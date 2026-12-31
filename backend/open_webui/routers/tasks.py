import logging
import time
from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from open_webui.constants import ERROR_MESSAGES
from open_webui.events import EVENTS, publish_event
from open_webui.internal.db import get_async_db_context, get_async_session
from open_webui.models.chats import Chat, ChatTitleIdResponse
from open_webui.models.config import Config
from open_webui.models.folders import Folders
from open_webui.models.groups import Groups
from open_webui.models.notifications import emit_changes, insert_notifications
from open_webui.models.tags import TagModel, Tags, get_tag_id
from open_webui.models.tasks import (
    TASK_SORT_KEYS,
    STATUS_GLYPHS,
    Task,
    TaskForm,
    TaskHistoryModel,
    TaskModel,
    Tasks,
    TaskUpdateForm,
    task_statuses,
)
from open_webui.models.users import Users
from open_webui.routers.chats import add_active_state_to_chat_list
from open_webui.routers.folders import check_folders_permission
from open_webui.socket.main import emit_to_users
from open_webui.utils.access_control.folders import accessible_folder_ids, has_folder_access
from open_webui.utils.access_control.tasks import folder_user_ids, has_task_access
from open_webui.utils.auth import get_verified_user, is_verified_user
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

log = logging.getLogger(__name__)

router = APIRouter()


async def check_tasks_enabled(request: Request, user=Depends(get_verified_user)):
    if not await Config.get('tasks.enable'):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=ERROR_MESSAGES.FEATURE_DISABLED('Tasks'))
    # Tasks live in folders, so they need folders too.
    await check_folders_permission(request, user)


class TaskResponse(TaskModel):
    folder: Optional[dict] = None
    user: Optional[dict] = None
    assignee: Optional[dict] = None
    chat_count: int = 0
    write_access: Optional[bool] = None
    # The task's tags as list rows show them: id, name and color.
    tags: list[dict] = []


class TaskListResponse(BaseModel):
    tasks: list[TaskResponse]
    total: int
    has_more: bool


class TaskHistoryResponse(TaskHistoryModel):
    user: Optional[dict] = None


class TaskChatResponse(ChatTitleIdResponse):
    user_id: str
    owner_name: Optional[str] = None


async def task_responses(tasks: list[TaskModel], db: AsyncSession, user=None) -> list[TaskResponse]:
    """Tasks with their folder, creator and assignee, fetched once for the whole list.

    With a user, each task also says whether that user may edit it, checked once per folder.
    """
    folders = {
        folder.id: folder for folder in await Folders.get_folders_by_ids(list({t.folder_id for t in tasks}), db=db)
    }
    writable = (
        {id: await has_folder_access(user.id, folder, 'write', db) for id, folder in folders.items()} if user else {}
    )
    user_ids = {t.user_id for t in tasks} | {t.assignee_id for t in tasks if t.assignee_id}
    users = {
        u.id: {'id': u.id, 'name': u.name, 'archived_at': u.archived_at}
        for u in await Users.get_users_by_user_ids(list(user_ids), db=db)
    }
    chat_counts = await Tasks.get_chat_counts([t.id for t in tasks], db=db)
    tags = await Tags.get_tags_by_resources('task', [t.id for t in tasks], db=db)
    responses = []
    for task in tasks:
        folder = folders.get(task.folder_id)
        responses.append(
            TaskResponse(
                **task.model_dump(),
                folder=(
                    {
                        'id': folder.id,
                        'user_id': folder.user_id,
                        'name': folder.name,
                        'icon': (folder.meta or {}).get('icon'),
                        'statuses': (folder.meta or {}).get('statuses') or [],
                    }
                    if folder
                    else None
                ),
                user=users.get(task.user_id),
                assignee=users.get(task.assignee_id) if task.assignee_id else None,
                chat_count=chat_counts.get(task.id, 0),
                write_access=writable.get(task.folder_id) if user else None,
                tags=tags.get(task.id, []),
            )
        )
    return responses


async def get_readable_task(id: str, user, db: AsyncSession, permission: str = 'read') -> TaskModel:
    task = await Tasks.get_task_by_id(id, db=db)
    if task is None or not await has_task_access(user.id, task, 'read', db):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=ERROR_MESSAGES.NOT_FOUND)
    if permission == 'write' and not await has_task_access(user.id, task, 'write', db):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=ERROR_MESSAGES.ACCESS_PROHIBITED)
    return task


async def get_writable_folder(folder_id: str, user, db: AsyncSession):
    folder = await Folders.get_folder_by_id(folder_id, db=db)
    if folder is None or not await has_folder_access(user.id, folder, 'write', db):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=ERROR_MESSAGES.NOT_FOUND)
    return folder


def check_status(statuses: list[dict], value: str | None) -> None:
    if value is not None and all(item['id'] != value for item in statuses):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Unknown status for this folder')


async def check_assignee(folder, assignee_id: str | None, db: AsyncSession) -> None:
    if assignee_id is None:
        return
    writers = await folder_user_ids(folder, 'write', db)
    if writers is not None and assignee_id not in writers:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail='The assignee must be able to edit the folder'
        )
    if not is_verified_user(await Users.get_user_by_id(assignee_id, db=db)):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Unknown assignee')


async def notify_task_change(task: TaskModel, actor_id: str, db: AsyncSession) -> None:
    """Refresh open task lists and pages of everyone who can read the task's folder."""
    folder = await Folders.get_folder_by_id(task.folder_id, db=db)
    readers = await folder_user_ids(folder, 'read', db) if folder else None
    [response] = await task_responses([task], db)
    await emit_to_users(
        'events',
        {'data': {'type': 'task:changed', 'data': {'task': response.model_dump()}}},
        list(readers if readers is not None else {actor_id}),
    )


async def notify_assignee(task: TaskModel, actor_id: str) -> None:
    if not task.assignee_id or task.assignee_id == actor_id:
        return
    async with get_async_db_context() as db:
        recipients = await insert_notifications(
            recipients={task.assignee_id: 'task.assigned'},
            event_key=f'task.assigned:{task.id}:{time.time_ns()}',
            actor_id=actor_id,
            resource_type='task',
            resource_id=task.id,
            object_type='task',
            object_id=task.id,
            data={'number': task.number},
            db=db,
        )
        await db.commit()
    await emit_changes(recipients)


############################
# Tasks
############################


@router.get('/', response_model=TaskListResponse, dependencies=[Depends(check_tasks_enabled)])
async def get_tasks(
    folder_id: Optional[str] = None,
    assigned_to_me: bool = False,
    created_by_me: bool = False,
    search: Optional[str] = Query(default=None, max_length=256),
    status_ids: list[str] = Query(default=[], alias='status'),
    # 'none' keeps tasks whose status has no category.
    categories: list[Literal[(*STATUS_GLYPHS, 'none')]] = Query(default=[], alias='category'),
    priorities: list[str] = Query(default=[], alias='priority'),
    assignee_ids: list[str] = Query(default=[], alias='assignee_id'),
    folder_ids: list[str] = Query(default=[], alias='folder'),
    # 'none' keeps untagged tasks.
    tag_ids: list[str] = Query(default=[], alias='tag'),
    # Seconds; keeps tasks changed since then, as the folder chat list's Updated filter does.
    updated_at_gte: Optional[int] = None,
    sort_by: str = 'updated_at',
    sort_dir: Literal['asc', 'desc'] = 'desc',
    page: int = Query(default=1, ge=1),
    user=Depends(get_verified_user),
    db: AsyncSession = Depends(get_async_session),
):
    if sort_by not in TASK_SORT_KEYS:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Unknown sort')
    group_ids = {group.id for group in await Groups.get_groups_by_member_id(user.id, db=db, include_inherited=True)}
    page_data = await Tasks.get_tasks(
        accessible_folder_ids(user.id, group_ids, 'read'),
        folder_id=folder_id,
        assignee_id=user.id if assigned_to_me else None,
        creator_id=user.id if created_by_me else None,
        statuses=status_ids,
        categories=categories,
        priorities=priorities,
        assignee_ids=assignee_ids,
        folder_ids=folder_ids,
        tag_ids=tag_ids,
        updated_at_gte=updated_at_gte,
        search=search,
        sort_by=sort_by,
        sort_dir=sort_dir,
        page=page,
        db=db,
    )
    return TaskListResponse(
        tasks=await task_responses(page_data['tasks'], db, user),
        total=page_data['total'],
        has_more=page_data['has_more'],
    )


@router.get('/assignees', dependencies=[Depends(check_tasks_enabled)])
async def get_task_assignees(
    folder_id: str,
    query: str = Query(default='', max_length=256),
    user=Depends(get_verified_user),
    db: AsyncSession = Depends(get_async_session),
):
    """Everyone who can edit the folder, plus archived people still holding tasks here when there is no search."""
    folder = await Folders.get_folder_by_id(folder_id, db=db)
    if folder is None or not await has_folder_access(user.id, folder, 'read', db):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=ERROR_MESSAGES.NOT_FOUND)
    writers = await folder_user_ids(folder, 'write', db)
    if writers is None:
        # Open to everyone: search the users instead of listing them all.
        result = await Users.get_users(
            filter={'query': query, 'archived': False, 'roles': ['user', 'admin']}, limit=30, db=db
        )
        users = result['users']
    else:
        users = await Users.get_users_by_user_ids(list(writers), db=db)
        text = query.strip().lower()
        users = [
            u
            for u in users
            if is_verified_user(u) and (not text or text in u.name.lower() or text in (u.email or '').lower())
        ]
    if not query:
        assignee_ids = await db.scalars(select(Task.assignee_id).where(Task.folder_id == folder_id).distinct())
        users += [u for u in await Users.get_users_by_user_ids(list(assignee_ids), db=db) if u.archived_at]
    return sorted(
        [{'id': u.id, 'name': u.name, 'archived_at': u.archived_at} for u in users],
        key=lambda entry: (entry['id'] != user.id, entry['name'].casefold()),
    )


@router.get('/tags', dependencies=[Depends(check_tasks_enabled)])
async def get_task_tag_counts(
    folder_id: Optional[str] = None,
    user=Depends(get_verified_user),
    db: AsyncSession = Depends(get_async_session),
):
    """Tags on the tasks the user can read, or a folder's, with how many carry each; for filters and pickers."""
    group_ids = {group.id for group in await Groups.get_groups_by_member_id(user.id, db=db, include_inherited=True)}
    task_ids = select(Task.id).where(Task.folder_id.in_(accessible_folder_ids(user.id, group_ids, 'read')))
    if folder_id:
        task_ids = task_ids.where(Task.folder_id == folder_id)
    return await Tags.get_tag_counts('task', task_ids, db=db)


@router.get('/count', dependencies=[Depends(check_tasks_enabled)])
async def count_folder_tasks(
    folder_id: str, user=Depends(get_verified_user), db: AsyncSession = Depends(get_async_session)
):
    """How many tasks a folder and its subfolders hold; they go with the folder when it's deleted."""
    folder = await Folders.get_folder_by_id(folder_id, db=db)
    if folder is None or not await has_folder_access(user.id, folder, 'read', db):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=ERROR_MESSAGES.NOT_FOUND)
    folder_ids = await Folders.get_folder_ids_by_id_and_user_id_in_subtree(folder_id, folder.user_id, db=db)
    return {'count': await Tasks.count_tasks_by_folder_ids(folder_ids, db=db)}


@router.post('/create', response_model=TaskResponse, dependencies=[Depends(check_tasks_enabled)])
async def create_task(
    request: Request,
    form_data: TaskForm,
    user=Depends(get_verified_user),
    db: AsyncSession = Depends(get_async_session),
):
    folder = await get_writable_folder(form_data.folder_id, user, db)
    statuses = task_statuses(folder.meta)
    check_status(statuses, form_data.status)
    await check_assignee(folder, form_data.assignee_id, db)

    task = await Tasks.insert_new_task(user.id, form_data, statuses, db=db)
    if form_data.tags:
        await Tags.set_resource_tags('task', task.id, form_data.tags, folder.user_id, db=db)
    await publish_event(
        request,
        EVENTS.TASK_CREATED,
        actor=user,
        subject_id=task.id,
        data={'title': task.title, 'folder_id': task.folder_id, 'number': task.number},
    )
    await notify_assignee(task, user.id)
    await notify_task_change(task, user.id, db)
    [response] = await task_responses([task], db, user)
    return response


@router.get('/id/{id}', response_model=TaskResponse, dependencies=[Depends(check_tasks_enabled)])
async def get_task_by_id(id: str, user=Depends(get_verified_user), db: AsyncSession = Depends(get_async_session)):
    task = await get_readable_task(id, user, db)
    [response] = await task_responses([task], db, user)
    return response


class TaskTagForm(BaseModel):
    name: str = Field(min_length=1, max_length=64)


class TaskTagColorForm(TaskTagForm):
    # A palette name chosen by the frontend, e.g. 'blue'; the server only stores it.
    color: str = Field(min_length=1, max_length=32, pattern=r'^[a-z][a-z0-9-]*$')


async def get_tag_owner(task: TaskModel, db: AsyncSession) -> str:
    """Whose tags a task's are: its folder owner's, so every task in a folder shares one set."""
    folder = await Folders.get_folder_by_id(task.folder_id, db=db)
    if folder is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=ERROR_MESSAGES.NOT_FOUND)
    return folder.user_id


@router.get('/id/{id}/tags', response_model=list[TagModel], dependencies=[Depends(check_tasks_enabled)])
async def get_task_tags(id: str, user=Depends(get_verified_user), db: AsyncSession = Depends(get_async_session)):
    await get_readable_task(id, user, db)
    return await Tags.get_tags_by_resource('task', id, db=db)


@router.post('/id/{id}/tags', response_model=list[TagModel], dependencies=[Depends(check_tasks_enabled)])
async def add_task_tag(
    id: str,
    form_data: TaskTagForm,
    user=Depends(get_verified_user),
    db: AsyncSession = Depends(get_async_session),
):
    task = await get_readable_task(id, user, db, 'write')
    # 'none' is how filters name untagged tasks.
    if get_tag_id(form_data.name) == 'none':
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=ERROR_MESSAGES.DEFAULT('Tag name cannot be "None"')
        )
    await Tags.add_tag_to_resource('task', id, form_data.name, await get_tag_owner(task, db), db=db)
    await notify_task_change(task, user.id, db)
    return await Tags.get_tags_by_resource('task', id, db=db)


@router.delete('/id/{id}/tags', response_model=list[TagModel], dependencies=[Depends(check_tasks_enabled)])
async def remove_task_tag(
    id: str,
    form_data: TaskTagForm,
    user=Depends(get_verified_user),
    db: AsyncSession = Depends(get_async_session),
):
    task = await get_readable_task(id, user, db, 'write')
    await Tags.remove_tag_from_resource('task', id, form_data.name, await get_tag_owner(task, db), db=db)
    await notify_task_change(task, user.id, db)
    return await Tags.get_tags_by_resource('task', id, db=db)


@router.patch('/id/{id}/tags', response_model=list[TagModel], dependencies=[Depends(check_tasks_enabled)])
async def update_task_tag_color(
    id: str,
    form_data: TaskTagColorForm,
    user=Depends(get_verified_user),
    db: AsyncSession = Depends(get_async_session),
):
    task = await get_readable_task(id, user, db, 'write')
    tags = await Tags.get_tags_by_resources('task', [id], db=db)
    if get_tag_id(form_data.name) not in [tag['id'] for tag in tags.get(id, [])]:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=ERROR_MESSAGES.ACCESS_PROHIBITED)
    owner = await get_tag_owner(task, db)
    if not await Tags.update_tag_color_by_name_and_user_id(form_data.name, owner, form_data.color, db=db):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=ERROR_MESSAGES.ACCESS_PROHIBITED)
    await notify_task_change(task, user.id, db)
    return await Tags.get_tags_by_resource('task', id, db=db)


@router.post('/id/{id}/update', response_model=TaskResponse, dependencies=[Depends(check_tasks_enabled)])
async def update_task_by_id(
    request: Request,
    id: str,
    form_data: TaskUpdateForm,
    user=Depends(get_verified_user),
    db: AsyncSession = Depends(get_async_session),
):
    task = await get_readable_task(id, user, db, 'write')
    changes = form_data.model_dump(include=form_data.model_fields_set)
    if 'title' in changes and changes['title'] is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='A task needs a title')
    if 'status' in changes and changes['status'] is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='A task needs a status')

    folder_id = changes.pop('folder_id', None) or task.folder_id
    folder = await get_writable_folder(folder_id, user, db)
    statuses = task_statuses(folder.meta)
    check_status(statuses, changes.get('status'))
    if changes.get('assignee_id'):
        await check_assignee(folder, changes['assignee_id'], db)

    previous_assignee = task.assignee_id
    if folder_id != task.folder_id:
        # The assignee comes along only if they can edit the new folder too.
        if 'assignee_id' in changes:
            keep = changes['assignee_id'] is not None
        else:
            writers = await folder_user_ids(folder, 'write', db)
            keep = (
                task.assignee_id is not None
                and (writers is None or task.assignee_id in writers)
                and is_verified_user(await Users.get_user_by_id(task.assignee_id, db=db))
            )
        task = await Tasks.move_task(id, user.id, folder_id, statuses, keep, db=db)

    task = await Tasks.update_task(id, user.id, changes, statuses, db=db)
    await publish_event(
        request,
        EVENTS.TASK_UPDATED,
        actor=user,
        subject_id=task.id,
        data={'title': task.title, 'folder_id': task.folder_id, 'number': task.number},
    )
    if task.assignee_id != previous_assignee and task.assignee_id:
        await publish_event(
            request,
            EVENTS.TASK_ASSIGNED,
            actor=user,
            subject_id=task.id,
            data={'title': task.title, 'assignee_id': task.assignee_id},
        )
        await notify_assignee(task, user.id)
    await notify_task_change(task, user.id, db)
    [response] = await task_responses([task], db, user)
    return response


@router.delete('/id/{id}/delete', response_model=bool, dependencies=[Depends(check_tasks_enabled)])
async def delete_task_by_id(
    request: Request, id: str, user=Depends(get_verified_user), db: AsyncSession = Depends(get_async_session)
):
    task = await get_readable_task(id, user, db, 'write')
    folder = await Folders.get_folder_by_id(task.folder_id, db=db)
    if user.role != 'admin' and user.id not in {task.user_id, folder.user_id if folder else None}:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=ERROR_MESSAGES.ACCESS_PROHIBITED)
    await Tasks.delete_tasks([task.id], db=db)
    await publish_event(
        request,
        EVENTS.TASK_DELETED,
        actor=user,
        subject_id=task.id,
        data={'title': task.title, 'folder_id': task.folder_id},
    )
    readers = await folder_user_ids(folder, 'read', db) if folder else None
    await emit_to_users(
        'events',
        {'data': {'type': 'task:deleted', 'data': {'id': task.id, 'folder_id': task.folder_id}}},
        list(readers if readers is not None else {user.id}),
    )
    return True


@router.get('/id/{id}/history', response_model=list[TaskHistoryResponse], dependencies=[Depends(check_tasks_enabled)])
async def get_task_history(id: str, user=Depends(get_verified_user), db: AsyncSession = Depends(get_async_session)):
    await get_readable_task(id, user, db)
    history = await Tasks.get_history(id, db=db)
    user_ids = list({row.user_id for row in history if row.user_id})
    users = {u.id: u.name for u in await Users.get_users_by_user_ids(user_ids, db=db)}
    return [
        TaskHistoryResponse(
            **row.model_dump(),
            user={'id': row.user_id, 'name': users[row.user_id]} if row.user_id in users else None,
        )
        for row in history
    ]


@router.get('/id/{id}/chats', response_model=list[TaskChatResponse], dependencies=[Depends(check_tasks_enabled)])
async def get_task_chats(
    request: Request, id: str, user=Depends(get_verified_user), db: AsyncSession = Depends(get_async_session)
):
    """The chats started from this task that the caller can open, newest first."""
    from open_webui.models.chats import Chats

    await get_readable_task(id, user, db)
    rows = (
        await db.execute(
            select(Chat.id, Chat.title, Chat.user_id, Chat.meta, Chat.folder_id, Chat.updated_at, Chat.created_at)
            .where(Chat.task_id == id, Chat.archived.is_(False))
            .order_by(Chat.updated_at.desc())
        )
    ).all()
    visible = [row for row in rows if await Chats.has_chat_access(row.id, user, db=db, chat=row)]
    owners = {u.id: u.name for u in await Users.get_users_by_user_ids(list({row.user_id for row in visible}), db=db)}
    chats = [
        TaskChatResponse(
            id=row.id,
            title=row.title,
            updated_at=row.updated_at,
            created_at=row.created_at,
            user_id=row.user_id,
            owner_name=owners.get(row.user_id),
        )
        for row in visible
    ]
    return await add_active_state_to_chat_list(request, chats, db=db)


# >>> petal · hush · begin >>>
##################################
#
# 🌸 petal · hush  ·  v0.17  (petal-patch, grafted by petal-hush-apply.sh)
# Petal writes the whisper in the empty chat field, at runtime.
# called directly through generate_chat_completion, like title
# generation — never through the chat pipeline, so memory injection,
# background review and the ledger never see it. nothing is saved to any chat.
#
# v0.3 · upstream errors come back loud with the model name.
# v0.4 · every failure names its model AND its real reason.
# v0.5 · app.state.MODELS is filled lazily in 0.12 — we fill it like chat does.
# v0.6 · the model is picked exactly like a new chat picks it, and Petal is
#        asked in HER OWN model so her system prompt + params shape every line.
# v0.7 · a trimmed answer says WHY ('reason').
# v0.8 · lenses + reply whispers + privacy by design:
#        · your lenses live in petal-lenses/ at the fork root — hand-tuned,
#          never generated, never served (the old static copies were public)
#        · GET /petal_hush/pool hands the page your lines, signed-in only
#        · mode 'reply': after you send, the server waits (a primary-key
#          lookup about once a second, no GPU) until Petal's reply is done,
#          then she whispers from that exchange through the reply lens
#        · everything shareable is numbers: debug, logs and errors carry
#          counts and reasons, never your words or hers. 'peek' is the one
#          explicit door to the text, for your eyes in your own console.
# v0.9 · time sense + lingering:
#        · open lens knows {{LAST_CHAT}} — when you two last talked
#        · reply lens knows {{LAST_SENT}} — when you last wrote in this chat
#        · mode 'linger': you've been quiet (window focused) since her whisper —
#          she writes a new one through petal-lenses/hush-linger.txt, knowing
#          {{QUIET}}, {{QUIET_SECONDS}}, {{LAST_WHISPER}} and {{LINGER_COUNT}}
# v0.10 · the new-chat page lingers too (mode 'linger' with no chat) —
#         lens petal-lenses/hush-open-linger.txt, same variables + {{LAST_CHAT}}
# v0.11 · presence in every linger: {{PRESENCE}} ('right here' … 'likely away'),
#         {{PRESENCE_SCORE}} (0–100), {{LAST_ACTIVE}} ('12 seconds ago'), {{DEVICE}}
# v0.12 · the pin: POST /petal_hush/pin renders the whisper she answered through
#         petal-lenses/hush-pin.txt and records it, keyed to Petal's reply id, in
#         data/petal/hush-pins.jsonl (private, git-ignored) — the page rides the note
#         at the bottom of the request's system message. the ledger reads the record
#         so a thumbed reply trains with the note she actually saw.
# v0.13 · fits the field on every device: the page says 'phone' or 'computer',
#         each has its own max (hush.json: max_chars / max_words for computer,
#         max_chars_phone / max_words_phone for phone). every lens can say
#         {{MAX_WORDS}} and {{MAX_CHARS}}. a line that comes out too long gets
#         ONE second ask with a gentle 'shorter please' before it's let go.
# v0.13.1 · a new chat's FIRST message is sent with no chat id (0.12 makes the chat
#           server-side) — the pin is recorded anyway, keyed by her reply id.
# v0.14 · reading time + the pulse:
#         · reply mode answers with 'pace' (numbers): her reply's length, how long it
#           streamed, how long the whisper took — the page waits that reading out
#           before her line types itself in. dials in hush.json: reply_read_base,
#           reply_read_cps, reply_read_max, reply_rest (the line while you read)
#         · POST /petal_hush/pulse: how she wrote this message (numbers only — when
#           she began, how long she wrote, typed / pasted / erased / sent, pauses,
#           emptied fields, time looked away) rendered through petal-lenses/hush-pulse.txt
#           and recorded, keyed to Petal's reply id, in data/petal/hush-pulse.jsonl.
#           the 🌸 petal · pulse filter sets the note in her system message — it rides
#           on every typed message, whisper or not. dials: "pulse": false · pulse_pause
# v0.14.1 · temp-chat silence (sprint contract 0): upstream now mints temp chats as
#           'temporary:…' (legacy 'local:'), so the old startswith('local') let
#           temp chats through. every check now asks is_saved_chat_id() — temp
#           and channel chats record nothing; the reasons she reads are unchanged.
# v0.15 · the gentle stop (sprint contract 8): while the launcher tucks Petal in (a stop,
#         a restart, a mode / model / profile switch) it leaves
#         Petal-App-Data/petal-launcher/gentle-stop.json. as long as it's there the hush
#         starts nothing new — no ask, no 'shorter please' retry — and answers
#         {whisper: null, gentle_stop: true}, a quiet 200, so the page lets the pool carry
#         the room and never counts it as a miss. work already in flight finishes.
# v0.16 · the clock switch (ch11 §11.7): when petal-witch-forge says the clock is hidden
#         (forge_core.clock_hidden(doc), `forge.py clock --hide`), every hush line Petal reads
#         keeps the day and loses the hour: {{CURRENT_TIME}} leaves (with the comma before it),
#         {{CURRENT_DATETIME}} becomes the date. whispers, the pin and the pulse alike. no forge
#         core, no forge.json, an error or an answer that isn't a bool → hidden. asked at most
#         every 2 s; debug says clock: hidden|shown and why.
# v0.17 · the pin knows her thank-you (A27): the line she wrote for your feedback now lives in the whisper
#         (hush.js v0.13's reflex). answer it and the pin says so — kind 'thanks' — instead of calling it
#         an opening line. verdict-blind like the line itself: it never says how you rated.
# v0.18 · her line as she writes it (A47): a page asking with "stream": true gets application/x-ndjson —
#         {"t":"line","text":…} each time more of the line is certain (utils/petal_hush_stream.py: the same
#         rules as _petal_hush_clean, cut where her words have reached), {"t":"again"} when a line grew past
#         the field and she begins once more, shorter (the second ask, as before), and {"t":"done",…} with
#         exactly what the JSON answer always held. the model is stopped the moment her first line ends,
#         or the moment it can no longer fit. thinking is off for the streamed ask (ch11: thinking is off,
#         everywhere). "wait": "only" (reply mode) waits for her reply to finish and answers its pace
#         without asking her anything: the page reads out the reading time first, then asks live.
#         answers that never reach the model (reasons, the gentle stop) stay plain JSON.
# v0.19 · how it streamed (A48): the "done" of a live line carries how {steps, first_ms, span_ms, pieces,
#         chunks, thinking, whole?} and the log line says the same, numbers only: a line that lands in one step
#         names why (answered whole · only thinking · one piece), and span_ms shows how fast she wrote it.
# v0.20 · a calmer hush (A52):
#         · her words live in the Petal Hush filter's valves (utils/petal_hush_words.py): open · reply · linger ·
#           open_linger · pin · pulse · facts · avoid · again · length_guard, written from her phone. its seed reads
#           her petal-lenses/ first, so installing it changes no prompt. an emptied valve stays silent. with no
#           filter, her lenses speak, then the fork's old words (a bridge until Petal Hush is installed)
#         · the length guard has her switch (§11.10): measure (default: one ask, a graceful trim at a word boundary,
#           counted; the field only ever shows whole words that stay) · ask (the old second ask, her `again` words)
#           · off (no limit)
#         · a markdown quote (> "…") arrives as a flag ("quote": true) the page draws as a pink quote; other stray
#           markdown is cleaned the same gentle way (utils/petal_hush_stream.unmark), on the stream and the answer
#         · facts by slot: {{LISTENING}} (her voice reading a reply) · {{PICK}} (a pick open, her phone's side) ·
#           [[ … ]] parts that disappear when their slot is empty · {{FACTS}} places her facts lines
# v0.21 · hush grows and speaks markdown (A53):
#         · her light markdown rides as marks ("marks": [[start, end, kind]], kind b · i · code) on every line and on
#           the answer, over the text with every marker let go (utils/petal_hush_stream.markdown): the page draws
#           them styled, never a raw * _ ` or >; a marker that never closes, or crosses another, styles nothing
#         · the length guard's default is off: a line that fits the grown field (hush.json grow_rows · grow_rows_phone,
#           4 rows by default, her one-row dials times its rows) is never cut; past that cap it's let go gracefully at a
#           word, as measure does at one row (trimmed.at: cap). measure and ask keep their one row, as before
#         · the pool tells the page grow_rows · grow_rows_phone
#
# v0.22 · a long whisper is read whole (A57, lily dec 11: "I want to be able to read whatever she says in those
#         moments"):
#         · her field grows to 6 rows by default (grow_rows · grow_rows_phone, was 4), and past them the page's
#           glass scrolls (her wheel, her thumb; a tap still writes)
#         · what is kept of her line is its own dial: keep_rows · keep_rows_phone (24 · 40 by default, her one-row
#           dials times its rows: about 1,700 characters either way): past it the line is let go at a word
#           (trimmed.at: cap), as before at the grown field
#         · the pool tells the page keep_rows · keep_rows_phone too (its console names them)
#
# v0.23 · the whisper she answered, named (A59):
#         · the pin record (data/petal/hush-pins.jsonl, schema petal-hush/pin@2) names the line itself: `whisper`
#           (the words that glowed in her field when she began writing), beside `note` (what rode in her system prompt)
#         · hush keeps a small store of its own, names and numbers only: Petal-App-Data/petal-hush/whispers-YYYY-MM.jsonl
#           (700/600) · one line per line Petal wrote for the field (ev written: mode, device, chars) and one per
#           whisper she answered (ev answered: kind, origin, device, waited_s, wrote_s, lingers) · never a word, never
#           a chat id · GET /petal_hush/share?days=N (admin) → per day: written, answered by origin, the reply-after
#           share (answered live / written)
#
# v0.24 · her thumb, answered live (HUSH-THUMB, utils/petal_hush_thumb.py):
#         · mode 'thumb' {chat_id, message_id, note?}: on her thumb (and her note's save) Petal writes a whisper right
#           then, streamed like every live line. nothing is written ahead of time (A26's pool is retired)
#         · asked through the ask door (A56): her turn built the way a reply of hers is (her card, her system prompt,
#           her filters, her state, her memories), on the model of the reply she rated, named petal-open-webui/hush
#           and a whisper at the wellspring, a numbers-only row in the door's log. her note rides along when she wrote
#           one; the verdict never does (no slot, no field: the page never sends it)
#         · her words: the Petal Hush filter's `thumb` valve when it has one (emptied: silent), else her thanks-ask.md
#         · her model away (no answer at its door, a gateway saying it isn't there, the gentle stop): no line at all,
#           the last word says {away: true, retry_s} and the page asks again then (never a canned line)
#         · hush's store keeps it as mode 'thumb'; answered, it pins as kind 'thumb' with trains: false
#
# v0.25 · porcelain only where skin lives (A-SMALL 3, utils/petal_tones.py): a skin tone (🏻…🏿) in her line stays only
#         right after an emoji that can wear one (👍 💅 ✋ 🙏 …), anywhere else it leaves (her phone drew one as a little
#         square of skin, dec 20). every mode, on the stream and the whole answer alike, before her marks are counted.
#         the page needs nothing new (≥ 0.24 still): hush.js mends the lines the server never saw on its own
#
# v0.26 · a whisper stays as long as she'd take to say it (A-BLOOM 2, lily dec 22: a long whisper faded before it was
#         read): the pool hands the page her voice's pace, `speak` {s_per_char, hangul_pace_x, min_expected_s,
#         offset_s, from} · the pace is her voice's own (VOICE-TAIL): Petal-App-Data/petal-voice/tail.json, merged
#         over the voice's defaults as the voice merges it, else the gate's GET /v1/petal/tail, else 0.065 s a
#         character (a hangul block ×3, never under 0.8 s) · offset_s: hush.json `speak_offset_s` (1.5 s) · read at
#         most once a minute, numbers only · the page (hush.js v0.28) holds every whisper at least that long
#
# v0.27 · her dials' own size (A-VIBES-c, lily dec 24: her field grew to 18 px on a computer and 20 on a phone, and her
#         one-row dials max_chars 72 · max_chars_phone 44 were fitted at 15 px): the pool tells the page `fit_px`, the
#         size those dials were fitted at (hush.json fit_px, 15 by default, 8–40), and the page fits them to her
#         field's own size on each device (a row holds max × fit_px ÷ her size characters), so a pool line fits its
#         rows as it did at 15 · nothing else moves here: her prompts, the guard and the rows kept of a live line read
#         the dials as she set them, so a live whisper is never cut any sooner (it scrolls in the glass instead) ·
#         the page (hush.js v0.30) needs ≥ 0.27
#
# v0.28 · her dials are hers (A-HUSH-b, lily dec 27: "the artificial 10 max takes my sense of agency away"):
#         · every hush.json dial she sets is honoured as she set it, whatever its size (linger_max any whole number:
#           0 = off, a very large one = as long as she's here · linger_growth from 1 up · the rest likewise): no clamp
#           here or on the page any more · only nonsense is refused (not a number, below zero, 0 where a pace or a
#           fade must divide) or adjusted (a half where a whole number belongs, a linger wait under 2 s that would ask
#           her model again and again, a share past 1, Infinity kept JSON-safe as 10^9), and the pool says which
#           and why: `dials {name: {value, by: yours|default, refused?|adjusted? {asked, why[, kept]}}}` ·
#           GET /petal_hush/dials (the hush card in Settings → 🌸 Petal) · nothing is ever silently overridden
#         · new dials: linger_floor_s (30: a line stays at least that long before a linger replaces it) ·
#           presence_min_phone (0: presence never blocks on her phone, its own closing is the guard) ·
#           presence_fade_phone (120, as the page always faded a phone)
#         · never mid listening: while her voice says a reading is in flight (utils/petal_listening.py: any page, any
#           app speaking in her voice), no whisper is asked: {whisper: null, listening: true, retry_s} and the page
#           waits (it waits on its own voice thread too, until her voice has finished plus her speak offset) · GET
#           /petal_hush/listening {listening, retry_s}: where the page looks before asking again (its field untouched)
#         · the page (hush.js v0.31) needs ≥ 0.28
#
# v0.29 · a first line that looks empty is passed over (A-HUSH-c, lily dec 30: one chat whose reply whisper never came):
#         · Petal mirrors the shape of the replies she's given, so her answer can open on a divider, a lone marker, a
#           label, an empty quote, a tag, one emoji. hush kept only her first line: there it cleaned to nothing, the model
#           wrote on to its own end, and no whisper came. now a line that says nothing (under 3 characters once it's
#           cleaned, or no letter and no number in it) is passed over and the next line with words is her whisper, the
#           model stopped at its end as always
#         · one rule for both cuts (utils/petal_hush_stream.her_line), so the live line starts at the line that counts
#           and nothing of a passed one is ever drawn
#         · at most 4 are passed over (PASS_MAX; blank lines never count): one more stops the model, and the reason is
#           "no line with words". a whisper of emojis alone (3 characters or more) is still hers when no words follow
#         · the debug numbers gain passed_over {count, kinds: {divider · marker · label · quote · emoji-only · tag ·
#           short: how many}} and the log line says the same: numbers and kinds, never her words
#         · the page needs nothing new (≥ 0.28 still)
#
# v0.30 · a whisper that opens on "Here" keeps its start (A-SKIN-b, lily dec 30):
#         · the label rule reached for any "here…:", so "Here, at 11:11, the garden opens for you" came out as "11, the
#           garden opens for you". now only an intro leaves: one that says here's and names the whisper before its colon
#           ("Here's one for you: …"), or a label alone on its line, passed over as v0.29 does ("Here you go:", then hers)
#         · one rule in both cuts (utils/petal_hush_stream: _label · _maybe_label): a line opening on "Here" is held only
#           while it may yet be an intro, then drawn as she writes it, and what's drawn is never cut back
#         · a chat's title walks its lines with the same eyes (utils/petal_titles.clean_title)
#         · the page needs nothing new (≥ 0.28 still)
#
# v0.31 · a label in her marks leaves too (A-DIARY, seen while v0.30 was built):
#         · "**Whisper:** come back" kept its label: the rule read her line before its marks were let go. now the label is
#           read again after (bold, italic, quoted, inside the bold with her words, after a quote's >), her words and
#           their own marks kept, by one rule in both cuts (utils/petal_hush_stream.read_line), nothing of it ever drawn
#         · still writing, a ~, a \ and a closing ` at the very end wait for the next letter as * and _ do: half of a mark
#           is never drawn, so nothing drawn is ever taken back
#         · a chat's title does the same with "**Title:** …" (utils/petal_titles)
#         · the page needs nothing new (≥ 0.28 still)
#
##################################

# 0.14 · upstream's tasks router now holds folder tasks (the old one became system_model): what the hush block took
# from the old router's header comes with the block
import re
from fastapi.responses import JSONResponse
from open_webui.routers.pipelines import process_pipeline_inlet_filter
from open_webui.utils.auth import get_admin_user
from open_webui.utils.chat import generate_chat_completion

import asyncio as _petal_asyncio
import importlib.util as _petal_importlib_util
import json as _petal_json
import os as _petal_os
import sys as _petal_sys
import threading as _petal_threading
import time as _petal_time
from pathlib import Path as _PetalPath

from open_webui.env import DATA_DIR as _PETAL_DATA_DIR
from open_webui.env import FRONTEND_BUILD_DIR as _PETAL_BUILD_DIR
from open_webui.env import STATIC_DIR as _PETAL_STATIC_DIR
from open_webui.models.chat_messages import ChatMessages as _PetalChatMessages
from open_webui.models.chats import Chats as _PetalChats
from open_webui.utils.chat_id import is_saved_chat_id as _petal_is_saved_chat_id
from open_webui.utils.misc import get_message_list as _petal_get_message_list
from open_webui.utils.misc import get_output_text as _petal_get_output_text
from open_webui.utils.models import get_all_models as _petal_get_all_models
from open_webui.utils.task import prompt_template as _petal_prompt_template
from open_webui.utils.task import replace_messages_variable as _petal_replace_messages
from open_webui.utils.task import replace_prompt_variable as _petal_replace_prompt
from fastapi.responses import StreamingResponse as _PetalStreamingResponse
from open_webui.utils import petal_hush_stream as _petal_hush_stream  # 🌸 A47 · her line as she writes it
from open_webui.utils import petal_hush_words as _petal_hush_words  # 🌸 A52 · her words, from her phone
from open_webui.utils import petal_hush_thumb as _petal_hush_thumb  # ✍🏻 HUSH-THUMB · her thumb, answered live

# your lenses — hand-tuned, never generated, never served. git-invisible by your own .gitignore.
# (this file is grafted into backend/open_webui/routers/tasks.py → parents[3] is the fork root)
_PETAL_LENSES = _PetalPath(
    _petal_os.getenv('PETAL_LENSES_DIR') or _PetalPath(__file__).resolve().parents[3] / 'petal-lenses'
)
# what scripts GROW (petal's pool lines) — private runtime data, beside OWUI's own, git-ignored upstream
_PETAL_GROWN = _PetalPath(_PETAL_DATA_DIR) / 'petal' / 'hush-grown.json'
# every pinned whisper, as rendered — the ledger's bridge from a thumb to what she saw
_PETAL_PINS = _PetalPath(_PETAL_DATA_DIR) / 'petal' / 'hush-pins.jsonl'
# every pulse, as rendered — how she wrote each message, keyed to Petal's reply
_PETAL_PULSE = _PetalPath(_PETAL_DATA_DIR) / 'petal' / 'hush-pulse.jsonl'
# the gentle stop (contract 8) — present while the launcher is putting Petal to bed
_PETAL_GENTLE_STOP = (
    _PetalPath(_petal_os.getenv('PETAL_APP_DATA') or '~/Gardens/Documents/Petal-App-Data').expanduser()
    / 'petal-launcher'
    / 'gentle-stop.json'
)


def _petal_gentle_stop():
    """the launcher's note while Petal is being tucked in ({service, reason, since}), else None.
    read fresh on every ask (a stat is nearly free), so the hush wakes the moment the file goes."""
    try:
        if not _PETAL_GENTLE_STOP.exists():
            return None
        return _petal_json.loads(_PETAL_GENTLE_STOP.read_text(encoding='utf-8')) or {}
    except Exception:
        return {}  # half-written or odd: still a stop


# 🌸 A59 · hush's own small store, names and numbers only (never a word, never a chat id)
_PETAL_HUSH_HOME = (
    _PetalPath(_petal_os.getenv('PETAL_APP_DATA') or '~/Gardens/Documents/Petal-App-Data').expanduser() / 'petal-hush'
)
_PETAL_HUSH_STORE_LOCK = _petal_threading.Lock()


def _petal_hush_note(ev, **numbers):
    """one line in hush's store: ev written | answered, plus names and numbers"""
    try:
        row = {'at': int(_petal_time.time()), 'ev': ev}
        for k, v in numbers.items():
            if isinstance(v, (int, float, bool)) or (isinstance(v, str) and len(v) <= 40) or v is None:
                row[k] = v
        _PETAL_HUSH_HOME.mkdir(parents=True, exist_ok=True)
        _petal_os.chmod(_PETAL_HUSH_HOME, 0o700)
        path = _PETAL_HUSH_HOME / f"whispers-{_petal_time.strftime('%Y-%m', _petal_time.localtime(row['at']))}.jsonl"
        with _PETAL_HUSH_STORE_LOCK:
            fd = _petal_os.open(path, _petal_os.O_WRONLY | _petal_os.O_APPEND | _petal_os.O_CREAT, 0o600)
            with _petal_os.fdopen(fd, 'a', encoding='utf-8') as f:
                f.write(_petal_json.dumps(row, separators=(',', ':')) + '\n')
            _petal_os.chmod(path, 0o600)
    except Exception as e:
        log.warning('petal hush: its store could not be written (%s)', type(e).__name__)


def _petal_hush_share(days=30, now=None):
    """per day (her local days): written · answered (by origin) · share (answered live / written)"""
    now = _petal_time.time() if now is None else now
    since = now - max(1, min(int(days), 400)) * 86400
    per = {}
    try:
        files = sorted(_PETAL_HUSH_HOME.glob('whispers-*.jsonl'))
    except Exception:
        files = []
    for path in files:
        try:
            lines = path.read_text(encoding='utf-8').splitlines()
        except Exception:
            continue
        for line in lines:
            try:
                row = _petal_json.loads(line)
            except ValueError:
                continue
            at = row.get('at') if isinstance(row, dict) else None
            if not isinstance(at, (int, float)) or at < since:
                continue
            day = _petal_time.strftime('%Y-%m-%d', _petal_time.localtime(at))
            d = per.setdefault(day, {'written': 0, 'answered': 0, 'answered_live': 0, 'by_origin': {}})
            if row.get('ev') == 'written':
                d['written'] += 1
            elif row.get('ev') == 'answered':
                d['answered'] += 1
                origin = row.get('origin') if isinstance(row.get('origin'), str) else 'petal'
                d['by_origin'][origin] = d['by_origin'].get(origin, 0) + 1
                if origin != 'pool':
                    d['answered_live'] += 1
    for d in per.values():
        d['share'] = round(d['answered_live'] / d['written'], 4) if d['written'] else None
    written = sum(d['written'] for d in per.values())
    live = sum(d['answered_live'] for d in per.values())
    return {'days': dict(sorted(per.items())), 'written': written, 'answered': sum(d['answered'] for d in per.values()),
            'answered_live': live, 'share': round(live / written, 4) if written else None,
            'store': 'Petal-App-Data/petal-hush/whispers-YYYY-MM.jsonl'}


def _petal_hush_thumb_wait(stop):
    """✍🏻 HUSH-THUMB · while she's being tucked in, her thumb's whisper waits: the page asks again soon"""
    why = (stop or {}).get('reason')
    return {'whisper': None, 'mode': 'thumb', 'away': True, 'gentle_stop': True,
            'why': 'gentle stop — Petal is being tucked in' + (f' ({why})' if why else ''),
            'retry_s': _petal_hush_thumb.RETRY_S}


async def _petal_hush_listening(mode):
    """🤫 v0.28 · never mid listening: while her voice says a reading is in flight (utils/petal_listening.py · any page,
    any device, any app that speaks in her voice), no whisper is asked · → the answer the page waits on, or None (no
    reading, or her voice can't say: as before)"""
    try:
        from open_webui.utils import petal_listening

        now = await petal_listening.reading()
    except Exception:
        now = None
    if now is not True:
        return None
    _PETAL_HUSH_HELD['listening'] += 1
    return {'whisper': None, 'mode': mode, 'listening': True, 'retry_s': _PETAL_HUSH_LISTEN_RETRY_S,
            'reason': 'her voice is reading to her: nothing asked until it has finished'}


_PETAL_HUSH_HELD = {'listening': 0}  # 🤫 v0.28 · asks held while her voice read to her (numbers only, since boot)


def _petal_hush_resting(mode, stop):
    why = (stop or {}).get('reason')
    return {
        'whisper': None,
        'mode': mode,
        'gentle_stop': True,
        'reason': 'gentle stop — Petal is being tucked in' + (f' ({why})' if why else '') + ', the pool carries the room',
    }


# ── the clock switch (ch11 §11.7): the forge keeps the day and drops the hour ─────────
# forge_core is petal-witch-forge's own (stdlib), read by path: $PETAL_FORGE_CORE, else the forge's
# default home (the same lookup as the forge's door, routers/petal_forge.py). it is put in sys.modules
# BEFORE exec_module: its dataclasses (`from __future__ import annotations`) look their own module up
# there while each class is built, and raise AttributeError when it isn't (ANA-HOUR's note).
_PETAL_FORGE_CORE = '~/Gardens/Transformation Sequences - Automation/petal_core/petal-witch-forge/core/forge_core.py'
_PETAL_FORGE_MODULE = '_petal_hush_forge_core'  # its own name: never shares a module with another reader
_PETAL_CLOCK_MEMO_S = 2.0
_PETAL_CLOCK_LOCK = _petal_threading.Lock()
_PETAL_CLOCK = {'at': None, 'hidden': True, 'by': 'not asked yet', 'core': None, 'module': None}
_PETAL_HOUR = r'(?:\(\s*\{\{CURRENT_TIME\}\}\s*\)|\[\s*\{\{CURRENT_TIME\}\}\s*\]|\{\{CURRENT_TIME\}\})'
_PETAL_HOUR_CUTS = (  # in this order, so each lens line keeps its own grammar
    re.compile(r'[ \t]*(?:,|·|—|–|-|\bat\b|\baround\b)[ \t]*' + _PETAL_HOUR),  # "Monday, 3 PM" · "Monday at 3 PM"
    re.compile(_PETAL_HOUR + r'[ \t]*(?:,|·)[ \t]*'),  # "3 PM, Monday"
    re.compile(r'[ \t]*' + _PETAL_HOUR),  # anywhere else
)


def _petal_forge_core():
    """the forge's own core, loaded once per version of its file (a new forge is read again)"""
    path = _PetalPath(_petal_os.getenv('PETAL_FORGE_CORE') or _PETAL_FORGE_CORE).expanduser()
    st = path.stat()  # FileNotFoundError: no forge here
    key = (str(path), st.st_mtime_ns, st.st_size)
    if _PETAL_CLOCK['core'] == key and _PETAL_CLOCK['module'] is not None:
        return _PETAL_CLOCK['module']
    spec = _petal_importlib_util.spec_from_file_location(_PETAL_FORGE_MODULE, path)
    module = _petal_importlib_util.module_from_spec(spec)
    _petal_sys.modules[_PETAL_FORGE_MODULE] = module  # before exec_module, or its dataclasses break
    try:
        spec.loader.exec_module(module)
    except BaseException:
        _petal_sys.modules.pop(_PETAL_FORGE_MODULE, None)
        _PETAL_CLOCK.update(core=None, module=None)
        raise
    _PETAL_CLOCK.update(core=key, module=module)
    return module


def _petal_clock_hidden():
    """(hidden, by) · the hour reaches her only when the forge says shown · asked at most every 2 s"""
    with _PETAL_CLOCK_LOCK:
        now = _petal_time.monotonic()
        if _PETAL_CLOCK['at'] is not None and now - _PETAL_CLOCK['at'] < _PETAL_CLOCK_MEMO_S:
            return _PETAL_CLOCK['hidden'], _PETAL_CLOCK['by']
        try:
            fc = _petal_forge_core()
        except FileNotFoundError:
            hidden, by = True, 'no forge core'
        except BaseException as e:  # a forge that can't load keeps the hour away
            hidden, by = True, f'the forge core did not load ({type(e).__name__})'
        else:
            try:
                if callable(getattr(fc, 'forge_path', None)) and callable(getattr(fc, 'home', None)) \
                        and not _PetalPath(fc.forge_path(fc.home())).exists():
                    hidden, by = True, 'no forge.json'
                else:
                    answer = fc.clock_hidden(fc.load())
                    hidden, by = (answer, 'the forge') if isinstance(answer, bool) else (True, 'the forge said no bool')
            except BaseException as e:
                hidden, by = True, f'the forge raised ({type(e).__name__})'
        _PETAL_CLOCK.update(at=now, hidden=hidden, by=by)
        return hidden, by


def _petal_hush_hide_hour(template: str) -> str:
    """the day stays, the hour leaves: {{CURRENT_DATETIME}} → the date, {{CURRENT_TIME}} (and its comma) out"""
    template = template.replace('{{CURRENT_DATETIME}}', '{{CURRENT_DATE}}')
    for cut in _PETAL_HOUR_CUTS:
        template = cut.sub('', template)
    return template


async def _petal_hush_template(template: str, user, stats=None) -> str:
    """OWUI's own filling (day, date, name…), once the clock switch has had its say"""
    hidden, by = await _petal_asyncio.to_thread(_petal_clock_hidden)
    if hidden:
        template = _petal_hush_hide_hour(template)
    if stats is not None:
        stats.update(clock='hidden' if hidden else 'shown', clock_by=by)
    return await _petal_prompt_template(template, user)


# where the old copies lived — read only as a migration fallback, and reported while they linger
_PETAL_SERVED = [
    ('served', _PetalPath(_PETAL_STATIC_DIR) / 'petal'),
    ('build', _PetalPath(_PETAL_BUILD_DIR) / 'static' / 'petal'),
]
_PETAL_LENS_NAMES = ('hush.json', 'hush-prompt.txt', 'hush-open.txt', 'hush-reply.txt', 'hush-pin.txt', 'hush-pulse.txt')

_PETAL_HUSH_REPLY_WAIT = 600  # seconds her reply may take before hush lets this one go
_PETAL_HUSH_WAITERS: dict = {}  # chat_id → newest waiter; older waits for that chat step aside

PETAL_HUSH_PROMPT = (
    "princess {{USER_NAME}} is about to open a fresh chat with you~ "
    "it's {{CURRENT_WEEKDAY}}, {{CURRENT_TIME}}. before she types, a tiny line of "
    "yours glows softly inside her empty message field, inviting her in. "
    "write that one line, in your own voice: short (under {{MAX_WORDS}} words), girly, "
    "a little witchy, a little teasing, addressed to her. one emoji at most. "
    "reply with the line only, nothing around it."
)
PETAL_HUSH_REPLY_PROMPT = (
    "you and princess {{USER_NAME}} are mid-conversation. here is where you left it:\n\n"
    "{{MESSAGES:END:4|middletruncate:600}}\n\n"
    "her message field is empty again, waiting for her answer. write one tiny line of yours "
    "that glows there — tied to what you two were just saying, inviting her reply. "
    "in your own voice, under {{MAX_WORDS}} words, one emoji at most. reply with the line only."
)
PETAL_HUSH_LINGER_PROMPT = (
    "you and princess {{USER_NAME}} are mid-conversation:\n\n"
    "{{MESSAGES:END:4|middletruncate:600}}\n\n"
    "after that, a little line of yours glowed in her empty message field: \u00ab{{LAST_WHISPER}}\u00bb. "
    "she has been quiet for {{QUIET}} since — not typing yet (on her {{DEVICE}}, she seems {{PRESENCE}}, last stirred {{LAST_ACTIVE}}). "
    "write one new tiny line for that field: notice the hush, gently, in your own voice — "
    "tease or coax her back, tied to what you two were just saying. "
    "under {{MAX_WORDS}} words, one emoji at most. reply with the line only."
)
PETAL_HUSH_OPEN_LINGER_PROMPT = (
    "princess {{USER_NAME}} opened a fresh chat with you, and a little line of yours glows in "
    "her empty message field: \u00ab{{LAST_WHISPER}}\u00bb. she's still here, window open, but "
    "hasn't started typing — {{QUIET}} so far (on her {{DEVICE}}, she seems {{PRESENCE}}). it's {{CURRENT_WEEKDAY}}, {{CURRENT_TIME}}. "
    "write one new tiny line for that field: notice her hesitating, gently, in your own voice — "
    "coax or tease her into beginning. under {{MAX_WORDS}} words, one emoji at most. reply with the line only."
)
PETAL_HUSH_PIN_PROMPT = (
    "<whisper_she_answered>\n"
    "your line, glowing in her empty field when she began to write: \u00ab{{WHISPER}}\u00bb\n"
    "it was {{KIND}}, {{LINGERED}}.\n"
    "it glowed {{WAITED}} before she began · she wrote for {{WROTE}} · longest stillness while it glowed: {{STILLEST}}\n"
    "she's on her {{DEVICE}} · presence just before she stirred to answer: {{PRESENCE_SCORE}}% ({{PRESENCE}})\n"
    "</whisper_she_answered>\n"
    "her message below is her answer to that line — let it color how you meet her; no need to quote it back."
)
PETAL_HUSH_PULSE_PROMPT = (
    "<how_she_wrote>\n"
    "she began {{BEGAN}} {{ANCHOR}} · wrote for {{WROTE}} · on her {{DEVICE}}\n"
    "typed {{TYPED}} · pasted {{PASTED}} · erased {{DELETED}} · sent {{SENT}} characters "
    "({{KEPT}}% of what she put down stayed)\n"
    "{{PAUSES}} pauses of {{PAUSE_MIN}} or more · longest {{LONGEST}} · "
    "emptied the field {{EMPTIED}}× · looked away {{AWAY}}\n"
    "</how_she_wrote>"
)
# 🌸 A52 · the prompts above (and these two tails) are the fork's old words: a bridge, spoken only while no Petal Hush
# filter is installed and no lens of hers exists. the filter's seed carries the same words; her valves win
PETAL_HUSH_AVOID = '(fresh words please — not these: {{AVOID}})'
PETAL_HUSH_AGAIN = ('(shorter please — at most {{MAX_WORDS}} words and {{MAX_CHARS}} characters, '
                    'it has to fit a small field on her {{DEVICE}})')
_PETAL_HUSH_BRIDGE = "the fork's old words (install Petal Hush)"
# 🌸 A52 · the length guard, counted (numbers only): lines measured, trimmed, asked again, let long
_PETAL_HUSH_GUARD = {'measure': 0, 'trimmed': 0, 'ask': 0, 'asked': 0, 'off': 0, 'long': 0}
_PETAL_HUSH_THINK = re.compile(r'<think>.*?</think>', re.S | re.I)
_PETAL_HUSH_DETAILS = re.compile(r'<details\b[^>]*>.*?</details>', re.S | re.I)


# ── lenses ────────────────────────────────────────────────────
def _petal_lens_text(*names):
    """(text, source) — the first non-empty lens among names, else (None, None)."""
    for name in names:
        try:
            text = (_PETAL_LENSES / name).read_text(encoding='utf-8').strip()
            if text:
                return text, f'petal-lenses/{name}'
        except Exception:
            pass
    return None, None


def _petal_read_json(path):
    try:
        data = _petal_json.loads(_PetalPath(path).read_text(encoding='utf-8'))
        return data if isinstance(data, dict) else {}
    except Exception:
        return None


def _petal_hush_open_prompt():
    text, src = _petal_lens_text('hush-open.txt', 'hush-prompt.txt')
    if text:
        return text, src
    try:  # migration fallback — the old public copy
        text = (_PetalPath(_PETAL_STATIC_DIR) / 'petal' / 'hush-prompt.txt').read_text(encoding='utf-8').strip()
        if text:
            return text, 'served static (exposed — move it to petal-lenses/)'
    except Exception:
        pass
    return PETAL_HUSH_PROMPT, _PETAL_HUSH_BRIDGE


def _petal_hush_reply_prompt():
    text, src = _petal_lens_text('hush-reply.txt')
    return (text, src) if text else (PETAL_HUSH_REPLY_PROMPT, _PETAL_HUSH_BRIDGE)


def _petal_hush_linger_prompt():
    text, src = _petal_lens_text('hush-linger.txt')
    return (text, src) if text else (PETAL_HUSH_LINGER_PROMPT, _PETAL_HUSH_BRIDGE)


def _petal_hush_open_linger_prompt():
    text, src = _petal_lens_text('hush-open-linger.txt')
    return (text, src) if text else (PETAL_HUSH_OPEN_LINGER_PROMPT, _PETAL_HUSH_BRIDGE)


async def _petal_hush_words_for(request, name):
    """🌸 A52 · (words, source) for one moment: the Petal Hush filter's valve (its seed when she left it alone; '' when
    she emptied it: silent), else her lens, else the fork's old words (the bridge)"""
    got = await _petal_hush_words.words(request.app)
    if got['installed']:
        value = got['values'].get(name)
        return (value if isinstance(value, str) else ''), got['from'].get(name, 'Petal Hush')
    lens = {
        'open': _petal_hush_open_prompt,
        'reply': _petal_hush_reply_prompt,
        'linger': _petal_hush_linger_prompt,
        'open_linger': _petal_hush_open_linger_prompt,
        'pin': _petal_hush_pin_prompt,
        'pulse': _petal_hush_pulse_prompt,
    }.get(name)
    if lens is not None:
        return lens()
    return {'avoid': PETAL_HUSH_AVOID, 'again': PETAL_HUSH_AGAIN}.get(name, ''), _PETAL_HUSH_BRIDGE


async def _petal_hush_guard(request):
    """🌸 A52 · (guard, again words, why): her length guard (the filter's valve, else hush.json's `length_guard`),
    off by default since A53 (never cut while it fits the grown field) · ask with her `again` emptied measures instead
    (there are no words to ask with)"""
    got = await _petal_hush_words.words(request.app)
    cfg, _ = _petal_hush_config()
    guard = _petal_hush_stream.guard_of(got['length_guard'] if got['installed'] else cfg.get('length_guard'))
    again, _src = await _petal_hush_words_for(request, 'again')
    if guard == 'ask' and not (again or '').strip():
        return 'measure', '', 'her again words are empty: measured instead'
    return guard, again, None


def _petal_hush_silent(mode, name, src):
    """🌸 A52 · her words for this moment are empty: no line, said plainly (never another source's words)"""
    return {'whisper': None, 'mode': mode, 'reason': f'her {name} words are empty ({src}): silent, as she chose'}


def _petal_hush_linger_values(form_data):
    """(values, stats) for any linger — how long the hush, her last line, which time."""
    try:
        quiet_s = max(0, int(float(form_data.get('quiet_seconds') or 0)))
    except (TypeError, ValueError):
        quiet_s = 0
    try:
        count = max(1, int(form_data.get('linger_count') or 1))
    except (TypeError, ValueError):
        count = 1
    last_whisper = re.sub(r'[\x00-\x1f\x7f]+', ' ', str(form_data.get('last_whisper') or '')).strip()[:160]
    try:
        score = min(100, max(0, int(float(form_data.get('presence') if form_data.get('presence') is not None else 100))))
    except (TypeError, ValueError):
        score = 100
    try:
        active_s = max(0, int(float(form_data.get('last_active_seconds') or 0)))
    except (TypeError, ValueError):
        active_s = 0
    device = 'phone' if form_data.get('device') == 'phone' else 'computer'
    word = 'right here' if score >= 85 else 'probably here' if score >= 65 else 'maybe drifting' if score >= 45 else 'likely away'
    values = {'QUIET': _petal_hush_dur(quiet_s), 'QUIET_SECONDS': quiet_s,
              'LAST_WHISPER': last_whisper or '…', 'LINGER_COUNT': count,
              'PRESENCE': word, 'PRESENCE_SCORE': score,
              'LAST_ACTIVE': _petal_hush_ago(active_s), 'DEVICE': device}
    return values, {'quiet_seconds': quiet_s, 'linger_count': count, 'presence': score, 'device': device}


# ── time, said the way you'd say it ──────────────────────────
def _petal_hush_dur(seconds) -> str:
    """'a few seconds' · '47 seconds' · '3 minutes' · '2 hours' · '4 days'"""
    s = max(0, int(seconds))
    def unit(n, word):
        return f'{n} {word}' + ('' if n == 1 else 's')
    if s < 10:
        return 'a few seconds'
    if s < 90:
        return unit(s, 'second')
    if s < 90 * 60:
        return unit(round(s / 60), 'minute')
    if s < 36 * 3600:
        return unit(round(s / 3600), 'hour')
    return unit(round(s / 86400), 'day')


def _petal_hush_ago(seconds) -> str:
    """'just now' · '3 minutes ago' · 'yesterday' · '4 days ago' · 'never before'"""
    if seconds is None:
        return 'never before'
    if seconds < 60:
        return 'just now'
    if 20 * 3600 <= seconds < 44 * 3600:
        return 'yesterday'
    return _petal_hush_dur(seconds) + ' ago'


def _petal_hush_fill(template: str, values: dict) -> str:
    """our own {{VARIABLES}} — filled before any chat text enters the template."""
    for key, value in values.items():
        template = template.replace('{{' + key + '}}', str(value))
    return template


async def _petal_hush_last_chat_seconds(user_id):
    """seconds since your newest message anywhere — None if you've never written."""
    rows = await _PetalChatMessages.get_messages_by_user_id(user_id, limit=20)
    for row in rows or []:
        if row.role == 'user' and row.created_at:
            return max(0, int(_petal_time.time() - row.created_at))
    return None


def _petal_hush_config():
    """(config dict, source) — your hush.json lens, else the old public copy, else defaults."""
    data = _petal_read_json(_PETAL_LENSES / 'hush.json')
    if data is not None:
        return data, 'petal-lenses/hush.json'
    data = _petal_read_json(_PetalPath(_PETAL_STATIC_DIR) / 'petal' / 'hush.json')
    if data is not None:
        return data, 'served static (exposed — move it to petal-lenses/)'
    return {}, 'defaults (no hush.json found)'


# 🤫 v0.28 · A-HUSH-b · her dials, honoured as she set them · each one's default and its kind:
#   count  a whole number from 0 (0 = none · off)      whole  a whole number from 1
#   secs   seconds from 0                               wait   a linger's quiet: seconds, never under _PETAL_HUSH_HAMMER_S
#   growth from 1 up                                    share  0 to 1 (how sure she's here)
#   pace   above 0 (it divides: a pace, a fade, a size)
_PETAL_HUSH_HAMMER_S = 2.0  # a linger's quiet under this would ask her model again and again: held here, and said
_PETAL_HUSH_MANY = 10**9  # Infinity, kept JSON-safe: as long as she's here
_PETAL_HUSH_DIALS = {
    'queue': (2, 'count'),
    'linger_after': (20, 'wait'),
    'linger_max': (3, 'count'),
    'linger_growth': (2, 'growth'),
    'linger_floor_s': (30, 'secs'),
    'queue_fresh_minutes': (15, 'secs'),
    'presence_min': (0.55, 'share'),
    'presence_min_phone': (0, 'share'),
    'presence_fade': (60, 'pace'),
    'presence_fade_phone': (120, 'pace'),
    'max_chars': (72, 'whole'),
    'max_chars_phone': (44, 'whole'),
    'max_words': (14, 'whole'),
    'max_words_phone': (9, 'whole'),
    'grow_rows': (6, 'whole'),
    'grow_rows_phone': (6, 'whole'),
    'keep_rows': (24, 'whole'),
    'keep_rows_phone': (40, 'whole'),
    'fit_px': (15, 'pace'),
    'reply_read_base': (2, 'secs'),
    'reply_read_cps': (22, 'pace'),
    'reply_read_max': (120, 'secs'),
    'pulse_pause': (5, 'pace'),
    'speak_offset_s': (1.5, 'secs'),
}
_PETAL_HUSH_LISTEN_RETRY_S = 3  # while her voice reads to her, the page asks again after this (and on her voice's end)
# her hush.json's other keys: switches and words, never numbers to honour (a key that's none of these is named on the card)
_PETAL_HUSH_WORDS_KEYS = frozenset({'petal', 'mine', 'reply_lines', 'reply_rest', 'live', 'reply_live', 'reply_on_open',
                                    'linger', 'pin', 'pulse', 'length_guard'})


def _petal_hush_echo(raw):
    """what she wrote, said back JSON-safe (a number as it is, words cut short, anything else by its kind)"""
    if isinstance(raw, bool):
        return raw
    if isinstance(raw, (int, float)):
        return raw if raw == raw and raw not in (float('inf'), float('-inf')) else str(raw).replace('inf', 'Infinity').replace('nan', 'NaN')
    if isinstance(raw, str):
        return raw[:60]
    return type(raw).__name__


def _petal_hush_dial(cfg, name):
    """🤫 v0.28 · one hush.json dial as she set it → (value, note) · honoured whatever its size; nonsense is refused
    (not a number, below zero, 0 where it must divide: her default stands) or adjusted (a half where a whole number
    belongs, a linger wait so short it would ask her model again and again, a share past 1, Infinity kept JSON-safe),
    and the note says which and why · note: {value, by: yours | default, refused? | adjusted? {asked, why}}"""
    default, kind = _PETAL_HUSH_DIALS[name]
    if not isinstance(cfg, dict) or name not in cfg:
        return default, {'value': default, 'by': 'default'}
    raw = cfg.get(name)
    asked = _petal_hush_echo(raw)

    def refused(why):
        return default, {'value': default, 'by': 'default', 'refused': {'asked': asked, 'why': why}}

    def adjusted(value, why):
        return value, {'value': value, 'by': 'yours', 'adjusted': {'asked': asked, 'why': why}}

    worded = None
    if isinstance(raw, str):  # a number written in quotes is still her number ("20" reads as 20, and the card says so)
        try:
            worded = float(raw.strip())
        except ValueError:
            worded = None
        if worded is None or worded != worded:
            return refused('not a number')
        raw = int(worded) if worded == int(worded) and worded not in (float('inf'), float('-inf')) else worded
    if isinstance(raw, bool) or not isinstance(raw, (int, float)):
        return refused('not a number')
    v = float(raw)
    if v != v:
        return refused('not a number (NaN)')
    if v < 0:
        return refused('below zero')
    if v == float('inf'):
        if kind == 'share':
            return adjusted(1, 'a share runs from 0 to 1: Infinity kept as 1')
        return adjusted(_PETAL_HUSH_MANY, f'Infinity kept as {_PETAL_HUSH_MANY:,} (as long as you are here)')
    if kind in ('count', 'whole'):
        n = int(round(v))
        if kind == 'whole' and n < 1:
            return refused('it needs at least 1')
        if n != v:
            return adjusted(n, f'a whole number: {asked} kept as {n}')
        if worded is not None:
            return adjusted(n, f'a number written in quotes, read as {n}')
        return n, {'value': n, 'by': 'yours'}
    value = int(v) if v == int(v) and isinstance(raw, int) else v
    if kind == 'wait' and v < _PETAL_HUSH_HAMMER_S:
        return adjusted(_PETAL_HUSH_HAMMER_S, f'a wait under {_PETAL_HUSH_HAMMER_S:g} s would ask her model again and '
                                               f'again: kept at {_PETAL_HUSH_HAMMER_S:g} s')
    if kind == 'growth' and v < 1:
        return adjusted(1, 'below 1 each linger would come sooner than the one before: kept at 1 (each waits the same)')
    if kind == 'share' and v > 1:
        return adjusted(1, 'a share runs from 0 to 1: kept at 1 (she waits until she is surely here)')
    if kind == 'pace' and v == 0:
        return refused('0 cannot be a pace or a fade (it divides)')
    if worded is not None:
        return adjusted(value, f'a number written in quotes, read as {value:g}')
    return value, {'value': value, 'by': 'yours'}


def _petal_hush_dials(cfg=None):
    """🤫 v0.28 · every dial at once → ({name: value}, {name: note}) · the rows kept never fewer than the rows her field
    grows to (a structural floor, said when it moves her number)"""
    if cfg is None:
        cfg, _src = _petal_hush_config()
    values, notes = {}, {}
    for name in _PETAL_HUSH_DIALS:
        values[name], notes[name] = _petal_hush_dial(cfg, name)
    for keep, grow in (('keep_rows', 'grow_rows'), ('keep_rows_phone', 'grow_rows_phone')):
        if values[keep] < values[grow]:
            asked = notes[keep].get('value')
            values[keep] = values[grow]
            notes[keep] = {'value': values[grow], 'by': notes[keep].get('by', 'default'),
                           'adjusted': {'asked': asked, 'why': f'the rows kept never fewer than {grow} ({values[grow]}): '
                                                              f'kept at {values[grow]}'}}
    return values, notes


def _petal_hush_dial_value(name, cfg=None):
    """🤫 v0.28 · one dial's value as honoured"""
    if cfg is None:
        cfg, _src = _petal_hush_config()
    return _petal_hush_dials(cfg)[0][name]


# 🎙️ v0.26 · her speaking time: the pace her voice reads a line at (VOICE-TAIL's tail.json and its defaults)
_PETAL_SPEAK_DEFAULTS = {'s_per_char': 0.065, 'hangul_pace_x': 3.0, 'min_expected_s': 0.8}
_PETAL_SPEAK_RANGE = {'s_per_char': (0.005, 1.0), 'hangul_pace_x': (0.5, 10.0), 'min_expected_s': (0.0, 30.0)}


def _petal_speak_ttl():
    """how long her pace is kept before it's read again (s): 60, or $PETAL_HUSH_SPEAK_TTL_S (the replica reads it each time)"""
    try:
        return max(0.0, float(_petal_os.getenv('PETAL_HUSH_SPEAK_TTL_S') or 60))
    except ValueError:
        return 60.0


_PETAL_SPEAK_CACHE = {'at': None, 'got': None}


def _petal_speak_tail_json():
    return (
        _PetalPath(_petal_os.getenv('PETAL_APP_DATA') or '~/Gardens/Documents/Petal-App-Data').expanduser()
        / 'petal-voice'
        / 'tail.json'
    )


def _petal_speak_numbers(src, *, nested=True):
    """the three pace numbers, merged over the voice's defaults the way the voice merges them (each one in range, a
    number or its default) · nested: also look under knobs / settings / tail (the gate's answer) · None: none there"""
    if not isinstance(src, dict):
        return None
    homes = [src] + ([src.get('knobs'), src.get('settings'), src.get('tail')] if nested else [])
    d = next((h for h in homes if isinstance(h, dict) and 's_per_char' in h), None)
    if d is None:
        if nested:
            return None
        d = src  # her tail.json without a pace of its own: the voice reads the default pace too
    out = {}
    for k, dflt in _PETAL_SPEAK_DEFAULTS.items():
        v = d.get(k)
        lo, hi = _PETAL_SPEAK_RANGE[k]
        out[k] = min(hi, max(lo, float(v))) if isinstance(v, (int, float)) and not isinstance(v, bool) else dflt
    return out


async def _petal_hush_speak(cfg):
    """🎙️ v0.26 · {s_per_char, hangul_pace_x, min_expected_s, offset_s, from}: from tail.json · voice · default"""
    now = _petal_time.monotonic()
    got = _PETAL_SPEAK_CACHE['got']
    if got is None or _PETAL_SPEAK_CACHE['at'] is None or now - _PETAL_SPEAK_CACHE['at'] > _petal_speak_ttl():
        got = None
        mine = _petal_read_json(_petal_speak_tail_json())
        if isinstance(mine, dict):
            got = {**_petal_speak_numbers(mine, nested=False), 'from': 'tail.json'}
        else:
            try:
                from open_webui.routers import petal_voice as _petal_voice_door

                ans = await _petal_voice_door._call('GET', '/v1/petal/tail', timeout=2)
                pace = _petal_speak_numbers(_petal_voice_door._json(ans[1])) if ans and ans[0] == 200 else None
                if pace:
                    got = {**pace, 'from': 'voice'}
            except Exception:
                got = None
        got = got or {**_PETAL_SPEAK_DEFAULTS, 'from': 'default'}
        _PETAL_SPEAK_CACHE.update(at=now, got=got)
    offset = _petal_hush_dial_value('speak_offset_s', cfg)  # 🤫 v0.28 · honoured as she set it (nonsense refused)
    return {**got, 'offset_s': offset}


def _petal_hush_exposed():
    """names of lens files still sitting in a served/build folder."""
    found = []
    for label, folder in _PETAL_SERVED:
        for name in _PETAL_LENS_NAMES:
            if (folder / name).exists():
                found.append(f'{label}/petal/{name}')
    return found


# ── words in, words out ──────────────────────────────────────
def _petal_hush_limits(form_data):
    """(device, max_chars, max_words) — the field is narrower on a phone · 🤫 v0.28: as she set them"""
    values, _notes = _petal_hush_dials()
    device = 'phone' if (form_data or {}).get('device') == 'phone' else 'computer'
    if device == 'phone':
        return device, values['max_chars_phone'], values['max_words_phone']
    return device, values['max_chars'], values['max_words']


def _petal_hush_limit_values(form_data):
    device, max_chars, max_words = _petal_hush_limits(form_data)
    return {'MAX_CHARS': max_chars, 'MAX_WORDS': max_words}


def _petal_hush_rows(form_data):
    """🌸 A53 · how many rows her field grows to (hush.json: grow_rows · grow_rows_phone) · A57: 6 by default, and
    past them the page's glass scrolls"""
    key = 'grow_rows_phone' if (form_data or {}).get('device') == 'phone' else 'grow_rows'
    return _petal_hush_dial_value(key)  # 🤫 v0.28 · as she set it


def _petal_hush_fit_px():
    """🌸 v0.27 · the size her one-row dials (max_chars · max_chars_phone) were fitted at, in px (hush.json fit_px: 15,
    her field before A-VIBES-b): the page fits them to her field's own size on each device · never read here for a
    live line (her prompts, the guard and the rows kept read the dials as she set them)"""
    px = float(_petal_hush_dial_value('fit_px'))  # 🤫 v0.28 · as she set it (nonsense refused)
    return int(px) if px == int(px) else round(px, 2)


def _petal_hush_keep_rows(form_data):
    """🌸 A57 · how many rows of her line are kept before it's let go at a word (hush.json: keep_rows 24 ·
    keep_rows_phone 40, the phone's rows being shorter: about 1,700 characters and 340 words either way): the glass
    scrolls past the rows her field grows to, so a long whisper is read whole · never fewer than those rows"""
    key = 'keep_rows_phone' if (form_data or {}).get('device') == 'phone' else 'keep_rows'
    return _petal_hush_dial_value(key)  # 🤫 v0.28 · as she set it, never fewer than the rows her field grows to


def _petal_hush_cap(form_data):
    """🌸 A53 · (chars, words) kept of her line: her one-row dials, times its rows · A57: the rows kept (keep_rows),
    past the rows her field grows to (the glass scrolls between the two)"""
    _device, max_chars, max_words = _petal_hush_limits(form_data)
    rows = _petal_hush_keep_rows(form_data)
    return max_chars * rows, max_words * rows


def _petal_hush_first_line(text, marks=False):
    """(line, None, quote) when her words survive the cleaning, before any length check · (None, why, False) when
    they don't · the same rules as utils/petal_hush_stream.LineCut, kept in step by the tests (A52: stray markdown
    cleaned gently, a quote becomes a flag · A53: her markdown kept as marks; marks=True answers them fourth ·
    🤫 v0.29: the first line that counts, both read by her_line; marks=True answers the kinds passed over fifth)"""
    def out(line, why, quote, found=(), passed=()):
        return (line, why, quote, list(found), list(passed)) if marks else (line, why, quote)

    if not isinstance(text, str) or not text.strip():
        return out(None, 'empty answer (no content — out of tokens while thinking?)', False)
    if '<think>' in text and '</think>' not in text:
        return out(None, 'still thinking when she stopped (unclosed <think>)', False)
    text = _PETAL_HUSH_THINK.sub('', text).split('</think>')[-1]
    if not text.strip():
        return out(None, 'only thinking, no line after it', False)
    got = _petal_hush_stream.her_line(text)  # 🤫 v0.29 · the empty-looking lines before her words passed over
    if got.line is None:
        return out(None, f'{_petal_hush_stream.NO_WORDS} ({len(got.passed)} passed over)', False, passed=got.passed)
    return out(got.line, None, got.quote, got.marks, got.passed)


def _petal_hush_clean(text, max_chars=72, max_words=14):
    """(line, None) when a whisper survives, (None, why) when it doesn't."""
    line, why, _quote = _petal_hush_first_line(text)
    if line is None:
        return None, why
    if len(line) > max_chars:
        return None, f'too long ({len(line)} chars, max {max_chars})'
    if len(line.split()) > max_words:
        return None, f'too many words ({len(line.split())}, max {max_words})'
    return line, None


def _petal_hush_shape(text, max_chars=72, max_words=14, guard='measure', cap=None):
    """🌸 A52 · (line, why, info) under her length guard · measure: a line past the field is let go gracefully at a
    word boundary (info.trimmed, numbers) · ask: too big is a reason (the caller asks once more) · off: no limit ·
    info.quote: her line was a markdown quote (the page draws it as her display quote) · 🤫 v0.29 · info.passed_over:
    the empty-looking lines before it ({count, kinds}, numbers and kinds only)
    🌸 A53 · info.marks: her markdown over the line ([[start, end, kind]]) · off with a `cap` (chars, words: the grown
    field's) never cuts a line that fits it; past it the line is let go gracefully, as measure does (info.trimmed.at)"""
    line, why, quote, marks, passed = _petal_hush_first_line(text, marks=True)
    info = {'quote': True} if quote else {}
    if passed:
        info['passed_over'] = _petal_hush_stream.passed_over(passed)
    if line is None:
        return None, why, info

    def done(text_, marks_):
        if marks_:
            info['marks'] = marks_
        return text_, None, info

    _PETAL_HUSH_GUARD[guard] = _PETAL_HUSH_GUARD.get(guard, 0) + 1
    if guard == 'off':
        if not _petal_hush_stream.fits(line, max_chars, max_words):
            _PETAL_HUSH_GUARD['long'] += 1
            info['long'] = {'chars': len(line), 'words': len(line.split())}
        if cap and not _petal_hush_stream.fits(line, cap[0], cap[1]):
            cut, cut_marks = _petal_hush_stream.trim_marked(line, marks, cap[0], cap[1])
            _PETAL_HUSH_GUARD['trimmed'] += 1
            info['trimmed'] = {'from_chars': len(line), 'to_chars': len(cut), 'from_words': len(line.split()),
                               'to_words': len(cut.split()), 'at': 'cap'}
            return done(cut, cut_marks)
        return done(line, marks)
    if _petal_hush_stream.fits(line, max_chars, max_words):
        return done(line, marks)
    if guard == 'measure':
        cut, cut_marks = _petal_hush_stream.trim_marked(line, marks, max_chars, max_words)
        _PETAL_HUSH_GUARD['trimmed'] += 1
        info['trimmed'] = {'from_chars': len(line), 'to_chars': len(cut), 'from_words': len(line.split()),
                           'to_words': len(cut.split())}
        return done(cut, cut_marks)
    if len(line) > max_chars:
        return None, f'too long ({len(line)} chars, max {max_chars})', info
    return None, f'too many words ({len(line.split())}, max {max_words})', info


def _petal_hush_passed(info) -> str:
    """🤫 v0.29 · the log's word on the empty-looking lines passed over before hers (numbers and kinds, never her words)"""
    over = info.get('passed_over')
    if not over:
        return ''
    kinds = ', '.join(k if n == 1 else f'{k} ×{n}' for k, n in over['kinds'].items())
    return f" · passed over {over['count']} ({kinds})"


def _petal_hush_text(message) -> str:
    """what was actually said in a message — her spoken words, not reasoning or tool blocks."""
    if message.get('role') == 'assistant':
        spoken = _petal_get_output_text(message.get('output'))
        if spoken:
            return spoken.strip()
    content = message.get('content')
    if isinstance(content, list):
        content = ' '.join(
            str(i.get('text', '')) for i in content if isinstance(i, dict) and i.get('type') == 'text'
        )
    if not isinstance(content, str):
        return ''
    content = _PETAL_HUSH_DETAILS.sub('', content)
    return _PETAL_HUSH_THINK.sub('', content).strip()


def _petal_hush_unwrap(res):
    """(status, body dict) from whatever generate_chat_completion handed back."""
    if isinstance(res, dict):
        return (502 if 'error' in res else 200), res
    status_code = getattr(res, 'status_code', 200)
    try:
        body = _petal_json.loads(res.body)
    except Exception:
        body = {}
    return status_code, body if isinstance(body, dict) else {}


async def _petal_hush_ask(request, user, models, model_id, content):
    if _petal_gentle_stop() is not None:  # a retry never starts while she's being tucked in
        return 503, {'error': 'gentle stop — Petal is resting'}
    payload = {
        'model': model_id,
        'messages': [{'role': 'user', 'content': content}],
        'stream': False,
        'temperature': 1.0,
        'max_tokens': 512,  # roomy, so a thinking model can finish her thought
        'metadata': {
            **(request.state.metadata if hasattr(request.state, 'metadata') else {}),
            'task': 'petal_hush',
            'task_body': {},
            'chat_id': None,  # never saved into any chat
        },
    }
    payload = await process_pipeline_inlet_filter(request, payload, user, models)
    try:
        res = await generate_chat_completion(request, form_data=payload, user=user)
    except Exception as e:
        return 502, {'error': _petal_hush_reason(e)}
    return _petal_hush_unwrap(res)


async def _petal_hush_ask_stream(request, user, models, model_id, content):
    """🌸 A47 · the same ask, streamed · (code, body, response): `response` is the model's live stream while
    she writes; None when her answer came whole or failed (code and body say which)"""
    if _petal_gentle_stop() is not None:
        return 503, {'error': 'gentle stop — Petal is resting'}, None
    payload = {
        'model': model_id,
        'messages': [{'role': 'user', 'content': content}],
        'stream': True,
        'temperature': 1.0,
        'max_tokens': 512,
        'chat_template_kwargs': {'enable_thinking': False},  # ch11: thinking is off, everywhere
        'metadata': {
            **(request.state.metadata if hasattr(request.state, 'metadata') else {}),
            'task': 'petal_hush',
            'task_body': {},
            'chat_id': None,  # never saved into any chat
        },
    }
    payload = await process_pipeline_inlet_filter(request, payload, user, models)
    try:
        res = await generate_chat_completion(request, form_data=payload, user=user)
    except Exception as e:
        return 502, {'error': _petal_hush_reason(e)}, None
    if hasattr(res, 'body_iterator') and getattr(res, 'status_code', 200) < 400:
        return 200, {}, res
    code, body = _petal_hush_unwrap(res)
    return code, body, None


async def _petal_hush_door_ask(request, user, models, model_id, content, stream=True):
    """✍🏻 HUSH-THUMB · her thumb whisper, asked through the ask door (A56): her turn built the way a reply of hers is
    (her card, her system prompt, the filters a new chat of hers runs, her state, her memories), thinking off, named
    petal-open-webui/hush and a whisper at the wellspring · the door's log keeps a numbers-only row · (code, body,
    response) as _petal_hush_ask_stream · her model away: 503 {away: True, why, retry_s}, never a line of ours"""
    from open_webui.routers import petal_ask as _door_route
    from open_webui.utils import petal_ask as _door
    from open_webui.utils.chat import generate_chat_completion as _petal_generate

    who = _petal_hush_thumb.CALLER
    t0 = _petal_time.monotonic()
    row = {'at': int(_petal_time.time()), 'from': who, 'kind': _petal_hush_thumb.KIND, 'dry': False, 'stream': bool(stream),
           'hush': 'thumb'}

    def finish(state, **extra):
        _door.keep({**row, 'status': state, 'ms': round((_petal_time.monotonic() - t0) * 1000), **extra})

    if _petal_gentle_stop() is not None:  # she's being tucked in: the page asks again soon
        return 503, {'away': True, 'why': 'gentle stop — Petal is resting', 'retry_s': _petal_hush_thumb.RETRY_S}, None
    try:
        _door.take_turn(who)
    except _door.Refused as e:
        _door.keep({**row, 'status': 'refused', 'code': e.code, 'counted': False})
        return 429, {'error': e.detail, 'refused': e.code, 'retry_s': e.retry_after or None}, None
    row['counted'] = True
    model = (dict(request.app.state.MODELS.items()) or models).get(model_id)
    if not model:
        finish('refused', code='no-model')
        return 404, {'error': f'no model called {str(model_id)[:80]} here'}, None
    row['model'] = model_id
    wreq = _door_route._worker_request(request.app, who)
    ask = {'from': who, 'kind': _petal_hush_thumb.KIND, 'dry': False, 'messages': [{'role': 'user', 'content': content}]}
    door = _door.Door(who, _petal_hush_thumb.KIND, False, ask['messages']).__enter__()
    try:
        try:
            form_data, _ran = await _door_route._turn(wreq, user, ask, model_id, model, door)
        except Exception as e:
            finish('error', code='turn')
            return 502, {'error': f'her turn could not be built · {type(e).__name__}'}, None
        form_data.pop('tools', None)  # a whisper is words: no tool loop rides on it
        form_data.pop('tool_choice', None)
        form_data['stream'] = bool(stream)
        form_data['chat_template_kwargs'] = {**(form_data.get('chat_template_kwargs') or {}), 'enable_thinking': False}
        form_data['max_tokens'] = 512  # roomy for a whisper, as hush's own asks
        try:
            res = await _petal_generate(wreq, form_data=form_data, user=user)
        except Exception as e:
            if _door.away_of(e):  # 🌙 nobody at her model's door: the page waits and asks again
                finish('away', code='away')
                return 503, {'away': True, 'why': 'her model is away', 'retry_s': _petal_hush_thumb.RETRY_S}, None
            finish('error', code='model')
            return 502, {'error': _petal_hush_reason(e)}, None
    finally:
        door.__exit__(None, None, None)
    if hasattr(res, 'body_iterator') and getattr(res, 'status_code', 200) < 400:
        finish('answered')
        return 200, {}, res
    code, body = _petal_hush_unwrap(res)
    if code in _door.AWAY_STATUS:  # a gateway in front of her model says she isn't there
        finish('away', code='away')
        return 503, {'away': True, 'why': f'her model is away (its door answered {code})',
                     'retry_s': _petal_hush_thumb.retry_s(getattr(res, 'headers', None))}, None
    finish('answered' if code < 400 else 'error', **({} if code < 400 else {'code': 'model'}))
    return code, body, None


async def _petal_hush_let_go(iterator) -> None:
    """stop the model mid-line: closing her stream closes its request (the voice of the GPU goes quiet)"""
    close = getattr(iterator, 'aclose', None)
    if close is None:
        return
    try:
        await close()
    except Exception:
        pass


async def _petal_hush_stream_body(request, user, models, form_data, model_id, picked_by, content, mode, stats,
                                  device, max_chars, max_words, guard='ask', again='', cap=None, asker=None):
    """🌸 A47 · application/x-ndjson: her line as it becomes certain, then the same answer the JSON route gives ·
    A52: under her length guard (measure: whole words only, a graceful trim, never a second ask · ask: as before ·
    off: no limit) · a quote rides as a flag on each line · A53: her markdown rides as marks on each line, and off
    with a cap is measure at the grown field's cap (a line that fits is never cut)"""
    t0 = _petal_time.monotonic()
    label = f'{_petal_hush_base(models, model_id)} · picked from {picked_by}'
    first_ms = None
    lines = 0
    prompt = content
    retried = None
    text = ''
    whisper, why, info = None, None, {}
    seen = {}  # 🌸 A48 · what her stream carried, numbers only (chunks · pieces · thinking)
    steps, step_first, step_last, answered_whole = 0, None, None, False

    def shown(cut):
        return _petal_hush_stream.event('line', text=cut.visible, **({'quote': True} if cut.quote else {}),
                                        **({'marks': cut.marks} if cut.marks else {}))

    # 🌸 A53 · off with a cap: the line streams as measure does, at the grown field's cap
    cut_guard, cut_chars, cut_words = ('measure', cap[0], cap[1]) if guard == 'off' and cap else (guard, max_chars, max_words)
    for attempt in ((1, 2) if guard == 'ask' else (1,)):
        code, body, res = await (asker or _petal_hush_ask_stream)(request, user, models, model_id, prompt)
        cut = _petal_hush_stream.LineCut(cut_chars, cut_words, cut_guard)
        seen = {}
        steps, step_first, step_last, answered_whole = 0, None, None, False
        if res is None:
            if code >= 400 and body.get('away'):  # ✍🏻 HUSH-THUMB · her model away: no line, the page asks again
                log.info('petal hush[%s]: %s — %s, asked again in %ss', mode, label, body.get('why'), body.get('retry_s'))
                yield _petal_hush_stream.event('done', whisper=None, mode=mode, away=True, why=body.get('why'),
                                               retry_s=body.get('retry_s'))
                return
            if code >= 400:
                err = _petal_hush_err(body)
                log.warning('petal hush[%s]: %s failed → %s', mode, label, err)
                if attempt == 2:  # the shorter ask failed: the first line was too big, and that's the reason
                    whisper, why = None, f'{retried} · the second ask failed ({err})'
                    break
                out = {'whisper': None, 'mode': mode, 'status': code if code in (404, 429) else 502,
                       'detail': 'petal hush: no whisper', 'tried': [{'model': label, 'error': err}]}
                if code == 503 and 'gentle stop' in err:
                    out = _petal_hush_resting(mode, _petal_gentle_stop())
                yield _petal_hush_stream.event('done', **out)
                return
            try:  # it came whole (a pipe that doesn't stream): one piece
                cut.feed((body['choices'][0].get('message') or {}).get('content') or '')
                answered_whole = True
            except (KeyError, IndexError, TypeError, AttributeError):
                pass
            if cut.visible and (not cut.over or cut_guard == 'measure'):
                first_ms = first_ms if first_ms is not None else round((_petal_time.monotonic() - t0) * 1000)
                lines += 1
                steps, step_first = 1, _petal_time.monotonic()
                step_last = step_first
                yield shown(cut)
        else:
            it = res.body_iterator
            try:
                async for piece in _petal_hush_stream.deltas(it, seen):
                    before = (cut.visible, cut.quote, len(cut.marks))
                    cut.feed(piece)
                    if cut.over and cut_guard != 'measure':
                        break  # past the field: never shown, the model stops here (ask: she begins again, shorter)
                    if cut.visible and (cut.visible, cut.quote, len(cut.marks)) != before:
                        now = _petal_time.monotonic()
                        if first_ms is None:
                            first_ms = round((now - t0) * 1000)
                        lines += 1
                        steps += 1
                        step_first = step_first if step_first is not None else now
                        step_last = now
                        yield shown(cut)
                    if cut.over:
                        break  # 🌸 A52 · measure: past the field, her whole words stay and the model stops here
                    if cut.done:
                        break  # her first line ended: a whisper is one line, the rest is never written
            except Exception as e:  # the stream broke mid-line: what she wrote so far is all there is
                log.warning('petal hush[%s]: %s broke mid-line → %s', mode, label, _petal_hush_reason(e))
            finally:
                await _petal_hush_let_go(it)
        text = cut.text
        whisper, why, info = _petal_hush_shape(text, max_chars, max_words, guard, cap)
        if guard != 'ask':
            break
        too_big = cut.over or (not whisper and bool(why) and why.startswith(('too long', 'too many words')))
        if not too_big:
            break
        if not why or not why.startswith(('too long', 'too many words')):
            why = f'too long (past {max_chars} characters or {max_words} words)'
        whisper = None
        if attempt == 2:
            why = f'{retried} · still too big after a second ask ({why})'
            break
        if _petal_gentle_stop() is not None:  # never a second ask while she's being tucked in
            break
        retried = why
        stats['retried'] = why
        _PETAL_HUSH_GUARD['asked'] += 1
        log.info('petal hush[%s]: %s — asking once more, shorter', mode, why)
        yield _petal_hush_stream.event('again', why=why)
        nudge = _petal_hush_fill(again, {'MAX_WORDS': max_words, 'MAX_CHARS': max_chars, 'DEVICE': device}).strip()
        prompt = content + (f'\n\n{nudge}' if nudge else '')
    ms = round((_petal_time.monotonic() - t0) * 1000)
    waited = f" waited {stats['waited_ms']}ms," if stats.get('waited_ms') else ''
    span_ms = round((step_last - step_first) * 1000) if step_first is not None and step_last is not None else None
    how = _petal_hush_stream.how(seen, steps, first_ms, span_ms, answered_whole)
    told = (f" · {how['steps']} steps over {how['span_ms']} ms (first at {how['first_ms']} ms, {how['pieces']} pieces"
            f"{', ' + str(how['thinking']) + ' thinking' if how['thinking'] else ''})"
            f"{' · whole: ' + how['whole'] if how.get('whole') else ''}")
    trimmed = info.get('trimmed')
    guarded = f" · {guard}" + (f" trimmed {trimmed['from_chars']}→{trimmed['to_chars']} chars" if trimmed else '')
    passed = _petal_hush_passed(info)  # 🤫 v0.29 · the empty-looking lines before hers
    if whisper:
        log.info('petal hush[%s]: %s (%s)%s streamed in %dms → %d chars%s%s%s', mode, model_id, picked_by, waited, ms,
                 len(whisper), told, guarded, passed)
    else:
        log.info('petal hush[%s]: %s (%s)%s streamed in %dms → trimmed: %s%s%s', mode, model_id, picked_by, waited, ms,
                 why, told, passed)
    out = {'whisper': whisper, 'mode': mode, 'model': model_id, 'picked_by': picked_by, 'streamed': True,
           'how': how, 'guard': guard}  # 🌸 A48 · numbers only: how her line reached the page
    if whisper:  # 🌸 A59 · hush's store: a line Petal wrote for her field (numbers only)
        _petal_hush_note('written', mode=mode, device=device, chars=len(whisper), streamed=True)
    if info.get('quote') and whisper:
        out['quote'] = True  # 🌸 A52 · the page draws it as her display quote (A53: its gradient, bold)
    if info.get('marks') and whisper:
        out['marks'] = info['marks']  # 🌸 A53 · her markdown, drawn styled (a marker never shows)
    if trimmed and whisper:
        out['trimmed'] = trimmed  # 🌸 A52 · numbers only: how much the measure let go
    if not whisper:
        out['reason'] = why
    if mode == 'reply':
        out['pace'] = {'reply_chars': stats.get('reply_chars', 0), 'stream_ms': stats.get('waited_ms', 0), 'gen_ms': ms}
    if form_data.get('debug'):  # numbers only — safe to paste anywhere
        out['debug'] = {'mode': mode, 'model': _petal_hush_base(models, model_id), 'picked_by': picked_by,
                        'prompt_chars': len(content), 'raw_chars': len(text), 'ms': ms, 'first_ms': first_ms,
                        'lines': lines, 'guard_counts': dict(_PETAL_HUSH_GUARD),
                        # 🤫 v0.29 · {count, kinds}: the empty-looking lines before hers, never her words
                        'passed_over': info.get('passed_over') or _petal_hush_stream.passed_over(()), **stats}
    if form_data.get('peek'):  # the one door to the words — your console, your eyes
        out['peek'] = {'prompt': content, 'raw': text}
    yield _petal_hush_stream.event('done', **out)


def _petal_hush_reason(e) -> str:
    detail = getattr(e, 'detail', None)  # HTTPException keeps its words here, str(e) is ''
    if isinstance(detail, dict):
        detail = detail.get('message') or detail.get('detail') or _petal_json.dumps(detail)
    text = str(detail or e or '').strip()
    return f'{e.__class__.__name__}: {text}' if text else e.__class__.__name__


def _petal_hush_err(body) -> str:
    err = body.get('error') or body.get('detail') or 'unknown error'
    if isinstance(err, dict):
        err = err.get('message') or err.get('detail') or _petal_json.dumps(err)
    return str(err)


def _petal_hush_base(models, model_id) -> str:
    """'petal-prose (→ base petal-huihui-27b)' — what the server will actually be asked for."""
    info = (models.get(model_id) or {}).get('info') or {}
    base = info.get('base_model_id')
    return f'{model_id} (→ base {base})' if base else model_id


def _petal_hush_pick_model(models, page_model, user, admin_defaults):
    """mirror the new-chat page (Chat.svelte → resolveDefaultModelIds) exactly:
    the tab's own pick → your personal default → the admin default → first visible.
    returns (model_id, how_it_was_picked)."""
    visible = [m_id for m_id, m in models.items() if not ((m.get('info') or {}).get('meta') or {}).get('hidden')]
    ui = {}
    try:
        ui = (user.settings.ui if user.settings else None) or {}
    except Exception:
        pass
    for how, prefs in (
        ('this tab', [page_model] if page_model else []),
        ('your default model', ui.get('models') or []),
        ('the admin default', admin_defaults),
    ):
        for m_id in dict.fromkeys(p for p in prefs if isinstance(p, str)):
            if m_id in visible:
                return m_id, how
    return (visible[0], 'first visible model') if visible else (None, None)


async def _petal_hush_models(request, user):
    if not request.app.state.MODELS:  # lazy in 0.12 — fill it the way /api/chat/completions does
        await _petal_get_all_models(request, user=user)
    if getattr(request.state, 'direct', False) and hasattr(request.state, 'model'):
        models = {**dict(request.app.state.MODELS.items()), request.state.model['id']: request.state.model}
    else:
        models = dict(request.app.state.MODELS.items())
    # ☁️ A-CLOUD · local Petal writes every whisper: hush never sees a cloud model (a page naming one gets hers)
    from open_webui.utils import petal_cloud

    local = set(await petal_cloud.local_ids(models))
    return {mid: m for mid, m in models.items() if mid in local}


# ── 🤫 v0.28 · her dials, as the hush card shows them (Settings → 🌸 Petal → 👄 Hush) ─────────
@router.get('/petal_hush/dials')
async def petal_hush_dials(request: Request, user=Depends(get_verified_user)):
    """every hush.json dial: its value, hers or the default, and what was refused or adjusted, and why · numbers and
    dial names only (no line of hers)"""
    cfg, cfg_src = _petal_hush_config()
    _values, dials = _petal_hush_dials(cfg)
    changed = [n for n, d in dials.items() if 'refused' in d or 'adjusted' in d]
    unknown = sorted(k for k in cfg if isinstance(k, str) and k not in _PETAL_HUSH_DIALS and k not in _PETAL_HUSH_WORDS_KEYS
                     and not k.startswith(('_', '#', '//')))  # her notes to herself are hers
    return {'source': cfg_src, 'dials': dials, 'changed': changed, 'unknown': unknown[:40], 'block': 'v0.31',
            'hammer_s': _PETAL_HUSH_HAMMER_S}


# ── 🤫 v0.28 · is her voice reading to her right now? (the page looks here while it waits: nothing asked) ─────────
@router.get('/petal_hush/listening')
async def petal_hush_listening_now(request: Request, user=Depends(get_verified_user)):
    """{listening: true | false | null, retry_s} · her voice's own word (utils/petal_listening.py: any page, any device,
    any app reading in her voice) · null: her voice can't say · the page that was told she listens looks here before
    it asks again, so its field is never touched while she listens elsewhere · numbers only"""
    try:
        from open_webui.utils import petal_listening

        now = await petal_listening.reading()
    except Exception:
        now = None
    return {'listening': now, 'retry_s': _PETAL_HUSH_LISTEN_RETRY_S}


# ── the pool: your lines, to the signed-in page only ─────────
@router.get('/petal_hush/pool')
async def petal_hush_pool(request: Request, user=Depends(get_verified_user)):
    cfg, cfg_src = _petal_hush_config()
    grown = (_petal_read_json(_PETAL_GROWN) or {}).get('petal') or []

    def lines(values):
        return list(dict.fromkeys(l.strip() for l in (values or []) if isinstance(l, str) and l.strip()))

    petal = lines((cfg.get('petal') or []) + grown)
    dial, dials = _petal_hush_dials(cfg)  # 🤫 v0.28 · her dials as she set them (only nonsense refused, and said)
    return {
        'live': cfg.get('live', True) is not False,
        'queue': dial['queue'],
        'reply_live': cfg.get('reply_live', True) is not False,
        'reply_on_open': cfg.get('reply_on_open', True) is not False,
        'linger': cfg.get('linger', True) is not False,
        'linger_after': dial['linger_after'],
        'linger_max': dial['linger_max'],
        'linger_growth': dial['linger_growth'],
        'linger_floor_s': dial['linger_floor_s'],  # 🤫 v0.28 · a line stays at least this long before a linger
        'queue_fresh_minutes': dial['queue_fresh_minutes'],
        'presence_min': dial['presence_min'],
        'presence_min_phone': dial['presence_min_phone'],  # 🤫 v0.28 · her phone's own (0: presence never blocks)
        'presence_fade': dial['presence_fade'],
        'presence_fade_phone': dial['presence_fade_phone'],
        'max_chars': dial['max_chars'],
        'max_chars_phone': dial['max_chars_phone'],
        'fit_px': _petal_hush_fit_px(),  # 🌸 v0.27 · the size those two were fitted at: the page fits them to her field
        'grow_rows': dial['grow_rows'],  # 🌸 A53 · the rows her field grows to (A57: then her glass scrolls)
        'grow_rows_phone': dial['grow_rows_phone'],
        'keep_rows': dial['keep_rows'],  # 🌸 A57 · the rows of her line kept (then it's let go at a word)
        'keep_rows_phone': dial['keep_rows_phone'],
        'pin': cfg.get('pin', True) is not False,
        'reply_read_base': dial['reply_read_base'],
        'reply_read_cps': dial['reply_read_cps'],
        'reply_read_max': dial['reply_read_max'],
        'reply_rest': cfg.get('reply_rest', 'write…') if isinstance(cfg.get('reply_rest', 'write…'), str) else 'write…',
        'pulse': cfg.get('pulse', True) is not False,
        'pulse_pause': dial['pulse_pause'],
        'dials': dials,  # 🤫 v0.28 · each dial: its value, yours or the default, and what was refused or adjusted, why
        'speak': await _petal_hush_speak(cfg),  # 🎙️ v0.26 · a whisper stays as long as she'd take to say it
        'mine': lines(cfg.get('mine')),
        'petal': petal,
        'reply_lines': lines(cfg.get('reply_lines')),
        'sources': {
            'pool': cfg_src,
            'grown': len(lines(grown)),
            # 🌸 A52 · where each moment's words come from now: Petal Hush (yours · its seed) · a lens · the bridge
            'open_lens': (await _petal_hush_words_for(request, 'open'))[1],
            'reply_lens': (await _petal_hush_words_for(request, 'reply'))[1],
            'linger_lens': (await _petal_hush_words_for(request, 'linger'))[1],
            'open_linger_lens': (await _petal_hush_words_for(request, 'open_linger'))[1],
            'pin_lens': (await _petal_hush_words_for(request, 'pin'))[1],
            'pulse_lens': (await _petal_hush_words_for(request, 'pulse'))[1],
            'facts': (await _petal_hush_words_for(request, 'facts'))[1],
            'petal_hush': (await _petal_hush_words.words(request.app))['installed'],
            'guard': (await _petal_hush_guard(request))[0],
            'guard_counts': dict(_PETAL_HUSH_GUARD),  # numbers only
            'held': dict(_PETAL_HUSH_HELD),  # 🤫 v0.28 · asks held while her voice read to her, since boot
            'exposed': _petal_hush_exposed(),
        },
    }


# ── reply mode: wait for her, then read the exchange ─────────
async def _petal_hush_wait_reply(request, chat_id, message_id, ticket):
    """wait until Petal's reply is done. returns (row_dict | None, waited_ms, why_not)."""
    t0 = _petal_time.monotonic()
    seen = False
    while True:
        row = await _PetalChatMessages.get_message_by_id(f'{chat_id}-{message_id}')
        if row is not None:
            seen = True
            if row.role != 'assistant' or row.done or row.error:
                return row, round((_petal_time.monotonic() - t0) * 1000), None
        elif not seen and _petal_time.monotonic() - t0 > 30:
            # no normalized row yet — fall back to the chat's own map once
            legacy = await _PetalChats.get_message_by_id_and_message_id(chat_id, message_id)
            if legacy is None:
                return None, round((_petal_time.monotonic() - t0) * 1000), 'reply not found in this chat'
            if legacy.get('role') != 'assistant' or legacy.get('done', True) or legacy.get('error'):
                return legacy, round((_petal_time.monotonic() - t0) * 1000), None
        if _PETAL_HUSH_WAITERS.get(chat_id) is not ticket:
            return None, round((_petal_time.monotonic() - t0) * 1000), 'superseded by a newer message'
        if _petal_time.monotonic() - t0 > _PETAL_HUSH_REPLY_WAIT:
            return None, round((_petal_time.monotonic() - t0) * 1000), 'her reply took longer than 10 min'
        if await request.is_disconnected():
            return None, round((_petal_time.monotonic() - t0) * 1000), 'page left'
        await _petal_asyncio.sleep(1.0)


async def _petal_hush_thumb_context(request, form_data, user, models, admin_defaults):
    """✍🏻 HUSH-THUMB · → (model_id, picked_by, content, stats) for the whisper after her thumb, or an early answer ·
    the model of the reply she rated · her words (the Petal Hush filter's `thumb` valve, else her thanks-ask.md) with
    her note when she wrote one · never the verdict"""
    from open_webui.utils import petal_thanks as _petal_thanks

    chat_id = str(form_data.get('chat_id') or '')
    message_id = str(form_data.get('message_id') or '')
    if not chat_id or not message_id:
        return {'whisper': None, 'mode': 'thumb', 'reason': 'a thumb names its chat and the reply it rated'}
    if not _petal_is_saved_chat_id(chat_id):
        return {'whisper': None, 'mode': 'thumb', 'reason': 'temporary chat — it keeps no feedback'}
    chat = await _PetalChats.get_chat_by_id_and_user_id(chat_id, user.id)
    if not chat:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='petal hush: chat not found (or not yours)')
    row = await _PetalChats.get_message_by_id_and_message_id(chat_id, message_id)
    if not isinstance(row, dict) or row.get('role') != 'assistant':
        return {'whisper': None, 'mode': 'thumb', 'reason': 'a thumb rates one of her replies, and this is none'}
    rated = row.get('model') if isinstance(row.get('model'), str) else None
    if rated and rated in models:
        model_id, picked_by = rated, 'the reply she rated'
    else:
        model_id, picked_by = _petal_hush_pick_model(models, form_data.get('model'), user, admin_defaults)
    if not model_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='petal hush: no visible model to ask')
    got = await _petal_hush_words.words(request.app)
    valve = got['values'].get('thumb') if got['installed'] else None
    file_text = None if isinstance(valve, str) else await _petal_asyncio.to_thread(_petal_thanks.ask_text)
    words, lens = _petal_hush_thumb.words_from(valve, file_text)
    if not words.strip():
        return _petal_hush_silent('thumb', 'thumb', lens)
    note = _petal_hush_thumb.note_of(form_data.get('note'))
    stats = {'lens': lens, 'note_chars': len(note), 'recent_placed': '{{RECENT}}' in words}
    values = dict(_petal_hush_limit_values(form_data))
    values['RECENT'] = _petal_hush_thumb.recent_of(form_data.get('avoid'))
    template = _petal_hush_thumb.compose(words, note, values)
    fact_values, fact_stats = _petal_hush_words.facts(form_data, None)  # 🌸 A52 · facts by slot, as every mode
    facts_words, _facts_src = await _petal_hush_words_for(request, 'facts')
    template, composed = _petal_hush_words.compose(template, facts_words, fact_values)
    stats.update(fact_stats, **composed)
    template = _petal_hush_fill(template, fact_values)
    content = await _petal_hush_template(template, user, stats)
    return model_id, picked_by, content, stats


async def _petal_hush_reply_context(request, form_data, user, models, admin_defaults, mode='reply'):
    """→ (model_id, picked_by, content, stats) or an early dict answer.
    reply  · waits for her reply to finish, then reads the exchange
    linger · reads where you left off right now — she's already done"""
    chat_id = form_data.get('chat_id')
    if not _petal_is_saved_chat_id(str(chat_id or '')):
        return {'whisper': None, 'mode': mode, 'reason': 'temporary chat — nothing saved to follow'}
    chat = await _PetalChats.get_chat_by_id_and_user_id(chat_id, user.id)
    if not chat:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='petal hush: chat not found (or not yours)')

    target = form_data.get('message_id') or (((chat.chat or {}).get('history') or {}).get('currentId'))
    if not target:
        return {'whisper': None, 'mode': mode, 'reason': 'chat has no messages yet'}

    if mode == 'reply':
        ticket = object()
        _PETAL_HUSH_WAITERS[chat_id] = ticket
        try:
            row, waited_ms, why_not = await _petal_hush_wait_reply(request, chat_id, target, ticket)
        finally:
            if _PETAL_HUSH_WAITERS.get(chat_id) is ticket:
                _PETAL_HUSH_WAITERS.pop(chat_id, None)
        if why_not:
            return {'whisper': None, 'mode': mode, 'reason': why_not, 'waited_ms': waited_ms}
    else:  # linger — no waiting; if she's somehow still writing, a linger makes no sense
        waited_ms = 0
        row = await _PetalChatMessages.get_message_by_id(f'{chat_id}-{target}')
        if row is None:
            row = await _PetalChats.get_message_by_id_and_message_id(chat_id, target)
        if row is None:
            return {'whisper': None, 'mode': mode, 'reason': 'reply not found in this chat'}
        role = row.get('role') if isinstance(row, dict) else row.role
        done = row.get('done', True) if isinstance(row, dict) else row.done
        if role == 'assistant' and not done:
            return {'whisper': None, 'mode': mode, 'reason': 'she is still writing — no linger yet'}

    error = row.get('error') if isinstance(row, dict) else row.error
    if error:
        return {'whisper': None, 'mode': mode, 'reason': 'her reply errored — nothing to follow', 'waited_ms': waited_ms}

    messages_map = await _PetalChats.get_messages_map_by_chat_id(chat_id) or {}
    chain = _petal_get_message_list(messages_map, target)
    turns = [
        {'role': m.get('role'), 'content': _petal_hush_text(m)}
        for m in chain
        if m.get('role') in ('user', 'assistant')
    ]
    turns = [t for t in turns if t['content']]
    if not turns:
        return {'whisper': None, 'mode': mode, 'reason': 'no words in this chat to follow', 'waited_ms': waited_ms}

    # the model that wrote this reply, so her whisper keeps that voice
    leaf = messages_map.get(target) or {}
    row_model = row.get('model_id') if isinstance(row, dict) else getattr(row, 'model_id', None)
    prefs = [leaf.get('model'), leaf.get('model_id'), row_model, *((chat.chat or {}).get('models') or [])]
    model_id = next((m for m in prefs if isinstance(m, str) and m in models), None)
    picked_by = 'this chat'
    if not model_id:
        model_id, picked_by = _petal_hush_pick_model(models, form_data.get('model'), user, admin_defaults)

    # when did you last write here? (message timestamps are unix seconds)
    sent_at = next((m.get('timestamp') for m in reversed(chain) if m.get('role') == 'user' and m.get('timestamp')), None)
    last_sent_s = max(0, int(_petal_time.time() - sent_at)) if sent_at else None
    values = {'LAST_SENT': _petal_hush_ago(last_sent_s), **_petal_hush_limit_values(form_data)}
    stats = {'waited_ms': waited_ms, 'last_sent_seconds': last_sent_s}

    if mode == 'linger':
        template, lens = await _petal_hush_words_for(request, 'linger')  # 🌸 A52 · her words (Petal Hush)
        linger_values, linger_stats = _petal_hush_linger_values(form_data)
        values.update(linger_values)
        stats.update(linger_stats)
    else:
        template, lens = await _petal_hush_words_for(request, 'reply')
    if not (template or '').strip():
        return _petal_hush_silent(mode, 'linger' if mode == 'linger' else 'reply', lens)
    # 🌸 A52 · what hush knows right now, by slot only: her voice reading a reply · a pick open (her phone's side)
    fact_values, fact_stats = _petal_hush_words.facts(form_data, target)
    values.update(fact_values)
    facts_words, _facts_src = await _petal_hush_words_for(request, 'facts')
    template, composed = _petal_hush_words.compose(template, facts_words, values)
    stats.update(fact_stats, **composed)

    template = _petal_hush_fill(template, values)  # ours first — chat text can't be re-filled
    last_user = next((t['content'] for t in reversed(turns) if t['role'] == 'user'), '')
    template = _petal_replace_prompt(template, last_user)
    template = _petal_replace_messages(template, turns)
    content = await _petal_hush_template(template, user, stats)
    stats.update({
        'lens': lens,
        'context_turns': len(turns),
        'context_chars': sum(len(t['content']) for t in turns),
        # how much of her there is to read — her spoken words only, not her thinking
        'reply_chars': len(turns[-1]['content']) if turns[-1]['role'] == 'assistant' else 0,
    })
    return model_id, picked_by, content, stats


@router.post('/petal_hush/completions')
async def petal_hush(request: Request, form_data: dict, user=Depends(get_verified_user)):
    models = await _petal_hush_models(request, user)
    if not models:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='petal hush: no models loaded at all')
    admin_defaults = [m.strip() for m in ((await Config.get('ui.default_models')) or '').split(',') if m.strip()]
    mode = form_data.get('mode') if form_data.get('mode') in ('reply', 'linger', 'thumb') else 'open'
    if mode == 'linger' and not form_data.get('chat_id'):
        mode = 'open-linger'  # the new-chat page — you haven't begun yet
    stop = _petal_gentle_stop()
    if stop is not None:
        log.info('petal hush[%s]: gentle stop — nothing asked', mode)
        return _petal_hush_thumb_wait(stop) if mode == 'thumb' else _petal_hush_resting(mode, stop)

    if mode == 'thumb':  # ✍🏻 HUSH-THUMB · her thumb, answered live through the ask door
        got = await _petal_hush_thumb_context(request, form_data, user, models, admin_defaults)
        if isinstance(got, dict):
            log.info('petal hush[thumb]: no whisper — %s', got.get('reason'))
            return got
        model_id, picked_by, content, stats = got
    elif mode in ('reply', 'linger'):
        try:
            got = await _petal_hush_reply_context(request, form_data, user, models, admin_defaults, mode=mode)
        except HTTPException:
            raise
        except Exception as e:  # an upstream rename shows up here as a reason, not a 500
            log.warning('petal hush[%s]: context failed → %s', mode, _petal_hush_reason(e))
            return JSONResponse(
                status_code=status.HTTP_502_BAD_GATEWAY,
                content={'detail': 'petal hush: could not read the chat', 'tried': [{'model': '(none)', 'error': _petal_hush_reason(e)}]},
            )
        if isinstance(got, dict):
            log.info('petal hush[%s]: no whisper — %s', mode, got.get('reason'))
            return got
        model_id, picked_by, content, stats = got
        if mode == 'reply' and form_data.get('wait') == 'only':
            # 🌸 A47 · her reply is done: its pace only, nothing asked yet (the page reads out the reading time,
            # then asks live, so the line she sees is the line Petal is writing right then)
            return {'whisper': None, 'mode': mode, 'ready': True, 'model': model_id, 'picked_by': picked_by,
                    'pace': {'reply_chars': stats.get('reply_chars', 0), 'stream_ms': stats.get('waited_ms', 0),
                             'gen_ms': 0}}
    else:
        # the model the next new chat will open on — Petal with her own style.
        model_id, picked_by = _petal_hush_pick_model(models, form_data.get('model'), user, admin_defaults)
        if not model_id:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='petal hush: no visible model to ask')
        name = 'open_linger' if mode == 'open-linger' else 'open'
        template, lens = await _petal_hush_words_for(request, name)  # 🌸 A52 · her words (Petal Hush)
        if not (template or '').strip():
            return _petal_hush_silent(mode, name.replace('_', ' '), lens)
        stats = {'lens': lens}
        values = dict(_petal_hush_limit_values(form_data))
        if mode == 'open-linger':
            linger_values, linger_stats = _petal_hush_linger_values(form_data)
            values.update(linger_values)
            stats.update(linger_stats)
        fact_values, fact_stats = _petal_hush_words.facts(form_data, None)  # 🌸 A52 · facts by slot
        values.update(fact_values)
        facts_words, _facts_src = await _petal_hush_words_for(request, 'facts')
        template, composed = _petal_hush_words.compose(template, facts_words, values)
        stats.update(fact_stats, **composed)
        template = _petal_hush_fill(template, values)
        if '{{LAST_CHAT}}' in template:  # only look when your lens asks
            try:
                last_chat_s = await _petal_hush_last_chat_seconds(user.id)
            except Exception as e:
                log.warning('petal hush[open]: last chat unknown → %s', _petal_hush_reason(e))
                last_chat_s = None
            template = _petal_hush_fill(template, {'LAST_CHAT': _petal_hush_ago(last_chat_s)})
            stats['last_chat_seconds'] = last_chat_s
        content = await _petal_hush_template(template, user, stats)

    avoid = [a for a in (form_data.get('avoid') or []) if isinstance(a, str)][:8]
    if mode == 'thumb' and stats.get('recent_placed'):
        avoid = []  # ✍🏻 her thumb words placed the lines she saw lately themselves ({{RECENT}})
    if avoid:  # 🌸 A52 · her avoid words (Petal Hush); emptied: no tail at all
        avoid_words, _avoid_src = await _petal_hush_words_for(request, 'avoid')
        joined = {'AVOID': ' / '.join(avoid)}
        tail = _petal_hush_fill(_petal_hush_words.optional(avoid_words or '', joined), joined).strip()
        if tail:
            content += '\n\n' + tail

    device, max_chars, max_words = _petal_hush_limits(form_data)
    guard, again, guard_why = await _petal_hush_guard(request)  # 🌸 A52 · measure | ask | off (A53: off first)
    cap = _petal_hush_cap(form_data)  # 🌸 A53 · what the grown field holds: off never cuts below it
    stats.update({'device': device, 'max_chars': max_chars, 'max_words': max_words, 'guard': guard, 'cap_chars': cap[0],
                  'cap_words': cap[1]})
    if guard_why:
        stats['guard_why'] = guard_why
    stop = _petal_gentle_stop()  # a reply wait can be long: look again right before asking
    if stop is not None:
        log.info('petal hush[%s]: gentle stop began while reading — nothing asked', mode)
        return _petal_hush_thumb_wait(stop) if mode == 'thumb' else _petal_hush_resting(mode, stop)
    heard = await _petal_hush_listening(mode)  # 🤫 v0.28 · never mid listening (any reading in her voice)
    if heard is not None:
        log.info('petal hush[%s]: her voice is reading to her — nothing asked, the page waits', mode)
        return heard
    asker = _petal_hush_door_ask if mode == 'thumb' else None  # ✍🏻 HUSH-THUMB · her thumb asks through the ask door
    if form_data.get('stream') is True:  # 🌸 A47 · her line as she writes it
        return _PetalStreamingResponse(
            _petal_hush_stream_body(request, user, models, form_data, model_id, picked_by, content, mode, stats,
                                    device, max_chars, max_words, guard, again, cap, asker=asker),
            media_type='application/x-ndjson',
            headers={'Cache-Control': 'no-store', 'X-Accel-Buffering': 'no'},
        )
    t0 = _petal_time.monotonic()
    if asker is not None:
        code, body, _res = await asker(request, user, models, model_id, content, stream=False)
    else:
        code, body = await _petal_hush_ask(request, user, models, model_id, content)
    label = f'{_petal_hush_base(models, model_id)} · picked from {picked_by}'

    if code >= 400 and body.get('away'):  # ✍🏻 her model away: no line at all, the page asks again later
        log.info('petal hush[%s]: %s — %s, asked again in %ss', mode, label, body.get('why'), body.get('retry_s'))
        return {'whisper': None, 'mode': mode, 'away': True, 'why': body.get('why'), 'retry_s': body.get('retry_s')}
    if code >= 400:
        ms = round((_petal_time.monotonic() - t0) * 1000)
        err = _petal_hush_err(body)
        log.warning('petal hush[%s]: %s failed → %s', mode, label, err)
        out = {'detail': 'petal hush: no whisper', 'mode': mode, 'tried': [{'model': label, 'error': err}]}
        if form_data.get('debug'):
            out['debug'] = {'mode': mode, 'model': label, 'prompt_chars': len(content), 'ms': ms, **stats}
        return JSONResponse(status_code=status.HTTP_502_BAD_GATEWAY, content=out)

    try:
        choice = body['choices'][0]
        message = choice.get('message') or {}
    except (KeyError, IndexError, TypeError):
        choice, message = {}, {}
    raw = message.get('content')
    whisper, why, info = _petal_hush_shape(raw, max_chars, max_words, guard, cap)  # 🌸 A52 · under her guard
    if guard == 'ask' and not whisper and why and why.startswith(('too long', 'too many words')):
        # one gentle second ask — her voice, just smaller (the field on a phone is narrow) · her `again` words
        log.info('petal hush[%s]: %s — asking once more, shorter', mode, why)
        _PETAL_HUSH_GUARD['asked'] += 1
        nudge = _petal_hush_fill(again, {'MAX_WORDS': max_words, 'MAX_CHARS': max_chars, 'DEVICE': device}).strip()
        shorter = content + (f'\n\n{nudge}' if nudge else '')
        if asker is not None:  # ✍🏻 a thumb's second ask goes through the door too
            code2, body2, _res2 = await asker(request, user, models, model_id, shorter, stream=False)
        else:
            code2, body2 = await _petal_hush_ask(request, user, models, model_id, shorter)
        if code2 < 400:
            try:
                choice2 = body2['choices'][0]
                message2 = choice2.get('message') or {}
                whisper2, why2, info2 = _petal_hush_shape(message2.get('content'), max_chars, max_words, 'ask')
            except (KeyError, IndexError, TypeError):
                whisper2, why2, info2 = None, why, {}
            stats['retried'] = why
            if whisper2:
                body, choice, message, raw, whisper, why, info = (body2, choice2, message2, message2.get('content'),
                                                                   whisper2, None, info2)
            else:
                why = f'{why} · still too big after a second ask ({why2})'
                if form_data.get('peek'):
                    raw = f'{raw}\n\n── second ask ──\n{message2.get("content")}'
    ms = round((_petal_time.monotonic() - t0) * 1000)
    waited = f" waited {stats['waited_ms']}ms," if stats.get('waited_ms') else ''
    passed = _petal_hush_passed(info)  # 🤫 v0.29 · the empty-looking lines before hers
    if whisper:
        log.info('petal hush[%s]: %s (%s)%s wrote in %dms → %d chars%s', mode, model_id, picked_by, waited, ms,
                 len(whisper), passed)
    else:
        log.info('petal hush[%s]: %s (%s)%s wrote in %dms → trimmed: %s%s', mode, model_id, picked_by, waited, ms, why,
                 passed)

    out = {'whisper': whisper, 'mode': mode, 'model': model_id, 'picked_by': picked_by, 'guard': guard}
    if whisper:  # 🌸 A59 · hush's store: a line Petal wrote for her field (numbers only)
        _petal_hush_note('written', mode=mode, device=device, chars=len(whisper), streamed=False)
    if info.get('quote') and whisper:
        out['quote'] = True  # 🌸 A52 · the page draws it as her display quote (A53: its gradient, bold)
    if info.get('marks') and whisper:
        out['marks'] = info['marks']  # 🌸 A53 · her markdown, drawn styled (a marker never shows)
    if info.get('trimmed') and whisper:
        out['trimmed'] = info['trimmed']  # 🌸 A52 · numbers only: how much the measure let go
    if not whisper:
        out['reason'] = why
    if mode == 'reply':  # numbers only — the page waits out your reading before she whispers
        out['pace'] = {
            'reply_chars': stats.get('reply_chars', 0),
            'stream_ms': stats.get('waited_ms', 0),
            'gen_ms': ms,
        }
    if form_data.get('debug'):  # numbers only — safe to paste anywhere
        reasoning = message.get('reasoning_content') or message.get('reasoning') or ''
        out['debug'] = {
            'mode': mode,
            'model': _petal_hush_base(models, model_id),
            'picked_by': picked_by,
            'prompt_chars': len(content),
            'raw_chars': len(raw) if isinstance(raw, str) else None,
            'finish_reason': choice.get('finish_reason'),
            'reasoning_chars': len(reasoning) if isinstance(reasoning, str) else None,
            'usage': body.get('usage'),
            'ms': ms,
            'passed_over': info.get('passed_over') or _petal_hush_stream.passed_over(()),  # 🤫 v0.29 · as the live line's
            **stats,
        }
    if form_data.get('peek'):  # the one door to the words — your console, your eyes
        out['peek'] = {'prompt': content, 'raw': raw}
    return out


# ── the pin: the whisper she answered, riding with her message ─────
# hush.js holds the line glowing in the field the moment she begins writing over it.
# on send, it asks here: we render the note through the pin lens and RECORD exactly
# what we rendered, keyed to her reply id — the page then sets it at the bottom of
# the request's system message (under the persona, above the memories). the record
# is what lets the ledger train on what Petal actually saw: chat history never holds
# the note, so without it a 👍🏻 would teach her answers to whispers that aren't there.
def _petal_hush_pin_prompt():
    text, src = _petal_lens_text('hush-pin.txt')
    return (text, src) if text else (PETAL_HUSH_PIN_PROMPT, _PETAL_HUSH_BRIDGE)


def _petal_hush_int(value, lo=0, hi=10**7, default=0):
    try:
        return min(hi, max(lo, int(float(value))))
    except (TypeError, ValueError):
        return default


async def _petal_hush_cloud_room(form_data: dict, chat_id: str) -> bool:
    """☁️ A-CLOUD · a room's chat (or one that ever held a cloud turn): hush keeps nothing of it · a new chat's first
    send says its folder"""
    from open_webui.utils import petal_cloud

    if form_data.get('cloud_room') is True:
        return True
    if chat_id and _petal_is_saved_chat_id(chat_id):
        return await petal_cloud.cloud_context(chat_id)
    folder_id = form_data.get('folder_id')
    return bool(isinstance(folder_id, str) and folder_id and (await petal_cloud.folder_room(folder_id))[1])


@router.post('/petal_hush/pin')
async def petal_hush_pin(request: Request, form_data: dict, user=Depends(get_verified_user)):
    cfg, _ = _petal_hush_config()
    if cfg.get('pin', True) is False:
        return {'note': None, 'recorded': False, 'reason': 'pin is off (hush.json)'}
    whisper = re.sub(r'[\x00-\x1f\x7f]+', ' ', str(form_data.get('whisper') or '')).strip()[:240]
    if not whisper:
        return {'note': None, 'recorded': False, 'reason': 'no whisper was glowing'}

    kind = form_data.get('kind') if form_data.get('kind') in ('open', 'reply', 'linger', 'thanks', 'thumb') else 'open'
    origin = form_data.get('origin') if form_data.get('origin') in ('petal', 'queue', 'pool') else 'petal'
    device = 'phone' if form_data.get('device') == 'phone' else 'computer'
    waited_s = _petal_hush_int(form_data.get('waited_seconds'))
    wrote_s = _petal_hush_int(form_data.get('wrote_seconds'))
    still_s = _petal_hush_int(form_data.get('stillest_seconds'))
    lingers = _petal_hush_int(form_data.get('linger_count'))  # 🤫 v0.28 · as many as she let come (no cap of 100)
    score = _petal_hush_int(form_data.get('presence'), hi=100, default=100)
    word = 'right here' if score >= 85 else 'probably here' if score >= 65 else 'maybe drifting' if score >= 45 else 'likely away'
    kind_words = {
        'open': 'your opening line on a fresh chat',
        'reply': 'your whisper after your last reply',
        'linger': 'a line you rewrote while she was quiet',
        'thanks': 'your thank-you for the feedback she just gave you',
        'thumb': 'your whisper after the feedback she just gave you',  # ✍🏻 HUSH-THUMB
    }
    if lingers == 0:
        lingered = 'your first line there — no rewrites'
    elif lingers == 1:
        lingered = 'after one rewrite of the hush'
    else:
        lingered = f'after {lingers} rewrites of the hush'
    if origin == 'pool':
        kind_words[kind] += ' (from the pool, not written live)'
    values = {
        'WHISPER': whisper,
        'KIND': kind_words[kind],
        'KIND_TAG': kind,
        'ORIGIN': origin,
        'LINGER_COUNT': lingers,
        'LINGERED': lingered,
        'WAITED': _petal_hush_dur(waited_s),
        'WAITED_SECONDS': waited_s,
        'WROTE': _petal_hush_dur(wrote_s),
        'WROTE_SECONDS': wrote_s,
        'STILLEST': _petal_hush_dur(still_s) if still_s else 'never — she stayed with you',
        'STILLEST_SECONDS': still_s,
        'PRESENCE': word,
        'PRESENCE_SCORE': score,
        'DEVICE': device,
    }
    template, lens = await _petal_hush_words_for(request, 'pin')  # 🌸 A52 · her words (Petal Hush)
    if not (template or '').strip():
        return {'note': None, 'recorded': False, 'reason': f'her pin words are empty ({lens}): silent, as she chose'}
    note = (await _petal_hush_template(_petal_hush_fill(template, values), user)).strip()
    if not note:
        return {'note': None, 'recorded': False, 'reason': 'the pin lens rendered empty'}

    # the record — private runtime data beside OWUI's own (data/ is git-ignored upstream)
    chat_id = str(form_data.get('chat_id') or '')
    ids = [str(i) for i in (form_data.get('message_ids') or []) if isinstance(i, (str, int)) and str(i)][:16]
    recorded, why_not = False, None
    if await _petal_hush_cloud_room(form_data, chat_id):  # ☁️ A-CLOUD · a room's chat: no pin, nothing kept
        return {'note': None, 'recorded': False, 'reason': 'a cloud room: no pin, nothing kept'}
    if chat_id and not _petal_is_saved_chat_id(chat_id):  # '' = a new chat's first send → still recorded (v0.13.1)
        why_not = 'temporary chat — pinned, nothing to record against'
    elif not ids:
        why_not = 'no reply id on this send — pinned, not recorded'
    else:
        record = {
            'schema': 'petal-hush/pin@2',  # 🌸 A59 · `whisper` names the line she answered
            'at': _petal_time.strftime('%Y-%m-%dT%H:%M:%SZ', _petal_time.gmtime()),
            'at_epoch': int(_petal_time.time()),
            'user_id': user.id,
            'chat_id': chat_id,
            'message_ids': ids,
            'model': form_data.get('model') if isinstance(form_data.get('model'), str) else None,
            'lens': lens,
            'note': note,  # exactly what rides in her system prompt
            'whisper': whisper,  # 🌸 A59 · the line itself: what glowed in her field when she began writing
            'kind': kind,
            **({'trains': False} if kind == 'thumb' else {}),  # ✍🏻 HUSH-THUMB · her thumb's whisper never trains
            'origin': origin,
            'waited_seconds': waited_s,
            'wrote_seconds': wrote_s,
            'linger_count': lingers,
            'stillest_seconds': still_s,
            'presence': score,
            'device': device,
        }
        try:
            _PETAL_PINS.parent.mkdir(parents=True, exist_ok=True)
            with open(_PETAL_PINS, 'a', encoding='utf-8') as f:
                f.write(_petal_json.dumps(record, ensure_ascii=False) + '\n')
            recorded = True
        except Exception as e:
            why_not = f'pinned, but the record failed: {_petal_hush_reason(e)}'
            log.warning('petal hush[pin]: record failed → %s', _petal_hush_reason(e))
    log.info('petal hush[pin]: %s · %d chars · glowed %ss · %d lingers · %s%s',
             kind, len(note), waited_s, lingers, device, ' · recorded' if recorded else f' · {why_not}')
    if not chat_id or _petal_is_saved_chat_id(chat_id):  # 🌸 A59 · hush's store: she answered a whisper (numbers only)
        _petal_hush_note('answered', kind=kind, origin=origin, device=device, waited_s=waited_s, wrote_s=wrote_s,
                         lingers=lingers)
    out = {'note': note, 'recorded': recorded, 'lens': lens}
    if why_not:
        out['reason'] = why_not
    return out


@router.get('/petal_hush/share')
async def petal_hush_share(days: int = 30, user=Depends(get_admin_user)):
    """🌸 A59 · numbers only: per day, the lines Petal wrote for her field and the whispers she answered (by origin),
    with the reply-after share (answered live / written), read from hush's own store"""
    return await _petal_asyncio.to_thread(_petal_hush_share, days)


# ── the pulse: how she wrote this message, riding with every one ─────
# hush.js measures the session in the field (numbers only, never words) and sends
# it here as the message leaves. we render it through the pulse lens and RECORD the
# note, keyed to Petal's reply id — the 🌸 petal · pulse filter finds it by that id
# and sets it in her system message, and the ledger can read it back the same way.
# unlike the pin, it doesn't need a whisper: any message you typed carries one.
def _petal_hush_pulse_prompt():
    text, src = _petal_lens_text('hush-pulse.txt')
    return (text, src) if text else (PETAL_HUSH_PULSE_PROMPT, _PETAL_HUSH_BRIDGE)


def _petal_pulse_dur(seconds) -> str:
    """exact under a minute and a half — the pulse lives in seconds ('1 second', '9 seconds')"""
    s = max(0, int(seconds))
    if s < 90:
        return f'{s} second' + ('' if s == 1 else 's')
    return _petal_hush_dur(s)


_PETAL_PULSE_ANCHORS = {
    'reply': 'after your reply finished',
    'open': 'after opening this chat',
    'new': 'after opening a fresh chat',
    'send': 'after her last message went out (your reply time included)',
}


@router.post('/petal_hush/pulse')
async def petal_hush_pulse(request: Request, form_data: dict, user=Depends(get_verified_user)):
    cfg, _ = _petal_hush_config()
    if cfg.get('pulse', True) is False:
        return {'recorded': False, 'chars': 0, 'reason': 'pulse is off (hush.json)'}

    anchor = form_data.get('anchor') if form_data.get('anchor') in _PETAL_PULSE_ANCHORS else 'send'
    device = 'phone' if form_data.get('device') == 'phone' else 'computer'
    began_s = _petal_hush_int(form_data.get('began_seconds'))
    wrote_s = _petal_hush_int(form_data.get('wrote_seconds'))
    typed = _petal_hush_int(form_data.get('typed_chars'))
    pasted = _petal_hush_int(form_data.get('pasted_chars'))
    deleted = _petal_hush_int(form_data.get('deleted_chars'))
    sent = _petal_hush_int(form_data.get('sent_chars'))
    pauses = _petal_hush_int(form_data.get('pauses'), hi=10**5)
    pause_min = _petal_hush_int(form_data.get('pause_min_seconds'), lo=1, hi=600, default=5)
    longest_s = _petal_hush_int(form_data.get('longest_pause_seconds'))
    emptied = _petal_hush_int(form_data.get('emptied'), hi=10**5)
    away_s = _petal_hush_int(form_data.get('away_seconds'))
    put_down = typed + pasted
    kept = min(100, round(100 * sent / put_down)) if put_down else 100

    values = {
        'ANCHOR': _PETAL_PULSE_ANCHORS[anchor],
        'ANCHOR_TAG': anchor,
        'BEGAN': _petal_pulse_dur(began_s),
        'BEGAN_SECONDS': began_s,
        'WROTE': _petal_pulse_dur(wrote_s),
        'WROTE_SECONDS': wrote_s,
        'TYPED': typed,
        'PASTED': pasted,
        'DELETED': deleted,
        'SENT': sent,
        'KEPT': kept,
        'PAUSES': pauses,
        'PAUSE_MIN': _petal_pulse_dur(pause_min),
        'PAUSE_MIN_SECONDS': pause_min,
        'LONGEST': _petal_pulse_dur(longest_s) if longest_s else 'no pause at all',
        'LONGEST_SECONDS': longest_s,
        'EMPTIED': emptied,
        'AWAY': f'for {_petal_pulse_dur(away_s)}' if away_s else 'not once',
        'AWAY_SECONDS': away_s,
        'DEVICE': device,
    }
    template, lens = await _petal_hush_words_for(request, 'pulse')  # 🌸 A52 · her words (Petal Hush)
    if not (template or '').strip():
        return {'recorded': False, 'chars': 0, 'reason': f'her pulse words are empty ({lens}): silent, as she chose'}
    note = (await _petal_hush_template(_petal_hush_fill(template, values), user)).strip()
    if not note:
        return {'recorded': False, 'chars': 0, 'reason': 'the pulse lens rendered empty'}

    chat_id = str(form_data.get('chat_id') or '')
    ids = [str(i) for i in (form_data.get('message_ids') or []) if isinstance(i, (str, int)) and str(i)][:16]
    if await _petal_hush_cloud_room(form_data, chat_id):  # ☁️ A-CLOUD · a room's chat: nothing kept
        return {'recorded': False, 'chars': 0, 'reason': 'a cloud room: nothing kept'}
    if chat_id and not _petal_is_saved_chat_id(chat_id):  # '' = a new chat's first send → still recorded
        return {'recorded': False, 'chars': len(note), 'reason': 'temporary chat — nothing to record against'}
    if not ids:
        return {'recorded': False, 'chars': len(note), 'reason': 'no reply id on this send'}
    record = {
        'schema': 'petal-hush/pulse@1',
        'at': _petal_time.strftime('%Y-%m-%dT%H:%M:%SZ', _petal_time.gmtime()),
        'at_epoch': int(_petal_time.time()),
        'user_id': user.id,
        'chat_id': chat_id,
        'message_ids': ids,
        'model': form_data.get('model') if isinstance(form_data.get('model'), str) else None,
        'lens': lens,
        'note': note,  # exactly what the filter sets in her system message
        'anchor': anchor,
        'began_seconds': began_s,
        'wrote_seconds': wrote_s,
        'typed_chars': typed,
        'pasted_chars': pasted,
        'deleted_chars': deleted,
        'sent_chars': sent,
        'kept_percent': kept,
        'pauses': pauses,
        'pause_min_seconds': pause_min,
        'longest_pause_seconds': longest_s,
        'emptied': emptied,
        'away_seconds': away_s,
        'device': device,
    }
    try:
        _PETAL_PULSE.parent.mkdir(parents=True, exist_ok=True)
        with open(_PETAL_PULSE, 'a', encoding='utf-8') as f:
            f.write(_petal_json.dumps(record, ensure_ascii=False) + '\n')
    except Exception as e:
        log.warning('petal hush[pulse]: record failed → %s', _petal_hush_reason(e))
        return {'recorded': False, 'chars': len(note), 'reason': f'the record failed: {_petal_hush_reason(e)}'}
    log.info('petal hush[pulse]: began %ss · wrote %ss · typed %d · pasted %d · erased %d · sent %d · %d pauses · %s · recorded',
             began_s, wrote_s, typed, pasted, deleted, sent, pauses, device)
    return {'recorded': True, 'chars': len(note), 'lens': lens}
# <<< petal · hush · end <<<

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
# 🌸 petal · hush  ·  v0.15  (petal-patch, grafted by petal-hush-apply.sh)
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
#
##################################

import asyncio as _petal_asyncio
import json as _petal_json
import os as _petal_os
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


def _petal_hush_resting(mode, stop):
    why = (stop or {}).get('reason')
    return {
        'whisper': None,
        'mode': mode,
        'gentle_stop': True,
        'reason': 'gentle stop — Petal is being tucked in' + (f' ({why})' if why else '') + ', the pool carries the room',
    }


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
    return PETAL_HUSH_PROMPT, 'built-in'


def _petal_hush_reply_prompt():
    text, src = _petal_lens_text('hush-reply.txt')
    return (text, src) if text else (PETAL_HUSH_REPLY_PROMPT, 'built-in')


def _petal_hush_linger_prompt():
    text, src = _petal_lens_text('hush-linger.txt')
    return (text, src) if text else (PETAL_HUSH_LINGER_PROMPT, 'built-in')


def _petal_hush_open_linger_prompt():
    text, src = _petal_lens_text('hush-open-linger.txt')
    return (text, src) if text else (PETAL_HUSH_OPEN_LINGER_PROMPT, 'built-in')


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
    """(device, max_chars, max_words) — the field is narrower on a phone."""
    cfg, _ = _petal_hush_config()
    device = 'phone' if (form_data or {}).get('device') == 'phone' else 'computer'

    def dial(key, default, lo, hi):
        try:
            return min(hi, max(lo, int(cfg.get(key, default))))
        except (TypeError, ValueError):
            return default
    if device == 'phone':
        return device, dial('max_chars_phone', 44, 8, 200), dial('max_words_phone', 9, 2, 40)
    return device, dial('max_chars', 72, 8, 200), dial('max_words', 14, 2, 40)


def _petal_hush_limit_values(form_data):
    device, max_chars, max_words = _petal_hush_limits(form_data)
    return {'MAX_CHARS': max_chars, 'MAX_WORDS': max_words}


def _petal_hush_clean(text, max_chars=72, max_words=14):
    """(line, None) when a whisper survives, (None, why) when it doesn't."""
    if not isinstance(text, str) or not text.strip():
        return None, 'empty answer (no content — out of tokens while thinking?)'
    if '<think>' in text and '</think>' not in text:
        return None, 'still thinking when she stopped (unclosed <think>)'
    text = _PETAL_HUSH_THINK.sub('', text).split('</think>')[-1]
    lines = [l.strip() for l in text.strip().splitlines() if l.strip()]
    if not lines:
        return None, 'only thinking, no line after it'
    line = re.sub(r"^(line|whisper|here'?s?[^:]*):\s*", '', lines[0], flags=re.I)
    line = line.strip().strip('"“”\'‘’`*_ ').strip()
    if len(line) < 3:
        return None, f'too short ({len(line)} chars)'
    if len(line) > max_chars:
        return None, f'too long ({len(line)} chars, max {max_chars})'
    if len(line.split()) > max_words:
        return None, f'too many words ({len(line.split())}, max {max_words})'
    return line, None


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
        return {**dict(request.app.state.MODELS.items()), request.state.model['id']: request.state.model}
    return request.app.state.MODELS


# ── the pool: your lines, to the signed-in page only ─────────
@router.get('/petal_hush/pool')
async def petal_hush_pool(request: Request, user=Depends(get_verified_user)):
    cfg, cfg_src = _petal_hush_config()
    grown = (_petal_read_json(_PETAL_GROWN) or {}).get('petal') or []

    def lines(values):
        return list(dict.fromkeys(l.strip() for l in (values or []) if isinstance(l, str) and l.strip()))

    petal = lines((cfg.get('petal') or []) + grown)
    return {
        'live': cfg.get('live', True) is not False,
        'queue': cfg.get('queue', 2),
        'reply_live': cfg.get('reply_live', True) is not False,
        'reply_on_open': cfg.get('reply_on_open', True) is not False,
        'linger': cfg.get('linger', True) is not False,
        'linger_after': cfg.get('linger_after', 20),
        'linger_max': cfg.get('linger_max', 3),
        'linger_growth': cfg.get('linger_growth', 2),
        'queue_fresh_minutes': cfg.get('queue_fresh_minutes', 15),
        'presence_min': cfg.get('presence_min', 0.55),
        'presence_fade': cfg.get('presence_fade', 60),
        'max_chars': _petal_hush_limits({})[1],
        'max_chars_phone': _petal_hush_limits({'device': 'phone'})[1],
        'pin': cfg.get('pin', True) is not False,
        'reply_read_base': cfg.get('reply_read_base', 2),
        'reply_read_cps': cfg.get('reply_read_cps', 22),
        'reply_read_max': cfg.get('reply_read_max', 120),
        'reply_rest': cfg.get('reply_rest', 'write…') if isinstance(cfg.get('reply_rest', 'write…'), str) else 'write…',
        'pulse': cfg.get('pulse', True) is not False,
        'pulse_pause': cfg.get('pulse_pause', 5),
        'mine': lines(cfg.get('mine')),
        'petal': petal,
        'reply_lines': lines(cfg.get('reply_lines')),
        'sources': {
            'pool': cfg_src,
            'grown': len(lines(grown)),
            'open_lens': _petal_hush_open_prompt()[1],
            'reply_lens': _petal_hush_reply_prompt()[1],
            'linger_lens': _petal_hush_linger_prompt()[1],
            'open_linger_lens': _petal_hush_open_linger_prompt()[1],
            'pin_lens': _petal_hush_pin_prompt()[1],
            'pulse_lens': _petal_hush_pulse_prompt()[1],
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
        template, lens = _petal_hush_linger_prompt()
        linger_values, linger_stats = _petal_hush_linger_values(form_data)
        values.update(linger_values)
        stats.update(linger_stats)
    else:
        template, lens = _petal_hush_reply_prompt()

    template = _petal_hush_fill(template, values)  # ours first — chat text can't be re-filled
    last_user = next((t['content'] for t in reversed(turns) if t['role'] == 'user'), '')
    template = _petal_replace_prompt(template, last_user)
    template = _petal_replace_messages(template, turns)
    content = await _petal_prompt_template(template, user)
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
    mode = form_data.get('mode') if form_data.get('mode') in ('reply', 'linger') else 'open'
    if mode == 'linger' and not form_data.get('chat_id'):
        mode = 'open-linger'  # the new-chat page — you haven't begun yet
    stop = _petal_gentle_stop()
    if stop is not None:
        log.info('petal hush[%s]: gentle stop — nothing asked', mode)
        return _petal_hush_resting(mode, stop)

    if mode in ('reply', 'linger'):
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
    else:
        # the model the next new chat will open on — Petal with her own style.
        model_id, picked_by = _petal_hush_pick_model(models, form_data.get('model'), user, admin_defaults)
        if not model_id:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='petal hush: no visible model to ask')
        template, lens = _petal_hush_open_linger_prompt() if mode == 'open-linger' else _petal_hush_open_prompt()
        stats = {'lens': lens}
        template = _petal_hush_fill(template, _petal_hush_limit_values(form_data))
        if mode == 'open-linger':
            linger_values, linger_stats = _petal_hush_linger_values(form_data)
            template = _petal_hush_fill(template, linger_values)
            stats.update(linger_stats)
        if '{{LAST_CHAT}}' in template:  # only look when your lens asks
            try:
                last_chat_s = await _petal_hush_last_chat_seconds(user.id)
            except Exception as e:
                log.warning('petal hush[open]: last chat unknown → %s', _petal_hush_reason(e))
                last_chat_s = None
            template = _petal_hush_fill(template, {'LAST_CHAT': _petal_hush_ago(last_chat_s)})
            stats['last_chat_seconds'] = last_chat_s
        content = await _petal_prompt_template(template, user)

    avoid = [a for a in (form_data.get('avoid') or []) if isinstance(a, str)][:8]
    if avoid:
        content += '\n\n(fresh words please — not these: ' + ' / '.join(avoid) + ')'

    device, max_chars, max_words = _petal_hush_limits(form_data)
    stats.update({'device': device, 'max_chars': max_chars, 'max_words': max_words})
    stop = _petal_gentle_stop()  # a reply wait can be long: look again right before asking
    if stop is not None:
        log.info('petal hush[%s]: gentle stop began while reading — nothing asked', mode)
        return _petal_hush_resting(mode, stop)
    t0 = _petal_time.monotonic()
    code, body = await _petal_hush_ask(request, user, models, model_id, content)
    label = f'{_petal_hush_base(models, model_id)} · picked from {picked_by}'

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
    whisper, why = _petal_hush_clean(raw, max_chars, max_words)
    if not whisper and why and why.startswith(('too long', 'too many words')):
        # one gentle second ask — her voice, just smaller (the field on a phone is narrow)
        log.info('petal hush[%s]: %s — asking once more, shorter', mode, why)
        shorter = (content + f'\n\n(shorter please — at most {max_words} words and {max_chars} characters, '
                   f'it has to fit a small field on her {device})')
        code2, body2 = await _petal_hush_ask(request, user, models, model_id, shorter)
        if code2 < 400:
            try:
                choice2 = body2['choices'][0]
                message2 = choice2.get('message') or {}
                whisper2, why2 = _petal_hush_clean(message2.get('content'), max_chars, max_words)
            except (KeyError, IndexError, TypeError):
                whisper2, why2 = None, why
            stats['retried'] = why
            if whisper2:
                body, choice, message, raw, whisper, why = body2, choice2, message2, message2.get('content'), whisper2, None
            else:
                why = f'{why} · still too big after a second ask ({why2})'
                if form_data.get('peek'):
                    raw = f'{raw}\n\n── second ask ──\n{message2.get("content")}'
    ms = round((_petal_time.monotonic() - t0) * 1000)
    waited = f" waited {stats['waited_ms']}ms," if stats.get('waited_ms') else ''
    if whisper:
        log.info('petal hush[%s]: %s (%s)%s wrote in %dms → %d chars', mode, model_id, picked_by, waited, ms, len(whisper))
    else:
        log.info('petal hush[%s]: %s (%s)%s wrote in %dms → trimmed: %s', mode, model_id, picked_by, waited, ms, why)

    out = {'whisper': whisper, 'mode': mode, 'model': model_id, 'picked_by': picked_by}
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
    return (text, src) if text else (PETAL_HUSH_PIN_PROMPT, 'built-in')


def _petal_hush_int(value, lo=0, hi=10**7, default=0):
    try:
        return min(hi, max(lo, int(float(value))))
    except (TypeError, ValueError):
        return default


@router.post('/petal_hush/pin')
async def petal_hush_pin(request: Request, form_data: dict, user=Depends(get_verified_user)):
    cfg, _ = _petal_hush_config()
    if cfg.get('pin', True) is False:
        return {'note': None, 'recorded': False, 'reason': 'pin is off (hush.json)'}
    whisper = re.sub(r'[\x00-\x1f\x7f]+', ' ', str(form_data.get('whisper') or '')).strip()[:240]
    if not whisper:
        return {'note': None, 'recorded': False, 'reason': 'no whisper was glowing'}

    kind = form_data.get('kind') if form_data.get('kind') in ('open', 'reply', 'linger') else 'open'
    origin = form_data.get('origin') if form_data.get('origin') in ('petal', 'queue', 'pool') else 'petal'
    device = 'phone' if form_data.get('device') == 'phone' else 'computer'
    waited_s = _petal_hush_int(form_data.get('waited_seconds'))
    wrote_s = _petal_hush_int(form_data.get('wrote_seconds'))
    still_s = _petal_hush_int(form_data.get('stillest_seconds'))
    lingers = _petal_hush_int(form_data.get('linger_count'), hi=100)
    score = _petal_hush_int(form_data.get('presence'), hi=100, default=100)
    word = 'right here' if score >= 85 else 'probably here' if score >= 65 else 'maybe drifting' if score >= 45 else 'likely away'
    kind_words = {
        'open': 'your opening line on a fresh chat',
        'reply': 'your whisper after your last reply',
        'linger': 'a line you rewrote while she was quiet',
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
    template, lens = _petal_hush_pin_prompt()
    note = (await _petal_prompt_template(_petal_hush_fill(template, values), user)).strip()
    if not note:
        return {'note': None, 'recorded': False, 'reason': 'the pin lens rendered empty'}

    # the record — private runtime data beside OWUI's own (data/ is git-ignored upstream)
    chat_id = str(form_data.get('chat_id') or '')
    ids = [str(i) for i in (form_data.get('message_ids') or []) if isinstance(i, (str, int)) and str(i)][:16]
    recorded, why_not = False, None
    if chat_id and not _petal_is_saved_chat_id(chat_id):  # '' = a new chat's first send → still recorded (v0.13.1)
        why_not = 'temporary chat — pinned, nothing to record against'
    elif not ids:
        why_not = 'no reply id on this send — pinned, not recorded'
    else:
        record = {
            'schema': 'petal-hush/pin@1',
            'at': _petal_time.strftime('%Y-%m-%dT%H:%M:%SZ', _petal_time.gmtime()),
            'at_epoch': int(_petal_time.time()),
            'user_id': user.id,
            'chat_id': chat_id,
            'message_ids': ids,
            'model': form_data.get('model') if isinstance(form_data.get('model'), str) else None,
            'lens': lens,
            'note': note,  # exactly what rides in her system prompt
            'kind': kind,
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
    out = {'note': note, 'recorded': recorded, 'lens': lens}
    if why_not:
        out['reason'] = why_not
    return out


# ── the pulse: how she wrote this message, riding with every one ─────
# hush.js measures the session in the field (numbers only, never words) and sends
# it here as the message leaves. we render it through the pulse lens and RECORD the
# note, keyed to Petal's reply id — the 🌸 petal · pulse filter finds it by that id
# and sets it in her system message, and the ledger can read it back the same way.
# unlike the pin, it doesn't need a whisper: any message you typed carries one.
def _petal_hush_pulse_prompt():
    text, src = _petal_lens_text('hush-pulse.txt')
    return (text, src) if text else (PETAL_HUSH_PULSE_PROMPT, 'built-in')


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
    template, lens = _petal_hush_pulse_prompt()
    note = (await _petal_prompt_template(_petal_hush_fill(template, values), user)).strip()
    if not note:
        return {'recorded': False, 'chars': 0, 'reason': 'the pulse lens rendered empty'}

    chat_id = str(form_data.get('chat_id') or '')
    ids = [str(i) for i in (form_data.get('message_ids') or []) if isinstance(i, (str, int)) and str(i)][:16]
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

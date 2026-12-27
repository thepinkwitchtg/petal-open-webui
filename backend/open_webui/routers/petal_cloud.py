"""
☁️ petal cloud — her doors for cloud rooms (A-CLOUD): the rules live in utils/petal_cloud.py

    POST /api/v1/petal/cloud/pair  {chat_id, message_id, shown}  → {changed: [ids], shown}
         a summoned pair (her message + Petal's reply in a room) shown to the cloud, or hidden again: both halves at
         once · her own chat only
    GET  /api/v1/petal/cloud/status  (admin) → {models: {id: local | cloud}, connections: {id: scheme://host[:port]}}
         what each model is, from its connection: nothing else is ever read
    GET  /api/v1/petal/cloud/room/{folder_id}/budget → {mode, budget, used, count, bytes, over, waiting, files}
         ☁️ A-CLOUD-b · what a whole send would carry of the room's own files (the attachments come per chat)
    POST /api/v1/petal/cloud/zip  multipart {file, folder_id, to: room | chat} → {zip, items, skipped, skipped_line,
         files?}  ☁️ A-CLOUD-b · a zip unpacked into files that keep their paths (rooms only): `room` adds them to the
         room's files, `chat` gives them back for her message · refused whole (nothing unpacked) past its caps or on a
         path that climbs out
"""

import asyncio
import hashlib
import io
import logging
import tempfile
import uuid

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, Request, UploadFile, status
from open_webui.models.chats import Chats
from open_webui.utils import petal_cloud, petal_room_files, petal_zip
from open_webui.utils.auth import get_admin_user, get_verified_user
from pydantic import BaseModel

log = logging.getLogger(__name__)
router = APIRouter()


class PairForm(BaseModel):
    chat_id: str
    message_id: str
    shown: bool


@router.post('/cloud/pair')
async def show_pair(form: PairForm, user=Depends(get_verified_user)):
    chat = await Chats.get_chat_by_id_and_user_id(form.chat_id, user.id)
    if not chat:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='not her chat')
    changed = await Chats.petal_cloud_pair(form.chat_id, form.message_id, shown=form.shown)
    if changed is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='the pair could not be changed')
    return {'changed': changed, 'shown': form.shown}


@router.get('/cloud/status')
async def cloud_status(request: Request, user=Depends(get_admin_user)):
    from open_webui.utils.models import get_all_models

    if not request.app.state.MODELS:
        await get_all_models(request, user=user)
    sides = await petal_cloud.sides(dict(request.app.state.MODELS.items()))
    return {
        'models': {mid: side for mid, (side, _) in sides.items()},
        'connections': {mid: conn for mid, (_, conn) in sides.items()},
    }


# ── ☁️ A-CLOUD-b · a coding room ──────────────────────────────────────────────────────────────────────────────────


async def _room(folder_id: str, user, *, write: bool):
    """the room behind a door, when this user may read (or write) it · 404 otherwise (a plain folder is no room)"""
    from open_webui.models.folders import Folders
    from open_webui.utils.access_control.folders import has_folder_access

    folder = await Folders.get_folder_by_id(folder_id) if folder_id else None
    room = petal_cloud.room_of(folder) if folder else None
    if folder is None or room is None or not (
        user.role == 'admin' or await has_folder_access(user.id, folder, 'write' if write else 'read', db=None)
    ):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='not a cloud room of hers')
    return folder, room


@router.get('/cloud/room/{folder_id}/budget')
async def room_budget(folder_id: str, user=Depends(get_verified_user)):
    folder, room = await _room(folder_id, user, write=False)
    return await petal_room_files.budget_view(folder, room, user)


async def _spooled(upload: UploadFile):
    """the upload, read no further than the cap (a plain refusal past it)"""
    out = tempfile.SpooledTemporaryFile(max_size=8 * 1024 * 1024)
    size = 0
    while chunk := await upload.read(1024 * 1024):
        size += len(chunk)
        if size > petal_zip.ZIP_MAX_BYTES:
            out.close()
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail=f'this zip is over {petal_zip.ZIP_MAX_BYTES // (1024 * 1024)} MB: a room takes zips up to '
                f'{petal_zip.ZIP_MAX_BYTES // (1024 * 1024)} MB',
            )
        out.write(chunk)
    out.seek(0)
    return out


def _store(files: list, user, zip_id: str) -> list[tuple]:
    """every kept file into storage under its own id (never where its path says) → (id, path, stored path)"""
    from open_webui.storage.provider import Storage

    stored = []
    for f in files:
        fid = str(uuid.uuid4())
        _, path = Storage.upload_file(
            io.BytesIO(f.text.encode('utf-8')),
            f'{fid}_{petal_zip.storage_name(f.path)}',
            {'OpenWebUI-User-Email': user.email, 'OpenWebUI-User-Id': user.id, 'OpenWebUI-User-Name': user.name,
             'OpenWebUI-File-Id': fid},
        )
        stored.append((fid, f, path))
    return stored


@router.post('/cloud/zip')
async def room_zip(
    request: Request,
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    folder_id: str = Form(...),
    to: str = Form('room'),
    user=Depends(get_verified_user),
):
    from open_webui.models.config import Config
    from open_webui.models.files import FileForm, Files
    from open_webui.models.folders import Folders, FolderUpdateForm
    from open_webui.utils.access_control import has_permission

    if to not in ('room', 'chat'):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='a zip goes to a room or a chat')
    folder, _ = await _room(folder_id, user, write=to == 'room')
    if user.role != 'admin' and not await has_permission(
        user.id, 'chat.file_upload', await Config.get('user.permissions')
    ):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail='uploads are not hers to make here')

    name = (file.filename or 'files.zip').replace('\\', '/').rsplit('/', 1)[-1][:120] or 'files.zip'
    spooled = await _spooled(file)
    try:
        plan, files = await asyncio.to_thread(petal_zip.read, spooled, name)
    except petal_zip.ZipRefused as e:
        raise HTTPException(status_code=e.status, detail=str(e))
    finally:
        spooled.close()

    if to == 'room' and files:
        limit = await Config.get('folders.max_file_count', '')
        current = len((folder.data or {}).get('files') or [])
        if limit and int(limit) and current + len(files) > int(limit):
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail=f'this room holds {current:,} files and takes up to {int(limit):,}: '
                f"the zip's {len(files):,} would not fit (nothing was unpacked)",
            )

    zip_id = str(uuid.uuid4())
    stored = await asyncio.to_thread(_store, files, user, zip_id) if files else []
    items, pending = [], []
    for fid, f, path in stored:
        empty = not f.text.strip()
        row = await Files.insert_new_file(
            user.id,
            FileForm(
                id=fid,
                filename=f.path.rsplit('/', 1)[-1],
                path=path,
                data={'content': f.text, 'status': 'completed' if empty else 'pending'},
                meta={
                    'name': f.path,
                    'content_type': 'text/plain',
                    'size': f.size,
                    'file_hash': hashlib.sha256(f.text.encode('utf-8')).hexdigest(),
                    'data': {},
                    'petal_path': f.path,
                    'petal_zip': name,
                    'petal_zip_id': zip_id,
                },
            ),
        )
        if row is None:
            continue
        if not empty:
            pending.append((fid, f.text))
        items.append({'type': 'file', 'id': fid, 'name': f.path, 'size': f.size, 'status': 'uploaded',
                      'content_type': 'text/plain', 'petal_path': f.path, 'petal_zip': name, 'petal_zip_id': zip_id})

    if pending:
        background_tasks.add_task(_index_all, request, pending, user)

    out = {
        'zip': {'id': zip_id, 'name': name, 'files': len(items), 'bytes': sum(i['size'] for i in items)},
        'items': items,
        'skipped': dict(plan.skipped),
        'skipped_line': petal_zip.skipped_line(plan.skipped),
    }
    if to == 'room' and items:
        latest = await Folders.get_folder_by_id(folder.id)
        current = list(((latest.data if latest else folder.data) or {}).get('files') or [])
        updated = await Folders.update_folder_by_id_and_user_id(
            folder.id, folder.user_id, FolderUpdateForm(data={'files': [*current, *items]})
        )
        if updated is None:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='the room could not take its files')
        out['files'] = (updated.data or {}).get('files') or []
    return out


async def _index_all(request, pending: list, user) -> None:
    """one after another, so a big zip never floods the rig: chunks for a room that reads them (whole mode reads the
    words already kept)"""
    from open_webui.internal.db import get_async_db
    from open_webui.models.files import Files
    from open_webui.routers.retrieval import ProcessFileForm, index_file

    for fid, text in pending:
        try:
            async with get_async_db() as session:
                await index_file(request, ProcessFileForm(file_id=fid, content=text), user=user, db=session)
            await Files.update_file_data_by_id(fid, {'status': 'completed', 'error': None})
        except Exception as e:
            log.warning(f'☁️ a zip file was not indexed ({type(e).__name__})')

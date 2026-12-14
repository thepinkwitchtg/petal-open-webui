"""
🔁 replay a reply (A62 · utils/petal_replay.py says what it is) · every door admin only

    GET  /api/v1/petal/replay/status[?keep_days=N]   numbers only: what's kept (requests, bytes, the oldest), her keep,
         what a keep of N days would let go, the queue, replays since boot
    POST /api/v1/petal/replay/prune                  her keep, now (Settings saves it, then asks)
    GET  /api/v1/petal/replay/{request_sha}[?message_id=]   its seed, model, params, what it wore, what came back the
         first time, every replay (alive ones as they are written)
    GET  /api/v1/petal/replay/{request_sha}/served   the names served where it went: the base, the adapters it wears
    POST /api/v1/petal/replay/{request_sha}/run {served: [names], message_id?}   each replayed alone, one at a time
    POST /api/v1/petal/replay/{request_sha}/stop     the ones still waiting (and the one running) stop

nothing here ever writes to a chat, its messages or its path.
"""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel

from open_webui.utils import petal_replay
from open_webui.utils.auth import get_admin_user

router = APIRouter()


class RunForm(BaseModel):
    served: list[str] = []
    message_id: Optional[str] = None


def _sha(request_sha: str) -> str:
    if not petal_replay.valid_sha(request_sha):
        raise HTTPException(status_code=400, detail='🔁 a request is named by its sha256 (64 hex)')
    return request_sha


@router.get('/replay/status')
async def replay_status(keep_days: str = '', user=Depends(get_admin_user)):
    days = ''
    if keep_days != '':
        try:
            days = int(keep_days)
        except ValueError:
            raise HTTPException(status_code=400, detail='🔁 keep_days is a whole number of days')
    return petal_replay.status(user, days)


@router.post('/replay/prune')
async def replay_prune(user=Depends(get_admin_user)):
    import asyncio

    days = petal_replay.keep_days_of(user)
    out = await asyncio.to_thread(petal_replay.prune, user.id, days)
    return {'keep_days': days, **out}


@router.get('/replay/{request_sha}')
async def replay_view(request_sha: str, message_id: Optional[str] = None, user=Depends(get_admin_user)):
    import asyncio

    got = await asyncio.to_thread(petal_replay.view, _sha(request_sha), message_id)
    if got is None:
        raise HTTPException(status_code=404, detail='🔁 this reply\'s request is no longer kept')
    return got


@router.get('/replay/{request_sha}/served')
async def replay_served(request_sha: str, request: Request, user=Depends(get_admin_user)):
    rec = petal_replay.load(_sha(request_sha))
    if rec is None:
        raise HTTPException(status_code=404, detail='🔁 this reply\'s request is no longer kept')
    return await petal_replay.served(request.app, rec)


@router.post('/replay/{request_sha}/run')
async def replay_run(request_sha: str, form: RunForm, request: Request, user=Depends(get_admin_user)):
    sha = _sha(request_sha)
    if petal_replay.load(sha) is None:
        raise HTTPException(status_code=404, detail='🔁 this reply\'s request is no longer kept')
    names = []
    for n in form.served:
        n = n.strip() if isinstance(n, str) else ''
        if n and len(n) <= 256 and n not in names:
            names.append(n)
    if not names:
        raise HTTPException(status_code=400, detail='🔁 pick at least one served name')
    if len(names) > petal_replay.MAX_SERVED:
        raise HTTPException(status_code=400, detail=f'🔁 at most {petal_replay.MAX_SERVED} at a time')
    jobs = petal_replay.ask(request.app, sha, names, user.id, form.message_id)
    return {'queued': [{'id': j.id, 'served': j.served} for j in jobs], 'queue': petal_replay.queue_numbers()}


@router.post('/replay/{request_sha}/stop')
async def replay_stop(request_sha: str, user=Depends(get_admin_user)):
    return {'stopped': petal_replay.stop(_sha(request_sha))}

"""
🔁 replay a reply (A62 · utils/petal_replay.py says what it is) · every door admin only

    GET  /api/v1/petal/replay/status[?keep_days=N]   numbers only: what's kept (requests, bytes, the oldest), her keep,
         what a keep of N days would let go, the queue, replays since boot
    POST /api/v1/petal/replay/prune                  her keep, now (Settings saves it, then asks)
    GET  /api/v1/petal/replay/{request_sha}[?message_id=]   its seed, model, params, what it wore, what came back the
         first time, every replay (alive ones as they are written), every run and how the gate stood, each text's
         numbers (length · how much of her previous reply it repeats · how templated it reads), the match tally
    GET  /api/v1/petal/replay/{request_sha}/served   the names served where it went: the base, the adapters it wears
    POST /api/v1/petal/replay/{request_sha}/run {served: [names], message_id?, seeds?: 1–5, temperature?: "hers" | 0,
         gate?: "closed" | "open"}   a run: every body at the same seeds, one replay at a time · the wellspring's quiet
         gate closed first and opened after (A62c), unless she asks it left open
    POST /api/v1/petal/replay/{request_sha}/stop     the ones still waiting (and the one running) stop
    POST /api/v1/petal/replay/{request_sha}/bring {run_id, message_id?}   a finished replay joins her chat as a sibling
         regen of the reply (never replacing it), stamped petal_brought · her path stays where she is

nothing here moves her path: only bring adds a message (a sibling, beside the one it replayed).
"""

from typing import Any, Optional

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from open_webui.utils import petal_replay
from open_webui.utils.auth import get_admin_user

router = APIRouter()


class RunForm(BaseModel):
    served: list[str] = []
    message_id: Optional[str] = None
    seeds: Any = 1
    temperature: Any = 'hers'
    gate: Any = 'closed'


class BringForm(BaseModel):
    run_id: str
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
    got = await petal_replay.compared(_sha(request_sha), message_id)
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
    seeds = form.seeds
    if isinstance(seeds, bool) or not isinstance(seeds, int) or not 1 <= seeds <= petal_replay.MAX_SEEDS:
        raise HTTPException(status_code=400, detail=f'🔁 seeds is a whole number, 1 to {petal_replay.MAX_SEEDS}')
    temp = form.temperature
    if not isinstance(temp, bool) and (temp == '0' or (isinstance(temp, (int, float)) and temp == 0)):
        temp = 0
    elif isinstance(temp, bool) or temp != 'hers':
        raise HTTPException(status_code=400, detail='🔁 temperature is "hers" (as she sent it) or 0')
    if form.gate not in petal_replay.GATES:
        raise HTTPException(status_code=400, detail='🔁 the gate is "closed" (fair) or "open"')
    run = petal_replay.ask(request.app, sha, names, user.id, form.message_id, seeds=seeds, temperature=temp,
                           gate=form.gate)
    return {'run': run.view(), 'queued': [{'id': j.id, 'served': j.served, 'seed': j.seed} for j in run.jobs],
            'queue': petal_replay.queue_numbers()}


@router.post('/replay/{request_sha}/stop')
async def replay_stop(request_sha: str, user=Depends(get_admin_user)):
    return {'stopped': petal_replay.stop(_sha(request_sha))}


@router.post('/replay/{request_sha}/bring')
async def replay_bring(request_sha: str, form: BringForm, request: Request, user=Depends(get_admin_user)):
    code, body = await petal_replay.bring(request.app, user, _sha(request_sha), form.run_id, form.message_id)
    return JSONResponse(status_code=code, content=body)

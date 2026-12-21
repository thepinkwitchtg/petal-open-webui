"""
petal_shelf 💗 — what her shelf offers as a pull, for Settings → 🌸 Petal (slice A30 · arms), and the picks'
small doors beside it (A30b).

    GET /api/v1/petal/shelf/pulls
      ← {ok, why, from, body, strung, pulls: [{name, kind: 'blend' | 'string', id, ready, waiting?, range?}],
         search: {'<kind>:<id>': {cap, lo, hi, centre, width, phase, steps, reopens, pull}},
         asks: {on, off?, away, since, asked, answered, by_search, told}}   (A60 · the decision service, numbers only)

read where the 💗 filter reads (utils/petal_shelf.py: petal-emotions' home.json → owui_view). nothing is written,
nothing is asked of vLLM. `search` is each pull's strength search (utils/petal_arms.py): the interval its 90%
of belief lies in, its centre, its phase (searching · narrowing · stable).

    GET /api/v1/petal/pick/offer?chat_id=…&message_id=…   (A30b)
      ← {offer: bool, why}

the seam picks that come to her ask through: after each of her turns ends, the page asks whether the next reply
should be a pick (petal_pick.should_offer). nothing asks yet; temporary chats and chats not hers never do.

admin only: her shelf's names are hers, and so is the search.

    POST /api/v1/petal/pick/end  {chat_id, pair: [a, b], how: 'kept' | 'dissolved', why, kept?, dead?: [ids]}   (A52)
      ← {ok, stamped}

a pick that won't be picked: she kept one side because the other didn't finish (no pair is recorded: no rows), or it
dissolved (a reply failed, reached for a tool, didn't finish, two frames). the reason is stamped on both replies as
`petal_pick_end {how, why, kept?, dead?, at}` (top level, never in meta, never replayed to the model), so a reload
still says why under the pair · a side that didn't finish is marked done (a task still writing it is stopped
first) · kept → the branch she's on

    POST /api/v1/petal/pick/stop  {chat_id, message_id}   (A52)
      ← {stopped: bool}

a side that didn't finish but still has a task writing it (a stream that stalled) is stopped before the page writes
it again, so the old stream never lands in the new one (the rig finds the task by the id it saved with the reply).

    GET /api/v1/petal/pick/frame?chat_id=…&message_id=…   (A52)
      ← {held: bool, from}

can a side that didn't finish be written again from its own frame (in reach, or in her eyes)? the page's ↻ asks
before it offers. her own chats only (a verified user: picks are hers, like her thumbs).
"""

import asyncio
import time

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel

from open_webui.utils import petal_arms, petal_decide, petal_homecoming, petal_pick
from open_webui.utils import petal_shelf as shelf
from open_webui.utils.auth import get_admin_user, get_verified_user
from open_webui.utils.chat_id import is_saved_chat_id

router = APIRouter()


@router.get('/shelf/pulls')
async def shelf_pulls(user=Depends(get_admin_user)):
    out = await asyncio.to_thread(shelf.pulls)
    try:
        out['search'] = await asyncio.to_thread(petal_arms.views)
    except Exception:  # the search never costs her the shelf
        out['search'] = {}
    out['asks'] = petal_decide.status()  # 🍒 A60 · whether the moment answers, and how often each one chose
    return out


@router.get('/pick/offer')
async def pick_offer(chat_id: str = '', message_id: str = '', user=Depends(get_admin_user)):
    if not is_saved_chat_id(chat_id):
        return {'offer': False, 'why': 'temporary chats never pick'}
    from open_webui.models.chats import Chats

    if not await Chats.get_chat_by_id_and_user_id(chat_id, user.id):
        return {'offer': False, 'why': 'not her chat'}
    offer, why = petal_pick.should_offer({'user_id': user.id, 'chat_id': chat_id, 'message_id': message_id})
    return {'offer': offer, 'why': why}


# ── 🍒 A52 · a pick that won't be picked: kept one side, or dissolved, said once and kept with the pair ─────────────
HOWS = ('kept', 'dissolved')


class PickEndForm(BaseModel):
    chat_id: str
    pair: list[str]
    how: str
    why: str = ''
    kept: str | None = None
    dead: list[str] = []


@router.post('/pick/end')
async def pick_end(request: Request, form: PickEndForm, user=Depends(get_verified_user)):
    await petal_homecoming.touch(request, user, 'pick')  # 💗 A54 · she's here: after a pause, the 💗 slider goes home first
    if not is_saved_chat_id(form.chat_id):
        return {'ok': False, 'stamped': 0, 'why': 'temporary chats keep nothing'}
    if form.how not in HOWS or len(form.pair) != 2 or len(set(form.pair)) != 2:
        raise HTTPException(status_code=400, detail='🍒 a pick ends kept or dissolved, between its two replies')
    from open_webui.models.chats import Chats

    if not await Chats.get_chat_by_id_and_user_id(form.chat_id, user.id):
        raise HTTPException(status_code=404, detail='🍒 not her chat')
    messages = {mid: await Chats.get_message_by_id_and_message_id(form.chat_id, mid) for mid in form.pair}
    for mid, message in messages.items():
        record = (message or {}).get('petal_pick') if isinstance(message, dict) else None
        if not isinstance(record, dict) or sorted(map(str, record.get('pair') or [])) != sorted(form.pair):
            raise HTTPException(status_code=409, detail='🍒 those two replies are not one pick')
    if form.how == 'kept' and form.kept not in form.pair:
        raise HTTPException(status_code=400, detail='🍒 kept: one of the pair')
    stamp = {'how': form.how, 'why': (form.why or '').strip()[:200] or None, 'at': int(time.time())}
    if form.kept:
        stamp['kept'] = form.kept
    dead = [d for d in form.dead if d in form.pair]
    if dead:
        stamp['dead'] = dead
    for mid in dead:  # a stream that stalled still has a task writing it: stopped, so nothing lands in it later
        if await petal_pick.stop_side(request.app.state.redis, form.chat_id, messages[mid]):
            messages[mid] = await Chats.get_message_by_id_and_message_id(form.chat_id, mid) or messages[mid]
    stamped = 0
    for mid, message in messages.items():
        if (message or {}).get('petal_pick_end'):
            continue  # said once: the first reason stays
        change = {'petal_pick_end': stamp}
        if mid in dead and not message.get('done'):
            change['done'] = True  # it didn't finish, and nothing writes it any more
        if await Chats.upsert_message_to_chat_by_id_and_message_id(form.chat_id, mid, change, touch=False):
            stamped += 1
    if form.how == 'kept':
        await Chats.update_chat_by_id(form.chat_id, {'history': {'currentId': form.kept, 'messages': {}}}, touch=False)
    return {'ok': True, 'stamped': stamped, 'stamp': stamp}


class PickStopForm(BaseModel):
    chat_id: str
    message_id: str


@router.post('/pick/stop')
async def pick_stop(request: Request, form: PickStopForm, user=Depends(get_verified_user)):
    """🍒 A52 · a side of a pick that didn't finish, still written by a task (a stream that stalled): stopped before
    the page writes it again, so the old stream never lands in the new one · {stopped}"""
    if not is_saved_chat_id(form.chat_id):
        return {'stopped': False, 'why': 'temporary chats keep nothing'}
    from open_webui.models.chats import Chats

    if not await Chats.get_chat_by_id_and_user_id(form.chat_id, user.id):
        raise HTTPException(status_code=404, detail='🍒 not her chat')
    message = await Chats.get_message_by_id_and_message_id(form.chat_id, form.message_id)
    record = (message or {}).get('petal_pick') if isinstance(message, dict) else None
    if not isinstance(record, dict) or not isinstance(record.get('pair'), list):
        raise HTTPException(status_code=409, detail='🍒 that reply is no side of a pick')
    return {'stopped': await petal_pick.stop_side(request.app.state.redis, form.chat_id, message)}


@router.get('/pick/frame')
async def pick_frame(chat_id: str = '', message_id: str = '', user=Depends(get_verified_user)):
    if not is_saved_chat_id(chat_id):
        return {'held': False, 'from': 'temporary chats never pick'}
    from open_webui.models.chats import Chats

    if not await Chats.get_chat_by_id_and_user_id(chat_id, user.id):
        return {'held': False, 'from': 'not her chat'}
    message = await Chats.get_message_by_id_and_message_id(chat_id, message_id) or {}
    held, where = await asyncio.to_thread(petal_pick.frame_held, chat_id, message_id, message.get('petal_pick'))
    return {'held': held, 'from': where}

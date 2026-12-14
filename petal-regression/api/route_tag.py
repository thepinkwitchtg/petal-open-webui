"""🧪 api · A61c addendum · the route tag through the rig: no map → no tag · her map names the stand-in model → its replies
wear meta.route (a plain turn and a streamed one) · a page's save never drops it · the map changes → new replies say
the new route, older ones keep theirs (nothing rewritten backwards) · both routes claiming a name → no tag · a preset
is read through to the weights that answered · meta never reaches the model · the status door · admin only"""

import json
import os
import sys
import time
import urllib.request
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from api import Api  # noqa: E402
from check import Suite  # noqa: E402
from turns import chat_for, turn_full  # noqa: E402

S = Suite('api · route tag')
A = Api()
CARD = 'stub'
MAP = Path(A.state['app']) / 'petal-open-webui' / 'routes.json'
_planted = [0]


def plant(doc) -> None:
    MAP.parent.mkdir(parents=True, exist_ok=True)
    MAP.write_text(json.dumps(doc))
    os.chmod(MAP, 0o600)
    _planted[0] += 1  # a later time each plant: the rig reads it again even within one clock tick
    t = time.time_ns() + _planted[0] * 1_000_000_000
    os.utime(MAP, ns=(t, t))


def meta_of(cid: str, mid: str) -> dict | None:
    msgs = (((A.get(f'/api/v1/chats/{cid}').json or {}).get('chat') or {}).get('history') or {}).get('messages') or {}
    m = msgs.get(mid) or {}
    return m.get('meta') if isinstance(m.get('meta'), dict) else None


def route_of(cid: str, mid: str):
    return (meta_of(cid, mid) or {}).get('route')


def streamed(cid: str, parent, text: str, card: str = CARD) -> str:
    """one turn of hers, streamed the way her page reads it (to the end) → the reply's id"""
    um = {'id': str(uuid.uuid4()), 'parentId': parent, 'childrenIds': [], 'role': 'user', 'content': text,
          'timestamp': int(time.time()), 'models': [card]}
    aid = str(uuid.uuid4())
    body = {'model': card, 'chat_id': cid, 'id': aid, 'parent_id': parent, 'user_message': um,
            'messages': [{'role': 'user', 'content': text}], 'stream': True}
    rq = urllib.request.Request(A.base + '/api/chat/completions', method='POST', data=json.dumps(body).encode(),
                                headers={'Content-Type': 'application/json', 'Authorization': f'Bearer {A.token}'})
    with urllib.request.urlopen(rq, timeout=120) as r:
        for _ in r:
            pass
    end = time.time() + 10
    while time.time() < end:  # the finished reply is written as the stream closes
        m = meta_of(cid, aid)
        if m and m.get('response_ended_at'):
            break
        time.sleep(0.1)
    return aid


# a clean slate in the replica's throwaway home
MAP.unlink(missing_ok=True)
cid = chat_for(A, CARD, 'route · the tag')

# ── no map: nothing guessed ──
t0 = turn_full(A, CARD, cid, None, '[[single]] before any map')
S.eq('route · no map yet: the reply wears no route', (route_of(cid, t0['reply']), bool((meta_of(cid, t0['reply']) or {}).get(
    'response_ended_at'))), (None, True))
st = A.get('/api/v1/petal/route/status').json or {}
S.eq('route · status says so', ((st.get('map') or {}).get('file'), (st.get('map') or {}).get('ok'),
                                ((st.get('since_boot') or {}).get('no_map') or 0) >= 1), (False, False, True))

# ── her map names the stand-in: creative ──
plant({'creative': [CARD], 'everyday': ['an-adapter-not-here']})
t1 = turn_full(A, CARD, cid, t0['reply'], '[[single]] a creative one')
S.eq('route · her map names what served it: creative', route_of(cid, t1['reply']), 'creative')
s1 = streamed(cid, t1['reply'], '[[single]] streamed, the way her page reads it')
S.eq('route · …a streamed reply too', route_of(cid, s1), 'creative')
t2 = turn_full(A, CARD, cid, s1, '[[single]] and the next')
sent = t2['body'].get('messages') or []
S.true('route · meta never reaches the model', len(sent) >= 4 and all(
    isinstance(m, dict) and not ({'meta', 'route'} & set(m)) for m in sent), [sorted(m) for m in sent])

# ── a page's save without it ──
msgs = ((A.get(f'/api/v1/chats/{cid}').json or {}).get('chat') or {}).get('history', {}).get('messages', {})
stale = {k: {kk: vv for kk, vv in v.items() if kk != 'meta'} for k, v in msgs.items()}
A.post(f'/api/v1/chats/{cid}', {'chat': {'history': {'messages': stale, 'currentId': t2['reply']}}})
S.eq('route · a page\'s save without it never drops it', (route_of(cid, t1['reply']), route_of(cid, s1),
                                                         route_of(cid, t0['reply'])), ('creative', 'creative', None))

# ── her map changes: only new replies hear it ──
plant({'everyday': [CARD]})
t3 = turn_full(A, CARD, cid, t2['reply'], '[[single]] an everyday one')
S.eq('route · the map says everyday now: the new reply wears it', route_of(cid, t3['reply']), 'everyday')
S.eq('route · …older replies keep theirs, the first stays unsorted (nothing guessed backwards)',
     (route_of(cid, t0['reply']), route_of(cid, t1['reply']), route_of(cid, t2['reply'])), (None, 'creative', 'creative'))

# ── never guessed ──
plant({'creative': ['st*'], 'everyday': ['*ub']})
t4 = turn_full(A, CARD, cid, t3['reply'], '[[single]] claimed twice')
S.eq('route · both routes claim the name: no tag', route_of(cid, t4['reply']), None)
plant({'creative': ['someone-else']})
t5 = turn_full(A, CARD, cid, t4['reply'], '[[single]] not in the map')
S.eq('route · a name the map doesn\'t hold: no tag', route_of(cid, t5['reply']), None)

# ── a preset is read through to the weights that answered ──
PRESET = f'route-preset-{uuid.uuid4().hex[:8]}'
made = A.post('/api/v1/models/create', {'id': PRESET, 'name': 'a preset on the stand-in', 'base_model_id': CARD,
                                         'meta': {}, 'params': {}})
S.eq('route · a preset over the stand-in is made', made.status, 200)
A.get('/api/models')  # the rig hears of it the way her page's model list makes it listen
plant({'creative': [CARD], 'everyday': [PRESET]})
pc = chat_for(A, PRESET, 'route · a preset')
tp = turn_full(A, PRESET, pc, None, '[[single]] through a preset')
S.eq('route · a preset wears what answered (its base), never its own name', route_of(pc, tp['reply']), 'creative')

# ── her eyes ──
st = A.get('/api/v1/petal/route/status').json or {}
rows = {r.get('id'): r for r in st.get('models') or []}
S.eq('route · status: the map and what each model would wear', (
    (st.get('map') or {}).get('names'), (rows.get(CARD) or {}).get('route'), (rows.get(PRESET) or {}).get('route'),
    (rows.get(PRESET) or {}).get('served_as')), ({'creative': 1, 'everyday': 1}, 'creative', 'creative', CARD))
sb = st.get('since_boot') or {}
S.true('route · status: replies counted since boot, numbers only', sb.get('creative', 0) >= 4 and sb.get('everyday', 0) >= 1
       and sb.get('both', 0) >= 1 and sb.get('unsorted', 0) >= 1 and all(isinstance(v, int) for v in sb.values()), sb)
S.eq('route · admin only', A.get('/api/v1/petal/route/status', token=A.second_user()).status in (401, 403), True)

S.eq('route · the preset is let go (the suites after this one see the models they knew)',
     A.post('/api/v1/models/model/delete', {'id': PRESET}).status, 200)
MAP.unlink(missing_ok=True)
sys.exit(S.done())

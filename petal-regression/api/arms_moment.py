"""🧪 api · what every reply wore, and a check told (A60): a normal reply carries `petal_wore` (0 and none when nothing
pulled · the slider's pull and `filter` when a filter set one), written once at its send and kept by a continue and by
a page's save · her shelf's numbers say whether the decision service answers · her 💗 on a check tells the decision
service how it went (the steered side's pull as sent, its strength, which side won), once, and keeps its answer on the
chosen reply · a row's `arm` is the server's own record · nothing is told for a plain arm, a lost side, or when the
service is away (said once in the rig's log)"""

import copy
import json
import sys
import time
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
import standins  # noqa: E402
import turns as T  # noqa: E402
from api import Api  # noqa: E402
from check import Suite  # noqa: E402

S = Suite('api · arms and what replies wore')
A = Api()
standins.install(A)
standins.install_shelf(A.app())
CARD = standins.install_pull(A)
A.get('/api/models')
PULL = standins.SHELF_STRING


def messages(cid: str) -> dict:
    return (((A.get(f'/api/v1/chats/{cid}').json or {}).get('chat') or {}).get('history') or {}).get('messages') or {}


def wore_of(cid: str, mid: str):
    return (messages(cid).get(mid) or {}).get('petal_wore')


def steer_sent(mark: int):
    """the pull the stand-in model received in the asks since mark (her turns only, never a task)"""
    seen = [x for x in A.model_log(mark) if not (x.get('headers') or {}).get('X-Petal-Kind')]
    raw = ((seen[-1]['body'].get('vllm_xargs') or {}).get('petal_steer')) if seen else None
    return json.loads(raw) if isinstance(raw, str) else raw


# ── a normal reply wears what it wore before A60, and says so ──────────────────────────────────────────────────────
standins.pull(A, None)
cid = T.chat_for(A, 'stub', 'arms · what replies wore')
t1 = T.turn_full(A, 'stub', cid, None, 'hello there [[single]]')
S.eq('wore · nothing pulled: 0, nobody chose', wore_of(cid, t1['reply']), {'strength': 0, 'by': 'none'})
S.eq('wore · nothing was sent to the model either', steer_sent(t1['mark']), None)

pid = T.chat_for(A, CARD, 'arms · her slider pulls')
standins.pull(A, 0.2)
t2 = T.turn_full(A, CARD, pid, None, 'a pulled hello [[single]]')
S.eq('wore · her slider\'s pull: what was sent, and a filter chose it', wore_of(pid, t2['reply']),
     {'string': PULL, 'strength': 0.2, 'by': 'filter'})
S.eq('wore · …exactly what the model received', steer_sent(t2['mark']), {'strings': {PULL: 0.2}, 'strength': 1})

# ── a continue keeps the stamp its reply was made with ──
standins.pull(A, 0.25)
mark = A.model_mark()
r = A.post('/api/chat/completions', {'model': CARD, 'chat_id': pid, 'id': t2['reply'], 'assistant_message_id': t2['reply'],
                                     'parent_id': t2['um'].get('parentId'), 'user_message': t2['um'],
                                     'messages': [{'role': 'user', 'content': t2['um']['content']}], 'stream': False}, timeout=120)
S.eq('continue · answered', r.status, 200)
S.eq('continue · the continuation pulled anew…', steer_sent(mark), {'strings': {PULL: 0.25}, 'strength': 1})
S.eq('continue · …and the reply keeps the stamp it was made with', wore_of(pid, t2['reply']),
     {'string': PULL, 'strength': 0.2, 'by': 'filter'})
standins.pull(A, None)

# ── a page's save never writes or drops it ──
before = (A.get(f'/api/v1/chats/{pid}').json or {}).get('chat') or {}
stale = copy.deepcopy(before)
for m in (stale.get('history') or {}).get('messages', {}).values():
    m.pop('petal_wore', None)
S.eq('page save · answered', A.post(f'/api/v1/chats/{pid}', {'chat': stale}).status, 200)
S.eq('page save · the stamp stays as the rig wrote it', wore_of(pid, t2['reply']), {'string': PULL, 'strength': 0.2, 'by': 'filter'})
forged = copy.deepcopy(before)
forged['history']['messages'][t2['reply']]['petal_wore'] = {'strength': 0.5, 'by': 'search'}
A.post(f'/api/v1/chats/{pid}', {'chat': forged})
S.eq('page save · a page can\'t write another', wore_of(pid, t2['reply']), {'string': PULL, 'strength': 0.2, 'by': 'filter'})

# ── her shelf's numbers ──
pulls = A.get('/api/v1/petal/shelf/pulls').json or {}
asks = pulls.get('asks') or {}
S.true('shelf · whether the moment answers, numbers only', asks.get('on') is True and isinstance(asks.get('asked'), int)
       and set(asks) <= {'on', 'off', 'away', 'since', 'asked', 'answered', 'by_search', 'told'}, asks)
S.true('shelf · the stand-in pull is on her shelf', any(p.get('id') == PULL for p in pulls.get('pulls') or []), pulls.get('pulls'))


# ── her 💗 on a check: told once, its answer kept ───────────────────────────────────────────────────────────────────
def pick(check: bool = True, steered: int = 0, did: str | None = None) -> dict:
    """a pick as the rig records one (both replies, their arm, the steered side's pull as sent), saved the way a chat is"""
    did = did or f'stand-check-{uuid.uuid4().hex[:8]}'
    u, a, b = (str(uuid.uuid4()) for _ in range(3))
    now = int(time.time())
    side_ids = [a, b]
    pull = {'strings': {PULL: 0.1}, 'strength': 1, 'tag': side_ids[steered]}
    hist = {u: {'id': u, 'parentId': None, 'childrenIds': [a, b], 'role': 'user', 'content': 'two little stories', 'timestamp': now}}
    for slot, mid in enumerate(side_ids):
        is_steered = slot == steered
        arm = {'name': 'rose thread', 'kind': 'string', 'id': PULL, 'strength': 0.1 if is_steered else 0, 'steered': is_steered,
               'by': 'moment', **({'tag': mid} if is_steered else {}), **({'decision_id': did, 'check': True} if check else {})}
        hist[mid] = {'id': mid, 'parentId': u, 'childrenIds': [], 'role': 'assistant', 'content': f'side {slot} words',
                     'model': 'stub', 'done': True, 'timestamp': now,
                     'petal_pick': {'pair': side_ids, 'slot': slot, 'seed': 7 + slot, 'pull': pull if is_steered else None,
                                    'frame_sha': 'f' * 64, 'arm': arm, 'baseline': {'strength': 0}}}
    chat = {'title': 'arms · a check', 'models': ['stub'], 'history': {'messages': hist, 'currentId': a},
            'messages': [hist[u], hist[a]]}
    r = A.post('/api/v1/chats/new', {'chat': chat})
    assert r.status == 200, r
    return {'cid': r.json['id'], 'pair': side_ids, 'did': did, 'pull': pull, 'steered': steered}


def verdict(p: dict, chosen: int, rating: int = 1):
    mid, other = p['pair'][chosen], p['pair'][1 - chosen]
    rec = messages(p['cid'])[mid]['petal_pick']
    meta = {'model_id': 'stub', 'message_id': mid, 'message_index': 2, 'chat_id': p['cid'], 'base_models': {}}
    ann = {'rating': rating, 'petal_pick': True, 'pick_of': other, 'pull': rec.get('pull'),
           'arm': {k: v for k, v in rec['arm'].items() if k != 'by'}}  # an older page's copy: the rig's own record wins
    return A.post('/api/v1/petal/thumbs', {'chat_id': p['cid'], 'message_id': mid, 'annotation': ann, 'model_id': 'stub', 'meta': meta})


def tells(since: int) -> list:
    return [x['body'] for x in A.decide_log(since) if x.get('path') == '/tell']


A.decide_knobs(mode='value', tell='renewed')
p1 = pick(steered=0)
mark = A.decide_mark()
v = verdict(p1, chosen=1)  # she kept the plain side
S.eq('check · her 💗 landed', v.status, 200)
S.eq('check · told: renewed', (v.json or {}).get('told'), 'renewed')
S.eq('check · what the service heard: the steered side\'s pull as sent, its strength, plain won', tells(mark),
     [{'decision_id': p1['did'], 'outcome': {'pull': p1['pull'], 'strength': 0.1, 'won': 'plain'}}])
kept = messages(p1['cid'])[p1['pair'][1]]['petal_pick']['arm']
S.eq('check · its answer kept on the chosen reply', kept.get('told'), 'renewed')
row = A.get(f"/api/v1/evaluations/feedback/{(v.json or {}).get('feedback_id')}").json or {}
S.eq("check · the row's arm is the rig's own record (who chose, the decision)",
     {k: (row.get('data') or {}).get('arm', {}).get(k) for k in ('by', 'decision_id', 'check')},
     {'by': 'moment', 'decision_id': p1['did'], 'check': True})
mark = A.decide_mark()
again = verdict(p1, chosen=1)
S.eq('check · sent again: told once', (again.status, 'told' in (again.json or {}), tells(mark)), (200, False, []))
lost = verdict(p1, chosen=0, rating=-1)
S.eq('check · the side she didn\'t keep tells nothing', (lost.status, tells(mark)), (200, []))

A.decide_knobs(mode='value', tell='confirmed')
p2 = pick(steered=1)
mark = A.decide_mark()
v2 = verdict(p2, chosen=1)  # she kept the pulled side
S.eq('check · the pulled side won: confirmed', ((v2.json or {}).get('told'), tells(mark)),
     ('confirmed', [{'decision_id': p2['did'], 'outcome': {'pull': p2['pull'], 'strength': 0.1, 'won': 'pulled'}}]))

p3 = pick(check=False)
mark = A.decide_mark()
v3 = verdict(p3, chosen=0)
S.eq('check · a plain arm tells nothing', ((v3.json or {}).get('told'), tells(mark)), (None, []))

A.decide_knobs(mode='value', tell='away')
owui_log = Path(A.state['root']) / 'logs' / 'owui.log'
said = owui_log.read_text(errors='replace').count('a check could not be told') if owui_log.exists() else 0
p4, p5 = pick(), pick()
v4, v5 = verdict(p4, chosen=0), verdict(p5, chosen=1)
S.eq('check · away: untold, her 💗 still lands', (v4.status, v5.status, 'told' in (v4.json or {}), 'told' in (v5.json or {})),
     (200, 200, False, False))
time.sleep(0.5)
now_said = owui_log.read_text(errors='replace').count('a check could not be told') if owui_log.exists() else 0
S.eq('check · away: said once in the rig\'s log', now_said - said, 1)
S.eq('check · away: nothing kept on the reply', messages(p4['cid'])[p4['pair'][0]]['petal_pick']['arm'].get('told'), None)
A.decide_knobs()

sys.exit(S.done())

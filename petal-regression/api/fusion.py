"""🧪 api · the fusion check learns from results (A58): when an ask appears Petal reads the stretch herself, her moon
makes it a hit or a miss, and the spacing moves on those results between her two bounds, never on a count

a stretch of real turns (so her eyes keep each request), an ask forced by her own bounds (1 in 1), Petal's read as
the stand-in model gives it, her moon, then the rate's numbers · her moon landing before the read: the row learns the
hit when the read comes back · a 🌗 pass teaches nothing"""

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
import standins  # noqa: E402
import turns as T  # noqa: E402
from api import Api  # noqa: E402
from check import Suite  # noqa: E402

S = Suite('api · the fusion check learns')
A = Api()
standins.install(A)
A.get('/api/models')
CARD = standins.CARD_ID
FORCE = {'on': True, 'start': 1, 'floor': 1}  # her bounds at 1 in 1: every finished reply inside the rails asks


def stretch(title: str, n: int = 3):
    cid = T.chat_for(A, CARD, title)
    parent, replies = None, []
    for i in range(n):
        aid, body, _u = T.turn(A, CARD, cid, parent, f'turn {i} [[single]]')
        replies.append((aid, body))
        parent = aid
    return cid, replies


def stamp_of(cid: str, mid: str) -> dict:
    hist = ((A.get(f'/api/v1/chats/{cid}').json or {}).get('chat') or {}).get('history', {}).get('messages', {})
    return (hist.get(mid) or {}).get('petal_fusion') or {}


def wait_read(cid: str, mid: str, s: float = 8.0) -> dict:
    t0 = time.time()
    while time.time() - t0 < s:
        st = stamp_of(cid, mid)
        if isinstance(st.get('read'), dict):
            return st
        time.sleep(0.2)
    return stamp_of(cid, mid)


def row_of(mid: str) -> dict:
    rows = A.get('/api/v1/evaluations/feedbacks/all/export').json or []
    for r in rows if isinstance(rows, list) else []:
        if (r.get('type') == 'petal_fusion') and ((r.get('meta') or {}).get('message_id') == mid):
            return r
    return {}


# ── a hit: Petal reads flowing, her moon is flowing ──
A.model_knobs(task='flowing')
mark = A.model_mark()
cid, replies = stretch('fusion · a flowing stretch')
last, sent = replies[-1]
ask = A.post('/api/v1/petal/fusion/ask', {'chat_id': cid, 'message_id': last, 'rules': FORCE})
S.eq('ask · inside the rails at 1 in 1, it asks', (ask.json or {}).get('ask'), True)
S.true("ask · …said without a count of turns ('no read proven yet')", 'no read proven yet' in str((ask.json or {}).get('why')), ask.json)
st = wait_read(cid, last)
S.eq("read · Petal's read kept on the ask's stamp", (st.get('read') or {}).get('score'), 'flowing')
S.eq('read · …from her eyes (the very turn she answered)', (st.get('read') or {}).get('how'), 'eyes')
reads = T.asks_by(A, mark, 'petal-open-webui/fusion')
S.eq('read · one read asked, named at the wellspring as a task', len(reads), 1)
rb = reads[0]['body'] if reads else {}
S.eq('read · it carries the very request she answered, then her reply, then the question',
     (rb.get('messages') or [])[:-2], sent.get('messages') or [])
S.true('read · thinking off · one word · temperature 0 · logprobs asked',
       ((rb.get('chat_template_kwargs') or {}).get('enable_thinking') is False and rb.get('max_tokens') == 6
        and rb.get('temperature') == 0 and rb.get('logprobs') is True), {k: rb.get(k) for k in ('max_tokens', 'temperature', 'logprobs')})
moon = A.post('/api/v1/petal/thumbs', {'chat_id': cid, 'message_id': last, 'annotation': {}, 'fusion': 'flowing'})
S.eq('moon · lands', moon.status, 200)
row = row_of(last)
S.eq('moon · the row keeps her read and the hit', ((row.get('data') or {}).get('read') or {}).get('score'), 'flowing')
S.eq('moon · …a hit', (row.get('data') or {}).get('hit'), True)

# ── a miss: Petal reads off, her moon is flowing ──
A.model_knobs(task='off')
cid2, replies2 = stretch('fusion · a stretch she misread')
ask2 = A.post('/api/v1/petal/fusion/ask', {'chat_id': cid2, 'message_id': replies2[-1][0], 'rules': FORCE})
S.true('ask · the second ask now says her read so far', 'her read 1 of 1' in str((ask2.json or {}).get('why')), ask2.json)
wait_read(cid2, replies2[-1][0])
A.post('/api/v1/petal/thumbs', {'chat_id': cid2, 'message_id': replies2[-1][0], 'annotation': {}, 'fusion': 'flowing'})
S.eq('moon · a miss', (row_of(replies2[-1][0]).get('data') or {}).get('hit'), False)
A.post('/api/v1/petal/thumbs', {'chat_id': cid2, 'message_id': replies2[-1][0], 'annotation': {}, 'fusion': 'off'})
S.eq('moon · changed to off: now a hit (recomputed against her newest moon)', (row_of(replies2[-1][0]).get('data') or {}).get('hit'), True)
A.post('/api/v1/petal/thumbs', {'chat_id': cid2, 'message_id': replies2[-1][0], 'annotation': {}, 'fusion': 'flowing'})

# ── her moon before Petal's read: the row learns the hit when the read comes back ──
A.model_knobs(task='mixed', task_delay_s=2.5)
cid3, replies3 = stretch('fusion · her moon came first')
A.post('/api/v1/petal/fusion/ask', {'chat_id': cid3, 'message_id': replies3[-1][0], 'rules': FORCE})
A.post('/api/v1/petal/thumbs', {'chat_id': cid3, 'message_id': replies3[-1][0], 'annotation': {}, 'fusion': 'off'})
S.eq('late read · her moon lands with no read yet', (row_of(replies3[-1][0]).get('data') or {}).get('hit'), None)
wait_read(cid3, replies3[-1][0], 10)
time.sleep(0.5)
d3 = row_of(replies3[-1][0]).get('data') or {}
S.eq('late read · the read reaches the row when it comes back', (d3.get('read') or {}).get('score'), 'mixed')
S.eq('late read · …and makes it a miss (she said off)', d3.get('hit'), False)

# ── a pass teaches nothing ──
A.model_knobs(task='flowing')
cid4, replies4 = stretch('fusion · a pass')
A.post('/api/v1/petal/fusion/ask', {'chat_id': cid4, 'message_id': replies4[-1][0], 'rules': FORCE})
wait_read(cid4, replies4[-1][0])
A.post('/api/v1/petal/thumbs', {'chat_id': cid4, 'message_id': replies4[-1][0], 'annotation': {}, 'fusion': 'mixed'})
S.eq('pass · a 🌗 is no hit and no miss', (row_of(replies4[-1][0]).get('data') or {}).get('hit'), None)

# ── what the results taught ──
rate = (A.get('/api/v1/petal/fusion/rate').json or {})
lr = rate.get('learner') or {}
S.eq('rate · hits and misses, every pass and unread ask left out', (lr.get('hits'), lr.get('misses')), (1, 2))
S.eq('rate · reads kept', rate.get('reads'), 4)
S.true('rate · the spacing sits between her bounds, moved by the hits', rate.get('start', 5) < rate.get('every', 0) < rate.get('floor', 25),
       rate)
S.true('rate · trust earned, never assumed (two unproven reads from the start)', 0 < (lr.get('trust') or 0) < 1 / 3, lr)
S.eq('rate · its gradient: weights halve every 30 days, never below 0.2', (rate.get('half_days'), rate.get('weight_floor')), (30.0, 0.2))
r_bounds = A.get('/api/v1/petal/fusion/rate?start=8&floor=60').json or {}
S.true('rate · her own bounds hold', 8 <= r_bounds.get('every', 0) <= 60, r_bounds)
A.model_knobs()
S.done()

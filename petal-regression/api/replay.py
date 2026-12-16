"""🧪 api · A62 · every reply can be replayed: a seed drawn when the request carries none (her own kept) and stamped on
the reply · the exact request kept private beside it (700/600, never in the chat), its bytes the ones the model got ·
a replay on the same model sends those bytes again, byte for byte, and says it matched exactly (or how far it went) ·
another served name (an adapter vLLM lists) gets the same request with only its model changed · each waits until the
model is quiet and goes alone, one at a time · stop · a streamed reply is heard as it came back and replayed streamed ·
nothing touches the chat or its path · her keep lets old requests go · admin only · the stand-in model throughout"""

import atexit
import hashlib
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

S = Suite('api · replay')
A = Api()
CARD = 'stub'
HOME = Path(A.state['app']) / 'petal-open-webui' / 'replay'


def knobs(**k) -> None:
    """the stand-in's knobs, its vLLM load gauges on (the replay reads quiet from them)"""
    A.model_knobs(gauges=True, **k)


atexit.register(A.model_knobs)  # however this suite ends, the stand-in goes back as every other suite knows it


def asks(mark: int, replay: bool) -> list:
    return [x for x in A.model_log(mark) if ((x.get('headers') or {}).get('X-Petal-Try') == 'replay') == replay
            and (replay or not (x.get('headers') or {}).get('X-Petal-Kind'))]


def history(cid: str) -> dict:
    return (((A.get(f'/api/v1/chats/{cid}').json or {}).get('chat') or {}).get('history')) or {}


def stamp(cid: str, mid: str) -> dict:
    return (history(cid).get('messages') or {}).get(mid, {}).get('petal_replay') or {}


def view(sha: str) -> dict:
    return A.get(f'/api/v1/petal/replay/{sha}').json or {}


def settle(sha: str, n: int, timeout: float = 30) -> list:
    """the runs of a request once n of them ended"""
    end, runs = time.time() + timeout, []
    while time.time() < end:
        runs = view(sha).get('runs') or []
        if sum(1 for r in runs if r.get('state') in ('done', 'error', 'stopped')) >= n:
            return runs
        time.sleep(0.25)
    return runs


def run(sha: str, *names: str, mid: str | None = None, **how):
    """A62c · `how`: seeds · temperature · gate (a run closes the wellspring's quiet gate unless gate='open')"""
    return A.post(f'/api/v1/petal/replay/{sha}/run', {'served': list(names), **({'message_id': mid} if mid else {}), **how})


def streamed(cid: str, parent, text: str) -> str:
    """one turn of hers, streamed the way her page reads it, to the end → the reply's id"""
    um = {'id': str(uuid.uuid4()), 'parentId': parent, 'childrenIds': [], 'role': 'user', 'content': text,
          'timestamp': int(time.time()), 'models': [CARD]}
    aid = str(uuid.uuid4())
    body = {'model': CARD, 'chat_id': cid, 'id': aid, 'parent_id': parent, 'user_message': um,
            'messages': [{'role': 'user', 'content': text}], 'stream': True}
    rq = urllib.request.Request(A.base + '/api/chat/completions', method='POST', data=json.dumps(body).encode(),
                                headers={'Content-Type': 'application/json', 'Authorization': f'Bearer {A.token}'})
    with urllib.request.urlopen(rq, timeout=120) as r:
        for _ in r:
            pass
    end = time.time() + 10
    while time.time() < end and not stamp(cid, aid).get('request_sha'):
        time.sleep(0.1)
    return aid


knobs()  # the stand-in plain: nothing busy, no adapters (its gauges on)
cid = chat_for(A, CARD, 'replay · every reply')

# ── a seed drawn and stamped ──
mark = A.model_mark()
t1 = turn_full(A, CARD, cid, None, '[[single]] a first little story')
got = asks(mark, False)
sent = got[-1] if got else {}
seed = (sent.get('body') or {}).get('seed')
st = stamp(cid, t1['reply'])
S.true('seed · the request left with a seed (31 bits) she never set', isinstance(seed, int) and 0 <= seed < 2**31, seed)
S.eq('seed · the reply wears it, drawn by the rig', (st.get('seed'), st.get('drawn'), st.get('model')), (seed, True, CARD))
S.eq("seed · the stamp is the rig's few facts, nothing of her words", set(st), {'seed', 'model', 'params', 'wore', 'request_sha', 'drawn'})
S.eq('seed · its request_sha is the sha256 of the bytes the model received', st.get('request_sha'), sent.get('raw_sha256'))
wore = (history(cid).get('messages') or {}).get(t1['reply'], {}).get('petal_wore')
S.eq('seed · what it wore rides in its stamp', st.get('wore'), wore)
sha1 = st.get('request_sha') or 'x'

# ── the request, kept private ──
rec_path, runs_path = HOME / f'{sha1}.json', HOME / f'{sha1}.runs.jsonl'
time.sleep(0.4)
S.true('kept · its request lives on the rig beside what came back', rec_path.exists() and runs_path.exists(),
       sorted(p.name for p in HOME.iterdir()) if HOME.exists() else None)
S.eq('kept · her folder 700, the files 600', (oct(HOME.stat().st_mode & 0o777), oct(rec_path.stat().st_mode & 0o777),
                                            oct(runs_path.stat().st_mode & 0o777)) if rec_path.exists() else None,
     ('0o700', '0o600', '0o600'))
rec = json.loads(rec_path.read_text()) if rec_path.exists() else {}
S.eq('kept · encoded again, its body is the exact bytes sent', hashlib.sha256(str(rec.get('body')).encode()).hexdigest(), sha1)
S.true("kept · the connection's key never rides in it", 'Bearer' not in rec_path.read_text() if rec_path.exists() else False)
chat_blob = json.dumps(A.get(f'/api/v1/chats/{cid}').json or {})
S.true('kept · the request never enters the chat (its body nowhere in the chat db)', str(rec.get('body') or '§')[:200] not in chat_blob)
v1 = view(sha1)
S.eq('kept · what came back the first time, heard raw', ((v1.get('original') or {}).get('against'),
                                                       (v1.get('original') or {}).get('content', '')[:24]),
     ('raw', 'The garden wakes in a sl'))

# ── replayed on the same model: the same bytes, the same words ──
mark = A.model_mark()
r = run(sha1, CARD, mid=t1['reply'])
S.eq('replay · queued', (r.status, [q.get('served') for q in (r.json or {}).get('queued', [])]), (200, [CARD]))
runs1 = settle(sha1, 1)
rep = asks(mark, True)
S.eq('replay · the model received byte-identical bytes', [x.get('raw_sha256') for x in rep], [sha1])
S.eq('replay · named at the wellspring as a test, never her turn',
     {k: (rep[0]['headers'] if rep else {}).get(k) for k in ('User-Agent', 'X-Petal-Kind', 'X-Petal-Try')},
     {'User-Agent': 'petal-open-webui/replay', 'X-Petal-Kind': 'test', 'X-Petal-Try': 'replay'})
last = runs1[-1] if runs1 else {}
S.eq('replay · it matched exactly, alone', (last.get('state'), (last.get('verdict') or {}).get('same'), last.get('alone')),
     ('done', True, True))

# ── another served name: the same request, its own model ──
knobs(adapters={'stub-lora': CARD})
served = A.get(f'/api/v1/petal/replay/{sha1}/served').json or {}
names = {m.get('name'): m for m in served.get('served') or []}
S.eq('served · where it went, the adapters it wears, the rest', (served.get('model'), names.get(CARD, {}).get('here'),
                                                              names.get('stub-lora', {}).get('adapter'),
                                                              names.get('stub-lora', {}).get('parent'), 'stub-b' in names),
     (CARD, True, True, CARD, True))
mark = A.model_mark()
run(sha1, 'stub-lora', 'stub-b')
runs2 = settle(sha1, 3)
rep2 = asks(mark, True)
orig_body = json.loads(rec.get('body') or '{}')
same_but_model = [({**x['body'], 'model': CARD} == orig_body, x['body'].get('model')) for x in rep2]
S.eq('served · each got the request whole, only its model changed, one at a time',
     same_but_model, [(True, 'stub-lora'), (True, 'stub-b')])
by = {x.get('served'): x for x in runs2}
S.eq('served · labeled by name, no same-or-not for another model',
     [(n, (by.get(n) or {}).get('state'), (by.get(n) or {}).get('verdict')) for n in ('stub-lora', 'stub-b')],
     [('stub-lora', 'done', None), ('stub-b', 'done', None)])
S.true('served · one at a time: the second began after the first ended',
       (by.get('stub-b') or {}).get('started_at', 0) >= (by.get('stub-lora') or {}).get('ended_at', 1e18) - 0.001, runs2)
knobs()

# ── how far it went before parting ──
t2 = turn_full(A, CARD, cid, t1['reply'], '[[drift]] the path again')
sha2 = stamp(cid, t2['reply']).get('request_sha') or 'x'
run(sha2, CARD)
d = (settle(sha2, 1) or [{}])[-1]
vd = d.get('verdict') or {}
S.eq('differs · said, never hidden', (d.get('state'), vd.get('same'), vd.get('same_words')), ('done', False, 7))
S.true('differs · how alike, as a share', isinstance(vd.get('alike'), float) and 0 < vd['alike'] < 1, vd)

# ── it waits for quiet, then goes alone (the gate left open: A62's own wait; A62c's held wait is in replay_fair) ──
knobs(running=1)
mark = A.model_mark()
run(sha1, CARD, gate='open')
time.sleep(2.5)
w = [x for x in view(sha1).get('runs') or [] if x.get('state') in ('queued', 'waiting')]
S.eq('quiet · while the model is busy it waits, and says why', [(x.get('state'), x.get('why')) for x in w],
     [('waiting', 'vLLM is busy')])
S.eq('quiet · …nothing was sent meanwhile', len(asks(mark, True)), 0)
knobs()
runs3 = settle(sha1, 4)
S.eq('quiet · once quiet, it went', [x.get('raw_sha256') for x in asks(mark, True)], [sha1])

# ── stop ──
knobs(waiting=2)
mark = A.model_mark()
run(sha1, CARD, 'stub-b', gate='open')
time.sleep(0.6)
stopped = A.post(f'/api/v1/petal/replay/{sha1}/stop', {})
S.eq('stop · both stopped before they went', (stopped.json or {}).get('stopped'), 2)
runs4 = settle(sha1, 6)
S.eq('stop · each says so, nothing reached the model', ([x.get('state') for x in runs4[-2:]], len(asks(mark, True))),
     (['stopped', 'stopped'], 0))
knobs()

# ── streamed ──
mark = A.model_mark()
s_id = streamed(cid, t2['reply'], '[[single]] streamed, the way her page reads it')
sha3 = stamp(cid, s_id).get('request_sha') or 'x'
got3 = asks(mark, False)
S.eq('stream · stamped, its sha the bytes the model got', sha3, got3[-1].get('raw_sha256') if got3 else None)
time.sleep(0.3)
o3 = view(sha3).get('original') or {}
S.eq('stream · what streamed back was heard whole', (o3.get('against'), o3.get('cut'), o3.get('content', '')[:24]),
     ('raw', False, 'The garden wakes in a sl'))
mark = A.model_mark()
run(sha3, CARD)
r3 = (settle(sha3, 1) or [{}])[-1]
rep3 = asks(mark, True)
S.eq('stream · replayed streamed, byte for byte, the same words', ([x.get('raw_sha256') for x in rep3],
                                                                   (rep3[0]['body'] if rep3 else {}).get('stream'),
                                                                   (r3.get('verdict') or {}).get('same')),
     ([sha3], True, True))

# ── the chat and its path, untouched ──
chat0 = (A.get(f'/api/v1/chats/{cid}').json or {})
h0 = history(cid)
mark = A.model_mark()
run(sha1, CARD, 'stub-b')
run(sha2, CARD)
run(sha3, CARD)
settle(sha1, 6), settle(sha2, 2), settle(sha3, 2)
S.eq('path · the replays all reached the model', len(asks(mark, True)), 4)
chat1 = (A.get(f'/api/v1/chats/{cid}').json or {})
h1 = history(cid)
S.eq('path · not one message added, moved or changed', h1.get('messages'), h0.get('messages'))
S.eq('path · her current leaf where it was, the chat untouched', (h1.get('currentId'), chat1.get('updated_at')),
     (h0.get('currentId'), chat0.get('updated_at')))

# ── her own seed is never replaced ──
PRESET = f'replay-seeded-{uuid.uuid4().hex[:8]}'
made = A.post('/api/v1/models/create', {'id': PRESET, 'name': 'a card with its own seed', 'base_model_id': CARD,
                                         'meta': {}, 'params': {'seed': 4242}})
A.get('/api/models')
pc = chat_for(A, PRESET, 'replay · her seed')
mark = A.model_mark()
tp = turn_full(A, PRESET, pc, None, '[[single]] with her own seed')
sp = stamp(pc, tp['reply'])
S.eq('her seed · sent as she set it, never drawn', ((asks(mark, False) or [{}])[-1].get('body', {}).get('seed'),
                                                    sp.get('seed'), sp.get('drawn'), sp.get('model')), (4242, 4242, False, CARD))
A.post('/api/v1/models/model/delete', {'id': PRESET})

# ── her keep ──
old = HOME / ('a' * 64 + '.json')
old_rec = {**rec, 'request_sha': 'a' * 64, 'at': time.time() - 5 * 86400}
old.write_text(json.dumps(old_rec))
os.chmod(old, 0o600)
(HOME / ('a' * 64 + '.runs.jsonl')).write_text('{"kind": "original", "content": "x"}\n')
st0 = A.get('/api/v1/petal/replay/status').json or {}
S.true('keep · numbers only: what is kept, how much, the oldest', {'kept', 'bytes', 'oldest_at', 'keep_days', 'queue',
                                                                  'since_boot', 'on'} <= set(st0) and st0.get('kept') >= 4
       and st0.get('keep_days') is None, st0)
S.eq("keep · keeping everything by default: nothing let go", (A.post('/api/v1/petal/replay/prune', {}).json or {}).get('let_go'), 0)
dry = A.get('/api/v1/petal/replay/status?keep_days=3').json or {}
S.eq('keep · a keep of 3 days would let the 5-day-old one go', (dry.get('would_let_go') or {}).get('let_go'), 1)
A.ui(petalReplay={'keep_days': 3})
pr = A.post('/api/v1/petal/replay/prune', {}).json or {}
S.eq('keep · her keep (3 days) lets it go, with what came back from it',
     (pr.get('keep_days'), pr.get('let_go'), old.exists(), (HOME / ('a' * 64 + '.runs.jsonl')).exists(), rec_path.exists()),
     (3, 1, False, False, True))
A.ui(petalReplay={'keep_days': None})

# ── doors ──
S.eq('doors · an unknown request', A.get(f'/api/v1/petal/replay/{"b" * 64}').status, 404)
S.eq('doors · a request is named by its sha', A.get('/api/v1/petal/replay/not-a-sha').status, 400)
S.eq('doors · nothing picked', run(sha1).status, 400)
other = A.second_user()
S.eq('doors · admin only', [A.get('/api/v1/petal/replay/status', token=other).status in (401, 403),
                            A.get(f'/api/v1/petal/replay/{sha1}', token=other).status in (401, 403),
                            A.post(f'/api/v1/petal/replay/{sha1}/run', {'served': [CARD]}, token=other).status in (401, 403)],
     [True, True, True])

A.model_knobs()  # the stand-in as every other suite knows it
sys.exit(S.done())

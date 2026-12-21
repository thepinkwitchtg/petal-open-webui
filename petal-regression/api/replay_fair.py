"""🧪 api · A62c · fair comparisons: a run is her bodies × 1–5 seeds (the same seeds for every body, the reply's own
first) at her temperature or 0 · the wellspring's quiet gate closed around it (named a62c, with a limit) and opened
after · held by the gate a replay goes once the work begun before the close has drained · her own turn sent meanwhile
waits at the gate and comes after, never refused · left open, her day runs beside it and a crowded batch parts the
words · the gate opening on its own mid-run (its limit) is said, never hidden · someone else's close is kept as theirs
· no gate door: each waits for quiet, said · the same-model match rate with the gate closed vs open · each text's
numbers (length · how much of the reply before it repeats) · a replay brought into the chat as a sibling of the reply
(never replacing it, her path where it was, the chat's place in her sidebar too), stamped petal_brought {from, model,
seed, of}, once, kept over a page's save · admin only · the stand-in model and its stand-in gate throughout"""

import atexit
import copy
import json
import sys
import threading
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from api import Api  # noqa: E402
from check import Suite  # noqa: E402
from turns import chat_for, turn_full  # noqa: E402

S = Suite('api · replay fair')
A = Api()
CARD = 'stub'
ENDED = ('done', 'error', 'stopped')
GATE = f"http://127.0.0.1:{A.state['ports']['model']}/__wellspring/gate"


def knobs(**k) -> None:
    A.model_knobs(gauges=True, **k)


def gate_get() -> dict:
    try:
        with urllib.request.urlopen(GATE, timeout=5) as r:
            return json.loads(r.read() or b'{}')
    except urllib.error.HTTPError as e:
        return {'status': e.code}


def gate_set(closed: bool, **k) -> dict:
    rq = urllib.request.Request(GATE, method='POST', data=json.dumps({'closed': closed, **k}).encode(),
                                headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(rq, timeout=5) as r:
        return json.loads(r.read() or b'{}')


def _leave() -> None:
    """however this suite ends, the stand-in goes back as every other suite knows it, its gate open"""
    A.model_knobs()
    try:
        gate_set(False)
    except Exception:
        pass


atexit.register(_leave)


def asks(mark: int, replay: bool) -> list:
    return [x for x in A.model_log(mark) if ((x.get('headers') or {}).get('X-Petal-Try') == 'replay') == replay
            and (replay or not (x.get('headers') or {}).get('X-Petal-Kind'))]


def chat(cid: str) -> dict:
    return (A.get(f'/api/v1/chats/{cid}').json or {})


def history(cid: str) -> dict:
    return ((chat(cid).get('chat') or {}).get('history')) or {}


def stamp(cid: str, mid: str) -> dict:
    return (history(cid).get('messages') or {}).get(mid, {}).get('petal_replay') or {}


def view(sha: str) -> dict:
    return A.get(f'/api/v1/petal/replay/{sha}').json or {}


def match() -> dict:
    return (A.get('/api/v1/petal/replay/status').json or {}).get('match') or {}


def run(sha: str, *names: str, **how):
    return A.post(f'/api/v1/petal/replay/{sha}/run', {'served': list(names), **how})


def queued(r) -> list:
    return (r.json or {}).get('queued') or []


def rid(r) -> str:
    """the run a press made"""
    return (((r.json or {}).get('run')) or {}).get('id') or ''


def settle_run(sha: str, run_id: str, timeout: float = 90) -> tuple:
    """a run once it's done → (its set, its replays in order, the view)"""
    end, st, jobs, v = time.time() + timeout, None, [], {}
    while time.time() < end:
        v = view(sha)
        st = next((x for x in v.get('sets') or [] if x.get('id') == run_id), None)
        by = {r.get('id'): r for r in v.get('runs') or []}
        jobs = [by.get(j) or {} for j in (st or {}).get('jobs') or []]
        if st and st.get('state') == 'done' and jobs and all(j.get('state') in ENDED for j in jobs):
            return st, jobs, v
        time.sleep(0.2)
    return st, jobs, v


def job(sha: str, jid: str) -> dict:
    return next((r for r in view(sha).get('runs') or [] if r.get('id') == jid), {})


def first_words(sha: str, jid: str, timeout: float = 30) -> dict:
    """a replay once its first words came back (or it ended)"""
    end, j = time.time() + timeout, {}
    while time.time() < end:
        j = job(sha, jid)
        if (j.get('state') == 'running' and (j.get('content') or '').strip()) or j.get('state') in ENDED:
            return j
        time.sleep(0.05)
    return j


def streamed(cid: str, parent, text: str) -> tuple:
    """one turn of hers, streamed the way her page reads it, to the end → (the reply's id, her message's id)"""
    um = {'id': str(uuid.uuid4()), 'parentId': parent, 'childrenIds': [], 'role': 'user', 'content': text,
          'timestamp': int(time.time()), 'models': [CARD]}
    aid = str(uuid.uuid4())
    body = {'model': CARD, 'chat_id': cid, 'id': aid, 'parent_id': parent, 'user_message': um,
            'messages': [{'role': 'user', 'content': text}], 'stream': True}
    rq = urllib.request.Request(A.base + '/api/chat/completions', method='POST', data=json.dumps(body).encode(),
                                headers={'Content-Type': 'application/json', 'Authorization': f'Bearer {A.token}'})
    with urllib.request.urlopen(rq, timeout=180) as r:
        for _ in r:
            pass
    end = time.time() + 10
    while time.time() < end and not stamp(cid, aid).get('request_sha'):
        time.sleep(0.1)
    return aid, um['id']


def meanwhile(cid: str, parent, text: str) -> tuple:
    """her turn sent while a replay runs (in its own thread) → (the thread, what it saw: reply · ended)"""
    out: dict = {}

    def go():
        try:
            out['reply'], _ = streamed(cid, parent, text)
        except Exception as e:  # said in the checks below
            out['error'] = repr(e)
        out['ended'] = time.time()

    th = threading.Thread(target=go, daemon=True)
    th.start()
    return th, out


def watch_gate(stop: threading.Event, seen: list) -> threading.Thread:
    def go():
        while not stop.is_set():
            try:
                seen.append((time.time(), gate_get()))
            except Exception:
                pass
            time.sleep(0.05)

    th = threading.Thread(target=go, daemon=True)
    th.start()
    return th


knobs(adapters={'stub-lora': CARD})
gate_set(False)
cid = chat_for(A, CARD, 'replay · fair comparisons')

# ── each text's numbers: its length, how much of the reply before it repeats ──
t1 = turn_full(A, CARD, cid, None, '[[single]] a first little story')
t2 = turn_full(A, CARD, cid, t1['reply'], '[[single]] the same story once more')
sha1, sha2 = stamp(cid, t1['reply']).get('request_sha') or 'x', stamp(cid, t2['reply']).get('request_sha') or 'x'
v1, v2 = view(sha1), view(sha2)
m1, m2 = (v1.get('original') or {}).get('metrics') or {}, (v2.get('original') or {}).get('metrics') or {}
S.eq('numbers · the first reply: no reply before it to repeat', (v1.get('previous'), m1.get('overlap_prev')), (False, None))
S.eq('numbers · the same story again repeats all of the reply before', (v2.get('previous'), m2.get('overlap_prev')), (True, 1.0))
S.true('numbers · its length in words and characters, its template score named',
       m2.get('words', 0) > 40 and m2.get('chars', 0) > m2.get('words', 0) and 'template' in m2, m2)

# ── a run: her bodies × seeds, the same seeds for every body, the reply's own first ──
s_id, s_user = streamed(cid, t2['reply'], '[[seeded]] [[pace=20]] seeded words to compare')
st3 = stamp(cid, s_id)
sha3, own = st3.get('request_sha') or 'x', st3.get('seed')
mark = A.model_mark()
r = run(sha3, CARD, 'stub-lora', seeds=3)
q = queued(r)
S.eq('seeds · 3 seeds × 2 bodies queued, seed by seed', (r.status, [x.get('served') for x in q]),
     (200, [CARD, 'stub-lora'] * 3))
seeds = [x.get('seed') for x in q]
S.eq("seeds · the same seeds for each body, the reply's own first",
     (seeds[0::2] == seeds[1::2], seeds[0] == own, len(set(seeds[0::2]))), (True, True, 3))
st, jobs, v3 = settle_run(sha3, rid(r))
rep = asks(mark, True)
kept_body = next((x['body'] for x in A.model_log(0) if x.get('raw_sha256') == sha3), {})
S.eq('seeds · each replay the request whole, only its model and seed changed',
     [({k: v for k, v in x['body'].items() if k not in ('model', 'seed')} ==
       {k: v for k, v in kept_body.items() if k not in ('model', 'seed')}, x['body'].get('model'), x['body'].get('seed'))
      for x in rep], [(True, n, s) for n, s in zip([CARD, 'stub-lora'] * 3, seeds)])
S.eq("seeds · only the reply's own body at its own seed is its exact bytes again, and it matched",
     [(j.get('exact'), (j.get('verdict') or {}).get('same')) for j in jobs],
     [(True, True)] + [(False, None)] * 5)
S.eq('seeds · the exact one went byte for byte', rep[0].get('raw_sha256') if rep else None, sha3)
mine = [j.get('content') for j in jobs if j.get('served') == CARD]
S.eq('seeds · each seed its own words, the first one the reply again',
     (len(set(mine)), mine[0] == (v3.get('original') or {}).get('content')), (3, True))
S.eq('seeds · the run says its bodies, seeds, temperature',
     ((st or {}).get('served'), (st or {}).get('seeds'), (st or {}).get('temperature')), ([CARD, 'stub-lora'], seeds[0::2], 'hers'))
S.true('seeds · every finished text carries its numbers',
       all(isinstance((j.get('metrics') or {}).get('words'), int) and (j.get('metrics') or {}).get('overlap_prev') == 0.0
           for j in jobs), [j.get('metrics') for j in jobs])

# ── temperature 0: each seed a repeat ──
mark = A.model_mark()
r0 = run(sha3, CARD, seeds=3, temperature=0)
st0, jobs0, _ = settle_run(sha3, rid(r0))
rep0 = asks(mark, True)
S.eq('temperature 0 · sent at 0, each at its own seed',
     [(x['body'].get('temperature'), x['body'].get('seed') == q0.get('seed')) for x, q0 in zip(rep0, queued(r0))],
     [(0, True)] * 3)
S.eq('temperature 0 · every seed wrote the same words, none counted as the reply again',
     (len({j.get('content') for j in jobs0}), [j.get('exact') for j in jobs0], [j.get('verdict') for j in jobs0]),
     (1, [False] * 3, [None] * 3))
S.eq('temperature 0 · the run says so', (st0 or {}).get('temperature'), 0)

# ── the gate around a run: closed (named a62c, with a limit), opened after ──
gate_seen: list = []
stop = threading.Event()
w = watch_gate(stop, gate_seen)
r = run(sha3, CARD, seeds=2)
stg, jobsg, _ = settle_run(sha3, rid(r))
time.sleep(0.2)
stop.set()
w.join(2)
closed_rows = [g for _, g in gate_seen if g.get('closed')]
gs = (stg or {}).get('gate') or {}
S.true('gate · closed while it ran, by a62c, its limit the one the run asked',
       bool(closed_rows) and {g.get('by') for g in closed_rows} == {'a62c'}
       and {g.get('max_s') for g in closed_rows} == {gs.get('max_s')}, (closed_rows[:1], gs))
S.eq('gate · opened after', (gate_seen[-1][1].get('closed') if gate_seen else None, gs.get('state'),
                             gs.get('opened_at') is not None, 'reopened_at' in gs), (False, 'closed', True, False))
S.eq('gate · each replay held alone', [(j.get('gate'), j.get('alone')) for j in jobsg], [('closed', True)] * 2)

# ── held: it goes once the work begun before the close has drained ──
knobs(adapters={'stub-lora': CARD}, running=1)
mark = A.model_mark()
r = run(sha3, CARD)
jid = queued(r)[0].get('id') if queued(r) else ''
time.sleep(2.0)
jw = job(sha3, jid)
S.eq('held · while vLLM still works on what came before, it waits, and says why', (jw.get('state'), jw.get('why')),
     ('waiting', 'the gate is closed: the work begun before it is finishing'))
S.eq('held · …the gate already closed, nothing sent', (gate_get().get('closed'), len(asks(mark, True))), (True, 0))
knobs(adapters={'stub-lora': CARD})
sth, jobsh, _ = settle_run(sha3, rid(r))
S.eq('held · once drained, it went, alone', [(j.get('state'), j.get('alone'), (j.get('verdict') or {}).get('same'))
                                             for j in jobsh], [('done', True, True)])

# ── her own turn meanwhile: held at the gate, it comes after (never refused) ──
slow_id, _ = streamed(cid, s_id, '[[seeded]] [[pace=150]] slow seeded words')
sha4 = stamp(cid, slow_id).get('request_sha') or 'x'
knobs(adapters={'stub-lora': CARD}, crowd=True)  # a crowded batch parts a seeded reply's words from then on
before = match()
held_seen: list = []
stop = threading.Event()
w = watch_gate(stop, held_seen)
mark = A.model_mark()
r = run(sha4, CARD)
jid = queued(r)[0].get('id') if queued(r) else ''
first_words(sha4, jid)
th, hers = meanwhile(cid, slow_id, '[[single]] [[pace=40]] her turn while it replays')
stc, jobsc, _ = settle_run(sha4, rid(r))
th.join(60)
stop.set()
w.join(2)
jc = jobsc[0] if jobsc else {}
S.eq('her turn · the replay ran held alone and matched, word for word',
     (jc.get('gate'), jc.get('alone'), (jc.get('verdict') or {}).get('same')), ('closed', True, True))
S.true('her turn · it waited at the gate while the replay ran', any((g.get('held') or 0) >= 1 for _, g in held_seen),
       held_seen[-3:])
hers_ask = [x for x in asks(mark, False) if '[[single]]' in json.dumps(x.get('body') or {})]
S.true('her turn · it reached the model only after the gate opened, and she got her reply',
       bool(hers_ask) and hers_ask[0].get('at', 0) >= ((stc or {}).get('gate') or {}).get('opened_at', 1e18) - 0.05
       and 'error' not in hers and (history(cid).get('messages') or {}).get(hers.get('reply'), {}).get('content'),
       (hers_ask[:1] and hers_ask[0].get('at'), (stc or {}).get('gate'), hers))

# ── the gate left open: her day runs beside it, the words part ──
mark = A.model_mark()
r = run(sha4, CARD, gate='open')
jid = queued(r)[0].get('id') if queued(r) else ''
first_words(sha4, jid)
th, hers2 = meanwhile(cid, slow_id, '[[single]] [[pace=40]] her turn beside it')
sto, jobso, v4 = settle_run(sha4, rid(r))
th.join(60)
jo = jobso[0] if jobso else {}
vo = jo.get('verdict') or {}
S.eq('open · the gate never closed for it', (((sto or {}).get('gate') or {}).get('state'), jo.get('gate')), ('open', 'open'))
S.eq('open · her turn ran beside it: not alone, and the words parted (said, never hidden)',
     (jo.get('alone'), vo.get('same'), 'crowded' in (jo.get('content') or '')), (False, False, True))
S.true('open · how far it went before parting', isinstance(vo.get('same_words'), int) and vo['same_words'] >= 1, vo)
after = match()
delta = {k: {x: (after.get(k) or {}).get(x, 0) - (before.get(k) or {}).get(x, 0) for x in ('same', 'of')}
         for k in ('closed', 'open', 'reopened')}
S.eq('match rate · the same bytes again: the gate closed 1 of 1, open 0 of 1', delta,
     {'closed': {'same': 1, 'of': 1}, 'open': {'same': 0, 'of': 1}, 'reopened': {'same': 0, 'of': 0}})
S.eq("match rate · this reply's own", v4.get('match'), delta)
knobs(adapters={'stub-lora': CARD})

# ── the gate opens on its own mid-run (its limit): said, never hidden ──
knobs(adapters={'stub-lora': CARD}, gate_cap_s=1.2)
before = match()
r = run(sha4, CARD, seeds=2)
str_, jobsr, _ = settle_run(sha4, rid(r))
gr = (str_ or {}).get('gate') or {}
S.eq('limit · the gate gave the run 1.2 s, opened on its own, and the run says so',
     (gr.get('state'), gr.get('max_s'), gr.get('reopened_why'), isinstance(gr.get('after_s'), (int, float))
      and gr['after_s'] >= 1.1), ('closed', 1.2, 'limit', True))
S.eq('limit · the replays it no longer held say so too', [j.get('gate') for j in jobsr], ['reopened', 'reopened'])
after = match()
S.eq('limit · its exact replay counts as reopened, never as closed',
     {k: (after.get(k) or {}).get('of', 0) - (before.get(k) or {}).get('of', 0) for k in ('closed', 'open', 'reopened')},
     {'closed': 0, 'open': 0, 'reopened': 1})
knobs(adapters={'stub-lora': CARD})

# ── someone else's close: kept as theirs ──
gate_set(True, by='bench')
r = run(sha3, CARD)
stb, jobsb, _ = settle_run(sha3, rid(r))
gb = (stb or {}).get('gate') or {}
now = gate_get()
S.eq("theirs · the run went inside their close and left it closed",
     (gb.get('state'), gb.get('by'), [j.get('state') for j in jobsb], now.get('closed'), now.get('by')),
     ('held', 'bench', ['done'], True, 'bench'))
gate_set(False)

# ── no gate door here: each waits for quiet, said ──
knobs(adapters={'stub-lora': CARD}, gate='absent')
r = run(sha3, CARD)
stn, jobsn, _ = settle_run(sha3, rid(r))
gn = (stn or {}).get('gate') or {}
S.eq('no gate · said, and each waited for quiet instead',
     (gn.get('state'), 'quiet' in (gn.get('why') or ''), [(j.get('state'), j.get('gate')) for j in jobsn]),
     ('none', True, [('done', 'none')]))
knobs(adapters={'stub-lora': CARD})

# ── bring a replay into the chat: a sibling of the reply, the path where she is ──
pick = next((j for j in jobs if j.get('served') == CARD and not j.get('exact')), {})
lora = next((j for j in jobs if j.get('served') == 'stub-lora'), {})
c0 = chat(cid)
h0 = (c0.get('chat') or {}).get('history') or {}
b = A.post(f'/api/v1/petal/replay/{sha3}/bring', {'run_id': pick.get('id'), 'message_id': s_id})
new = (b.json or {}).get('message_id')
c1 = chat(cid)
h1 = (c1.get('chat') or {}).get('history') or {}
msgs = h1.get('messages') or {}
nm = msgs.get(new) or {}
S.eq('bring · answered with the new reply', (b.status, isinstance(new, str), (b.json or {}).get('of')), (200, True, s_id))
S.eq('bring · a sibling of the reply it replayed, the reply kept and first',
     ((msgs.get(s_user) or {}).get('childrenIds'), nm.get('parentId'), s_id in msgs), ([s_id, new], s_user, True))
S.eq('bring · its words the replay\'s, its model the reply\'s', (nm.get('role'), nm.get('content'), nm.get('model'),
                                                              nm.get('done')),
     ('assistant', pick.get('content'), CARD, True))
S.eq('bring · stamped where the ledger reads it', nm.get('petal_brought'),
     {'from': 'replay', 'model': CARD, 'seed': pick.get('seed'), 'of': s_id})
S.eq('bring · her path where she is, the chat in its place', (h1.get('currentId'), c1.get('updated_at')),
     (h0.get('currentId'), c0.get('updated_at')))
S.eq('bring · nothing else changed', {k: v for k, v in msgs.items() if k not in (new, s_user)},
     {k: v for k, v in (h0.get('messages') or {}).items() if k != s_user})
S.eq('bring · the panel knows it', (job(sha3, pick.get('id')).get('brought') or {}).get('message_id'), new)
again = A.post(f'/api/v1/petal/replay/{sha3}/bring', {'run_id': pick.get('id'), 'message_id': s_id})
S.eq('bring · once: again, the same reply', ((again.json or {}).get('message_id'), (again.json or {}).get('already'),
                                             (history(cid).get('messages') or {}).get(s_user, {}).get('childrenIds')),
     (new, True, [s_id, new]))
bl = A.post(f'/api/v1/petal/replay/{sha3}/bring', {'run_id': lora.get('id'), 'message_id': s_id})
lm = (history(cid).get('messages') or {}).get((bl.json or {}).get('message_id')) or {}
S.eq("bring · another body's replay wears its own model", (bl.status, lm.get('model'), (lm.get('petal_brought') or {}).get('model')),
     (200, 'stub-lora', 'stub-lora'))
stale = copy.deepcopy(chat(cid).get('chat') or {})
for m in (stale.get('history') or {}).get('messages', {}).values():
    m.pop('petal_brought', None)
S.eq("bring · a page's save answered", A.post(f'/api/v1/chats/{cid}', {'chat': stale}).status, 200)
S.eq("bring · …and the stamp stays as the rig wrote it", (history(cid).get('messages') or {}).get(new, {}).get('petal_brought'),
     {'from': 'replay', 'model': CARD, 'seed': pick.get('seed'), 'of': s_id})

# ── doors ──
knobs(adapters={'stub-lora': CARD}, running=1)
r = run(sha3, CARD, gate='open')
waiting = queued(r)[0].get('id') if queued(r) else ''
S.eq('doors · a replay still on its way is not brought', A.post(f'/api/v1/petal/replay/{sha3}/bring',
                                                                {'run_id': waiting, 'message_id': s_id}).status, 409)
A.post(f'/api/v1/petal/replay/{sha3}/stop', {})
knobs(adapters={'stub-lora': CARD})
settle_run(sha3, rid(r))
S.eq('doors · nor a stopped one', A.post(f'/api/v1/petal/replay/{sha3}/bring', {'run_id': waiting, 'message_id': s_id}).status, 409)
S.eq('doors · an unknown replay', A.post(f'/api/v1/petal/replay/{sha3}/bring', {'run_id': 'nope', 'message_id': s_id}).status, 404)
S.eq('doors · seeds 1 to 5, temperature hers or 0, the gate closed or open',
     [run(sha3, CARD, seeds=x).status for x in (0, 6, 'two', True)] + [run(sha3, CARD, temperature=x).status for x in (0.7, 'cold')]
     + [run(sha3, CARD, gate=x).status for x in ('ajar', None)], [400] * 8)
other = A.second_user()
S.eq('doors · admin only', [A.post(f'/api/v1/petal/replay/{sha3}/bring', {'run_id': pick.get('id')}, token=other).status
                            in (401, 403),
                            A.post(f'/api/v1/petal/replay/{sha3}/run', {'served': [CARD], 'seeds': 2}, token=other).status
                            in (401, 403)], [True, True])

_leave()
sys.exit(S.done())

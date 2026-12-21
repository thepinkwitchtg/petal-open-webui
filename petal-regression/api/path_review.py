"""🧪 api · A61c · her review of moved paths: a goto slip put back on its newest leaf (dry first, nothing written) and
undone (refused once her path moved since), messages never touched · a sibling pick kept → one pair at the ledger
(its name from the ledger's own row when its file is here, else the formula; a stand-in door with its admin key, never
an Origin) · a non-sibling pick → kept, no pair · a pair the ledger doesn't know: kept, refused · the ledger away:
waits, goes at her next look · chats on their own path, and paths a mark holds, untouched · admin only"""

import hashlib
import json
import sys
import time
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from api import Api  # noqa: E402
from check import Suite  # noqa: E402

S = Suite('api · path review')
A = Api()
APP = Path(A.state['app'])
HOME = APP / 'petal-open-webui'


def chat(tag: str, spec: list, current: str, extra: dict | None = None) -> tuple[str, dict]:
    """spec: [(key, parent key, seconds after the start)] (u… hers, a… Petal's) → (chat id, {key: id})"""
    ids = {k: str(uuid.uuid4()) for k, _, _ in spec}
    base = int(time.time()) - 900
    hist = {}
    for key, parent, dt in spec:
        mid = ids[key]
        user = key.startswith('u')
        hist[mid] = {'id': mid, 'parentId': ids[parent] if parent else None, 'childrenIds': [],
                     'role': 'user' if user else 'assistant', 'content': f'{key} · {tag} · a rose line',
                     'timestamp': base + dt, **({'models': ['stub']} if user else {'model': 'stub', 'done': True}),
                     **((extra or {}).get(key) or {})}
        if parent:
            hist[ids[parent]]['childrenIds'].append(mid)
    path, cur = [], ids[current]
    while cur:
        path.append(cur)
        cur = hist[cur]['parentId']
    body = {'title': f'paths · {tag}', 'models': ['stub'], 'history': {'messages': hist, 'currentId': ids[current]},
            'messages': [hist[i] for i in reversed(path)]}
    r = A.post('/api/v1/chats/new', {'chat': body})
    assert r.status == 200, r
    return r.json['id'], ids


def current(cid: str) -> str:
    return ((A.get(f'/api/v1/chats/{cid}').json or {}).get('chat') or {}).get('history', {}).get('currentId')


def messages(cid: str) -> dict:
    return ((A.get(f'/api/v1/chats/{cid}').json or {}).get('chat') or {}).get('history', {}).get('messages', {})


def cards() -> dict:
    return {c['chat_id']: c for c in (A.get('/api/v1/petal/diary/paths/review').json or {}).get('cards') or []}


def reviews(since: int) -> list:
    return [x for x in A.stand_log('ledger', since) if x.get('path') == '/pairs/review']


REGENS = [('u1', None, 0), ('a1', 'u1', 10), ('a1b', 'u1', 20), ('u2', 'a1', 30), ('a2', 'u2', 40), ('u3', 'a2', 50),
          ('a3', 'u3', 60), ('a3b', 'u3', 70), ('u4', 'a3', 80), ('a4', 'u4', 90)]

for p in (HOME / 'path-restores.jsonl', HOME / 'path-review.json'):  # a clean slate (a rerun starts as the first did)
    p.unlink(missing_ok=True)
A.stand_knobs('ledger')

# ── a goto slip: the path jumped to the newest regen, she never wrote there ──
slip, sid = chat('a goto slip', REGENS, 'a3b')
kept_path, kid = chat('her own path', REGENS, 'a4')
held, hid = chat('a path a mark holds', REGENS, 'a3b')
S.eq('paths · a mark on the held one', A.post('/api/v1/petal/markers', {'kind': 'climax', 'via': 'owui', 'chat_id': held,
                                                                        'message_id': hid['a2']}).status, 200)
cs = cards()
c = cs.get(slip) or {}
S.eq('review · the slip is a card: now beside the newest leaf, not siblings', (
    (c.get('now') or {}).get('id'), (c.get('newest') or {}).get('id'), c.get('siblings'), c.get('title')),
     (sid['a3b'], sid['a4'], False, 'paths · a goto slip'))
S.true('review · …with short previews and their times', 'a3b · a goto slip' in (c.get('now') or {}).get('preview', '')
       and isinstance((c.get('newest') or {}).get('at'), int), c)
S.eq('review · her own path and a path a mark holds are no cards', (kept_path in cs, held in cs), (False, False))

before = json.dumps(messages(slip), sort_keys=True)
dry = A.post('/api/v1/petal/diary/paths/restore', {'chat_ids': [slip]}).json or {}
r0 = (dry.get('results') or [{}])[0]
S.eq('restore · dry by default: what it would do, nothing written', (dry.get('dry_run'), r0.get('ok'), r0.get('from', {}).get('id'),
                                                                     r0.get('to', {}).get('id'), current(slip),
                                                                     (HOME / 'path-restores.jsonl').exists()),
     (True, True, sid['a3b'], sid['a4'], sid['a3b'], False))
real = A.post('/api/v1/petal/diary/paths/restore', {'chat_ids': [slip, kept_path, held], 'dry_run': False}).json or {}
res = {x['chat_id']: x for x in real.get('results') or []}
S.eq('restore · put back on its newest leaf', (res.get(slip, {}).get('ok'), current(slip)), (True, sid['a4']))
S.eq('restore · her own path and a held one refused, untouched', (
    res.get(kept_path, {}).get('ok'), current(kept_path), res.get(held, {}).get('ok'), current(held),
    res.get(held, {}).get('why')), (False, kid['a4'], False, hid['a3b'], 'a mark holds this path: hers to keep'))
S.eq('restore · no message edited or deleted', json.dumps(messages(slip), sort_keys=True), before)
log = [json.loads(x) for x in (HOME / 'path-restores.jsonl').read_text().splitlines()]
S.eq('restore · one line: chat, from, to, when', ([{k: x[k] for k in ('chat_id', 'from_id', 'to_id')} for x in log],
                                                 all(isinstance(x.get('at'), int) for x in log)),
     ([{'chat_id': slip, 'from_id': sid['a3b'], 'to_id': sid['a4']}], True))
S.eq('restore · its file is hers alone', oct((HOME / 'path-restores.jsonl').stat().st_mode & 0o777), '0o600')
rv = A.get('/api/v1/petal/diary/paths/review').json or {}
S.eq('review · it leaves the cards, and waits in her recent put-backs', (slip in {c['chat_id'] for c in rv.get('cards') or []},
                                                                        [x['chat_id'] for x in rv.get('recent') or []][:1]),
     (False, [slip]))
u = A.post('/api/v1/petal/diary/paths/undo', {'chat_id': slip})
S.eq('undo · back where it was', (u.status, current(slip)), (200, sid['a3b']))
S.eq('undo · …once (nothing left to undo)', A.post('/api/v1/petal/diary/paths/undo', {'chat_id': slip}).status, 404)
A.post('/api/v1/petal/diary/paths/restore', {'chat_ids': [slip], 'dry_run': False})
A.post(f'/api/v1/chats/{slip}', {'chat': {'history': {'messages': {}, 'currentId': sid['a1b']}}})  # she moves on, her arrows
S.eq('undo · refused once her path moved since: her later choice stands',
     (A.post('/api/v1/petal/diary/paths/undo', {'chat_id': slip}).status, current(slip)), (409, sid['a1b']))

# ── a sibling pick she keeps: one pair at the ledger ──
PICK = [('u1', None, 0), ('a1', 'u1', 10), ('a1b', 'u1', 20)]
thumbs = {'a1': {'annotation': {'rating': -1}}, 'a1b': {'annotation': {'rating': 1}}}
sib, bid = chat('a sibling pick', PICK, 'a1', thumbs)
cs = cards()
S.eq('review · two regens of one message of hers: siblings', (cs.get(sib, {}).get('siblings'),
                                                               cs.get(sib, {}).get('now', {}).get('id'),
                                                               cs.get(sib, {}).get('newest', {}).get('id')),
     (True, bid['a1'], bid['a1b']))
mark = A.stand_mark('ledger')
k = A.post('/api/v1/petal/diary/paths/keep', {'chat_id': sib})
sent = reviews(mark)
want = hashlib.sha256(json.dumps({'chosen': [{'role': 'assistant', 'content': 'a1 · a sibling pick · a rose line'}],
                                  'rejected': [{'role': 'assistant', 'content': 'a1b · a sibling pick · a rose line'}]},
                                 sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode()).hexdigest()[:12]
S.eq('keep · one pair at the ledger, as it reads one', (k.status, len(sent), (k.json or {}).get('pair', {}).get('state')),
     (200, 1, 'sent'))
body = sent[0]['body'] if sent else {}
S.eq('keep · …chosen = the reply she kept, rejected = the newer sibling', (
    body.get('pair_sha12'), body.get('verdict'), body.get('reviewer'), body.get('from'), body.get('ids')),
     (want, 'pick', 'lily', 'path-review', {'chat_id': sib, 'chosen_message_id': bid['a1'], 'rejected_message_id': bid['a1b'],
                                           'parent_message_id': bid['u1']}))
S.eq('keep · …with its admin key, never an Origin', (sent[0]['auth_ok'], sent[0]['origin']) if sent else None, (True, None))
S.eq('keep · the path stays, the card stops showing', (current(sib), sib in cards()), (bid['a1'], False))

# ── the ledger's own name for a pair, when its file is here ──
sib2, b2 = chat('a sibling pick, named by the ledger', PICK, 'a1', thumbs)
pairs = APP / 'petal-ledger' / 'pairs.jsonl'
pairs.parent.mkdir(parents=True, exist_ok=True)
pairs.write_text(json.dumps({'chosen': [{'role': 'assistant', 'content': 'x'}], 'rejected': [], 'meta': {
    'chat_id': sib2, 'chosen_id': b2['a1'], 'rejected_id': b2['a1b'], 'pair_sha12': 'abcdef012345', 'source': 'continued'}}) + '\n')
mark = A.stand_mark('ledger')
A.post('/api/v1/petal/diary/paths/keep', {'chat_id': sib2})
S.eq('keep · the ledger\'s own pair_sha12 is used when its row is here', [x['body']['pair_sha12'] for x in reviews(mark)],
     ['abcdef012345'])
pairs.unlink()

# ── a pair the ledger doesn't know · the ledger away ──
sib3, b3 = chat('a pick the ledger never met', PICK, 'a1', thumbs)
A.stand_knobs('ledger', known=['000000000000'])
k3 = A.post('/api/v1/petal/diary/paths/keep', {'chat_id': sib3}).json or {}
S.eq('keep · a pair the ledger doesn\'t know: kept, refused, said', ((k3.get('pair') or {}).get('state'),
                                                                     'no continued pair' in str((k3.get('pair') or {}).get('why')),
                                                                     sib3 in cards()), ('refused', True, False))
sib4, b4 = chat('a pick while the ledger sleeps', PICK, 'a1', thumbs)
A.stand_knobs('ledger', mode='away')
k4 = A.post('/api/v1/petal/diary/paths/keep', {'chat_id': sib4}).json or {}
S.eq('keep · the ledger away: kept, the pick waits', (k4.get('ok'), (k4.get('pair') or {}).get('state')), (True, 'waiting'))
A.stand_knobs('ledger')
mark = A.stand_mark('ledger')
A.get('/api/v1/petal/diary/paths/review')
for _ in range(60):
    if reviews(mark):
        break
    time.sleep(0.1)
S.eq('keep · …and goes at her next look', [x['body']['ids']['chat_id'] for x in reviews(mark)], [sib4])
doc = json.loads((HOME / 'path-review.json').read_text())
S.eq('keep · …said sent in her review file (ids and numbers only)', (doc['kept'][sib4]['pair']['state'],
                                                                     oct((HOME / 'path-review.json').stat().st_mode & 0o777)),
     ('sent', '0o600'))

# ── a non-sibling pick: kept, no pair ──
slip2, s2 = chat('a goto slip kept as it is', REGENS, 'a3b')
mark = A.stand_mark('ledger')
k5 = A.post('/api/v1/petal/diary/paths/keep', {'chat_id': slip2})
S.eq('keep · not siblings: kept, no pair', (k5.status, (k5.json or {}).get('pair'), reviews(mark), current(slip2),
                                           slip2 in cards()), (200, None, [], s2['a3b'], False))
S.eq('keep · a chat that is no card refuses', A.post('/api/v1/petal/diary/paths/keep', {'chat_id': kept_path}).status, 409)

S.eq('review · admin only', [A.post(p, b, token=A.second_user()).status in (401, 403) for p, b in (
    ('/api/v1/petal/diary/paths/restore', {'chat_ids': [slip]}), ('/api/v1/petal/diary/paths/undo', {'chat_id': slip}),
    ('/api/v1/petal/diary/paths/keep', {'chat_id': slip}))] + [
    A.get('/api/v1/petal/diary/paths/review', token=A.second_user()).status in (401, 403)], [True] * 4)
sys.exit(S.done())

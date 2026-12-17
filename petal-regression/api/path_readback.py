"""🧪 api · item 3 (dec 16) · the path review reads the ledger's answers back: a pick the ledger refused and took at its
one replay says held (by her hand, once refused) · one refused again at the replay stays refused, the replay's word
beside it · a pick that waited while the ledger already held it is never sent again · a pick it heard says held at her
next look (the stand-in keeps its own record, as the ledger does) · a later no takes it back · a keep of a pick it
holds already sends nothing · her file written only when something changed, the ledger's record never written · her
picks listed with their state, titles and names only (no words) · its record unreadable: picks as they were"""

import hashlib
import json
import sys
import time
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from api import Api  # noqa: E402
from check import Suite  # noqa: E402

S = Suite('api · path readback')
A = Api()
APP = Path(A.state['app'])
HOME = APP / 'petal-open-webui'
DOC = HOME / 'path-review.json'
REC = APP / 'petal-ledger' / 'soft-hints'
REVIEWS, REPLAYED = REC / 'reviews.jsonl', REC / 'replayed.json'
PICK = [('u1', None, 0), ('a1', 'u1', 10), ('a1b', 'u1', 20)]
THUMBS = {'a1': {'annotation': {'rating': -1}}, 'a1b': {'annotation': {'rating': 1}}}


def chat(tag: str) -> tuple[str, dict]:
    ids = {k: str(uuid.uuid4()) for k, _, _ in PICK}
    base = int(time.time()) - 900
    hist = {}
    for key, parent, dt in PICK:
        mid = ids[key]
        user = key.startswith('u')
        hist[mid] = {'id': mid, 'parentId': ids[parent] if parent else None, 'childrenIds': [],
                     'role': 'user' if user else 'assistant', 'content': f'{key} · {tag} · a rose line',
                     'timestamp': base + dt, **({'models': ['stub']} if user else {'model': 'stub', 'done': True}),
                     **(THUMBS.get(key) or {})}
        if parent:
            hist[ids[parent]]['childrenIds'].append(mid)
    r = A.post('/api/v1/chats/new', {'chat': {'title': f'readback · {tag}', 'models': ['stub'],
                                              'history': {'messages': hist, 'currentId': ids['a1']},
                                              'messages': [hist[ids['u1']], hist[ids['a1']]]}})
    assert r.status == 200, r
    return r.json['id'], ids


def look() -> dict:
    return A.get('/api/v1/petal/diary/paths/review').json or {}


def pick_of(rv: dict, cid: str) -> dict:
    return next((p for p in rv.get('picks') or [] if p['chat_id'] == cid), {})


def kept(cid: str) -> dict:
    return (json.loads(DOC.read_text())['kept'].get(cid) or {}).get('pair') or {}


def posts(since: int) -> list:
    return [x for x in A.stand_log('ledger', since) if x.get('path') == '/pairs/review']


def settle_time() -> None:
    time.sleep(1.0)  # the look's own re-send runs after it answers: give it time to do (or not do) its work


def replay_key(body: dict) -> str:  # the ledger's own formula (L-SIBLINGS)
    return hashlib.sha256(json.dumps(body, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()[:16]


def ledger_writes(rows=(), replayed=None) -> None:
    """what the ledger itself would add to its record (its replay at boot, her no elsewhere)"""
    REC.mkdir(parents=True, exist_ok=True)
    with open(REVIEWS, 'a', encoding='utf-8') as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')
    if replayed:
        try:
            d = json.loads(REPLAYED.read_text())
        except (OSError, ValueError):
            d = {'v': 1, 'done': {}}
        d['done'].update(replayed)
        d['at'] = '2026-12-16T05:00:00+00:00'
        REPLAYED.write_text(json.dumps(d))


def hand_row(body: dict, name: str, verdict: str = 'pick', **over) -> dict:
    return {'pair_sha12': name, 'asked_sha12': body['pair_sha12'], 'verdict': verdict, 'hand': True,
            'ids': {k: body['ids'][k] for k in sorted(body['ids'])}, 'reviewer': 'lily', 'from': 'path-review',
            'at': body['at'], 'received_at': '2026-12-16T05:00:00+00:00', **over}


for p in (DOC, HOME / 'path-restores.jsonl', REVIEWS, REPLAYED):  # a clean slate
    p.unlink(missing_ok=True)
A.stand_knobs('ledger')

# ── refused, then taken at the ledger's one replay ──
once, oid = chat('refused, then taken')
A.stand_knobs('ledger', refuse='no continued pair has this pair_sha12')
k = A.post('/api/v1/petal/diary/paths/keep', {'chat_id': once}).json or {}
S.eq('refused · kept, the ledger\'s own why said', ((k.get('pair') or {}).get('state'), (k.get('pair') or {}).get('why')),
     ('refused', 'no continued pair has this pair_sha12'))
A.stand_knobs('ledger')
body = kept(once)['body']
ledger_writes([hand_row(body, '1a2b3c4d5e6f')], {replay_key(body): {'ok': True, 'pair_sha12': '1a2b3c4d5e6f',
                                                                   'at': '2026-12-16T05:00:00+00:00'}})
ledger_before = REVIEWS.read_bytes()
mark = A.stand_mark('ledger')
rv = look()
settle_time()
p = pick_of(rv, once)
S.eq('refused · her next look reads it back: held, by her hand, once refused', (
    p.get('state'), (p.get('ledger') or {}).get('how'), p.get('pair_sha12'), p.get('was'), p.get('title')),
     ('held', 'hand', '1a2b3c4d5e6f', 'refused', 'readback · refused, then taken'))
S.eq('refused · …her file says held now, the refusal kept in was, the body as it was sent', (
    kept(once)['state'], kept(once)['was'], kept(once)['body'] == body, oct(DOC.stat().st_mode & 0o777)),
     ('held', {'state': 'refused', 'why': 'no continued pair has this pair_sha12'}, True, '0o600'))
S.eq('refused · nothing sent for it again', posts(mark), [])

# ── refused again at the replay ──
twice, tid = chat('refused at the replay too')
A.stand_knobs('ledger', refuse='the two replies don\'t share the parent')
A.post('/api/v1/petal/diary/paths/keep', {'chat_id': twice})
A.stand_knobs('ledger')
tbody = kept(twice)['body']
ledger_writes(replayed={replay_key(tbody): {'ok': False, 'why': 'the parent isn\'t a message of hers',
                                            'at': '2026-12-16T05:00:00+00:00'}})
p = pick_of(look(), twice)
S.eq('again · still refused, the replay\'s word beside it', (p.get('state'), p.get('why'), (p.get('ledger') or {}).get('replay'),
                                                           (p.get('ledger') or {}).get('why')),
     ('refused', 'the two replies don\'t share the parent', 'refused', 'the parent isn\'t a message of hers'))

# ── waiting, while the ledger already held it ──
held_all_along, hid = chat('waiting, held all along')
A.stand_knobs('ledger', mode='away')
k = A.post('/api/v1/petal/diary/paths/keep', {'chat_id': held_all_along}).json or {}
S.eq('waiting · the ledger away: it waits', (k.get('pair') or {}).get('state'), 'waiting')
A.stand_knobs('ledger')
wbody = kept(held_all_along)['body']
ledger_writes([hand_row(wbody, '777777777777')])  # it heard her after all (a slow answer the fork never saw)
mark = A.stand_mark('ledger')
p = pick_of(look(), held_all_along)
settle_time()
S.eq('waiting · read back: held, and never sent again', (p.get('state'), p.get('was'), posts(mark),
                                                         kept(held_all_along)['state']), ('held', 'waiting', [], 'held'))

# ── heard now, held at her next look ──
fresh, fid = chat('heard, then held')
mark = A.stand_mark('ledger')
k = A.post('/api/v1/petal/diary/paths/keep', {'chat_id': fresh}).json or {}
S.eq('heard · sent once, its answer kept (by her hand)', ((k.get('pair') or {}).get('state'), len(posts(mark)),
                                                          (k.get('pair') or {}).get('answer')),
     ('sent', 1, {'pair_sha12': kept(fresh)['body']['pair_sha12'], 'hand': True}))
p = pick_of(look(), fresh)
S.eq('heard · her next look: held, from the stand-in\'s own record', (p.get('state'), (p.get('ledger') or {}).get('how'),
                                                                     p.get('was')), ('held', 'hand', 'sent'))

# ── a later no ──
ledger_writes([{'pair_sha12': p['pair_sha12'], 'verdict': 'no', 'ids': {'chat_id': fresh}, 'reviewer': 'lily',
                'from': 'elsewhere', 'received_at': '2026-12-16T06:00:00+00:00'}])
p = pick_of(look(), fresh)
S.eq('no · a later no takes it back', (p.get('state'), p.get('was')), ('withdrawn', 'sent'))

# ── a keep of a pick the ledger already holds ──
known, kid = chat('a pick it already holds')
ledger_writes([{'pair_sha12': 'abcabcabcabc', 'asked_sha12': '000000000000', 'verdict': 'pick', 'already': 'thumbs',
                'ids': {'chat_id': known, 'chosen_message_id': kid['a1'], 'parent_message_id': kid['u1'],
                        'rejected_message_id': kid['a1b']}, 'reviewer': 'lily', 'from': 'path-review',
                'received_at': '2026-12-16T05:00:00+00:00'}])
mark = A.stand_mark('ledger')
k = A.post('/api/v1/petal/diary/paths/keep', {'chat_id': known}).json or {}
settle_time()
S.eq('keep · a pick it already holds: kept, nothing sent', ((k.get('pair') or {}).get('state'),
                                                            ((k.get('pair') or {}).get('ledger') or {}).get('already'),
                                                            (k.get('pair') or {}).get('pair_sha12'), posts(mark)),
     ('held', 'thumbs', 'abcabcabcabc', []))

# ── her file and the ledger's record ──
st = DOC.stat()
rv = look()
settle_time()
S.eq('file · a look with nothing new writes nothing', DOC.stat().st_mtime_ns, st.st_mtime_ns)
S.true('record · the ledger\'s record only read (it grew by its own lines, never ours)',
       REVIEWS.read_bytes().startswith(ledger_before), len(REVIEWS.read_bytes()))
t = rv.get('picks_totals') or {}
S.eq('picks · totals by state', {k: t.get(k) for k in ('held', 'refused', 'withdrawn', 'waiting', 'sent', 'all')},
     {'held': 3, 'refused': 1, 'withdrawn': 1, 'waiting': 0, 'sent': 0, 'all': 5})
words = json.dumps(rv.get('picks'))
S.true('picks · ids, names, states and titles only (no words of the chats)', 'a rose line' not in words, words[:200])
S.eq('picks · newest kept first', [p['chat_id'] for p in rv.get('picks') or []][:5], [known, fresh, held_all_along, twice, once])

# ── a chat gone · the record unreadable ──
A.delete(f'/api/v1/chats/{once}')
S.eq('gone · a pick in a chat she deleted still shows, untitled', [(p.get('state'), p.get('title')) for p in look().get('picks') or []
                                                                   if p['chat_id'] == once], [('held', None)])
lost, lid = chat('heard, its record not here')
A.stand_knobs('ledger', record=False)
REVIEWS.rename(REVIEWS.with_suffix('.away'))
REPLAYED.rename(REPLAYED.with_suffix('.away'))
try:
    A.post('/api/v1/petal/diary/paths/keep', {'chat_id': lost})
    rv = look()
    S.eq('unread · its record not here: a heard pick stays heard, the page told', (
        pick_of(rv, lost).get('state'), (rv.get('ledger') or {}).get('record'), pick_of(rv, fresh).get('state')),
         ('sent', False, 'withdrawn'))
finally:
    REVIEWS.with_suffix('.away').rename(REVIEWS)
    REPLAYED.with_suffix('.away').rename(REPLAYED)
    A.stand_knobs('ledger')
sys.exit(S.done())

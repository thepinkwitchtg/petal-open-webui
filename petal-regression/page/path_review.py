"""🧪 page · A61c · her review of moved paths in the diary: a card per moved chat (where it sits now beside its newest
branch), put back → undo, keep, my pick (siblings: one pair at the stand-in ledger, the card leaves), skip (the card
folds and stays) · nothing acts before her tap · item 3 (dec 16): her picks listed as the ledger holds them, a pick
once refused and taken at the ledger's one replay saying both, nothing sent for it again · desktop and phone"""

import hashlib
import json
import sys
import time
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from api import Api  # noqa: E402
from check import Suite  # noqa: E402
from page import B, run  # noqa: E402

S = Suite('page · path review')
A = Api()
HOME = Path(A.state['app']) / 'petal-open-webui'
REC = Path(A.state['app']) / 'petal-ledger' / 'soft-hints'  # the ledger's own record (the stand-in keeps one too)


def chat(tag, spec, current, extra=None):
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
    r = A.post('/api/v1/chats/new', {'chat': {'title': f'paths · {tag}', 'models': ['stub'],
                                              'history': {'messages': hist, 'currentId': ids[current]},
                                              'messages': [hist[i] for i in reversed(path)]}})
    assert r.status == 200, r
    return r.json['id'], ids


def current(cid):
    return ((A.get(f'/api/v1/chats/{cid}').json or {}).get('chat') or {}).get('history', {}).get('currentId')


REGENS = [('u1', None, 0), ('a1', 'u1', 10), ('a1b', 'u1', 20), ('u2', 'a1', 30), ('a2', 'u2', 40), ('u3', 'a2', 50),
          ('a3', 'u3', 60), ('a3b', 'u3', 70), ('u4', 'a3', 80), ('a4', 'u4', 90)]
PICK = [('u1', None, 0), ('a1', 'u1', 10), ('a1b', 'u1', 20)]
THUMBS = {'a1': {'annotation': {'rating': -1}}, 'a1b': {'annotation': {'rating': 1}}}


async def tap(p, sel):
    await p.p.evaluate(f"document.querySelector('{sel}')?.scrollIntoView({{block: 'center'}})")
    await (p.p.tap(sel) if p.device == 'phone' else p.p.click(sel))


async def open_review(p):
    await p.p.goto(f'{B}/diary', wait_until='domcontentloaded')
    await p.p.wait_for_selector('[data-petal-diary-view="paths"]', timeout=30000)
    await tap(p, '[data-petal-diary-view="paths"]')
    await p.p.wait_for_selector('[data-path-totals]', timeout=60000)


async def put_back_and_undo(p):
    A.stand_knobs('ledger')
    slip, sid = chat(f'a slip on the {p.device}', REGENS, 'a3b')
    await open_review(p)
    card = f'[data-path-card="{slip}"]'
    await p.p.wait_for_selector(card, timeout=10000)
    text = await p.js(f"document.querySelector('{card}').innerText")
    assert 'a3b · a slip' in text and 'a4 · a slip' in text, text
    assert current(slip) == sid['a3b'], 'acted before her tap'
    await tap(p, f'{card} [data-path-act="restore"]')
    await p.p.wait_for_selector(f'{card}[data-path-state="restored"]', timeout=10000)
    assert current(slip) == sid['a4'], current(slip)
    await tap(p, f'{card} [data-path-act="undo"]')
    await p.until(f"!document.querySelector('{card}[data-path-state=\"restored\"]')", 10, what='undone')
    assert current(slip) == sid['a3b'], current(slip)
    await tap(p, f'{card} [data-path-act="skip"]')
    await p.p.wait_for_selector(f'{card}[data-path-state="skipped"]', timeout=5000)
    assert current(slip) == sid['a3b']
    return 'put back on the newest leaf · undone · skipped stays folded'


async def keep_my_pick(p):
    A.stand_knobs('ledger')
    sib, bid = chat(f'a pick on the {p.device}', PICK, 'a1', THUMBS)
    await open_review(p)
    card = f'[data-path-card="{sib}"]'
    await p.p.wait_for_selector(f'{card} [data-path-siblings]', timeout=10000)
    mark = A.stand_mark('ledger')
    await tap(p, f'{card} [data-path-act="keep"]')
    await p.until(f"!document.querySelector('{card}')", 10, what='the card leaves')
    sent = [x for x in A.stand_log('ledger', mark) if x.get('path') == '/pairs/review']
    assert [(x['body']['ids']['chat_id'], x['body']['ids']['chosen_message_id'], x['origin']) for x in sent] == [
        (sib, bid['a1'], None)], json.dumps(sent)[:300]
    assert current(sib) == bid['a1']
    return 'kept · one pair at the ledger · the path stays'


def the_ledgers_replay(body: dict, name: str) -> None:
    """what the ledger writes when its one replay takes a pick it had refused (L-SIBLINGS, at its boot)"""
    REC.mkdir(parents=True, exist_ok=True)
    with open(REC / 'reviews.jsonl', 'a', encoding='utf-8') as f:
        f.write(json.dumps({'pair_sha12': name, 'asked_sha12': body['pair_sha12'], 'verdict': 'pick', 'hand': True,
                            'ids': {k: body['ids'][k] for k in sorted(body['ids'])}, 'reviewer': 'lily',
                            'from': 'path-review', 'at': body['at'], 'received_at': '2026-12-16T05:00:00+00:00'}) + '\n')
    key = hashlib.sha256(json.dumps(body, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()[:16]
    try:
        doc = json.loads((REC / 'replayed.json').read_text())
    except (OSError, ValueError):
        doc = {'v': 1, 'done': {}}
    doc['done'][key] = {'ok': True, 'pair_sha12': name, 'at': '2026-12-16T05:00:00+00:00'}
    (REC / 'replayed.json').write_text(json.dumps(doc))


async def picks_as_held(p):
    A.stand_knobs('ledger', refuse='no continued pair has this pair_sha12')
    sib, bid = chat(f'a pick once refused on the {p.device}', PICK, 'a1', THUMBS)
    await open_review(p)
    card = f'[data-path-card="{sib}"]'
    await p.p.wait_for_selector(f'{card} [data-path-siblings]', timeout=10000)
    await tap(p, f'{card} [data-path-act="keep"]')
    row = f'[data-path-pick="{sib}"]'
    await p.until(f"document.querySelector('{row}')?.dataset.pathPickState === 'refused'", 10, what='her pick, refused')
    said = await p.js(f"document.querySelector('{row} [data-path-pick-words]').innerText")
    assert 'didn’t take it' in said and 'no continued pair' in said, said
    A.stand_knobs('ledger')
    body = json.loads((HOME / 'path-review.json').read_text())['kept'][sib]['pair']['body']
    the_ledgers_replay(body, '5a5a5a5a5a5a')
    mark = A.stand_mark('ledger')
    await open_review(p)  # her next look
    await p.until(f"document.querySelector('{row}')?.dataset.pathPickState === 'held'", 10, what='her pick, held')
    said = await p.js(f"document.querySelector('{row} [data-path-pick-words]').innerText")
    assert 'the ledger holds it · a pair by your hand' in said and 'once refused' in said, said
    tally = await p.js("document.querySelector('[data-path-picks-tally]').innerText")
    assert tally.startswith('the ledger holds '), tally
    title = await p.js(f"document.querySelector('{row} a')?.innerText")
    assert title == f'paths · a pick once refused on the {p.device}', title
    await p.p.wait_for_timeout(1000)  # her look's own re-send had its time
    sent = [x for x in A.stand_log('ledger', mark) if x.get('path') == '/pairs/review']
    assert not sent, json.dumps(sent)[:300]
    return f'{said.strip()} · nothing sent again · {tally}'


SCENARIOS = [
    ('a goto slip: put back, undone, skipped', put_back_and_undo),
    ('a sibling pick kept: one pair at the ledger', keep_my_pick),
    ('her picks as the ledger holds them: once refused, then taken', picks_as_held),
]

for f in (HOME / 'path-review.json',):
    f.unlink(missing_ok=True)
try:
    run(S, SCENARIOS, fresh_chat=False)
finally:
    A.stand_knobs('ledger')
sys.exit(S.done())

"""🧪 api · A61 · two read-only doors, numbers only: the finder for chats an old diary goto may have moved
(GET /api/v1/petal/diary/paths) and the moon audit (GET /api/v1/petal/fusion/audit) · admin only, never a word of
any message, never a write"""

import sys
import time
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from api import Api  # noqa: E402
from check import Suite  # noqa: E402

S = Suite('api · paths and moons')
A = Api()
SECRET = 'quiet-rose-words'  # in every fabricated message: it must never come back


def chat(tag: str, spec: list, current: str, extra: dict | None = None) -> tuple[str, dict]:
    """spec: [(key, parent key, seconds after the start)] (u… hers, a… Petal's) → (chat id, {key: id})"""
    ids = {k: str(uuid.uuid4()) for k, _, _ in spec}
    base = int(time.time()) - 240
    hist = {}
    for key, parent, dt in spec:
        mid = ids[key]
        user = key.startswith('u')
        hist[mid] = {'id': mid, 'parentId': ids[parent] if parent else None, 'childrenIds': [],
                     'role': 'user' if user else 'assistant', 'content': f'{key} {SECRET} {tag}',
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


def mark(cid: str, mid: str, kind: str = 'climax') -> int:
    return A.post('/api/v1/petal/markers', {'kind': kind, 'via': 'owui', 'chat_id': cid, 'message_id': mid}).status


REGENS = [('u1', None, 0), ('a1', 'u1', 10), ('a1b', 'u1', 20), ('u2', 'a1', 30), ('a2', 'u2', 40), ('u3', 'a2', 50),
          ('a3', 'u3', 60), ('a3b', 'u3', 70), ('u4', 'a3', 80), ('a4', 'u4', 90)]

# ── 🌸 the finder ──
kept_id, kept_ids = chat('her own path', REGENS, 'a4')
moved_id, moved_ids = chat('moved by an old goto', REGENS, 'a3b')  # what the old goto left: the newest regen below
S.eq('paths · marks land', (mark(kept_id, kept_ids['a2']), mark(moved_id, moved_ids['a2']),
                            mark(moved_id, moved_ids['a1b'], 'orbit')), (200, 200, 200))
got = A.get('/api/v1/petal/diary/paths')
S.eq('paths · the door answers', got.status, 200)
rows = {r.get('chat_id'): r for r in (got.json or {}).get('chats') or []}
S.true('paths · every marked chat is read', kept_id in rows and moved_id in rows, list(rows)[:5])
k, m = rows.get(kept_id) or {}, rows.get(moved_id) or {}
S.eq('paths · her own path: nothing looks moved', (k.get('looks_moved'), k.get('latest_words_elsewhere'),
                                                   k.get('newest_below_mark')), (False, False, False))
S.eq('paths · the moved one: her latest words elsewhere, the newest regen below the mark',
     (m.get('looks_moved'), m.get('latest_words_elsewhere'), m.get('newest_below_mark'), m.get('marks')),
     (True, True, True, 2))
S.eq('paths · where she wrote last, as a pointer', m.get('suggest'), f"#{moved_ids['a4'][:8]}")
S.true('paths · moved chats come first', ((got.json or {}).get('chats') or [{}])[0].get('looks_moved') is True,
       (got.json or {}).get('chats', [])[:1])
S.true('paths · the totals count it', ((got.json or {}).get('totals') or {}).get('looks_moved', 0) >= 1, got.json.get('totals'))
S.true('paths · never a word of any message', SECRET not in got.text, got.text[:200])
S.eq('paths · reading writes nothing (her current message stays)',
     (A.get(f'/api/v1/chats/{moved_id}').json or {}).get('chat', {}).get('history', {}).get('currentId'),
     moved_ids['a3b'])
S.eq('paths · admin only', A.get('/api/v1/petal/diary/paths', token=A.second_user()).status in (401, 403), True)
# a search result opened chats the same way and leaves no mark: `all` reads every chat of hers
searched_id, searched_ids = chat('moved from a search', REGENS, 'a3b')
S.true('paths · without `all`, a chat with no mark isn\'t read', searched_id not in
       {r.get('chat_id') for r in (A.get('/api/v1/petal/diary/paths').json or {}).get('chats') or []}, searched_id)
every = A.get('/api/v1/petal/diary/paths?all=true')
srow = next((r for r in (every.json or {}).get('chats') or [] if r.get('chat_id') == searched_id), {})
S.eq('paths · with `all`: the searched chat looks moved, where she wrote last as a pointer',
     (srow.get('looks_moved'), srow.get('latest_words_elsewhere'), srow.get('suggest'), srow.get('marks')),
     (True, True, f"#{searched_ids['a4'][:8]}", 0))
S.true('paths · …and a chat on her own path never shows', all(r.get('looks_moved') or r.get('marks')
                                                              for r in (every.json or {}).get('chats') or []), every.json)
S.true('paths · …every chat counted read, never a word', ((every.json or {}).get('totals') or {}).get('chats_read', 0) >= 3
       and SECRET not in every.text, (every.json or {}).get('totals'))

# ── 🌕 the moon audit ──
LONG = [('u1', None, 0), ('a1', 'u1', 10), ('u2', 'a1', 20), ('a2', 'u2', 30), ('u3', 'a2', 40), ('a3', 'u3', 50),
        ('u4', 'a3', 60), ('a4', 'u4', 70), ('u5', 'a4', 80), ('a5', 'u5', 90), ('u6', 'a5', 100), ('a6', 'u6', 110)]
now = int(time.time())
# a first moon of the day, so the audit's window (from the day of her first moon) is the same before and after
chat('a first moon', LONG[:6], 'a3', {'a3': {'petal_fusion': {'asked_at': now - 230, 'stretch_replies': 3}}})
before = A.get('/api/v1/petal/fusion/audit')
S.eq('audit · the door answers', before.status, 200)
b = before.json or {}
moons = {
    'a3': {'petal_fusion': {'asked_at': now - 180, 'stretch_replies': 3, 'score': 'flowing', 'answered_at': now - 170}},
    'a5': {'petal_fusion': {'asked_at': now - 140, 'stretch_replies': 5}},
}
mc, _ = chat('moons', LONG, 'a6', moons)
after = A.get('/api/v1/petal/fusion/audit')
a = after.json or {}


def delta(section: str, key: str):
    return (a.get(section) or {}).get(key, 0) - (b.get(section) or {}).get(key, 0)


S.eq('audit · two more moons shown, one answered flowing, one never answered', (
    delta('moons shown', 'total'), delta('your answers', 'answered'), delta('your answers', 'flowing'),
    delta('your answers', 'never answered')), (2, 1, 1, 1))
S.eq('audit · one more stretch, asked', (delta('stretches along the paths you kept', 'stretches'),
                                         delta('stretches along the paths you kept', 'asked')), (1, 1))
S.eq('audit · six more replies along her path', delta('replies along the paths you kept', 'finished replies'), 6)
S.true('audit · her numbers now are hers', set((a.get('your numbers now') or {})) >= {'on', '1 in N at first',
                                                                                     'calming to 1 in N', '1 in N today'},
       a.get('your numbers now'))
S.true('audit · numbers and dates only, never a word', SECRET not in after.text and mc not in after.text, after.text[:200])
S.eq('audit · a window of days', A.get('/api/v1/petal/fusion/audit?days=1').status, 200)
S.eq('audit · admin only', A.get('/api/v1/petal/fusion/audit', token=A.second_user()).status in (401, 403), True)

sys.exit(S.done())

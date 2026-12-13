"""🧪 api · pictures in long chats (A58 · A58b · A59 sets its fading by hand): her card as it is, each picture's name, the tower reading each once

her card as it is (a live slot inside the system prompt: her start changes every turn and stays where she wrote it),
ten turns with a picture on each of the first three. what Petal receives keeps A57's shape (the slot in the system
message, nothing moved), and every picture part carries its name (`uuid`: the sha256 of its bytes), the same name on
every turn and in her note asks. a stand-in model whose vision tower trusts only those names counts its runs: once per
picture, not once per reply; the same chat with the names let go on the way (what A57 sent) costs that tower one run
per picture per request. then her notes, the fading switch and the pin (A58). one `@@petal-measure` line carries the
numbers (the landing's report)"""

import base64
import hashlib
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
import standins  # noqa: E402
import turns as T  # noqa: E402
from api import Api  # noqa: E402
from check import Suite  # noqa: E402

S = Suite('api · pictures in long chats')
A = Api()
standins.install(A)
standins.install_pictures(A)
A.get('/api/models')
CARD = standins.PICTURES_CARD
NOTE = 'a pink lotus opening on dark water'
A.ui(petalPictures={'v': 2, 'expire': False, 'after': 3})  # A59: fading is on by default; this sitting counts every picture


def pictures_of(body: dict) -> list[dict]:
    return [p for m in body.get('messages') or [] if isinstance(m.get('content'), list) for p in m['content']
            if isinstance(p, dict) and p.get('type') == 'image_url']


def url_of(part: dict) -> str:
    v = part.get('image_url')
    return v.get('url') if isinstance(v, dict) else str(v)


def bytes_sha(url: str) -> str:
    return hashlib.sha256(base64.b64decode(url.split(',', 1)[1])).hexdigest()


def system_of(body: dict) -> str:
    m = (body.get('messages') or [{}])[0]
    return m.get('content') if m.get('role') == 'system' and isinstance(m.get('content'), str) else ''


def sitting(title: str, seed: int, n: int = 10) -> tuple[str, list[dict]]:
    """ten turns: a picture of hers on each of the first three, words alone after"""
    cid = T.chat_for(A, CARD, title)
    parent, out = None, []
    for i in range(n):
        pics = (T.picture(seed + i, 512, 384),) if i < 3 else ()
        t = T.turn_full(A, CARD, cid, parent, f'turn {i + 1} [[single]]', pics)
        out.append(t)
        parent = t['reply']
        time.sleep(0.05)
    return cid, out


# ── a turn of words: A57's request, byte for byte in shape ──
A.model_knobs(prefix_cache=True, tower='uuid')
cid0 = T.chat_for(A, CARD, 'pictures · words only')
w = T.turn_full(A, CARD, cid0, None, 'only words today [[single]]')
S.eq('words · no picture, no name anywhere in what she receives', 'uuid' in json.dumps(w['body']), False)
S.eq('words · her message reaches her as she wrote it (a string, never cut into parts)',
     [(m.get('role'), type(m.get('content')).__name__) for m in w['body'].get('messages') or []], [('system', 'str'), ('user', 'str')])
sysm = system_of(w['body'])
S.true("words · her card's live slot stays in the system message, where she wrote it (nothing moved)",
       sysm.startswith(standins.CARD_SYSTEM) and f'{standins.NOW_SLOT_LINE}\nthe garden clock reads' in sysm, sysm[-160:])

# ── ten turns, three pictures: each picture's name, the tower once per picture ──
A.model_knobs(prefix_cache=True, tower='uuid', task=f'1. {NOTE}')
mark = A.model_mark()
cid, turns = sitting('pictures · named', 300)
time.sleep(2.5)  # her notes are written in the background after each picture reply
log = A.model_log(mark)
chat_asks = [x for x in log if not (x.get('headers') or {}).get('X-Petal-Kind')]
note_asks = T.asks_by(A, mark, 'petal-open-webui/seen')
S.eq('named · ten replies', len(turns), 10)
names_ok = all(p.get('uuid') == bytes_sha(url_of(p)) for t in turns for p in pictures_of(t['body']))
S.true("named · every picture part carries its name: the sha256 of its bytes", names_ok and pictures_of(turns[-1]['body']),
       [p.get('uuid', '')[:12] for p in pictures_of(turns[-1]['body'])])
by_url: dict = {}
for t in turns:
    for p in pictures_of(t['body']):
        by_url.setdefault(url_of(p), set()).add(p.get('uuid'))
S.eq('named · three pictures, each with one name on every turn', sorted(len(v) for v in by_url.values()), [1, 1, 1])
S.eq('named · pictures per reply (A57 shape: every earlier picture is still sent)', [len(pictures_of(t['body'])) for t in turns],
     [1, 2, 3, 3, 3, 3, 3, 3, 3, 3])
runs = [t['tower'].get('ran') for t in turns]
S.eq('named · the tower ran once per picture, not once per reply', runs, [1, 1, 1, 0, 0, 0, 0, 0, 0, 0])
S.eq('named · her note asks found every picture by its name (no run)', [x['tower'].get('ran') for x in note_asks], [0, 0, 0])
S.eq("named · …carrying the same names", all(p.get('uuid') == bytes_sha(url_of(p)) for x in note_asks for p in pictures_of(x['body'])),
     True)
after_total = sum((x.get('tower') or {}).get('ran') or 0 for x in log)
S.eq('named · every request of the sitting together: three runs, one per picture', after_total, 3)

# ── what Petal receives kept A57's shape: the probe reads it from her eyes ──
r = A.get(f'/api/v1/petal/eyes/prefix?chat_id={cid}')
assert r.status == 200, r
probe = r.json
rows = probe['rows']
S.eq('probe · her eyes kept every turn', len(rows), 10)
S.true('probe · every later turn first changes inside the system message (her live slot, where she wrote it)',
       all((r_.get('change') or {}).get('where') == 'system' for r_ in rows[1:]), [(r_.get('change') or {}).get('where') for r_ in rows])
S.true('probe · …and her eyes name the live slot', all((r_.get('change') or {}).get('source') == '🌙 stand-in readout' for r_ in rows[1:]),
       [(r_.get('change') or {}).get('source') for r_ in rows])
S.eq("probe · every picture carried its name", [r_.get('named') for r_ in rows], [1, 2, 3, 3, 3, 3, 3, 3, 3, 3])
S.eq('probe · the pictures of the turn before were found again by their names', [r_.get('ids_again') for r_ in rows[1:]],
     [1, 2, 3, 3, 3, 3, 3, 3, 3])
S.true('probe · its verdict says so', '27 of 27 picture parts carried their id: the tower read each picture once' in probe['verdict'],
       probe['verdict'])
kept = [round(((t['usage'].get('prompt_tokens_details') or {}).get('cached_tokens') or 0) / t['usage']['prompt_tokens'], 3)
        for t in turns if t['usage'].get('prompt_tokens')]

# ── the same chat as A57 sent it: the names let go on the way ──
A.model_knobs(prefix_cache=True, tower='uuid', drop_names=True, task=f'1. {NOTE}')
mark2 = A.model_mark()
cid2, turns2 = sitting('pictures · names let go', 400)
time.sleep(2.5)
log2 = A.model_log(mark2)
runs2 = [t['tower'].get('ran') for t in turns2]
S.eq('before · a tower that knows pictures only by name reads every picture on every reply', runs2, [1, 2, 3, 3, 3, 3, 3, 3, 3, 3])
before_total = sum((x.get('tower') or {}).get('ran') or 0 for x in log2)
S.eq('before · …and again in each note ask (1 · 2 · 3)', [x['tower'].get('ran') for x in T.asks_by(A, mark2, 'petal-open-webui/seen')],
     [1, 2, 3])
S.eq('before · OWUI still named every picture: only the way let the names go', all(
    p.get('uuid') == bytes_sha(url_of(p)) for t in turns2 for p in pictures_of(t['body'])), True)
A.model_knobs(prefix_cache=True, tower='uuid', task=f'1. {NOTE}')
print('@@petal-measure ' + json.dumps({
    'chat': '10 turns · a picture on each of the first 3 · her card as it is (live slot in the system message)',
    'tower_runs_per_reply': {'before': runs2, 'after': runs},
    'tower_runs_whole_sitting': {'before': before_total, 'after': after_total},
    'first_change': [(r_.get('change') or {}).get('where') for r_ in rows],
    'stand_in_kept': kept,
}, ensure_ascii=False))

# ── her notes of what she saw (A58) ──
S.eq('notes · one note ask per message with pictures (three here)', len(note_asks), 3)
first = note_asks[0]['body'] if note_asks else {}
S.eq('notes · the ask carries the very request she answered, then her reply, then the ask',
     (first.get('messages') or [])[:-2], (turns[0]['body'].get('messages') or []))
S.eq("notes · …her reply as she wrote it", ((first.get('messages') or [{}, {}])[-2]).get('role'), 'assistant')
S.true('notes · thinking off', (first.get('chat_template_kwargs') or {}).get('enable_thinking') is False, first.get('chat_template_kwargs'))
hist = ((A.get(f'/api/v1/chats/{cid}').json or {}).get('chat') or {}).get('history', {}).get('messages', {})
stamped = [m for m in hist.values() if m.get('role') == 'user' and isinstance(m.get('petal_seen'), dict)]
S.eq('notes · kept on her three picture messages', len(stamped), 3)
S.true("notes · her note, numbering let go", all((m['petal_seen'].get('notes') or [{}])[0].get('note') == NOTE for m in stamped),
       [m['petal_seen'] for m in stamped])
S.true('notes · a picture message holds its picture still (the chat is never changed)',
       all(len(m.get('files') or []) == 1 for m in stamped), [len(m.get('files') or []) for m in stamped])

# ── pictures fade into her notes, as her choice ──
A.ui(petalPictures={'v': 2, 'expire': True, 'after': 2})
nxt = T.turn_full(A, CARD, cid, turns[-1]['reply'], 'one more turn [[single]]')
body = nxt['body']
users = [m for m in body.get('messages') or [] if m.get('role') == 'user']
S.eq('fade · all three pictures (2+ replies after each) reach her as her notes', len(pictures_of(body)), 0)
lines = [p.get('text') for m in users if isinstance(m.get('content'), list) for p in m['content']
         if p.get('type') == 'text' and NOTE in (p.get('text') or '')]
S.eq('fade · …in the in-place line, once per picture', len(lines), 3)
S.true("fade · …framed by her md's in-place words", all(l.startswith('‹ a picture ') for l in lines), lines)
S.eq('fade · no picture left: the tower has nothing to do', nxt['tower'].get('ran'), 0)
again = ((A.get(f'/api/v1/chats/{cid}').json or {}).get('chat') or {}).get('history', {}).get('messages', {})
S.eq('fade · the chat she keeps still holds every picture', sum(len(m.get('files') or []) for m in again.values()), 3)
S.eq('fade · …and the reply after the fade wrote no note again', len(T.asks_by(A, nxt['mark'], 'petal-open-webui/seen')), 0)
eyes = A.get(f"/api/v1/petal/eyes?chat_id={cid}&message_id={nxt['reply']}").json or {}
S.eq('fade · her eyes tint each note where its picture was', [x.get('source') for x in (eyes.get('rounds') or [{}])[0].get('parts') or []].count('🖼️ seen'), 3)
st = A.get(f'/api/v1/petal/pictures/chat/{cid}').json or {}
S.eq("fade · the heart row's numbers (no steady key any more)", {k: st.get(k) for k in ('keep', 'expire', 'after', 'pictures', 'noted', 'fading', 'waiting')},
     {'keep': False, 'expire': True, 'after': 2, 'pictures': 3, 'noted': 3, 'fading': 3, 'waiting': 0})

# ── the pin keeps every picture of the chat ──
r = A.post(f'/api/v1/petal/pictures/chat/{cid}', {'keep': True})
S.eq('pin · kept for this chat', (r.json or {}).get('keep'), True)
pinned = T.turn_full(A, CARD, cid, nxt['reply'], 'pinned now [[single]]')
S.eq('pin · every picture reaches her again, each with its name',
     [p.get('uuid') == bytes_sha(url_of(p)) for p in pictures_of(pinned['body'])], [True, True, True])
S.eq('pin · …and the tower still knows all three', pinned['tower'].get('ran'), 0)
S.eq('pin · nothing fades in a pinned chat', (A.get(f'/api/v1/petal/pictures/chat/{cid}').json or {}).get('fading'), 0)
pins = A.app() / 'petal-open-webui' / 'pictures' / 'chats.json'
S.eq('pin · kept as 600 beside the chat ids', oct(pins.stat().st_mode & 0o777) if pins.exists() else None, '0o600')
S.true('pin · holds chat ids and a time only', set(json.loads(pins.read_text())['chats'][cid]) == {'keep', 'at'})
r = A.post(f'/api/v1/petal/pictures/chat/{cid}', {'keep': False})
S.eq('pin · let go', (r.json or {}).get('keep'), False)
other = A.second_user()
S.eq("pin · someone else's chat reads as not found", A.get(f'/api/v1/petal/pictures/chat/{cid}', token=other).status, 404)
S.eq('pin · a temporary chat keeps nothing', A.get('/api/v1/petal/pictures/chat/temporary:123').status, 400)

# ── her status, in numbers ──
st = A.get('/api/v1/petal/pictures/status').json or {}
S.eq('status · the names are on for her own vLLM (local)', st.get('ids'), 'local')
S.true('status · pictures named since boot', (st.get('named') or 0) >= 60, st.get('named'))
S.eq('status · numbers only: no note, no word', NOTE in json.dumps(st), False)
A.ui(petalPictures=None)  # the replica's own: no setting of hers (A59's defaults)
A.model_knobs()
S.done()

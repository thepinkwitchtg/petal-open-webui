"""🧪 api · hush (her whisper in the empty chat field): the pool's knobs, a live line as NDJSON (each line a prefix of
the next, the last word carrying the whisper, its model and how it came), the same ask as one JSON, named at the
wellspring as a whisper (A51) · the pin and the pulse (notes that ride on her next message) · A59: the pin's record
names the whisper she answered, hush keeps a small store of its own (names and numbers), the mirror reads its share"""

import json
import stat
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from api import Api  # noqa: E402
from check import Suite  # noqa: E402

S = Suite('api · hush')
A = Api()
A.voice_clear()  # 🤫 A-HUSH-b · readings left by suites before let go: hush holds every whisper while her voice reads
HOME = A.app() / 'petal-hush'  # 🌸 A59 · hush's own small store


def store_rows() -> list:
    return [json.loads(x) for f in sorted(HOME.glob('whispers-*.jsonl')) for x in f.read_text().splitlines() if x.strip()]


before = len(store_rows())

pool = A.get('/api/v1/tasks/petal_hush/pool')
S.eq('hush pool · answers', pool.status, 200)
S.true('hush pool · carries its knobs', all(k in (pool.json or {}) for k in ('live', 'queue', 'linger', 'max_chars', 'max_chars_phone')), pool.json)
S.eq('hush pool · her field grows to 6 rows, then the glass scrolls (A57)', ((pool.json or {}).get('grow_rows'), (pool.json or {}).get('grow_rows_phone')), (6, 6))
S.eq('hush pool · the rows of her line kept (A57: about 1,700 characters on either device)',
     ((pool.json or {}).get('keep_rows'), (pool.json or {}).get('keep_rows_phone')), (24, 40))
S.eq("hush pool · her one-row dials and the size they were fitted at (A-VIBES-c: the page fits them to her field)",
     ((pool.json or {}).get('max_chars'), (pool.json or {}).get('max_chars_phone'), (pool.json or {}).get('fit_px')), (72, 44, 15))

mark = A.model_mark()
st, lines, h = A.lines('POST', '/api/v1/tasks/petal_hush/completions', {'mode': 'open', 'stream': True})
S.eq('hush live · answers as NDJSON', (st, h.get('content-type')), (200, 'application/x-ndjson'))
grow = [x['text'] for x in lines if x.get('t') == 'line']
S.true('hush live · her line grows word by word', len(grow) >= 2, grow)
S.true('hush live · each line a prefix of the next', all(grow[i + 1].startswith(grow[i]) for i in range(len(grow) - 1)), grow)
last = lines[-1] if lines else {}
S.eq('hush live · the last word is done', last.get('t'), 'done')
S.eq('hush live · it carries the whisper', last.get('whisper'), 'a soft little whisper')
S.true('hush live · …its model and how it came (numbers only)', last.get('model') == 'stub' and isinstance(last.get('how'), dict)
       and all(isinstance(v, int) for v in last['how'].values() if v is not None), last)
seen = A.model_log(mark)
S.eq('hush live · one ask reached the model', len(seen), 1)
S.eq('hush live · named a whisper at the wellspring (A51)', seen[0]['headers'].get('X-Petal-Kind') if seen else None, 'whisper')
S.true('hush live · streamed from the model', seen[0]['body'].get('stream') is True if seen else False)

r = A.post('/api/v1/tasks/petal_hush/completions', {'mode': 'open'})
S.eq('hush json · one JSON answer', (r.status, (r.json or {}).get('whisper')), (200, 'a soft little whisper'))

# 🌸 A57 · a long whisper is kept whole (up to keep_rows), no longer cut at the rows her field grows to
LONG = ' '.join(f'line {i} of a long whisper that Petal writes in an important moment, every word of it hers.'
                for i in range(1, 15)) + ' the very last words'
A.model_knobs(whisper=LONG)
try:
    for device in ('computer', 'phone'):
        lw = A.post('/api/v1/tasks/petal_hush/completions', {'mode': 'open', 'device': device})
        S.eq(f'hush long · {device}: her whole line, never let go at the old four rows', (lw.json or {}).get('whisper'), LONG)
        st, ll, _ = A.lines('POST', '/api/v1/tasks/petal_hush/completions', {'mode': 'open', 'device': device, 'stream': True})
        S.eq(f'hush long · {device}: as she writes it too', (ll[-1].get('t'), ll[-1].get('whisper')) if ll else None, ('done', LONG))
    A.model_knobs(whisper=LONG * 3)
    cut = A.post('/api/v1/tasks/petal_hush/completions', {'mode': 'open'}).json or {}
    S.true('hush long · past what is kept, let go at a word (never mid-word)', cut.get('whisper', '').endswith('…')
           and len(cut['whisper']) <= 72 * 24 + 1 and len(cut['whisper']) > 1000, len(cut.get('whisper', '')))
    # a character cut across network chunks (the model's stream as raw UTF-8, 3 bytes at a time): never a "�"
    A.model_knobs(whisper='💗💗💗💗 *glow* softly 🌸', chunk_bytes=3)
    st, cl, _ = A.lines('POST', '/api/v1/tasks/petal_hush/completions', {'mode': 'open', 'stream': True})
    S.eq('hush cut stream · her line whole, every emoji whole', cl[-1].get('whisper') if cl else None, '💗💗💗💗 glow softly 🌸')
    S.true('hush cut stream · never a "�" in any step', cl and not any('\ufffd' in (x.get('text') or '') for x in cl), [x.get('text') for x in cl][:4])
    S.eq('hush cut stream · her italic, counted in characters', cl[-1].get('marks') if cl else None, [[5, 9, 'i']])
finally:
    A.model_knobs()

pin = A.post('/api/v1/tasks/petal_hush/pin', {'whisper': ''})
S.eq('hush pin · nothing glowing, nothing pinned', ((pin.json or {}).get('recorded'), (pin.json or {}).get('reason')), (False, 'no whisper was glowing'))
pin2 = A.post('/api/v1/tasks/petal_hush/pin', {'whisper': 'a soft little whisper', 'kind': 'open', 'device': 'phone',
                                               'waited_seconds': 4, 'wrote_seconds': 9, 'linger_count': 0, 'presence': 90})
S.eq('hush pin · a glowing whisper answers', pin2.status, 200)
S.true('hush pin · its note is words for Petal (never her text)', isinstance((pin2.json or {}).get('note'), (str, type(None))), pin2.json)
pulse = A.post('/api/v1/tasks/petal_hush/pulse', {'anchor': 'send', 'device': 'computer', 'typed_chars': 40, 'sent_chars': 38,
                                                  'wrote_seconds': 12, 'pauses': 1})
S.eq('hush pulse · answers', pulse.status, 200)
S.true('hush pulse · says whether it rode along', 'recorded' in (pulse.json or {}), pulse.json)

# ── 🌸 A59 · the whisper she answered, named · hush's small store · the mirror's share ──
rows = store_rows()[before:]
S.eq('hush store · each line Petal wrote for her field, counted (eight above)', sum(1 for r in rows if r.get('ev') == 'written'), 8)
S.eq('hush store · …and the one she answered', [(r.get('ev'), r.get('origin'), r.get('device'), r.get('waited_s'), r.get('wrote_s'))
                                               for r in rows if r.get('ev') == 'answered'], [('answered', 'petal', 'phone', 4, 9)])
files = sorted(HOME.glob('whispers-*.jsonl'))
# every month's file 600 (a run across a month's end holds two: A-LOOP's full run began dec 31 and ended jan 1)
S.eq('hush store · 600 in a 700 folder', (bool(files), sorted({stat.S_IMODE(f.stat().st_mode) for f in files}), stat.S_IMODE(HOME.stat().st_mode)), (True, [0o600], 0o700))
raw = ''.join(f.read_text() for f in files)
S.true('hush store · names and numbers only: never a word of hers or Petal\'s, never a chat',
       'whisper' not in raw and 'glow' not in raw and 'line 1' not in raw and 'chat_id' not in raw, raw[:200])
chat = A.chat('a chat she answered a whisper in')
rec = A.post('/api/v1/tasks/petal_hush/pin', {'whisper': 'a candle for the long night', 'kind': 'reply', 'device': 'computer',
                                              'waited_seconds': 2, 'wrote_seconds': 30, 'linger_count': 1, 'presence': 70,
                                              'chat_id': chat['id'], 'message_ids': chat['message_ids'][-1:]})
S.eq('hush pin · in a saved chat with its reply: recorded', (rec.json or {}).get('recorded'), True)
pins = Path(A.state['root']) / 'data' / 'petal' / 'hush-pins.jsonl'
last = json.loads(pins.read_text().splitlines()[-1]) if pins.exists() else {}
S.eq("hush pin · its record names the whisper she answered (pin@2)", (last.get('schema'), last.get('whisper')),
     ('petal-hush/pin@2', 'a candle for the long night'))
S.true('hush pin · …beside the note that rode in her system prompt', isinstance(last.get('note'), str) and last['note'], last)
A.post('/api/v1/tasks/petal_hush/pin', {'whisper': 'a line from the pool', 'origin': 'pool', 'chat_id': chat['id'],
                                        'message_ids': chat['message_ids'][-1:]})
tmp = A.post('/api/v1/tasks/petal_hush/pin', {'whisper': 'a temporary hello', 'chat_id': 'temporary:12345'})
S.eq('hush pin · a temporary chat: pinned, nothing kept anywhere', (tmp.json or {}).get('recorded'), False)
answered = [r for r in store_rows()[before:] if r.get('ev') == 'answered']
S.eq('hush store · answered, by origin (the temporary chat left nothing)', [r.get('origin') for r in answered], ['petal', 'petal', 'pool'])
sh = A.get('/api/v1/tasks/petal_hush/share?days=7')
d = sh.json or {}
S.eq('hush share · answers', sh.status, 200)
S.true('hush share · written · answered · answered live · the reply-after share',
       d.get('written', 0) >= 8 and d.get('answered', 0) >= 3 and d.get('answered_live', 0) >= 2
       and d.get('share') == round(d['answered_live'] / d['written'], 4), d)
today = list((d.get('days') or {}).values())[-1] if d.get('days') else {}
S.true("hush share · per day, by origin", today.get('by_origin', {}).get('pool', 0) >= 1 and today.get('by_origin', {}).get('petal', 0) >= 2, today)
S.true('hush share · numbers only', 'candle' not in sh.text and 'whisper' not in json.dumps(d.get('days')), sh.text[:200])
S.true("hush share · the mirror's, her admin's alone", A.get('/api/v1/tasks/petal_hush/share', token=A.second_user()).status in (401, 403))

sys.exit(S.done())

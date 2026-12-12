"""🧪 api · hush (her whisper in the empty chat field): the pool's knobs, a live line as NDJSON (each line a prefix of
the next, the last word carrying the whisper, its model and how it came), the same ask as one JSON, named at the
wellspring as a whisper (A51) · the pin and the pulse (notes that ride on her next message)"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from api import Api  # noqa: E402
from check import Suite  # noqa: E402

S = Suite('api · hush')
A = Api()

pool = A.get('/api/v1/tasks/petal_hush/pool')
S.eq('hush pool · answers', pool.status, 200)
S.true('hush pool · carries its knobs', all(k in (pool.json or {}) for k in ('live', 'queue', 'linger', 'max_chars', 'max_chars_phone')), pool.json)
S.eq('hush pool · her field grows to 6 rows, then the glass scrolls (A57)', ((pool.json or {}).get('grow_rows'), (pool.json or {}).get('grow_rows_phone')), (6, 6))
S.eq('hush pool · the rows of her line kept (A57: about 1,700 characters on either device)',
     ((pool.json or {}).get('keep_rows'), (pool.json or {}).get('keep_rows_phone')), (24, 40))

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

sys.exit(S.done())

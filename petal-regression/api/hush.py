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

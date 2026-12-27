"""🧪 api · HUSH-THUMB · her thumb, answered live: mode thumb streams Petal's whisper as NDJSON, asked through the ask door
(named petal-open-webui/hush and a whisper at the wellspring, thinking off, a numbers-only row in the door's log) on
the model of the reply she rated · her note goes along when she wrote one, the verdict never (whatever a body carries)
· her words from her thanks-ask.md (comments never reach Petal) · hush's store keeps it as mode thumb, the pin as kind
thumb with trains: false · her model away (its door really shut) or the gentle stop: no line at all, {away, retry_s},
and the whisper comes once she's back · a temporary chat, a message of hers, another's chat · A26's pool retired:
nothing handed out on a landing, nothing written ahead of time · the stand-in model throughout"""

import json
import sys
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from api import Api  # noqa: E402
from check import Suite  # noqa: E402
from turns import chat_for, turn_full  # noqa: E402

S = Suite('api · hush thumb')
A = Api()
A.voice_clear()  # 🤫 A-HUSH-b · readings left by suites before let go: hush holds every whisper while her voice reads
APP = A.app()
CARD = 'stub'
DOOR = '/api/v1/tasks/petal_hush/completions'
MODEL_DOOR = f"http://127.0.0.1:{A.state['ports']['model']}"
ASKFILE = APP / 'petal-open-webui' / 'thanks-ask.md'
STORE = APP / 'petal-hush'
PINS = Path(A.state['root']) / 'data' / 'petal' / 'hush-pins.jsonl'


def thumb(chat_id: str, message_id: str, **extra) -> tuple:
    """her thumb's whisper, streamed → (status, lines, the last word)"""
    st, lines, _h = A.lines('POST', DOOR, {'mode': 'thumb', 'chat_id': chat_id, 'message_id': message_id, 'stream': True,
                                           **extra})
    return st, lines, (lines[-1] if lines else {})


def whispers(mark: int) -> list:
    return [x for x in A.model_log(mark) if (x.get('headers') or {}).get('X-Petal-Kind') == 'whisper']


def asked_words(x: dict) -> str:
    msgs = (x.get('body') or {}).get('messages') or []
    return '\n'.join(m.get('content') if isinstance(m.get('content'), str) else json.dumps(m.get('content')) for m in msgs)


def door_rows() -> list:
    out = []
    for f in sorted((APP / 'petal-open-webui' / 'ask').glob('asks-*.jsonl')):
        out += [json.loads(x) for x in f.read_text().splitlines() if x.strip()]
    return [r for r in out if r.get('from') == 'petal-open-webui/hush']


def store_rows() -> list:
    return [json.loads(x) for f in sorted(STORE.glob('whispers-*.jsonl')) for x in f.read_text().splitlines() if x.strip()]


def model_there() -> bool:
    try:
        with urllib.request.urlopen(MODEL_DOOR + '/v1/models', timeout=2) as r:
            return r.status == 200
    except Exception:
        return False


A.model_knobs()
cid = chat_for(A, CARD, 'hush · her thumb')
t1 = turn_full(A, CARD, cid, None, '[[single]] a story she will rate')
rid = t1['reply']

# ── her thumb, answered live ──
rows0, store0 = len(door_rows()), len(store_rows())
mark = A.model_mark()
st, lines, last = thumb(cid, rid)
grow = [x['text'] for x in lines if x.get('t') == 'line']
S.eq('live · answers as NDJSON, the last word done', (st, last.get('t')), (200, 'done'))
S.eq('live · her whisper, mode thumb, on the model of the reply she rated',
     (last.get('whisper'), last.get('mode'), last.get('model'), last.get('picked_by')),
     ('a soft little whisper', 'thumb', CARD, 'the reply she rated'))
S.true('live · it streamed as she wrote it (each line a prefix of the next)',
       len(grow) >= 2 and all(grow[i + 1].startswith(grow[i]) for i in range(len(grow) - 1)), grow)
seen = whispers(mark)
x = seen[0] if seen else {}
S.eq('door · one ask reached the model, named petal-open-webui/hush and a whisper',
     (len(seen), (x.get('headers') or {}).get('User-Agent'), (x.get('headers') or {}).get('X-Petal-Kind')),
     (1, 'petal-open-webui/hush', 'whisper'))
S.eq('door · streamed, thinking off, roomy for a whisper',
     ((x.get('body') or {}).get('stream'), ((x.get('body') or {}).get('chat_template_kwargs') or {}).get('enable_thinking'),
      (x.get('body') or {}).get('max_tokens')), (True, False, 512))
plain = asked_words(x)
S.true('door · no note: nothing of one in her ask', 'wrote you a note' not in plain and '{{NOTE}}' not in plain, plain[-300:])
rows = door_rows()[rows0:]
S.eq("door · a numbers-only row in the door's log", [(r.get('kind'), r.get('hush'), r.get('status'), r.get('model'))
                                                   for r in rows], [('whisper', 'thumb', 'answered', CARD)])
S.true("door · the row keeps no words", all(set(r) <= {'at', 'from', 'kind', 'dry', 'stream', 'hush', 'status', 'ms',
                                                     'counted', 'model', 'code'} for r in rows), rows)
written = [r for r in store_rows()[store0:] if r.get('ev') == 'written']
S.eq("store · hush keeps it as mode thumb (numbers only)", [(r.get('mode'), r.get('streamed')) for r in written],
     [('thumb', True)])

# ── her note goes along, the verdict never ──
mark = A.model_mark()
st, lines, last = thumb(cid, rid, note='the garden felt   alive\nthank you', rating=1, verdict='up',
                        annotation={'rating': 1, 'reason': 'accurate', 'details': {'rating': 10}})
asked = asked_words((whispers(mark) or [{}])[0])
S.eq('note · answered', (st, last.get('whisper')), (200, 'a soft little whisper'))
S.true('note · her note reached Petal, in her words', 'the garden felt alive\nthank you' in asked, asked[-300:])
S.true('note · the verdict never did (no rating, no reason, no 1–10, no thumb)',
       not any(w in asked for w in ('rating', 'accurate', 'verdict', '👍', '👎', 'thumbs', ' up"', '10/10')), asked[-300:])

# ── her words, read live from her thanks-ask.md ──
before = ASKFILE.read_text() if ASKFILE.exists() else None
ASKFILE.parent.mkdir(parents=True, exist_ok=True)
ASKFILE.write_text('<!-- a secret note to myself -->\nwhisper your thanks, love, in rose words.[[ she said: {{NOTE}}]]\n')
mark = A.model_mark()
thumb(cid, rid)
mine = asked_words((whispers(mark) or [{}])[0])
S.true('her words · read live, her comment never reaches Petal, an empty note part gone',
       'whisper your thanks, love, in rose words.' in mine and 'secret note' not in mine and 'she said' not in mine, mine[-200:])
mark = A.model_mark()
thumb(cid, rid, note='ribbons')
S.true('her words · {{NOTE}} where she placed it', 'in rose words. she said: ribbons' in asked_words((whispers(mark) or [{}])[0]))
if before is None:
    ASKFILE.unlink()
else:
    ASKFILE.write_text(before)

# ── the pin: kind thumb, never trains ──
pin = A.post('/api/v1/tasks/petal_hush/pin', {'whisper': 'a soft little whisper', 'kind': 'thumb', 'device': 'computer',
                                             'chat_id': cid, 'message_ids': [rid]})
lastpin = json.loads(PINS.read_text().splitlines()[-1]) if PINS.exists() else {}
S.eq('pin · recorded as kind thumb, trains: false', ((pin.json or {}).get('recorded'), lastpin.get('kind'), lastpin.get('trains')),
     (True, 'thumb', False))
S.true("pin · its note names it as her feedback's whisper", 'after the feedback' in ((pin.json or {}).get('note') or ''),
       (pin.json or {}).get('note'))

# ── her model away: no line at all, then the whisper once she's back ──
rq = urllib.request.Request(MODEL_DOOR + '/stub/away', method='POST', data=json.dumps({'seconds': 6}).encode(),
                            headers={'Content-Type': 'application/json'})
urllib.request.urlopen(rq, timeout=5).read()
time.sleep(0.5)
S.eq("away · the stand-in really is down", model_there(), False)
store1, rows1 = len(store_rows()), len(door_rows())
t0 = time.monotonic()
st, lines, last = thumb(cid, rid)
S.eq('away · no line at all, said as away with when to ask again',
     (st, [x.get('t') for x in lines], last.get('whisper'), last.get('away'), last.get('retry_s')), (200, ['done'], None, True, 2))
S.true('away · said fast (no waiting on a shut door)', time.monotonic() - t0 < 5, round(time.monotonic() - t0, 2))
S.eq("away · never a canned line, nothing written in hush's store",
     [r for r in store_rows()[store1:] if r.get('ev') == 'written'], [])
S.eq("away · the door's log says away", [(r.get('status'), r.get('code')) for r in door_rows()[rows1:]], [('away', 'away')])
for _ in range(80):
    if model_there():
        break
    time.sleep(0.25)
st, lines, last = thumb(cid, rid)
S.eq("away · once she's back, the whisper comes", (st, last.get('whisper')), (200, 'a soft little whisper'))
A.model_knobs(gateway={'status': 503, 'retry_after': 7})
st, lines, last = thumb(cid, rid)
S.eq('away · a gateway saying she is not there: away, its own Retry-After', (last.get('away'), last.get('retry_s')), (True, 7))
A.model_knobs()

# ── the gentle stop: she waits, never a resting line ──
stop = APP / 'petal-launcher' / 'gentle-stop.json'
stop.parent.mkdir(parents=True, exist_ok=True)
stop.write_text(json.dumps({'service': 'vllm', 'reason': 'a stand-in restart'}))
mark = A.model_mark()
r = A.post(DOOR, {'mode': 'thumb', 'chat_id': cid, 'message_id': rid, 'stream': True})
S.eq('gentle stop · nothing asked, she waits (asked again later)',
     ((r.json or {}).get('away'), (r.json or {}).get('gentle_stop'), (r.json or {}).get('whisper'), len(whispers(mark))),
     (True, True, None, 0))
stop.unlink()

# ── where a thumb can't be ──
tmp = A.post(DOOR, {'mode': 'thumb', 'chat_id': 'temporary:123', 'message_id': rid, 'stream': True})
S.eq('doors · a temporary chat keeps no feedback', ((tmp.json or {}).get('whisper'), 'temporary' in (tmp.json or {}).get('reason', '')),
     (None, True))
hers = A.post(DOOR, {'mode': 'thumb', 'chat_id': cid, 'message_id': t1['user'], 'stream': True})
S.eq("doors · a message of hers isn't a reply to rate", ((hers.json or {}).get('whisper'), 'none' in (hers.json or {}).get('reason', '')),
     (None, True))
S.eq('doors · another chat of nobody', A.post(DOOR, {'mode': 'thumb', 'chat_id': 'not-a-chat-of-hers', 'message_id': rid}).status, 404)
S.eq('doors · a thumb names its reply', (A.post(DOOR, {'mode': 'thumb', 'chat_id': cid}).json or {}).get('whisper', '?'), None)

# ── A26's pool, retired ──
mark = A.model_mark()
landed = A.post('/api/v1/petal/thumbs', {'chat_id': cid, 'message_id': rid, 'annotation': {'rating': 1}, 'model_id': CARD,
                                         'meta': {}, 'thanks': True})
time.sleep(0.5)
S.eq('retired · a landing hands no line, even asked (an older page)', (landed.status, (landed.json or {}).get('thanks')), (200, None))
S.eq('retired · and nothing is written ahead of time', [x for x in A.model_log(mark) if (x.get('headers') or {}).get('User-Agent',
                                                                                        '').endswith('/thanks')], [])
S.eq("retired · her view says so", (A.get('/api/v1/petal/thumbs/thanks').json or {}).get('retired'), True)
S.eq("retired · a refill wakes nothing", ((A.post('/api/v1/petal/thumbs/thanks/refill', {}).json or {}).get('writing')), False)

A.model_knobs()
sys.exit(S.done())

"""🧪 api · her voice as one stream (A37 · A45 · A46 · A51 · A55): a ticket for a reply's sentences, its audio (mp3)
from the stand-in gate in the voice each part asks, its events on the player's clock (one per sentence, then the end),
a ticket spent on first use, a growing stream fed sentence by sentence, the voice changed while she speaks, a flag
with nothing to flag refused, a trail sent (A55: kept 600 in her app data)"""

import json
import stat
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from api import Api  # noqa: E402
from check import Suite  # noqa: E402

S = Suite('api · petal stream (audio)')
A = Api()

h = A.get('/api/v1/audio/petal-stream/health', token=None)
S.true('stream · health names its encoder', h.status == 200 and (h.json or {}).get('encoder') == 'lameenc', h.json)
S.eq('stream · nothing to speak is refused', A.post('/api/v1/audio/petal-stream', {'parts': []}).status, 400)

parts = [{'text': 'The garden wakes in a slow pink light.', 'para_end': False},
         {'text': 'Every petal turns toward the window.', 'para_end': True},
         {'text': 'A deep voice answers from the hall.', 'para_end': True, 'voice': 'nova'}]
mark = A.voice_mark()
op = A.post('/api/v1/audio/petal-stream', {'parts': parts, 'voice': 'petal', 'meta': {'message_id': 'm-standin'}})
tid = (op.json or {}).get('id')
S.true('stream · a ticket, its trace and its events', op.status == 200 and tid and (op.json or {}).get('events') == f'petal-stream/{tid}/events', op.json)


def play(ticket):
    rq = urllib.request.Request(f"{A.base}/api/v1/audio/petal-stream/{ticket}")
    with urllib.request.urlopen(rq, timeout=120) as r:
        return r.status, r.headers.get('Content-Type'), r.read()


code, ctype, audio = play(tid)
S.true('stream · plays as mp3', code == 200 and ctype == 'audio/mpeg' and len(audio) > 1000, (code, ctype, len(audio)))
said = A.voice_log(mark)
S.eq('stream · each sentence asked of the gate once', len(said), 3)
S.eq('stream · …in the voice each part asks', [x.get('voice') for x in said], ['petal', 'petal', 'nova'])
ev = A.get(f'/api/v1/audio/petal-stream/{tid}/events')
blocks = [b for b in ev.text.split('\n\n') if b.startswith('id:')]
kinds = [next((ln.split(': ', 1)[1] for ln in b.splitlines() if ln.startswith('event: ')), None) for b in blocks]
S.eq('stream · events: a saying and a sentence per part, then the end', (kinds.count('sentence'), kinds[-1] if kinds else None), (3, 'end'))
sentences = [json.loads(next(ln[6:] for ln in b.splitlines() if ln.startswith('data: '))) for b in blocks if 'event: sentence' in b]
S.true("stream · sentences on the player's clock, in order", all(sentences[i]['start'] <= sentences[i + 1]['start'] for i in range(len(sentences) - 1)), sentences)
try:
    play(tid)
    spent = False
except urllib.error.HTTPError as e:
    spent = e.code == 404
S.true('stream · a ticket is spent on first use', spent)
S.eq('stream · events are hers alone', A.get(f'/api/v1/audio/petal-stream/{tid}/events', token=A.second_user()).status, 404)

grow = A.post('/api/v1/audio/petal-stream', {'parts': [], 'growing': True, 'voice': 'petal'})
feed = (grow.json or {}).get('feed')
S.true('stream · a growing stream has a feed', grow.status == 200 and feed, grow.json)
f1 = A.post(f'/api/v1/audio/petal-stream/feed/{feed}', {'parts': [{'text': 'A first line arrives as she writes.', 'para_end': False}]})
S.eq('stream · fed one sentence', ((f1.json or {}).get('parts'), (f1.json or {}).get('done')), (1, False))
f2 = A.post(f'/api/v1/audio/petal-stream/feed/{feed}', {'parts': [{'text': 'And the last one closes it.', 'para_end': True}], 'done': True})
S.eq('stream · fed to its end', ((f2.json or {}).get('parts'), (f2.json or {}).get('done')), (2, True))
S.eq('stream · a feed that ended is gone', A.post(f'/api/v1/audio/petal-stream/feed/{feed}', {'parts': []}).status, 404)
vc = A.post(f"/api/v1/audio/petal-stream/{(grow.json or {}).get('id')}/voice", {'voice': 'quick'})
S.eq('stream · her voice changes while she speaks', ((vc.json or {}).get('ok'), (vc.json or {}).get('voice')), (True, 'quick'))
S.eq('stream · a voice is a name', A.post(f"/api/v1/audio/petal-stream/{(grow.json or {}).get('id')}/voice", {'voice': 3}).status, 400)
S.eq('stream · nothing to flag', A.post('/api/v1/audio/petal-stream/flag', {'trace': 'no-such', 'message_id': 'none'}).status, 404)

tr = A.post('/api/v1/audio/petal-stream/trail', {'trail': {'kind': 'petal-trail', 'moves': []}, 'note': 'a stand-in trail'})
S.true('trail · sent and named', tr.status == 200 and (tr.json or {}).get('ok') is True and (tr.json or {}).get('name'), tr.json)
kept = Path(A.state['app']) / 'petal-open-webui' / 'trails' / ((tr.json or {}).get('name') or 'none')
S.true('trail · kept 600 in her app data', kept.exists() and stat.S_IMODE(kept.stat().st_mode) == 0o600, kept)
S.eq('trail · only a trail is a trail', A.post('/api/v1/audio/petal-stream/trail', {'trail': {'kind': 'x'}}).status, 400)

sys.exit(S.done())

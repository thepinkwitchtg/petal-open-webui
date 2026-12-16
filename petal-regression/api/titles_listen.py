"""🧪 api · A62b · her listening comes first: while her voice says a reading is in flight, the titles that came due wait
(not one ask reaches the model), the lane says so · once it's over they go one at a time, each after its own quiet
stretch, never in a burst · her own ask never waits, and the title that waited behind it isn't written again · a voice
that doesn't count readings changes nothing (titles go as before) · the stand-in voice counts a real take by its own
clock and lets it go once heard"""

import atexit
import json
import sys
import time
import urllib.request
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from api import Api  # noqa: E402
from check import Suite  # noqa: E402
from env import PORTS  # noqa: E402
from turns import chat_for  # noqa: E402

S = Suite('api · titles wait while she listens')
A = Api()
atexit.register(A.knobs)  # however this suite ends, her voice's stand-in goes back to plain
QUIET_S = 5.0  # the polite guest's quiet stretch (PETAL_THANKS_QUIET_S, unset here)
TITLES = 'petal-open-webui/titles'


def send(cid: str, text: str) -> str:
    """her turn from a live page (a session): the reply runs in the background, and its end asks for a title look"""
    um = {'id': str(uuid.uuid4()), 'parentId': None, 'childrenIds': [], 'role': 'user', 'content': text,
          'timestamp': int(time.time()), 'models': ['stub']}
    aid = str(uuid.uuid4())
    r = A.post('/api/chat/completions', {'model': 'stub', 'chat_id': cid, 'id': aid, 'parent_id': None, 'user_message': um,
                                         'messages': [{'role': 'user', 'content': text}], 'stream': True,
                                         'session_id': 'stand-in-' + uuid.uuid4().hex[:10]}, timeout=60)
    assert r.status == 200, r
    for _ in range(120):
        m = (((A.get(f'/api/v1/chats/{cid}').json or {}).get('chat') or {}).get('history') or {}).get('messages', {})
        if (m.get(aid) or {}).get('done'):
            return aid
        time.sleep(0.25)
    raise AssertionError('the reply never finished')


def title_asks(mark: int, word: str | None = None) -> list:
    rows = [x for x in A.model_log(mark) if ((x.get('headers') or {}).get('User-Agent') or '').startswith(TITLES)]
    return [x for x in rows if word is None or word in json.dumps(x.get('body') or {})]


def status() -> dict:
    return A.get('/api/v1/petal/titles/status').json or {}


def settled(timeout: float = 60) -> dict:
    t0 = time.time()
    while time.time() - t0 < timeout:
        st = status()
        if not st.get('looking') and not st['lane']['queued'] and st['lane']['chat'] is None:
            return st
        time.sleep(0.25)
    return status()


def title_of(cid: str) -> str:
    return (A.get(f'/api/v1/chats/{cid}').json or {}).get('title')


# ── from a quiet lane: titles the suites before this one left due are written first (one at a time, each after its
# quiet stretch), so the lane's numbers below are this suite's own ──
A.knobs()
pre = settled(300)
S.true('before · the lane is quiet', not pre.get('looking') and not pre['lane']['queued'] and pre['lane']['chat'] is None,
       {'looking': pre.get('looking'), 'lane': pre['lane']})

# ── a reading in flight: the titles that come due wait ──
A.knobs(reading_now=1)
mark = A.model_mark()
chats = [chat_for(A, 'stub', 'a stand-in chat') for _ in range(3)]
for i, cid in enumerate(chats):
    send(cid, f'hello from listening chat {i}')
time.sleep(QUIET_S + 3)
st = status()
S.eq('listening · not one title asked of the model while she listens', len(title_asks(mark)), 0)
S.eq('listening · the lane says why: its head waits for her voice, two behind it',
     (st['lane']['waits'], st['lane']['queued'], st['looking'], st['listening']['reading']), ('her voice', 2, 3, True))
S.eq('listening · the chats keep their names meanwhile', [title_of(c) for c in chats], ['a stand-in chat'] * 3)

# ── it's over: one at a time, never a burst ──
released = time.time()
A.knobs()
st = settled(90)
asks = title_asks(mark, 'listening chat')
gaps = [round(b['at'] - a['at'], 2) for a, b in zip(asks, asks[1:])]
S.eq('after · each chat titled once', (len(asks), [title_of(c) for c in chats]), (3, ['A Small Pink Title'] * 3))
S.true('after · in the order they came due', [next((i for i in range(3) if f'listening chat {i}' in json.dumps(x['body'])), None)
                                                for x in asks] == [0, 1, 2], [json.dumps(x['body'])[:80] for x in asks])
S.true('after · one at a time: each after its own quiet stretch (never a burst)',
       len(gaps) == 2 and all(g >= QUIET_S - 0.5 for g in gaps) and bool(asks) and asks[0]['at'] - released >= QUIET_S - 0.5,
       {'first_after_s': round(asks[0]['at'] - released, 2) if asks else None, 'gaps_s': gaps})
S.eq('after · the lane is empty, the reading over', (st['lane']['chat'], st['lane']['queued'], st['listening']['reading']),
     (None, 0, False))

# ── her own ask never waits, and the title that waited behind it isn't written again ──
A.knobs(reading_now=1)
mark = A.model_mark()
mine = chat_for(A, 'stub', 'a stand-in chat')
send(mine, 'hello from her own ask')
time.sleep(1.5)
now = A.post(f'/api/v1/petal/titles/chat/{mine}/now', timeout=60)
for _ in range(60):
    if title_of(mine) == 'A Small Pink Title':
        break
    time.sleep(0.25)
S.eq('her ask · answered at once while she listens, and written', (now.status, (now.json or {}).get('state'),
                                                                    title_of(mine)), (200, 'writing', 'A Small Pink Title'))
S.eq('her ask · the quiet look still waits for her voice', status()['lane']['waits'], 'her voice')
A.knobs()
st = settled(60)
S.eq('her ask · once the reading is over, the waiting look finds it named already: one ask, one title',
     (len(title_asks(mark, 'hello from her own ask')), st['last']['state'] if st.get('last') else None),
     (1, 'not due'))

# ── a voice that doesn't count readings: titles go as before ──
A.knobs(reading='absent', reading_now=1)
mark = A.model_mark()
plain = chat_for(A, 'stub', 'a stand-in chat')
t0 = time.time()
send(plain, 'hello from a voice that cannot say')
for _ in range(80):
    if title_asks(mark, 'cannot say'):
        break
    time.sleep(0.25)
asks = title_asks(mark, 'cannot say')
S.true("can't say · titles go as before: asked after the quiet stretch, without waiting for a reading",
       len(asks) == 1 and asks[0]['at'] - t0 < QUIET_S + 6, round(asks[0]['at'] - t0, 2) if asks else None)
S.eq("can't say · the lane heard that her voice can't say", settled(30)['listening']['reading'], None)
A.knobs()

# ── the stand-in voice counts a real take by its own clock ──
VOICE = f"http://127.0.0.1:{PORTS['voice']}"


def voice_health() -> dict:
    with urllib.request.urlopen(f'{VOICE}/health', timeout=5) as r:
        return json.loads(r.read()).get('reading') or {}


def speak(group: str, text: str) -> None:
    req = urllib.request.Request(f'{VOICE}/v1/audio/speech', method='POST', data=json.dumps(
        {'input': text, 'voice': 'petal', 'response_format': 'wav'}).encode(),
        headers={'Content-Type': 'application/json', 'X-Petal-Group': group, 'User-Agent': 'petal-regression/titles'})
    with urllib.request.urlopen(req, timeout=30) as r:
        r.read()


A.knobs(pace={'petal': 15}, reading_margin_s=0.5)
speak('a62b-take', 'Fifteen letters a second, about three seconds of her voice to hear.')  # ~4.5 s of audio
during = voice_health()
time.sleep(5.5)
after = voice_health()
speak('a62b-heard', 'A short line she hears.')
req = urllib.request.Request(f'{VOICE}/v1/petal/groups/a62b-heard/heard', method='PUT', data=b'x',
                             headers={'Content-Type': 'audio/mpeg'})
urllib.request.urlopen(req, timeout=5).read()
S.eq("stand-in · a take is a reading until its audio is heard, then it's over · heard ends one at once",
     (during.get('now'), after.get('now'), voice_health().get('now')), (1, 0, 0))
A.knobs()

sys.exit(S.done())

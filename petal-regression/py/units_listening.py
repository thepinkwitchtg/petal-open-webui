"""🧪 py · A62b · her listening comes first: what the voice's health says (a reading in flight · none · can't say: no
count, a bad count, an error, a slow voice, away, not on this machine · her own gate's answer today) · the polite
guest waits while she listens, and her listening never spends its patience (up to its own ceiling) · the titles' lane:
one title at a time, first come first written, a cancelled waiter never jams it, another OWUI process's lane waited
for · the lane's head asks her voice and says so once"""

import asyncio
import json
import os
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from env import isolate  # noqa: E402

ROOT = isolate('units-listening')
from check import Suite  # noqa: E402

S = Suite('py · units-listening')

from open_webui.utils import petal_listening as L  # noqa: E402
from open_webui.utils import petal_thanks as T  # noqa: E402
from open_webui.utils import petal_titles as TT  # noqa: E402


# ── what the voice's health says ──
S.eq('health · a reading in flight', L.from_health({'reading': {'now': 2, 'since': 1.5}}),
     (True, {'readings': 2, 'since': 1.5}))
S.eq('health · none in flight', L.from_health({'reading': {'now': 0, 'since': None}})[0], False)
HER_GATE = {"status": "ok", "gate": "0.7.0", "mode": "chat", "floor": {"state": "closed", "why": "absent", "via": None,
            "left_s": 0}, "floor_version": "floor-2", "voice_behind": True, "gentle_stop": False}
S.eq("health · her gate today doesn't count readings: it can't say (titles go as before)",
     L.from_health(HER_GATE), (None, {'why': 'the voice does not count readings'}))
S.eq('health · anything but a whole count ≥ 0 can\'t say',
     [L.from_health({'reading': {'now': v}})[0] for v in (-1, True, '2', 1.5, None)] + [L.from_health(x)[0] for x in
                                                                                         (None, [], 'ok', {'reading': 3})],
     [None] * 9)


# ── her voice, asked over the wire ──
class Voice(BaseHTTPRequestHandler):
    answer: dict = {'status': 200, 'body': {}, 'delay': 0.0}
    agents: list = []

    def do_GET(self):  # noqa: N802
        Voice.agents.append(self.headers.get('User-Agent'))
        a = Voice.answer
        if a['delay']:
            time.sleep(a['delay'])
        body = a['body'] if isinstance(a['body'], (bytes, str)) else json.dumps(a['body'])
        body = body.encode() if isinstance(body, str) else body
        try:
            self.send_response(a['status'])
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def log_message(self, *_):
        pass


srv = ThreadingHTTPServer(('127.0.0.1', 0), Voice)
threading.Thread(target=srv.serve_forever, daemon=True).start()
PORT = srv.server_address[1]
os.environ['PETAL_VOICE_BOX_URL'] = f'http://127.0.0.1:{PORT}'


def ask(answer: dict):
    Voice.answer = {'status': 200, 'body': {}, 'delay': 0.0, **answer}
    t0 = time.monotonic()
    out = asyncio.run(L.reading())
    return out, time.monotonic() - t0


S.eq('wire · reading', ask({'body': {'reading': {'now': 1, 'since': 10}}})[0], True)
S.eq('wire · it names itself at the voice', Voice.agents[-1], 'petal-open-webui/listening')
st = L.status()
S.eq('wire · status keeps what it said', (st['reading'], st['readings'], st['since']), (True, 1, 10.0))
S.eq('wire · none', ask({'body': {'reading': {'now': 0}}})[0], False)
S.eq("wire · her gate's answer today: can't say", ask({'body': HER_GATE})[0], None)
S.eq("wire · an error can't say", ask({'status': 503, 'body': {'reading': {'now': 1}}})[0], None)
S.eq("wire · words that aren't json can't say", ask({'body': 'not json'})[0], None)
slow, took = ask({'body': {'reading': {'now': 1}}, 'delay': 3.0})
S.true("wire · a voice slower than its timeout can't say, and isn't waited for", slow is None and took < 2.6, took)
os.environ['PETAL_VOICE_BOX_URL'] = 'http://127.0.0.1:9'  # nothing listens there
S.eq("wire · away: can't say", asyncio.run(L.reading()), None)
hits = len(Voice.agents)
os.environ['PETAL_VOICE_BOX_URL'] = 'http://example.org:8100'
S.eq("wire · not on this machine: can't say, and never asked", (asyncio.run(L.reading()), len(Voice.agents) - hits,
                                                                 L.status()['why']),
     (None, 0, 'her voice is not on this machine'))
os.environ['PETAL_VOICE_BOX_URL'] = f'http://127.0.0.1:{PORT}'


# ── the polite guest, while she listens ──
async def _models(*_a, **_k):
    return {'m': {}}


async def _base(*_a, **_k):
    return None


async def _no(*_a, **_k):
    return False


async def _zero(*_a, **_k):
    return 0


from open_webui.utils import petal_gentle_stop  # noqa: E402

T._models, T._live_stop, T._owui_busy = _models, _no, _zero
petal_gentle_stop.petal_base_url = _base
T.QUIET_S, T.POLL_S, T.PATIENCE_S = 0.3, 0.05, 0.5


def guest(held=None, free=0.0):
    t0 = time.monotonic()
    ok = asyncio.run(T._wait_quiet(None, None, None, 'm', held=held, held_free_s=free))
    return ok, time.monotonic() - t0


S.true('guest · nothing holds: quiet after its stretch', (lambda r: r[0] is True and 0.28 < r[1] < 0.6)(guest()))


def listening_for(s: float):
    t0 = time.monotonic()
    calls = {'n': 0}

    async def held(_session):
        calls['n'] += 1
        return time.monotonic() - t0 < s

    return held, calls


held, calls = listening_for(1.2)
ok, took = guest(held, free=60)
S.true('guest · she listens 1.2 s: it waits it out, then its quiet stretch (patience 0.5 s never spent)',
       ok is True and took >= 1.45 and calls['n'] > 5, (ok, round(took, 2), calls))
held, _ = listening_for(60)
ok, took = guest(held, free=0.4)
S.true("guest · past her listening's ceiling the wait spends patience again, and it gives up",
       ok is False and 0.85 <= took < 1.6, (ok, round(took, 2)))
flips = iter([False] * 4 + [True] + [False] * 400)


async def flicker(_session):
    return next(flips)


ok, took = guest(flicker, free=60)
S.true('guest · a reading mid-stretch starts the quiet stretch over', ok is True and took >= 0.3 + 4 * 0.05, round(took, 2))


async def _stopped(*_a, **_k):
    return True


T._live_stop = _stopped
held, calls = listening_for(60)
T.PATIENCE_S = 0.2
ok, took = guest(held, free=60)
S.eq('guest · while Petal is tucked in, her voice is never asked (and the gentle stop is not free time)',
     (ok, calls['n']), (False, 0))
T._live_stop, T.PATIENCE_S = _no, 0.5


# ── the lane ──
async def lane_run(n: int, hold: float):
    seen, live, peak, queued = [], {'n': 0}, {'n': 0}, []

    async def one(i):
        async with TT._Lane(f'chat-{i:02d}-xxxx'):
            live['n'] += 1
            peak['n'] = max(peak['n'], live['n'])
            seen.append(i)
            await asyncio.sleep(hold / 2)
            queued.append(TT._LANE['queued'])  # mid-way: everyone who came after it waits behind
            await asyncio.sleep(hold / 2)
            live['n'] -= 1

    tasks = []
    for i in range(n):
        tasks.append(asyncio.create_task(one(i)))
        await asyncio.sleep(0.01)
    await asyncio.gather(*tasks)
    return seen, peak['n'], queued


seen, peak, queued = asyncio.run(lane_run(4, 0.1))
S.eq('lane · one title at a time, first come first written', (seen, peak), ([0, 1, 2, 3], 1))
S.eq('lane · it counts who waits behind', queued[0], 3)
S.eq('lane · its file stays hers', oct((TT.store() / '.lane.lock').stat().st_mode & 0o777), '0o600')


async def cancelled():
    order = []

    async def holder():
        async with TT._Lane('holder-xxxxxxx'):
            order.append('holder')
            await asyncio.sleep(0.2)

    async def waiter(name):
        async with TT._Lane(f'{name}-xxxxxxxx'):
            order.append(name)

    h = asyncio.create_task(holder())
    await asyncio.sleep(0.02)
    w1 = asyncio.create_task(waiter('gone'))
    await asyncio.sleep(0.02)
    w2 = asyncio.create_task(waiter('next'))
    await asyncio.sleep(0.02)
    w1.cancel()
    await asyncio.gather(h, w2, return_exceptions=True)
    return order, TT._LANE['queued'], TT._LANE['chat']


S.eq('lane · a cancelled waiter never jams it', asyncio.run(cancelled()), (['holder', 'next'], 0, None))

HOLD = """
import fcntl, sys, time
f = open(sys.argv[1], 'a+')
fcntl.flock(f.fileno(), fcntl.LOCK_EX)
print('held', flush=True)
time.sleep(float(sys.argv[2]))
"""
other = subprocess.Popen([sys.executable, '-c', HOLD, str(TT.store() / '.lane.lock'), '1.0'], stdout=subprocess.PIPE,
                         text=True)
other.stdout.readline()


async def across():
    t0 = time.monotonic()
    async with TT._Lane('across-xxxxxxx'):
        return time.monotonic() - t0


waited = asyncio.run(across())
other.wait(timeout=10)
S.true("lane · another OWUI process's lane is waited for", 0.7 <= waited < 2.0, round(waited, 2))


# ── the lane's head asks her voice ──
Voice.answer = {'status': 200, 'body': {'reading': {'now': 1}}, 'delay': 0.0}
held_before = TT._LANE['held']


async def head():
    f = TT._her_listening('headchat-xxxxxx')
    answers = [await f(None) for _ in range(3)]
    return answers, TT._LANE['waits']


answers, waits = asyncio.run(head())
S.eq("lane · its head hears her voice reading, and says it once", (answers, waits, TT._LANE['held'] - held_before),
     ([True, True, True], 'her voice', 1))
Voice.answer = {'status': 200, 'body': HER_GATE, 'delay': 0.0}
answers, waits = asyncio.run(head())
S.eq("lane · a voice that can't say holds nothing", (answers, waits), ([False, False, False], 'quiet'))
st = TT.status()
S.true('status · the lane and what her voice said, numbers only',
       set(st['lane']) == {'queued', 'chat', 'waits', 'since', 'through', 'held'} and st['listening']['reading'] is None
       and st['lane']['through'] >= 6, st)

srv.shutdown()
sys.exit(S.done())

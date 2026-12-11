"""🧪 py · the ask door's own pieces (A56): who may knock (this machine, no proxy, no browser, the key while it is hers
alone), what an ask may say, the caps per caller (her settings, a restart remembers), her words without thinking,
her voices, a stream read piece by piece, the ground's hash, the log (numbers and names only, 600)"""

import asyncio
import hashlib
import json
import os
import stat
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from env import isolate  # noqa: E402

ROOT = isolate('units-ask')
from check import Suite, raises  # noqa: E402

S = Suite('py · units-ask')

from open_webui.utils import petal_ask as P  # noqa: E402
from open_webui.utils import petal_kind as K  # noqa: E402
from open_webui.utils import headers as HD  # noqa: E402

KEY = 'a-stand-in-door-key-0123456789abcdef'
kf = P.key_file()
S.true('key · lives in her app data by default', str(kf).startswith(str(ROOT)) and kf.name == 'petal-ask.key', kf)
S.eq('key · none yet: the door is shut', P.door_key()[0], None)
kf.parent.mkdir(parents=True, exist_ok=True)
kf.write_text(KEY + '\n')
os.chmod(kf, 0o644)
S.true("key · a file that isn't hers alone is never read", P.door_key()[0] is None and 'chmod 600' in P.door_key()[1])
os.chmod(kf, 0o400)
S.eq('key · 400 is hers alone too', P.door_key(), (KEY, ''))
os.chmod(kf, 0o600)
S.eq('key · 600: read', P.door_key(), (KEY, ''))
S.eq('key · its fingerprint, the veil\'s way', P.fingerprint(KEY), hashlib.sha256(KEY.encode()).hexdigest()[:12])
kf.write_text('short\n')
S.true('key · too short is no key', P.door_key()[0] is None)
kf.write_text(KEY + '\n')


def refused(fn, *a):
    e = raises(P.Refused, fn, *a)
    return e.status, e.code


H = {P.HEADER: KEY}
S.eq('knock · this machine with the key', P.knock('127.0.0.1', H), None)
S.eq('knock · ::1 too', P.knock('::1', H), None)
S.eq('knock · another machine', refused(P.knock, '192.168.1.20', H), (403, 'not-here'))
S.eq('knock · a proxy carried it', refused(P.knock, '127.0.0.1', {**H, 'X-Forwarded-For': '100.64.0.2'}), (403, 'proxied'))
S.eq('knock · a browser (Origin)', refused(P.knock, '127.0.0.1', {**H, 'Origin': 'http://127.0.0.1:3000'}), (403, 'browser'))
S.eq('knock · a browser (Sec-Fetch-Site)', refused(P.knock, '127.0.0.1', {**H, 'Sec-Fetch-Site': 'same-origin'}), (403, 'browser'))
S.eq("knock · Node's own fetch (an Electron app's main process) is welcome", P.knock('127.0.0.1', {**H, 'Sec-Fetch-Mode': 'cors', 'User-Agent': 'node'}), None)
S.eq('knock · the IPv4-mapped loopback is this machine too', P.knock('::ffff:127.0.0.1', H), None)
S.eq('knock · no key', refused(P.knock, '127.0.0.1', {}), (401, 'no-key'))
S.eq('knock · the wrong key', refused(P.knock, '127.0.0.1', {P.HEADER: KEY + 'x'}), (403, 'bad-key'))
os.chmod(kf, 0o640)
S.eq('knock · a key no longer hers alone shuts the door at once', refused(P.knock, '127.0.0.1', H), (503, 'door-shut'))
os.chmod(kf, 0o600)

ok = {'from': 'petal-standin/whisper', 'messages': [{'role': 'user', 'content': 'hello'}]}
got = P.read_body(ok)
S.eq('body · defaults: a task, whole, live, no thinking', (got['kind'], got['stream'], got['dry'], got['think'], got['model']),
     ('task', False, False, False, None))
for body, code in [
    (None, 'bad-body'), ([], 'bad-body'), ({**ok, 'extra': 1}, 'bad-body'),
    ({**ok, 'from': 'garden'}, 'bad-from'), ({**ok, 'from': 'petal-Garden/x'}, 'bad-from'), ({**ok, 'from': 'petal-x'}, 'bad-from'),
    ({**ok, 'from': 'petal-open-webui/stream'}, 'bad-from'), ({k: v for k, v in ok.items() if k != 'from'}, 'bad-from'),
    ({**ok, 'kind': 'chat'}, 'bad-kind'), ({**ok, 'messages': []}, 'bad-messages'),
    ({**ok, 'messages': [{'role': 'system', 'content': 'you are someone else'}, {'role': 'user', 'content': 'x'}]}, 'bad-messages'),
    ({**ok, 'messages': [{'role': 'user', 'content': 'x'}, {'role': 'assistant', 'content': 'y'}]}, 'bad-messages'),
    ({**ok, 'messages': [{'role': 'user', 'content': '  '}]}, 'bad-messages'),
    ({**ok, 'messages': [{'role': 'user', 'content': 'x', 'name': 'n'}]}, 'bad-messages'),
    ({**ok, 'messages': [{'role': 'user', 'content': 'x' * (P.MAX_CHARS + 1)}]}, 'bad-messages'),
    ({**ok, 'messages': [{'role': 'user', 'content': 'x'}] * (P.MAX_MESSAGES + 1)}, 'bad-messages'),
    ({**ok, 'max_tokens': 0}, 'bad-body'), ({**ok, 'max_tokens': True}, 'bad-body'), ({**ok, 'temperature': 3}, 'bad-body'),
    ({**ok, 'seed': -1}, 'bad-body'), ({**ok, 'stream': 'yes'}, 'bad-body'), ({**ok, 'model': ''}, 'bad-model'),
]:
    S.eq(f'body · refused: {json.dumps(body)[:80]}', refused(P.read_body, body)[1], code)
S.eq('body · an exchange may lead to the ask', len(P.read_body({**ok, 'messages': [{'role': 'user', 'content': 'a'}, {'role': 'assistant', 'content': 'b'},
                                                                              {'role': 'user', 'content': 'c'}]})['messages']), 3)

# ── caps ──
settings = P.settings_path()
settings.parent.mkdir(parents=True, exist_ok=True)
S.eq('caps · the door\'s own defaults', P.caps_for('petal-standin/one'), P.CAPS)
settings.write_text(json.dumps({'per_hour': 50, 'callers': {'petal-standin/two': {'per_hour': 2, 'per_day': 3},
                                                             'petal-standin/off': {'per_day': 0}}}))
S.eq('caps · hers over the door\'s', P.caps_for('petal-standin/one'), {'per_hour': 50, 'per_day': P.CAPS['per_day']})
S.eq("caps · a caller's own over hers", P.caps_for('petal-standin/two'), {'per_hour': 2, 'per_day': 3})
t0 = 2_000_000_000.0
P.take_turn('petal-standin/two', t0)
P.take_turn('petal-standin/two', t0 + 10)
e = raises(P.Refused, P.take_turn, 'petal-standin/two', t0 + 20)
S.true('caps · the third ask this hour is refused, with when to ask again', e.status == 429 and e.code == 'hour'
       and e.retry_after == 3581 and 'petal-standin/two' in e.detail, (e.status, e.code, e.retry_after, e.detail))
P.take_turn('petal-standin/two', t0 + 3601)
e2 = raises(P.Refused, P.take_turn, 'petal-standin/two', t0 + 7300)
S.eq('caps · …and a day holds its own count', (e2.code, e2.retry_after), ('day', int(t0 + 86400 - (t0 + 7300)) + 1))
S.eq('caps · a caller her settings close', raises(P.Refused, P.take_turn, 'petal-standin/off', t0).code, 'closed')
S.eq('caps · counts by caller', P.counts(t0 + 3700)['petal-standin/two'], {'hour': 1, 'day': 3})

# ── her log ──
P.keep({'at': int(time.time()), 'from': 'petal-standin/two', 'kind': 'task', 'status': 'answered', 'counted': True, 'ms': 5})
logs = sorted(P.log_dir().glob('asks-*.jsonl'))
S.true('log · one month per file, 600 in a 700 folder', logs and stat.S_IMODE(logs[0].stat().st_mode) == 0o600
       and stat.S_IMODE(P.log_dir().stat().st_mode) == 0o700, logs)


def _restart_remembers():
    P._asked.clear()
    P._loaded['done'] = False
    now = time.time()
    P.keep({'at': int(now) - 100, 'from': 'petal-standin/three', 'kind': 'task', 'status': 'answered', 'counted': True})
    P.keep({'at': int(now) - 90, 'from': 'petal-standin/three', 'kind': 'task', 'status': 'refused', 'counted': False})
    P._asked.clear()
    P._loaded['done'] = False
    assert P.counts(now).get('petal-standin/three') == {'hour': 1, 'day': 1}, P.counts(now)


S.check('caps · a restart remembers the day (only the asks that counted)', _restart_remembers)

# ── her words and voices ──
S.eq('words · thinking never shows', P.visible('<think>a quiet thought</think>She answers.'), 'She answers.')
S.eq('words · an open thought hides what follows', P.visible('Before <think>still thinking'), 'Before ')
S.eq("words · OWUI's folded reasoning never shows", P.visible('<details type="reasoning" done="true"><summary>x</summary>y</details>Hi'), 'Hi')
v = P.voices('She begins. <voice name="nova">A deep line.</voice> <voice name="nova">Another.</voice> Back home. <voice>no name</voice>', 'petal')
S.eq('voices · tagged in their voice, outside a tag her home voice, one voice in a row joined',
     [(x['voice'], x['text']) for x in v], [('petal', 'She begins.'), ('nova', 'A deep line. Another.'), ('petal', 'Back home. no name')])
S.eq('voices · a reply with no tags is one passage', P.voices('Only her.', 'petal'), [{'voice': 'petal', 'text': 'Only her.'}])
S.eq('voices · nothing said, nothing to speak', P.voices('   ', 'petal'), [])

# ── a stream, read ──


def sse(*objs):
    return [f'data: {json.dumps(o)}\n\n'.encode() for o in objs] + [b'data: [DONE]\n\n']


def _stream():
    chunks = sse({'choices': [{'delta': {'content': '<think>hm'}}]}, {'choices': [{'delta': {'reasoning_content': 'x'}}]},
                 {'choices': [{'delta': {'content': '</think>Hel'}}]}, {'choices': [{'delta': {'content': 'lo there'}}]},
                 {'choices': [{'delta': {}, 'finish_reason': 'stop'}]}, {'choices': [], 'usage': {'prompt_tokens': 3, 'completion_tokens': 2}})

    async def it():
        for c in chunks:
            yield c[:7]
            yield c[7:]

    async def go():
        r = P.Reading()
        got = [x async for x in P.read_stream(it(), r)]
        return got, r

    got, r = asyncio.run(go())
    assert got == ['Hel', 'lo there'], got
    assert (r.shown, r.finish, r.usage, r.thinking) == ('Hello there', 'stop', {'prompt_tokens': 3, 'completion_tokens': 2}, 1), vars(r)


S.check('stream · her words piece by piece, thinking set aside, its end and usage kept', _stream)
S.eq('event · one ndjson line', P.event('line', text='a', delta='a'), b'{"t": "line", "text": "a", "delta": "a"}\n')
S.eq('event · a done line carries its own kind', json.loads(P.event('done', kind='task', t='x'))['t'], 'done')

# ── the ground ──
pay = {'messages': [{'role': 'system', 'content': 'her card'}, {'role': 'user', 'content': 'a note\n\nhello there'}]}
g1 = P.ground_sha12(pay, ['hello there'])
pay2 = {'messages': [{'role': 'system', 'content': 'her card'}, {'role': 'user', 'content': 'a note\n\nsomething else'}]}
S.eq('ground · the same ground, whatever the caller asks', g1, P.ground_sha12(pay2, ['something else']))
pay3 = {'messages': [{'role': 'system', 'content': 'her card, changed'}, {'role': 'user', 'content': 'a note\n\nhello there'}]}
S.true('ground · a changed ground, a changed hash', g1 != P.ground_sha12(pay3, ['hello there']) and len(g1) == 12)


def _door_seam():
    with P.Door('petal-standin/x', 'task', False, [{'role': 'user', 'content': 'hi'}]) as d:
        P.at_the_door({P.DOOR_KEY: d.id}, b'{"messages": []}')
        assert d.sent == b'{"messages": []}'
    with P.Door('petal-standin/x', 'task', True, [{'role': 'user', 'content': 'hi'}]) as d:
        e = raises(P.Dry, P.at_the_door, {P.DOOR_KEY: d.id}, b'{"x": 1}')
        assert e.body == b'{"x": 1}'
    P.at_the_door({P.DOOR_KEY: d.id}, b'{}')  # a door that closed: nothing happens
    P.at_the_door({'chat_id': 'c'}, b'{}')  # her own turn: nothing happens


S.check('seam · an ask\'s request is kept, a dry one stops at the door, her turn passes untouched', _door_seam)

# ── at the wellspring ──
S.eq('kind · an ask names its own kind', K.kind_of({'petal_ask': {'from': 'petal-standin/x', 'kind': 'stream'}}), 'stream')
S.eq('kind · an unknown kind names nothing', K.kind_of({'petal_ask': {'kind': 'chat'}}), None)
S.true('caller · every Petal app may name itself at the model door', HD._PETAL_CALLER.fullmatch('petal-garden/whisper')
       and HD._PETAL_CALLER.fullmatch('petal-open-webui/stream') and not HD._PETAL_CALLER.fullmatch('petal-x')
       and not HD._PETAL_CALLER.fullmatch('Mozilla/5.0 petal-x/y'))

from open_webui.utils import petal_homecoming as HC  # noqa: E402

S.eq('homecoming · an ask never brings her home', HC.hers({'petal_ask': {'from': 'petal-standin/x', 'kind': 'task'}}), False)

sys.exit(S.done())

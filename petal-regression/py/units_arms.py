"""🧪 py · the arms ask the moment (A60): the decision service's client (where it lives, its answers, said once), an
arm drawn with its answer (the strength it tries, home at 0, a check, who chose), the global search while it's away or
slow, the search learning from every arm that pulled (never from home), what every reply wore (`wore`), each sibling
keeping its own stamp, a page's save never dropping it · on stand-ins: a decision service in a thread, a shelf of one
♡'d string (its card ending at 0.3), her throwaway app data"""

import asyncio
import json
import logging
import os
import random
import socket
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from env import HERE, isolate  # noqa: E402

ROOT = isolate('units-arms')
sys.path.insert(0, str(HERE / 'replica'))
import stand_decide  # noqa: E402
import standins  # noqa: E402
from check import Suite  # noqa: E402

S = Suite('py · units-arms')

from open_webui.utils import petal_arms  # noqa: E402
from open_webui.utils import petal_decide as D  # noqa: E402
from open_webui.utils import petal_pick as P  # noqa: E402


class Catch(logging.Handler):
    """what the client said in the log (said once: counted here)"""

    def __init__(self):
        super().__init__(logging.DEBUG)
        self.lines: list = []

    def emit(self, record):
        self.lines.append((record.levelname, record.getMessage()))

    def said(self, level: str, words: str) -> int:
        return sum(1 for lv, m in self.lines if lv == level and words in m)


CATCH = Catch()
_lg = logging.getLogger('open_webui.utils.petal_decide')
_lg.addHandler(CATCH)
_lg.setLevel(logging.DEBUG)


def free_port() -> int:
    s = socket.socket()
    s.bind(('127.0.0.1', 0))
    port = s.getsockname()[1]
    s.close()
    return port


PORT = free_port()
(ROOT / 'decide').mkdir(parents=True, exist_ok=True)
KNOBS, LOG = ROOT / 'decide' / 'knobs.json', ROOT / 'decide' / 'asks.jsonl'
SRV = stand_decide.serve(PORT, str(KNOBS), str(LOG))
URL = f'http://127.0.0.1:{PORT}'


def knobs(**k):
    KNOBS.write_text(json.dumps(k))


def logged(path: str = '/ask') -> list:
    if not LOG.exists():
        return []
    return [x for x in (json.loads(line) for line in LOG.read_text().splitlines() if line.strip()) if x['path'] == path]


def env(**k):
    for key, v in k.items():
        if v is None:
            os.environ.pop(key, None)
        else:
            os.environ[key] = v


run = asyncio.run

# ── 🚪 where it lives: loopback only, `off` honoured ─────────────────────────────────────────────────────────────────
env(PETAL_DECIDE_URL=None)
S.eq('where · unset: the rig default (:8800)', D.where(), ('http://127.0.0.1:8800', None))
for raw, want in [('off', None), ('', None), ('http://10.0.0.5:8800', None), ('http://example.test:8800', None),
                  ('ftp://127.0.0.1:8800', None), ('not a url', None), ('http://localhost:8800/', 'http://localhost:8800'),
                  ('http://[::1]:8800', 'http://[::1]:8800'), ('http://127.0.0.2:9', 'http://127.0.0.2:9')]:
    env(PETAL_DECIDE_URL=raw)
    S.eq(f'where · {raw!r}', D.where()[0], want)
env(PETAL_DECIDE_URL='http://10.0.0.5:8800')
S.true('where · not on this machine: refused, and why', 'never leave' in (D.where()[1] or ''), D.where())
env(PETAL_DECIDE_TIMEOUT_S='abc')
S.eq('timeout · a bad value: 1.5 s', D.timeout_s(), 1.5)
env(PETAL_DECIDE_TIMEOUT_S='999')
S.eq('timeout · never past 30 s', D.timeout_s(), 30.0)
env(PETAL_DECIDE_TIMEOUT_S=None, PETAL_DECIDE_URL=URL)

# ── 🗣️ its answers, as an arm takes them ───────────────────────────────────────────────────────────────────────────
for raw, want in [
    ({'value': 0.1234, 'decision_id': 'a'}, {'value': 0.123, 'decision_id': 'a'}),
    ({'value': 0}, {'value': 0.0}),
    ({'value': 0.2, 'check': True}, {'value': 0.2}),  # a check it can't be told about is a try
    ({'value': 0.2, 'check': True, 'decision_id': 'd'}, {'value': 0.2, 'decision_id': 'd', 'check': True}),
    ({'value': 0.2, 'check': 'yes', 'decision_id': 'd'}, {'value': 0.2, 'decision_id': 'd'}),
    ({'value': 0.2, 'by': 'tide'}, {'value': 0.2, 'by': 'tide'}),
    ({'value': 0.2, 'by': 'Tide!'}, {'value': 0.2}),
    ({'value': 0.2, 'by': 'search'}, {'value': 0.2}),  # its word never passes for another chooser
    ({'value': 0.2, 'decision_id': 'x' * 121}, {'value': 0.2}),
]:
    S.eq(f'answer · {json.dumps(raw)[:60]}', D.answer_of(raw)[0], want)
for raw in [{'error': 'down', 'value': 0.2}, {'value': -0.1}, {'value': True}, {'value': float('nan')}, {'value': '0.2'},
            {}, None, 'a string', [0.2]]:
    S.eq(f'answer · refused: {raw!r}'[:70], D.answer_of(raw)[0], None)
S.eq('answer · a fallback answer says why', D.answer_of({'error': 'down'})[1], 'said down')
for raw, want in [({'renewed': True}, 'renewed'), ({'confirmed': True}, 'confirmed'), ({'said': 'noted'}, 'noted'),
                  ({'result': 'confirmed'}, 'confirmed'), ('renewed', 'renewed'), ({}, 'noted'), (None, 'noted')]:
    S.eq(f'told · {raw!r}', D.said_of(raw), want)

# ── 🌙 the moment: her message, the turns before it newest first, text only ────────────────────────────────────────
mo = D.moment_of('her words now', ['the turn just before', '', None, 'two before', 'three', 'four', 'five', 'six', 'seven'])
S.eq('moment · newest first, at most 6, nothing empty', mo,
     {'latest': 'her words now', 'turns': ['the turn just before', 'two before', 'three', 'four', 'five', 'six']})
S.eq('moment · a very long message keeps its tail', len(D.moment_of('x' * 70000 + 'END', [])['latest']), D.LATEST_CHARS)
S.true('moment · …its tail', D.moment_of('x' * 70000 + 'END', [])['latest'].endswith('END'))
S.eq('moment · a turn keeps its tail', len(D.moment_of('', ['y' * 20000])['turns'][0]), D.TURN_CHARS)
S.eq('text · tool calls and their results left out',
     D.text_of({'role': 'assistant', 'content': 'before <details type="tool_calls" done="true">\n<summary>x</summary>\nresult\n</details> after'}),
     'before   after')
S.eq('text · a message in parts: its words', D.text_of({'content': [{'type': 'text', 'text': 'in parts'}, {'type': 'image_url'}]}), 'in parts')
S.eq('text · not a message', D.text_of(None), '')
S.eq('moment · no chat: her words alone', run(D.moment_for({'user_message': {'content': 'just her', 'parentId': 'p'},
                                                             'chat_id': 'temporary:x'})), {'latest': 'just her', 'turns': []})
S.eq('moment · nothing at all', run(D.moment_for(None)), {'latest': '', 'turns': []})

# ── 🔮 asking it: an answer, away and back (said once each way), slow, a fallback answer, junk ─────────────────────
MO = {'latest': 'a stand-in moment', 'turns': ['the turn before']}
knobs(mode='value', value=0.12)
got = run(D.ask('pull:string:rose-thread', MO))
S.true('ask · it answers a strength and its decision', got and got['value'] == 0.12 and str(got.get('decision_id', '')).startswith('stand-'), got)
S.eq('ask · what it hears: the dial, the purpose, the moment (nothing else)', logged()[-1]['body'],
     {'dial': 'pull:string:rose-thread', 'purpose': 'try', 'moment': MO})
knobs(mode='away')
S.eq('ask · away: the search chooses', (run(D.ask('pull:string:rose-thread', MO)), run(D.ask('pull:string:rose-thread', MO))), (None, None))
S.eq('ask · away, said once', CATCH.said('WARNING', 'is away (answered 503)'), 1)
S.true('ask · away, in its status', D.status()['away'] == 'answered 503' and D.status()['since'], D.status())
knobs(mode='value', value=0.2)
S.eq('ask · back', (run(D.ask('pull:string:rose-thread', MO)) or {}).get('value'), 0.2)
S.eq('ask · back, said once (with how many the search chose meanwhile)', CATCH.said('INFO', 'answers again (the global search chose 2 meanwhile)'), 1)
S.eq('ask · back, its status clear', D.status()['away'], None)
env(PETAL_DECIDE_TIMEOUT_S='0.3')
knobs(mode='slow', sleep=1.5)
t0 = time.monotonic()
slow = run(D.ask('pull:string:rose-thread', MO))
took = time.monotonic() - t0
S.true('ask · slow: never waited past its timeout', slow is None and took < 1.0, (slow, took))
S.eq('ask · slow, said once', CATCH.said('WARNING', 'is away (slow: no answer in 0.3 s)'), 1)
env(PETAL_DECIDE_TIMEOUT_S=None)
for mode in ('error', 'junk', 'below'):
    knobs(mode=mode)
    S.eq(f'ask · {mode}: the search chooses', run(D.ask('pull:string:rose-thread', MO)), None)
S.eq('ask · still away: nothing said again', sum(1 for lv, m in CATCH.lines if lv == 'WARNING' and 'is away' in m), 2)
env(PETAL_DECIDE_URL='http://127.0.0.1:9')
S.eq('ask · nobody listening: the search chooses', run(D.ask('pull:string:rose-thread', MO)), None)
env(PETAL_DECIDE_URL='off')
n_before = len(logged())
S.eq('ask · off: nothing asked', (run(D.ask('pull:string:rose-thread', MO)), len(logged())), (None, n_before))
env(PETAL_DECIDE_URL=URL)
knobs(mode='value', value=0.12)
run(D.ask('pull:string:rose-thread', MO))
S.eq('ask · away kinds kept apart from her words (status numbers only)', sorted(D.status()),
     ['answered', 'asked', 'away', 'by_search', 'on', 'since', 'told'])

# ── 📨 telling a check ────────────────────────────────────────────────────────────────────────────────────────────
OUT = {'pull': {'strings': {'rose-thread': 0.1}, 'strength': 1, 'tag': 'm-a'}, 'strength': 0.1, 'won': 'plain'}
knobs(mode='value', tell='renewed')
S.eq('tell · renewed', run(D.tell('stand-1', OUT)), 'renewed')
S.eq('tell · what it hears: the decision and how it went', logged('/tell')[-1]['body'], {'decision_id': 'stand-1', 'outcome': OUT})
knobs(mode='value', tell='confirmed')
S.eq('tell · confirmed', run(D.tell('stand-2', OUT)), 'confirmed')
knobs(mode='value', tell='away')
S.eq('tell · away: untold', (run(D.tell('stand-3', OUT)), run(D.tell('stand-4', OUT))), (None, None))
S.eq('tell · away, said once', CATCH.said('WARNING', 'a check could not be told (answered 503)'), 1)
knobs(mode='value', tell='noted')
S.eq('tell · back', run(D.tell('stand-5', OUT)), 'noted')
S.eq('tell · back, said once', CATCH.said('INFO', 'checks are told again'), 1)

# ── 🍒 the arm drawn with its answer ──────────────────────────────────────────────────────────────────────────────
standins.install_shelf(ROOT / 'app')
PULL = standins.SHELF_STRING


def pending() -> dict:
    try:
        return json.loads((petal_arms.home() / 'arms-search.json').read_text()).get('pending') or {}
    except (OSError, ValueError):
        return {}


steer, what, why, extra = P._choose(PULL, ['a1', 'b1'], 1, random.Random(1), {'value': 0.12, 'decision_id': 'd1'})
S.eq('choose · the moment\'s strength, played as her card plays it', steer, {'strings': {PULL: 0.12}, 'strength': 1})
S.eq('choose · what it records', what, {'name': 'rose thread', 'kind': 'string', 'id': PULL, 'strength': 0.12})
S.eq('choose · who chose: the moment', extra, {'by': D.BY_ASKED, 'decision_id': 'd1'})
S.true('choose · the search remembers the try (it learns from every arm that pulled)',
       pending().get('a1', {}).get('m') == 0.12 and pending().get('a1', {}).get('by') == D.BY_ASKED, pending().get('a1'))
steer, what, why, extra = P._choose(PULL, ['a2', 'b2'], 0, random.Random(1), {'value': 0})
S.eq('choose · home: nothing pulls', (steer, what, extra),
     (None, {'name': 'rose thread', 'kind': 'string', 'id': PULL, 'strength': 0}, {'by': D.BY_ASKED, 'home': True}))
S.true('choose · home: the search never learns from it', 'a2' not in pending() and 'b2' not in pending(), pending())
steer, what, why, extra = P._choose(PULL, ['a3', 'b3'], 0, random.Random(1), {'value': 0.45})
S.eq('choose · past her card\'s end: the card wins, what it asked kept', (steer, what.get('strength'), what.get('asked')),
     ({'strings': {PULL: 0.3}, 'strength': 1}, 0.3, 0.45))
steer, what, why, extra = P._choose(PULL, ['a4', 'b4'], 0, random.Random(1), {'value': 0.003})
S.true('choose · a whisper of a pull plays, the search leaves it (below its smallest try)',
       steer == {'strings': {PULL: 0.003}, 'strength': 1} and 'a4' not in pending(), (steer, pending().get('a4')))
steer, what, why, extra = P._choose(PULL, ['a5', 'b5'], 0, random.Random(1), {'value': 0.2, 'by': 'tide', 'check': True, 'decision_id': 'd5'})
S.eq('choose · a check, and the service\'s own word', extra, {'by': 'tide', 'decision_id': 'd5', 'check': True})
steer, what, why, extra = P._choose(PULL, ['a6', 'b6'], 0, random.Random(1), None)
S.true('choose · away: the search chooses (inside her card) and says so', extra == {'by': P.BY_SEARCH}
       and petal_arms.MIN_TRY <= what['strength'] <= 0.3 and 'a6' in pending(), (extra, what))
S.eq('choose · a pull the shelf doesn\'t hold', P._choose('nobody-here', ['a7', 'b7'], 0, random.Random(1), {'value': 0.1})[0], None)


def frame_checks():
    async def go():
        home = {'side': 1, 'steer': None, 'what': {'name': 'rose thread', 'kind': 'string', 'id': PULL, 'strength': 0},
                'by': D.BY_ASKED, 'home': True, 'decision_id': 'd9', 'check': True}
        f = P.Frame(['fa', 'fb'], arm=home)
        assert f.arm is not None, 'a home arm is an arm'
        r1, r0 = f.record_for(1)['arm'], f.record_for(0)['arm']
        assert r1 == {'name': 'rose thread', 'kind': 'string', 'id': PULL, 'strength': 0, 'steered': True,
                      'by': D.BY_ASKED, 'decision_id': 'd9', 'check': True}, r1
        assert r0 == {**r1, 'steered': False}, r0
        assert f.steer_for({'petal_pick': {'slot': 1}}) is None and f.steer_for({'petal_pick': {'slot': 0}}) is None
        pulling = {'side': 0, 'steer': {'strings': {PULL: 0.1}, 'strength': 1},
                   'what': {'name': 'rose thread', 'kind': 'string', 'id': PULL, 'strength': 0.1}, 'by': P.BY_SEARCH}
        g = P.Frame(['ga', 'gb'], arm=pulling)
        assert g.steer_for({'petal_pick': {'slot': 0}}) == {'strings': {PULL: 0.1}, 'strength': 1, 'tag': 'ga'}
        assert g.steer_for({'petal_pick': {'slot': 1}}) is None
        assert g.record_for(0)['arm'].get('tag') == 'ga' and 'tag' not in g.record_for(1)['arm']
        assert g.record_for(1)['arm']['by'] == P.BY_SEARCH and 'decision_id' not in g.record_for(1)['arm']
        assert P.Frame(['ha', 'hb'], arm={'side': 0, 'steer': None, 'what': {}}).arm is None, 'no steer and not home: no arm'
        return 'home and pulling arms recorded'

    return asyncio.run(go())


S.check('frame · a home arm: both sides plain, 0 on both, no tag, its chooser and its check on both', frame_checks)


def own_stamp():
    async def go():
        f = P.Frame(['oa', 'ob'])
        first, second = {}, {}
        await f.offer({'messages': []}, {'chat_id': 'temporary:x', 'message_id': 'oa', 'petal_wore': first}, [])
        _form, meta, _ev = await f.take({'chat_id': 'temporary:x', 'message_id': 'ob', 'petal_wore': second})
        assert meta['petal_wore'] is second and meta['petal_wore'] is not first, 'each sibling keeps its own stamp'
        return 'own'

    return asyncio.run(go())


S.check('frame · the second reply keeps its own stamp (never its sibling\'s)', own_stamp)

RULES = {'every': 1, 'pull': PULL}
knobs(mode='value', value=0.15)
n0 = len(logged())
arm, said = run(P.draw_arm(RULES, ['da', 'db'], rng=random.Random(3), moment=MO))
S.true('draw · the moment chose', arm and arm['by'] == D.BY_ASKED and arm['what']['strength'] == 0.15 and said is None, (arm, said))
S.eq('draw · one ask, for her pull\'s dial', [x['body']['dial'] for x in logged()[n0:]], [f'pull:string:{PULL}'])
arm, said = run(P.draw_arm(RULES, ['dc', 'dd'], rng=random.Random(3),
                           metadata={'user_message': {'content': 'what she just wrote', 'parentId': None}, 'chat_id': 'temporary:y'}))
S.eq('draw · the moment read from her turn', logged()[-1]['body']['moment'], {'latest': 'what she just wrote', 'turns': []})
knobs(mode='zero')
arm, said = run(P.draw_arm(RULES, ['de', 'df'], rng=random.Random(3), moment=MO))
S.true('draw · home is an arm too', arm and arm.get('home') is True and arm['steer'] is None and arm['what']['strength'] == 0, arm)
knobs(mode='check', value=0.1)
arm, said = run(P.draw_arm(RULES, ['dg', 'dh'], rng=random.Random(3), moment=MO))
S.true('draw · a check', arm and arm.get('check') is True and str(arm.get('decision_id', '')).startswith('stand-'), arm)
knobs(mode='away')
warned = sum(1 for lv, m in CATCH.lines if lv == 'WARNING' and 'is away' in m)
a1, _ = run(P.draw_arm(RULES, ['di', 'dj'], rng=random.Random(3), moment=MO))
a2, _ = run(P.draw_arm(RULES, ['dk', 'dl'], rng=random.Random(4), moment=MO))
S.true('draw · away: the search chose both', a1 and a2 and a1['by'] == a2['by'] == P.BY_SEARCH, (a1, a2))
S.eq('draw · away: said once for both', sum(1 for lv, m in CATCH.lines if lv == 'WARNING' and 'is away' in m) - warned, 1)
knobs(mode='value', value=0.15)
n0 = len(logged())
S.eq('draw · not an arm this time: nothing asked', (run(P.draw_arm({'every': 5, 'pull': PULL}, ['dm', 'dn'], rng=random.Random(0), moment=MO)),
                                                     len(logged()) - n0), ((None, None), 0))


class Plain:
    role = 'user'


S.eq('draw · not her shelf\'s keeper: refused, nothing asked', (run(P.draw_arm(RULES, ['do', 'dp'], user=Plain(), moment=MO))[1],
                                                                 len(logged()) - n0), ("no arm: the shelf is its keeper's (an admin's)", 0))
S.true('draw · a pull the shelf doesn\'t hold: refused before any ask',
       (run(P.draw_arm({'every': 1, 'pull': 'nobody-here'}, ['dq', 'dr'], moment=MO))[1] or '').startswith('no arm:') and len(logged()) == n0)
env(PETAL_DECIDE_URL='off')
real_moment = D.moment_for


async def never(_m):
    raise AssertionError('the chat was read for a service that is off')

D.moment_for = never
arm, said = run(P.draw_arm(RULES, ['ds', 'dt'], rng=random.Random(3), metadata={'user_message': {'content': 'x'}}))
S.true('draw · off: the chat is never read for it, the search chooses', arm and arm['by'] == P.BY_SEARCH, (arm, said))
D.moment_for = real_moment
env(PETAL_DECIDE_URL=URL)

# ── 📚 the search learns from every arm that pulled, and says who chose ─────────────────────────────────────────────
v = petal_arms.learn('a1', True)
lines = (petal_arms.home() / 'arms-search.jsonl').read_text().splitlines()
S.true('search · learns from the moment\'s arm', v is not None and json.loads(lines[-1]).get('by') == D.BY_ASKED, lines[-1:])
petal_arms.learn('b6', False)
S.eq('search · its own arm says search', json.loads((petal_arms.home() / 'arms-search.jsonl').read_text().splitlines()[-1]).get('by'), 'search')
S.eq('search · home teaches it nothing', petal_arms.learn('a2', True), None)

# ── 💗 what every reply wore ──────────────────────────────────────────────────────────────────────────────────────
STEER = json.dumps({'strings': {PULL: 0.12}, 'strength': 1, 'tag': 'x'})


def wore_of(meta, payload):
    P.wore(meta, payload)
    return meta.get('petal_wore')


S.eq('wore · an arm\'s pulled side: its strength, its chooser',
     wore_of({'petal_wore': {}, 'petal_pick': {'arm': {'steered': True, 'by': D.BY_ASKED}}}, {'vllm_xargs': {'petal_steer': STEER}}),
     {'string': PULL, 'strength': 0.12, 'by': D.BY_ASKED})
S.eq('wore · its plain side: 0, nobody chose',
     wore_of({'petal_wore': {}, 'petal_pick': {'arm': {'steered': False, 'by': D.BY_ASKED}}}, {}), {'strength': 0, 'by': 'none'})
S.eq('wore · home\'s drawn side: 0, the moment chose it',
     wore_of({'petal_wore': {}, 'petal_pick': {'arm': {'steered': True, 'by': D.BY_ASKED, 'strength': 0}}}, {}),
     {'strength': 0, 'by': D.BY_ASKED})
S.eq('wore · an older arm record (no by): the search',
     wore_of({'petal_wore': {}, 'petal_pick': {'arm': {'steered': True}}}, {'vllm_xargs': {'petal_steer': STEER}})['by'], 'search')
S.eq('wore · a normal reply, nothing pulls', wore_of({'petal_wore': {}}, {'model': 'x'}), {'strength': 0, 'by': 'none'})
S.eq('wore · a pull a filter set', wore_of({'petal_wore': {}}, {'vllm_xargs': {'petal_steer': {'strings': {PULL: 0.2}, 'strength': 1}}}),
     {'string': PULL, 'strength': 0.2, 'by': 'filter'})
S.eq('wore · a blend', wore_of({'petal_wore': {}}, {'vllm_xargs': {'petal_steer': {'blend': 'b', 'strength': 0.3}}}),
     {'blend': 'b', 'strength': 0.3, 'by': 'filter'})
S.eq('wore · a pull named at 0 keeps its name', wore_of({'petal_wore': {}}, {'vllm_xargs': {'petal_steer': {'strings': {PULL: 0}, 'strength': 1}}}),
     {'string': PULL, 'strength': 0, 'by': 'filter'})
S.eq('wore · a pull it can\'t read', wore_of({'petal_wore': {}}, {'vllm_xargs': {'petal_steer': '{not json'}}),
     {'strength': None, 'unread': 'petal_steer', 'by': 'filter'})
twice = {'petal_wore': {}}
P.wore(twice, {'vllm_xargs': {'petal_steer': STEER}})
P.wore(twice, {})
S.eq('wore · once: a later round of the reply keeps the first', twice['petal_wore'], {'string': PULL, 'strength': 0.12, 'by': 'filter'})
bare = {'chat_id': 'c'}
P.wore(bare, {'vllm_xargs': {'petal_steer': STEER}})
S.eq('wore · no stamp to fill (a task, an ask, a continued reply): nothing written', bare, {'chat_id': 'c'})
P.wore(None, {})
S.true('wore · no metadata at all: nothing breaks', True)

from open_webui.models.chats import ChatTable  # noqa: E402

S.true('stamp · a page\'s save never drops it', 'petal_wore' in ChatTable.PETAL_STAMPS)
merged = ChatTable.merge_history({'messages': {'r': {'id': 'r', 'role': 'assistant', 'petal_wore': {'strength': 0.1, 'by': 'filter'}}}},
                                 {'messages': {'r': {'id': 'r', 'role': 'assistant', 'content': 'edited'}}})
S.eq('stamp · …kept through her edit', merged['messages']['r'].get('petal_wore'), {'strength': 0.1, 'by': 'filter'})

SRV.shutdown()
sys.exit(S.done())

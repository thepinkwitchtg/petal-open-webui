"""🧪 py · the rig never reads a storm into her ears (A-SKIN) · the collapse guard's twin on the rig, verdict for verdict
with the page's (the shared cases in fixtures/runaway-cases.json; unit/echo.test.ts reads the same), and the follower
that asks it before it gives her voice a word: a page that sleeps or comes late can't stop a storm, so the rig does"""

import asyncio
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from env import isolate  # noqa: E402

ROOT = isolate('units-follow')
from check import Suite  # noqa: E402

S = Suite('py · units-follow')

from open_webui.utils import petal_follow as F  # noqa: E402
from open_webui.utils import petal_runaway as R  # noqa: E402

CASES = json.loads((Path(__file__).resolve().parents[1] / 'fixtures' / 'runaway-cases.json').read_text(encoding='utf-8'))


def build(parts: list) -> str:
    """a case's text (the same recipe the unit suite follows)"""
    out = []
    for p in parts:
        if p[0] == 'x':
            out.append(p[1] * p[2])
            continue
        _, count, x, words, join = p
        got = []
        for _ in range(count):
            x = (x * 16807) % 2147483647
            got.append(words[x % len(words)])
        out.append(join.join(got))
    return ''.join(out)


# ── the twin ──
S.eq('guard · the version both sides speak', (CASES['v'], R.RUNAWAY_V), (1, 1))
for c in CASES['cases']:
    S.eq(f"guard · {c['name']}", (R._len(build(c['parts'])), R.runaway(build(c['parts']))), (c['chars'], c['want']))
S.eq('guard · not words at all', [R.runaway(x) for x in (None, 7, [], '')], [None] * 4)

STORM = build(CASES['cases'][0]['parts'])
TWO = 'She begins softly, and the lantern sways over the river. Then the words start to go round and round. '


def watch():
    w = R.Watch()
    assert w.look(TWO, False) is None and w.len == 0, 'too little to read yet'
    assert w.look(TWO + STORM[:1600], False) is None and w.len > 1500, 'read, and still words'
    n = w.len
    assert w.look(TWO + STORM[:1700], False) is None and w.len == n, 'not read again for a few letters'
    v = w.look(TWO + STORM, False)
    assert v and v['why'] == 'drift', v
    assert w.look(TWO, True) is v, 'a verdict stays'
    w = R.Watch()
    assert w.look(TWO + STORM, True)['why'] == 'drift', 'a reply seen for the first time when it is whole'
    w = R.Watch()
    assert w.look(TWO + 'you are mine and ' * 60, True)['why'] == 'loop'
    w = R.Watch()
    assert w.look(TWO * 16, False) is None and w.len > 1500
    assert w.look('a short edit', True) is None and w.len == len('a short edit'), 'its words shrank: read fresh'


S.check('guard · as a reply grows: every 1500 characters, once whole, a verdict stays', watch)


# ── the follower ──
class Fed(list):
    """what a stream holds (petal_stream.Growing's shape, without a voice behind it)"""

    def __init__(self):
        super().__init__()
        self.done, self.why, self.broken, self.keep, self.fed_at, self.texts = False, None, None, None, 0.0, {}

    def feed(self, parts, done=False):
        self.extend(parts)
        self.done = self.done or bool(done)
        return len(parts)


def out(text):
    return [{'type': 'message', 'content': [{'type': 'output_text', 'text': text}]}]


async def follow(segments, write) -> Fed:
    """a follower at a quick pace, beside a writer"""
    fed = Fed()
    was, F.POLL_S = F.POLL_S, 0.005
    try:
        f = F.Follower(fed, segments).start()
        await write()
        await asyncio.wait_for(f.task, 5)
    finally:
        F.POLL_S = was
    return fed


def said(fed: Fed) -> str:
    return ' '.join(p['text'] for p in fed)


async def late():
    """the page asleep: the storm lands with the reply's last words, all at once"""
    F.provide('late', lambda: out(TWO))

    async def write():
        await asyncio.sleep(0.05)
        F.done('late', out(TWO + STORM))

    fed = await follow([F.Segment('late')], write)
    assert 'lantern sways' in said(fed) and 'Vib' not in said(fed), said(fed)[:300]
    assert len(said(fed)) < 200, f'{len(said(fed))} letters given to her voice'
    assert fed.done and fed.why == 'the reply ran away: she said what came before it', (fed.done, fed.why)
    assert not fed.broken, fed.broken


async def growing():
    """the storm grows under her voice: nothing of it is given while it grows either"""
    text = {'t': TWO}
    F.provide('grow', lambda: out(text['t']))

    async def write():
        for i in range(0, len(STORM), 700):
            text['t'] = TWO + STORM[:i]
            await asyncio.sleep(0.008)
        F.done('grow', out(TWO + STORM))

    fed = await follow([F.Segment('grow')], write)
    assert len(said(fed)) < 200 and fed.why, (len(said(fed)), fed.why)


async def whole():
    """after-she-finishes: a reply read once it's written, and it ran away: nothing at all"""
    F.done('whole', out(STORM))

    async def write():
        pass

    fed = await follow([F.Segment('whole', whole=True)], write)
    assert list(fed) == [] and fed.done and fed.why, (len(fed), fed.why)


async def pick():
    """a pick read aloud: the side that ran away ends before its storm, the other is read whole"""
    F.done('left', out(TWO + STORM))
    F.done('right', out('The other side holds. It stays with her until the lamp goes out.'))

    async def write():
        pass

    fed = await follow([F.Segment('left', lead='One.'), F.Segment('right', lead='Two.')], write)
    mids = [p['mid'] for p in fed]
    assert 'right' in mids and 'until the lamp goes out' in said(fed), said(fed)[-200:]
    assert 'Vib' not in said(fed) and len(said(fed)) < 300, len(said(fed))


async def her_words():
    """a long reply that is words is given whole, to its last sentence"""
    text = ' '.join(f'She counts lantern number {i}, and the path goes on a little further.' for i in range(120)) + ' And there she rests.'
    F.provide('words', lambda: out(text[:900]))

    async def write():
        await asyncio.sleep(0.05)
        F.done('words', out(text))

    fed = await follow([F.Segment('words')], write)
    assert fed.why is None and said(fed).endswith('And there she rests.'), (fed.why, said(fed)[-80:])
    assert len(fed) == 121, len(fed)


S.check('follow · a storm that lands with the last words is never given to her voice (a sleeping page)', late)
S.check('follow · nor one that grows under it', growing)
S.check('follow · nor a whole reply read after she finishes', whole)
S.check("follow · a pick's other side is still read", pick)
S.check('follow · a long reply that is words is given to its last sentence', her_words)

sys.exit(S.done())

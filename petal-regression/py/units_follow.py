"""🧪 py · the collapse guard's twin on the rig, verdict for verdict with the page's (the shared cases in
fixtures/runaway-cases.json; unit/echo.test.ts reads the same) · 🌀 A-LOOP (lily, dec 31: "when she loops like that its a
feature~ we need the audio to keep up as well"): the follower reads a loop and a storm to her like any other reply, all of
it, as it is written, in pieces her voice can say as they come (petal_words.speakable, piece for piece with the page's:
fixtures/words-cases.json), and never ends her voice for it"""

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
from open_webui.utils import petal_words as W  # noqa: E402

CASES = json.loads((Path(__file__).resolve().parents[1] / 'fixtures' / 'runaway-cases.json').read_text(encoding='utf-8'))
PIECES = json.loads((Path(__file__).resolve().parents[1] / 'fixtures' / 'words-cases.json').read_text(encoding='utf-8'))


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

# ── 🌀 A-LOOP · the pieces her voice says (the page's twin) ──
S.eq('pieces · the version and dials both sides speak', (PIECES['v'], PIECES['piece']), (W.PIECES_V, W.PIECE))
for c in PIECES['cases']:
    S.eq(f"pieces · {c['name']}", W.speakable(c['text']), c['pieces'])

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
    """the page asleep: the storm lands with the reply's last words, all at once · she reads it all, in pieces"""
    F.provide('late', lambda: out(TWO))

    async def write():
        await asyncio.sleep(0.05)
        F.done('late', out(TWO + STORM))

    fed = await follow([F.Segment('late')], write)
    whole_ = W.parts(TWO + STORM)
    assert [p['text'] for p in fed] == [p['text'] for p in whole_], (len(fed), len(whole_))
    assert 'lantern sways' in said(fed) and len(fed) > 10, len(fed)
    assert all(len(p['text']) <= W.PIECE['long'] + 40 for p in fed), max(len(p['text']) for p in fed)
    assert fed.done and fed.why is None and not fed.broken, (fed.done, fed.why, fed.broken)


async def growing():
    """the storm grows under her voice: its pieces are given as it grows, never held for a full stop that won't come"""
    text = {'t': TWO}
    F.provide('grow', lambda: out(text['t']))
    seen = []

    async def write():
        for i in range(0, len(STORM), 700):
            text['t'] = TWO + STORM[:i]
            await asyncio.sleep(0.02)
            seen.append(len(fed_now))
        F.done('grow', out(TWO + STORM))

    fed_now = Fed()
    was, F.POLL_S = F.POLL_S, 0.005
    try:
        f = F.Follower(fed_now, [F.Segment('grow')]).start()
        await write()
        await asyncio.wait_for(f.task, 5)
    finally:
        F.POLL_S = was
    assert seen and seen[len(seen) // 2] > 4, f'given while it grew: {seen[:12]}'
    assert [p['text'] for p in fed_now] == [p['text'] for p in W.parts(TWO + STORM)], 'every piece, in order, once'
    assert fed_now.why is None, fed_now.why


async def loop247():
    """her loop (dec 31: one token × 247), written a token at a time: a piece every twelve tokens, as they come"""
    words = ['yours~'] * 247
    text = {'t': 'She hums it once, softly, and then it goes round. '}
    F.provide('loop', lambda: out(text['t']))
    fed_now, lag = Fed(), []

    async def write():
        for i, w in enumerate(words, 1):
            text['t'] += w + ' '
            await asyncio.sleep(0.004)
            if i % 12 == 0:
                await asyncio.sleep(0.02)  # the follower looks
                lag.append(i // 12 - sum(1 for p in fed_now if 'yours~' in p['text']))
        F.done('loop', out(text['t'].strip()))

    was, F.POLL_S = F.POLL_S, 0.005
    try:
        f = F.Follower(fed_now, [F.Segment('loop')]).start()
        await write()
        await asyncio.wait_for(f.task, 5)
    finally:
        F.POLL_S = was
    loop_words = ' '.join(p['text'] for p in fed_now if 'yours~' in p['text']).split()
    assert loop_words.count('yours~') == 247, loop_words.count('yours~')
    assert max(lag) <= 2, f'pieces waiting behind the writing: {lag}'
    assert fed_now.why is None and fed_now.done, fed_now.why


async def whole():
    """after-she-finishes: a reply read once it's written, and it ran away: all of it, in pieces"""
    F.done('whole', out(STORM))

    async def write():
        pass

    fed = await follow([F.Segment('whole', whole=True)], write)
    assert [p['text'] for p in fed] == [p['text'] for p in W.parts(STORM)] and fed.done and fed.why is None, (len(fed), fed.why)


async def pick():
    """a pick read aloud: the side that runs away is read all through, then the other"""
    F.done('left', out(TWO + STORM))
    F.done('right', out('The other side holds. It stays with her until the lamp goes out.'))

    async def write():
        pass

    fed = await follow([F.Segment('left', lead='One.'), F.Segment('right', lead='Two.')], write)
    mids = [p['mid'] for p in fed]
    assert 'right' in mids and 'until the lamp goes out' in said(fed), said(fed)[-200:]
    assert mids.index('right') > len(W.parts(TWO + STORM)), 'the storm first, whole'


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


S.check('follow · a storm that lands with the last words is read to her, all of it, in pieces (a sleeping page)', late)
S.check('follow · one that grows under her voice is given as it grows', growing)
S.check('follow · her loop of 247: a piece every twelve tokens, none waiting for a full stop', loop247)
S.check('follow · a whole reply read after she finishes, storm and all', whole)
S.check("follow · a pick: the side that runs away, then the other", pick)
S.check('follow · a long reply that is words is given to its last sentence', her_words)

sys.exit(S.done())

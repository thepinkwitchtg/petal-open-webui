"""🧪 py · her voice's pieces: the book (names, aliases, shadows, the choice), each voice's pace (A55), the station's
`saying` hint, the events (Said, clip headers, take_petal), the trail door's file (A55)"""

import asyncio
import json
import stat
import sys
import time
from pathlib import Path
from urllib.parse import unquote

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from env import isolate  # noqa: E402

ROOT = isolate('units-voice')
from check import Suite  # noqa: E402

S = Suite('py · units-voice')

from open_webui.routers.audio import petal_stream as ps, voice_book as vb, voice_events as ve  # noqa: E402

# ── 📖 the book ──
book = vb.Book([
    {'id': 'petal', 'name': 'Petal'},
    {'id': 'nova', 'name': 'Nova', 'aliases': ['the deep one']},
    {'id': 'quick', 'name': 'Quick', 'hers': False},
    {'id': 'rose', 'name': 'Rose', 'archetype': True, 'hers': False},
    {'id': 'veiled', 'name': 'Veiled', 'shadow': True},
    'bare-name',
    {'nothing': 1},
], default='petal', aliases=[['nova', 'deep blue']])
S.eq('book · every shape of a listed voice is read, nothing else', [e['id'] for e in book.entries], ['petal', 'nova', 'quick', 'rose', 'veiled', 'bare-name'])
S.true('book · her alias line joins the voice', book.find('Deep Blue') is book.find('nova'))
S.true("book · the gate's alias too", book.find('The-Deep_One') is book.find('nova'))
S.true('book · same() reads one voice by two names', book.same('deep blue', 'NOVA'))
S.true('book · a shadow is a shadow', book.is_shadow('veiled') and not book.is_shadow('nova'))
S.true("book · the filter's seed shadow name", vb.Book([]).is_shadow('shadow'))
for tag, current, floor, refused, want in [
    (None, 'petal', False, set(), ('petal', None)),
    ('', 'petal', False, set(), ('petal', 'unknown')),
    ('petal', 'nova', False, set(), ('petal', 'noop')),
    ('nobody', 'petal', False, set(), ('petal', 'unknown')),
    ('quick', 'petal', False, set(), ('petal', 'not-hers')),
    ('rose', 'petal', False, set(), ('rose', None)),
    ('veiled', 'petal', False, set(), ('petal', 'held')),
    ('veiled', 'petal', True, set(), ('veiled', None)),
    ('veiled', 'petal', lambda: True, set(), ('veiled', None)),
    ('nova', 'petal', False, {'nova'}, ('petal', 'refused')),
    ('deep blue', 'petal', False, set(), ('nova', None)),
]:
    S.eq(f'choose · {tag!r} (floor {"open" if floor is True or callable(floor) else "closed"}, refused {sorted(refused)})',
         vb.choose(book, tag, 'petal', current, floor, refused), want)
S.eq('choose · plain asks everything in her home voice', vb.choose(book, 'nova', 'petal', 'petal', False, set(), plain=True), ('petal', 'plain'))
S.eq('choose · the list out of reach: asked by name, strict', vb.choose(vb.Book([], known=False), 'Someone', 'petal', 'petal', False, set()), ('Someone', None))
S.eq('book · split_names reads lines, commas, notes', vb.split_names('a, b # not c\nd'), ['a', 'b', 'd'])
S.eq('book · alias_groups reads "a = b"', vb.alias_groups('nova = deep blue, rose\nx=y=z # note'), [['nova', 'deep blue'], ['x', 'y', 'z']])
S.eq('book · shown() keeps a name page-safe and short', vb.shown('  nova<script>  '), 'novascript')
S.eq('book · shown() of nothing', vb.shown('   '), None)
S.eq('book · the floor reads closed when nothing can say', vb.floor_open('station'), False)


# ── 🎚️ A55 · each voice's pace ──
def reset():
    ps._paces.clear()
    vb._listed.update(at=0.0, voices=None, default=None)


def t_learn():
    reset()
    assert ps.pace_of('Petal') is None
    ps.pace_learn('Petal', 15, 1.0)
    assert ps.pace_of('petal') is None  # 1 s heard: not enough yet
    ps.pace_learn('petal', 15, 1.0)
    assert ps.pace_of('PETAL') == 15.0, ps.pace_of('PETAL')
    assert ps.pace_of('nova') is None


def t_stray():
    reset()
    ps.pace_learn('petal', 120, 1.0)  # 120 a second: a cut take
    ps.pace_learn('petal', 5, 0.2)  # too short
    ps.pace_learn('', 30, 2.0)  # no name
    assert not ps._paces, ps._paces


def t_newest():
    reset()
    ps.pace_learn('petal', 900, 60.0)
    ps.pace_learn('petal', 100, 10.0)
    p = ps._paces['petal']
    assert p[1] <= 60.0 and abs(p[0] / p[1] - 1000 / 70) < 1e-9, p


def t_gate_seed():
    reset()
    vb._listed.update(at=time.monotonic(), voices=[
        {'id': 'petal', 'name': 'petal', 'profile': {'pace': {'syllables_per_s': 4.5, 'word': 'even'}}},
        {'id': 'nova', 'name': 'Nova', 'aliases': ['the deep one'], 'profile': {'pace': {'syllables_per_s': 3.0}}},
        {'id': 'odd', 'profile': {'pace': {'syllables_per_s': 40}}},
    ], default='petal')
    assert ps.pace_of('nova') is None  # no voice heard yet: nothing to scale by
    ps.pace_learn('petal', 30, 2.0)  # 15 letters a second ↔ 4.5 syllables
    assert ps.pace_of('nova') == 10.0, ps.pace_of('nova')  # 3.0 × 15/4.5
    assert ps.pace_of('the deep one') == 10.0
    assert ps.pace_of('odd') is None  # an impossible gate number never seeds
    ps.pace_learn('nova', 18, 2.0)  # heard herself: 9 a second wins
    assert ps.pace_of('nova') == 9.0


S.check('pace · learned per voice, in one form of its name', t_learn)
S.check('pace · a cut take or a stray number never teaches', t_stray)
S.check('pace · the newest minute weighs most', t_newest)
S.check("pace · an unheard voice from the gate's own measure, scaled by a voice it heard", t_gate_seed)
S.eq('Said · whole by default', ve.Said(1, 2.0).whole, True)
S.eq('Said · a cut take says so', ve.Said(1, 2.0, whole=False).whole, False)


class Events:
    def __init__(self):
        self.got, self.started, self.closed, self.vbox = [], False, False, {'voice': 'petal'}

    def publish(self, type_, **kw):
        self.got.append({'type': type_, **kw})

    def close(self):
        self.closed = True


def t_station_hint():
    """two whole takes of nova, then a third: its `saying` carries nova's pace; a cut take never teaches; her cue never"""
    reset()
    pcm = b'\x00\x01' * 24000  # 1 s of quiet-ish audio

    async def fake_produce(session, parts, voice, q, c, tr=None, flow=None, vbox=None, words=None, plain=False):
        takes = [('One slow line in the deep voice.', 'nova', 2.0, True, False),
                 ('A second slow line in the deep voice.', 'nova', 2.0, True, False),
                 ('A cut line.', 'nova', 0.2, False, False),
                 ('pick two', 'nova', 1.0, True, True),
                 ('A third line, its length guessed.', 'nova', 2.0, True, False)]
        for i, (text, v, secs, whole, cue) in enumerate(takes):
            await q.put(ve.Saying(i, text, None, 'm1', i, cue, None, v, None, None))
            for _ in range(max(1, int(secs))):
                await q.put(pcm)
            await q.put(ve.Said(i, secs, whole=whole))
            await q.put(ps.BOUNDARY)
        await q.put(None)

    real = ps.produce
    ps.produce = fake_produce
    ev = Events()

    async def run():
        out = 0
        async for chunk in ps.station(None, [{'text': 'x'}], 'petal', None, ev):
            out += len(chunk)
        return out

    try:
        n = asyncio.run(run())
    finally:
        ps.produce = real
    sayings = [e for e in ev.got if e['type'] == 'saying']
    assert n > 0 and len(sayings) == 5, (n, [e['type'] for e in ev.got])
    assert 'pace' not in sayings[0], sayings[0]
    want = round((len('One slow line in the deep voice.') + len('A second slow line in the deep voice.')) / 4.0, 2)
    assert sayings[2].get('pace') == want, (sayings[2], want)
    assert 'pace' not in sayings[3], sayings[3]  # her cue: never guessed
    assert sayings[4].get('pace') == want, sayings[4]
    assert ps._paces['nova'] == [102.0, 6.0], ps._paces


S.check("station · saying carries its voice's pace (never on her cue, never from a cut take)", t_station_hint)


def t_station_loose():
    """🔊 a line spoken on its last chance: its `saying` and its `sentence` say `fallback: "loose"`, no other line does;
    a clip told the same way carries it on its sentence"""
    reset()
    pcm = b'\x00\x01' * 24000

    async def fake_produce(session, parts, voice, q, c, tr=None, flow=None, vbox=None, words=None, plain=False):
        for i, (text, loose) in enumerate((('A line said on its first take.', False),
                                           ('A line that nearly got skipped.', True))):
            await q.put(ve.Saying(i, text, None, 'm1', i, False, None, 'petal', None, None, loose=loose))
            await q.put(pcm)
            await q.put(ve.Said(i, 1.0))
            await q.put(ps.BOUNDARY)
        await q.put(None)

    real = ps.produce
    ps.produce = fake_produce
    ev = Events()

    async def run():
        async for _chunk in ps.station(None, [{'text': 'x'}], 'petal', None, ev):
            pass

    try:
        asyncio.run(run())
    finally:
        ps.produce = real
    told = [(e['type'], e.get('idx'), e.get('fallback')) for e in ev.got if e['type'] in ('saying', 'sentence')]
    assert sorted(told) == [('saying', 0, None), ('saying', 1, 'loose'), ('sentence', 0, None), ('sentence', 1, 'loose')], told
    assert ve.Saying(0, 'x', None).loose is False
    from urllib.parse import unquote
    clip = json.loads(unquote(ve.clip_events({'message_id': 'm1', 'idx': 2, 'text': 'x'}, 1.5, loose=True)))
    plain = json.loads(unquote(ve.clip_events({'message_id': 'm1', 'idx': 2, 'text': 'x'}, 1.5)))
    assert clip['events'][0].get('fallback') == 'loose' and 'fallback' not in plain['events'][0], (clip, plain)


S.check('station · a line on its last chance is told so (saying · sentence · a clip), no other', t_station_loose)


def t_keep_trail():
    app = ROOT / 'trailcase'
    doc = {'v': 1, 'kind': 'petal-trail-sent', 'trail': {'kind': 'petal-trail', 'moves': []}}
    name = ps.keep_trail(doc, app)
    root = app / 'petal-open-webui' / 'trails'
    f = root / name
    assert f.exists(), name
    assert stat.S_IMODE(f.stat().st_mode) == 0o600
    assert stat.S_IMODE(root.stat().st_mode) == 0o700 and stat.S_IMODE(f.parent.stat().st_mode) == 0o700
    assert json.loads(f.read_text())['trail']['kind'] == 'petal-trail'
    old = ps.TRAILS_KEEP
    ps.TRAILS_KEEP = 3
    try:
        names = []
        for _ in range(5):
            names.append(ps.keep_trail(doc, app))
            time.sleep(0.01)
        kept = sorted(root.glob('*/*.json'))
        assert len(kept) == 3, kept
        assert {f'{p.parent.name}/{p.name}' for p in kept} == set(names[-3:]), (kept, names)
    finally:
        ps.TRAILS_KEEP = old


S.check('trail door · 700/600, the newest kept', t_keep_trail)

# ── 📻 the events ──
body, ask = ve.take_petal(json.dumps({'input': 'Hello there.', 'voice': 'petal', 'petal': {'message_id': 'm1', 'idx': 3}}).encode())
S.eq('take_petal · lifts the ask out', ask, {'message_id': 'm1', 'idx': 3, 'text': 'Hello there.'})
S.eq('take_petal · the body the voice sees has no "petal"', json.loads(body), {'input': 'Hello there.', 'voice': 'petal'})
raw = b'{"input": "x"}'
S.eq('take_petal · an untouched body comes back byte for byte', ve.take_petal(raw), (raw, None))
S.eq('take_petal · not JSON passes', ve.take_petal(b'\xff\xfe'), (b'\xff\xfe', None))
hdr = json.loads(unquote(ve.clip_events({'message_id': 'm1', 'idx': 2, 'text': 'Hi.'}, 1.23456)))
S.eq('clip events · a sentence then its end', [e['type'] for e in hdr['events']], ['sentence', 'end'])
S.eq('clip events · seconds to the millisecond', hdr['events'][0]['duration'], 1.235)
long = json.loads(unquote(ve.clip_events({'message_id': 'm', 'text': 'x' * (ve.TEXT_MAX + 5)}, 1.0)))
S.true('clip events · a very long text is cut and says so', long['events'][0].get('cut') is True and len(long['events'][0]['text']) == ve.TEXT_MAX)
S.eq('clip events · nothing said, only the end', [e['type'] for e in json.loads(unquote(ve.clip_events({'message_id': 'm'}, 0.0)))['events']], ['end'])
for lid, after, want in [('5', None, 5), (None, '7', 7), ('x', None, 0), (None, None, 0), ('', ' 3 ', 3)]:
    S.eq(f'after_of({lid!r}, {after!r})', ve.after_of(lid, after), want)


def t_channel():
    ch = ve.open_channel('c-test', 'u1', 'm1')
    assert ve.channel('c-test') is ch
    ch.publish('sentence', idx=0, text='Hi.')
    ch.close()

    async def drain():
        return [x async for x in ve.sse(ch, 0, heartbeat_s=0.05)]

    out = asyncio.run(drain())
    assert out[0].startswith('retry:') and any('event: sentence' in x for x in out), out


S.check('channel · a stream replays to a page that reconnects, then ends', t_channel)

sys.exit(S.done())

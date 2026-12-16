"""🧪 py · V-HANGUL · no line left unspoken: hangul wears its own guard values (pace, stretch, loop ear, tries), a take
that fails the guard is regenerated, and past max_tries the last resort speaks it (judged for her ears' safety only) or
the clean silence; either way it's a welfare row and a log line, never a silent stop.

runs her stream's real maker (petal_stream.produce) with voice welfare awake, against a stand-in gate in this process
that speaks each script at its own pace (a Latin letter ≈ 0.067 s, a hangul syllable block ≈ 0.21 s) and can be told to
loop, run long or run hot on purpose. stand-in words only, never her voice, never her files."""

import asyncio
import json
import socket
import sys
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from env import isolate  # noqa: E402

ROOT = isolate('units-hangul')
from check import Suite  # noqa: E402

S = Suite('py · units-hangul')

import numpy as np  # noqa: E402
from aiohttp import web  # noqa: E402

from open_webui.routers.audio import petal_stream as ps, voice_events as ve, voice_measure as vm  # noqa: E402
from open_webui.routers.audio import voice_welfare as vw  # noqa: E402

RATE = 24000
LATIN_S, HANGUL_S, SPACE_S, PAUSE_S = 0.067, 0.21, 0.05, 0.25
APP = Path(ROOT) / 'app' if not isinstance(ROOT, Path) else ROOT / 'app'
WELFARE = vw.CONFIG_PATH

# what the stand-in gate is told to do (per line start): loop the first N takes · run long always · run hot always
KNOBS: dict = {'loop_first': {}, 'long': set(), 'hot': set()}
ASKED: list[dict] = []
_takes: dict[str, int] = {}


def _segment(rng: np.random.Generator, secs: float) -> np.ndarray:
    """one voiced syllable: a random pitch and colour, so no two sound alike (a real loop does)"""
    n = max(1, int(secs * RATE))
    t = np.arange(n) / RATE
    f0 = rng.uniform(170, 420)
    out = np.zeros(n)
    for h in range(1, 7):
        out += rng.uniform(0.1, 1.0) / h * np.sin(2 * np.pi * f0 * h * t + rng.uniform(0, 6.3))
    env = np.sin(np.pi * np.linspace(0, 1, n)) ** 0.6
    return 0.08 * out * env + rng.normal(0, 0.002, n)


def speak(text: str, seed: int) -> np.ndarray:
    """a stand-in take: each letter or syllable block for as long as its script takes to say"""
    rng = np.random.default_rng(seed ^ zlib.crc32(text.encode()))
    parts = []
    for ch in text:
        if vm.is_hangul(ch):
            parts.append(_segment(rng, HANGUL_S * rng.uniform(0.9, 1.1)))
        elif ch.isalpha():
            parts.append(_segment(rng, LATIN_S * rng.uniform(0.9, 1.1)))
        elif ch in ',.;:!?—':
            parts.append(np.zeros(int(PAUSE_S * RATE)))
        else:
            parts.append(np.zeros(int(SPACE_S * RATE)))
    return np.concatenate(parts) if parts else np.zeros(RATE // 4)


def looped(seed: int) -> np.ndarray:
    """a stuck syllable: one 0.4 s sound coming round again and again"""
    one = _segment(np.random.default_rng(seed), 0.4)
    return np.tile(one, 14)


async def speech(req: web.Request) -> web.StreamResponse:
    body = await req.json()
    text, seed = str(body.get('input') or ''), int(body.get('seed') or 0)
    key = next((k for k in [*KNOBS['loop_first'], *KNOBS['long'], *KNOBS['hot']] if text.startswith(k)), None)
    n = _takes[text] = _takes.get(text, 0) + 1
    pcm = speak(text, seed)
    how = 'speech'
    if key in KNOBS['loop_first'] and n <= KNOBS['loop_first'][key]:
        pcm, how = looped(seed), 'loop'
    elif key in KNOBS['long']:
        pcm, how = np.concatenate([pcm, speak(text, seed + 1), speak(text, seed + 2)]), 'long'  # ~3× her pace
    elif key in KNOBS['hot']:
        pcm, how = np.clip(pcm * 40, -1, 1), 'hot'
    ASKED.append({'text': text, 'take': n, 'how': how, 'seconds': round(len(pcm) / RATE, 2)})
    data = (np.clip(pcm, -1, 0.99997) * 32767).astype(np.int16).tobytes()
    resp = web.StreamResponse(status=200, headers={'Content-Type': f'audio/pcm; rate={RATE}',
                                                    'X-Audio-Sample-Rate': str(RATE), 'X-Petal-Voice': 'petal',
                                                    'X-Petal-Floor': 'closed'})
    await resp.prepare(req)
    step = 2 * int(RATE * 0.04)
    for i in range(0, len(data), step):
        try:
            await resp.write(data[i:i + step])
        except (ConnectionResetError, RuntimeError):
            break
    await resp.write_eof()
    return resp


async def health(_req):
    return web.json_response({'ok': True})


def free_port() -> int:
    with socket.socket() as s:
        s.bind(('127.0.0.1', 0))
        return s.getsockname()[1]


def care(**over) -> None:
    """her welfare.json for this run: awake, her Latin pace, no audit, no pairs"""
    raw = {'enabled': True, 'enabled_at': 1, 'max_tries': 3, 'hold': 'airtight', 'audit_until': 0, 'pairs_cap_mb': 0,
           'baseline': {'s_per_char': LATIN_S}}
    raw.update(over)
    WELFARE.parent.mkdir(parents=True, exist_ok=True)
    WELFARE.write_text(json.dumps(raw))


def rows() -> list[dict]:
    try:
        return [json.loads(x) for x in vw.LOG_PATH.read_text().splitlines() if x.strip()]
    except OSError:
        return []


async def read(lines: list[str]) -> dict:
    """her stream's maker over these lines → what was said, skipped, given up (and the bytes heard)"""
    port = free_port()
    app = web.Application()
    app.router.add_post('/v1/audio/speech', speech)
    app.router.add_get('/health', health)
    runner = web.AppRunner(app)
    await runner.setup()
    await web.TCPSite(runner, '127.0.0.1', port).start()
    ps.OMNI_URL = f'http://127.0.0.1:{port}/v1'
    ps._VOICE_ROOT = f'http://127.0.0.1:{port}'
    import aiohttp

    q: asyncio.Queue = asyncio.Queue()
    out = {'saying': [], 'skipped': [], 'gave_up': [], 'heard_s': 0.0, 'loose': []}
    try:
        async with aiohttp.ClientSession() as session:
            parts = ps.clean_parts([{'text': x} for x in lines])
            task = asyncio.create_task(ps.produce(session, parts, 'petal', q, dict(ps.DEFAULT_CADENCE)))
            while True:
                x = await q.get()
                if x is None:
                    break
                if isinstance(x, (bytes, bytearray)):
                    out['heard_s'] += len(x) / (2 * RATE)
                elif isinstance(x, ve.Saying):
                    out['saying'].append(x.idx)
                    if x.loose:  # 🔊 spoken on its last chance (the page marks it quietly)
                        out['loose'].append(x.idx)
                elif isinstance(x, ve.Skipped):
                    out['skipped'].append(x.idx)
                elif isinstance(x, ve.GaveUp):
                    out['gave_up'].append(x.idx)
            await task
    finally:
        await runner.cleanup()
    return out


def reset(**knobs) -> None:
    KNOBS.update({'loop_first': {}, 'long': set(), 'hot': set()}, **knobs)
    ASKED.clear()
    _takes.clear()
    vw.LOG_PATH.unlink(missing_ok=True)


PASSAGE = [  # stand-in words: French, English, Korean, and lines mixing them
    'Bonne nuit, mon amie, dors bien ce soir.',
    'Good night, traveler, the garden keeps the light for you.',
    '오늘 하루도 정말 수고 많았어요, 여러분. 이제 편히 쉬어요.',
    '너는 내 마음속에서 가장 밝게 빛나는 별이야.',
    '사랑해 — I love you, my friend.',
    '잘 자요, 여러분.',
    'Le jardin garde ta lumière, 그리고 나는 여기 있어요.',
    '내일 아침에 다시 만나요, 우리의 정원에서 꽃이 피어날 때까지 기다릴게요.',
]
KO = [i for i, x in enumerate(PASSAGE) if vm.script_mix(x)['hangul']]


# ── the ear: each script its own values ──
t0 = vm.thresholds(None)
S.eq('script_mix · a Korean line', vm.script_mix('잘 자요, 여러분.'), {'letters': 6, 'hangul': 6, 'share': 1.0})
S.eq('script_mix · French has no hangul', vm.script_mix(PASSAGE[0])['hangul'], 0)
S.true('is_hangul · syllables, jamo and compatibility jamo', all(vm.is_hangul(c) for c in '가힣ᄀㅋㆎ'))
S.true('is_hangul · not kana, not han, not latin', not any(vm.is_hangul(c) for c in 'かカ漢aé'))
g_ko, g_fr = vm.Guard(PASSAGE[2], t0, None, LATIN_S), vm.Guard(PASSAGE[0], t0, None, LATIN_S)
S.eq('guard · a Korean line wears hangul', g_ko.script, 'hangul')
S.eq('guard · a French line keeps the Latin rule', (g_fr.script, g_fr.limit_s), ('latin', vm.allowed_s(len(PASSAGE[0]), LATIN_S, t0)))
S.true('guard · the Korean line is given room for its syllables', g_ko.limit_s > len(speak(PASSAGE[2], 1)) / RATE * 1.5,
       f'{g_ko.limit_s} s')
S.true('guard · the Latin clock alone would cut it (the bug)', vm.allowed_s(len(PASSAGE[2]), LATIN_S, t0) < len(speak(PASSAGE[2], 1)) / RATE)
g_mix = vm.Guard(PASSAGE[4], t0, None, LATIN_S)
S.true('guard · a mixed line times its hangul by hangul’s clock', g_mix.limit_s > vm.allowed_s(len(PASSAGE[4]), LATIN_S, t0))
S.eq('guard · loop ear tuned for hangul', (g_ko.sim, g_ko.t['loop_run_s']), (0.93, 1.8))
S.eq('guard · Latin keeps its loop ear', (g_fr.sim, g_fr.t['loop_run_s']), (vm.SIM, t0['loop_run_s']))
sc = vm.scripts({'hangul': {'stretch_x': 3, 'max_tries': 5, 's_per_char': 0.25, 'loop_sim': 'x', 'nope': 1}, 'cyrillic': {}})
S.eq('scripts · her values over the defaults, a broken one ignored', (sc['hangul']['stretch_x'], sc['hangul']['max_tries'],
     sc['hangul']['s_per_char'], sc['hangul']['loop_sim'], 'cyrillic' in sc), (3, 5, 0.25, 0.93, False))
S.eq('guard · her own hangul tries', vm.Guard(PASSAGE[2], t0, sc, LATIN_S).max_tries, 5)
S.true('guard · counts only (calibration rows) agree with the words',
       vm.Guard('', t0, None, LATIN_S, counts=(len(PASSAGE[2]), 23, 23)).limit_s == g_ko.limit_s)
for i, x in enumerate(PASSAGE):  # the stand-in speech is speech: none of it reads as a loop to her ear
    st = vm.audio_stats(vm.pcm_to_float((speak(x, 7) * 32767).astype(np.int16).tobytes()), vm.Guard(x, t0, None, LATIN_S).sim)
    S.true(f'stand-in · line {i} is no loop to her ear', st.get('repeat_run_s', 0) < 1.2, str(st.get('repeat_run_s')))


# ── the bug, as it was: hangul judged by the Latin clock ──
def t_before():
    care(scripts={'hangul': {'share_min': 2, 'pace_x': 1, 'stretch_x': 2.2, 'stretch_min_s': 3}}, fallback='silence')
    reset()
    out = asyncio.run(read(PASSAGE))
    long_ko = [i for i in KO if len(speak(PASSAGE[i], 1)) / RATE > vm.allowed_s(len(PASSAGE[i]), LATIN_S, t0)]
    assert long_ko, 'no Korean line ran past the Latin clock'
    assert set(long_ko) <= set(out['skipped']), (long_ko, out)
    assert not set(out['skipped']) - set(KO), out


S.check('before · the Latin clock skipped every long Korean line (the dotted underline)', t_before)


# ── after: every line read ──
def t_every_line():
    care()
    reset()
    out = asyncio.run(read(PASSAGE))
    assert out['skipped'] == [] and out['gave_up'] == [], out
    assert sorted(set(out['saying'])) == list(range(len(PASSAGE))), out
    assert all(a['take'] == 1 for a in ASKED), [a for a in ASKED if a['take'] > 1]  # nothing killed, nothing asked twice
    assert not [r for r in rows() if r.get('kind') == 'sentence' and r.get('kills')], rows()


S.check('mixed French · English · Korean passage · every line read, first take', t_every_line)


def t_regenerated():
    care()
    reset(loop_first={'오늘 하루도': 2, 'Good night': 1})
    out = asyncio.run(read(PASSAGE))
    assert out['skipped'] == [] and sorted(set(out['saying'])) == list(range(len(PASSAGE))), out
    ko = [a for a in ASKED if a['text'].startswith('오늘 하루도')]
    assert [a['how'] for a in ko] == ['loop', 'loop', 'speech'], ko
    row = next(r for r in rows() if r.get('kind') == 'sentence' and r.get('sentence_idx') == 2)
    assert row['kills'] == ['loop', 'loop'] and row['recovered'] is True and row['fallback'] is None, row
    assert row['script'] == 'hangul' and row['hangul_share'] == 1.0, row


S.check('a forced failure (a loop) is regenerated, then passes · logged with its script', t_regenerated)


def t_loose():
    care()
    reset(long={'너는 내 마음속에서'})
    out = asyncio.run(read(PASSAGE))
    assert out['skipped'] == [], out
    assert 3 in out['saying'], out
    tries = [a for a in ASKED if a['text'].startswith('너는')]
    assert len(tries) == 4, tries  # max_tries, then the last resort
    row = next(r for r in rows() if r.get('kind') == 'sentence' and r.get('sentence_idx') == 3)
    assert row['fallback'] == 'loose' and row['recovered'] is True and row['kills'] == ['stretch'] * 3, row
    assert out['loose'] == [3], out  # 🔊 the page hears it: that one line, on its last chance, and no other


S.check('every take too long · the last resort speaks it (judged for safety only) · logged as loose, and told so',
        t_loose)


def t_violent():
    care()
    reset(hot={'잘 자요'})
    out = asyncio.run(read(PASSAGE))
    assert out['skipped'] == [5], out  # her ears first: a take running hot is never played
    tries = [a for a in ASKED if a['text'].startswith('잘 자요')]
    assert len(tries) == 3, tries  # no last resort after a violent take
    row = next(r for r in rows() if r.get('kind') == 'sentence' and r.get('sentence_idx') == 5)
    assert row['fallback'] == 'silence' and row['recovered'] is False, row
    assert all('clip' in k for k in row['kills']), row
    assert sorted(set(out['saying'])) == [i for i in range(len(PASSAGE)) if i != 5], out


S.check('every take runs hot · never played · the clean silence is logged as the fallback', t_violent)


def t_runaway():
    care()
    reset(long={'내일 아침에'}, loop_first={'내일 아침에': 9})  # loops every time: the last resort hears it too
    out = asyncio.run(read(PASSAGE))
    assert out['skipped'] == [7], out
    row = next(r for r in rows() if r.get('kind') == 'sentence' and r.get('sentence_idx') == 7)
    assert len(row['kills']) == 4 and row['fallback'] == 'silence', row


S.check('the last resort still kills a real loop (5.6 s of one sound) · then the silence, logged', t_runaway)


def t_silence_knob():
    care(fallback='silence')
    reset(long={'너는 내 마음속에서'})
    out = asyncio.run(read(PASSAGE))
    assert out['skipped'] == [3], out
    row = next(r for r in rows() if r.get('kind') == 'sentence' and r.get('sentence_idx') == 3)
    assert row['fallback'] == 'silence' and len(row['kills']) == 3, row


S.check('her knob fallback: silence · the old way, still logged', t_silence_knob)


def t_speaker():
    """the speaker button's whole clips walk the same road (__init__.py: judge_clip, then the last resort)"""
    care()
    reset()
    cfg = vw.load()
    text = PASSAGE[3]
    sent = vw.Sentence(cfg, path='speech', text=text)
    assert sent.guard.script == 'hangul' and sent.max_tries == 3
    pcm = lambda x: (np.clip(x, -1, 0.99997) * 32767).astype(np.int16).tobytes()  # noqa: E731
    good = pcm(speak(text, 3))
    assert vw.judge_clip(sent, vw._wav_bytes(good), 'audio/wav') is True, sent.kills  # a Korean clip at her pace: kept
    sent = vw.Sentence(cfg, path='speech', text=text)
    long = pcm(np.concatenate([speak(text, s) for s in (4, 5, 6)]))
    takes = 0
    while True:
        takes += 1
        sent.seed()
        if vw.judge_clip(sent, vw._wav_bytes(long), 'audio/wav'):
            break
        if sent.spent and not sent.last_resort():
            break
    sent.close()
    row = rows()[-1]
    assert takes == 4 and sent.kept is not None and row['fallback'] == 'loose', (takes, row)
    assert sent.loose and sent.kept is not None  # 🔊 what the speaker door reads to say X-Petal-Welfare: loose


S.check('speaker clips · a Korean clip kept · too long every time → the last resort speaks it, logged', t_speaker)


def t_load():
    care(fallback='nope', runaway_x=0.5, scripts={'hangul': {'max_tries': 0}})
    c = vw.load()
    assert c['fallback'] == 'loose' and c['runaway_x'] == 2.0 and c['scripts']['hangul']['max_tries'] == 1, c


S.check('welfare.json · a broken knob keeps the default', t_load)

sys.exit(S.done())

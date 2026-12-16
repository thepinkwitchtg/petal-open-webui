"""🧪 page · a line spoken on its last chance (V-HANGUL's last resort: welfare's `fallback: "loose"`), desktop and phone

her welfare guard awake (stretch kills, every other rule only watched), the stand-in voice saying one line of her reply
far too long every time: that line is killed, then spoken on its last chance, and once her player reaches it the reply
wears one small quiet line in plain words (nothing new in the bar) · welfare's own row says loose · a reply read cleanly
wears nothing"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from check import Suite  # noqa: E402
from page import STATE, knobs, model_knobs, rhythm, run  # noqa: E402

S = Suite('page · last chance')
VOICE = Path(STATE['app']) / 'petal-voice'
WELFARE, ROWS = VOICE / 'welfare.json', VOICE / 'welfare.jsonl'
CARE = {'enabled': True, 'max_tries': 2, 'skip_silence_ms': 200, 'pairs_cap_mb': 0, 'fallback': 'loose',
        'acts': {'loop': 'watch', 'cover': 'watch', 'stretch': 'kill', 'hiss': 'watch', 'clip': 'watch', 'surge': 'watch'}}
SLOW = 'She walks the path barefoot'  # the third line of [[single]]: said three times too long, every take
MARK = "(() => { const e = document.querySelector('[data-petal-voice-loose]'); return e ? e.innerText : null; })()"
THREAD = "window.petalVoice ? window.petalVoice.thread : {state: 'none'}"


def loose_rows() -> list:
    try:
        rows = [json.loads(x) for x in ROWS.read_text().splitlines() if x.strip()]
    except OSError:
        return []
    return [r for r in rows if r.get('kind') == 'sentence' and r.get('fallback') == 'loose']


def awake(**voice) -> None:
    VOICE.mkdir(parents=True, exist_ok=True)
    WELFARE.write_text(json.dumps(CARE))
    knobs(**voice)
    model_knobs()


def asleep() -> None:
    WELFARE.unlink(missing_ok=True)
    knobs()


async def nearly_skipped(p):
    awake(slow={SLOW: 3})
    before = len(loose_rows())
    try:
        await p.new_chat()
        await p.send(f'[[single]] a story read aloud, {p.device}')
        await p.until(f"(t => t.state === 'playing')({THREAD})", 60, what='her voice')
        said = await p.until(MARK, 120, every=0.2, what='the quiet line, once her player reached it')
        assert said.strip().endswith('one line nearly got skipped: her voice said it on its last chance'), said
        rows = loose_rows()[before:]
        assert len(rows) == 1 and rows[0].get('recovered') is True and rows[0].get('kills') == ['stretch'] * 2, rows
        bar = await p.js("[...document.querySelectorAll('[data-petal-heart-pin], [data-petal-bar-item]')]"
                         ".filter(e => /last chance|nearly/.test(e.innerText)).length")
        assert bar == 0, 'nothing new in the bar'
        return said.strip()
    finally:
        asleep()


async def read_cleanly(p):
    awake()
    try:
        await p.new_chat()
        await p.send(f'[[single]] a story read cleanly, {p.device}')
        await p.until(f"(t => t.state === 'playing')({THREAD})", 60, what='her voice')
        await p.until(f"(t => t.state !== 'playing' && t.state !== 'loading')({THREAD})", 120, every=0.25,
                      what='her voice, to the end')
        assert await p.js(MARK) is None, 'a reply read cleanly wears no mark'
        return 'read to the end · no mark'
    finally:
        asleep()


SCENARIOS = [
    ('a line spoken on its last chance: one small quiet line on the reply', nearly_skipped),
    ('a reply read cleanly wears nothing', read_cleanly),
]

rhythm(False)
try:
    run(S, SCENARIOS, fresh_chat=False)
finally:
    asleep()
    model_knobs()
sys.exit(S.done())

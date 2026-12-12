"""🧪 page · "send the trail" (A55, moved under the 💗 heart in A57: the bar holds only what she pinned)

desktop and phone, while her voice speaks: no 🛰️ on the bar until she pins it · the heart's row sends the trail in one
tap (the file it keeps: 600, no words of hers) · her 📌 brings it to the bar and lets it go again · her switch off: no
row, no chip · a drift turns the row pink and puts a dot on the heart (unpinned), the pinned chip's edge pink · the
panel's own button (Ctrl+Alt+V) shares the one send"""

import asyncio
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from check import Skip, Suite  # noqa: E402
from page import STATE, knobs, rhythm, run  # noqa: E402

S = Suite('page · the trail send')
TRAILS = Path(STATE['app']) / 'petal-open-webui' / 'trails'
THREAD = "window.petalVoice ? window.petalVoice.thread : {state: 'none'}"
HEART = '[data-petal-heart]'
ROW = '[data-petal-heart-row="trail"]'
ROW_SEND = '[data-petal-trail-send="heart"]'
PIN = '[data-petal-heart-pin="trail"]'
BAR = '[data-petal-trail-send="bar"]'
PINS = "JSON.parse(localStorage.getItem('petal-heart-pins') ?? 'null')"


def sent_files():
    return sorted(TRAILS.glob('*/*.json')) if TRAILS.exists() else []


async def speaking(p, text='[[single]] [[pace=60]] a garden story'):
    rhythm(False)
    try:
        await p.new_chat()
        await p.send(text)
        await p.until(f"(t => t.state === 'playing')({THREAD})", 60, what='her voice')
    finally:
        rhythm(True)


async def tap(p, sel):
    if p.device == 'phone':
        await p.p.tap(sel)
    else:
        await p.p.click(sel)


async def open_heart(p):
    if not await p.p.query_selector('.phh-sheet'):
        await tap(p, HEART)
    await p.p.wait_for_selector('.phh-sheet', state='visible', timeout=5000)


async def close_heart(p):
    if await p.p.query_selector('.phh-sheet'):
        await p.p.keyboard.press('Escape')
        await p.p.wait_for_selector('.phh-sheet', state='detached', timeout=5000)


def check_file(p, new):
    assert len(new) == 1, new
    doc = json.loads(new[0].read_text())
    assert doc['kind'] == 'petal-trail-sent' and doc['trail']['kind'] == 'petal-trail', doc.keys()
    assert doc['page']['phone'] is (p.device == 'phone'), doc['page']
    assert doc['rows'] and all('text' not in r for r in doc['rows']), doc['rows'][:2]
    assert isinstance(doc['thread'], list) and doc['thread'], "her voice's last steps ride with it"
    assert oct(new[0].stat().st_mode & 0o777) == '0o600', oct(new[0].stat().st_mode & 0o777)
    raw = new[0].read_text()
    assert 'garden' not in raw and 'petal holds a drop' not in raw, 'a word of the reply leaked into the trail'
    return doc


async def bar_holds_only_her_pins(p):
    knobs(pace={'petal': 15}, rtf={'petal': 0.2})
    await speaking(p)
    await p.p.wait_for_selector('[data-petal-voice-stop]', state='visible', timeout=10000)
    assert await p.p.query_selector(BAR) is None, 'a 🛰️ on the bar she never pinned'
    pins = await p.js(PINS)
    assert pins is None or 'trail' not in pins, pins
    return f'⏹ only · her pins: {pins}'


async def row_sends(p):
    knobs(pace={'petal': 15}, rtf={'petal': 0.2})
    await speaking(p)
    await open_heart(p)
    await p.p.wait_for_selector(ROW, state='visible', timeout=5000)
    before = set(sent_files())
    await tap(p, ROW_SEND)
    toast = await p.p.wait_for_selector('text=/the trail is on the rig/', timeout=15000)
    said = (await toast.inner_text())[:140]
    doc = check_file(p, [f for f in sent_files() if f not in before])
    return f"{said} · {len(doc['trail']['moves'])} moves"


async def pin_brings_it_to_the_bar(p):
    knobs(pace={'petal': 15}, rtf={'petal': 0.2})
    await speaking(p)
    await open_heart(p)
    await p.p.wait_for_selector(ROW, state='visible', timeout=5000)
    await tap(p, PIN)
    pins = await p.js(PINS)
    assert 'trail' in pins, pins
    await close_heart(p)
    await p.p.wait_for_selector(BAR, state='visible', timeout=5000)
    before = set(sent_files())
    await tap(p, BAR)
    await p.p.wait_for_selector('text=/the trail is on the rig/', timeout=15000)
    check_file(p, [f for f in sent_files() if f not in before])
    await open_heart(p)
    await tap(p, PIN)
    assert 'trail' not in (await p.js(PINS)), 'her second tap lets it go'
    await close_heart(p)
    await p.p.wait_for_selector(BAR, state='detached', timeout=5000)
    return f'pinned {pins} → sent from the bar → let go'


async def switch_off(p):
    await p.js("localStorage.setItem('petal-trail-chip', 'off'); localStorage.setItem('petal-heart-pins', JSON.stringify(['trail']))")
    knobs(pace={'petal': 15}, rtf={'petal': 0.2})
    await p.p.reload()
    await speaking(p)
    await asyncio.sleep(1.0)
    assert await p.p.query_selector('[data-petal-voice-stop]') is not None, 'her ⏹ shows while she speaks'
    assert await p.p.query_selector(BAR) is None, 'the 🛰️ stays off the bar when her switch is off, pinned or not'
    await open_heart(p)
    assert await p.p.query_selector(ROW) is None, 'no row when her switch is off'
    await p.js("localStorage.removeItem('petal-trail-chip'); localStorage.removeItem('petal-heart-pins')")
    return '⏹ only, no row'


async def drift_turns_it_pink(p):
    # nova speaks in a pace the rig doesn't know yet (far from the gate's profile, ≈ 9 letters, and from whatever the rig
    # last heard of her: the pace swings between runs): the first guess is far off, the lead drifts, the recorder
    # catches it, the row turns pink and the heart wears its dot (the row unpinned)
    flip = Path(STATE['root']) / '.nova-pace'
    pace = 5 if (flip.read_text().strip() if flip.exists() else '16') == '16' else 16
    flip.write_text(str(pace))
    knobs(pace={'petal': 15, 'nova': pace, 'quick': 22}, rtf={'petal': 0.95, 'nova': 0.95, 'quick': 0.95})
    await speaking(p, '[[tags]] [[pace=60]] a story in voices')
    await p.until('window.petalVoice.trailLog.drift > 0', 60, every=0.2, what='a drift caught by the recorder')
    await p.p.wait_for_selector(f'{HEART}[data-petal-heart-trail]', timeout=5000)
    await open_heart(p)
    await p.p.wait_for_selector(f'{ROW_SEND}[data-trail-odd]', timeout=5000)
    await tap(p, PIN)
    await close_heart(p)
    await p.p.wait_for_selector(f'{BAR}[data-trail-odd]', timeout=5000)
    assert await p.p.query_selector(f'{HEART}[data-petal-heart-trail]') is None, 'pinned, the chip says it: no dot'
    log = await p.js('window.petalVoice.trailLog')
    return f"drift={log['drift']} · {log['odd'][-1]['cause'][:100]}"


async def panel_sends(p):
    knobs(pace={'petal': 15}, rtf={'petal': 0.2})
    if p.device == 'phone':
        raise Skip('the panel is Ctrl+Alt+V (desktop only)')
    await speaking(p)
    before = set(sent_files())
    await p.p.keyboard.press('Control+Alt+KeyV')
    btn = await p.p.wait_for_selector('[data-pvt-trail-send]', timeout=5000)
    await btn.click()
    await p.until("(() => { const s = document.querySelector('[data-pvt-trail-said]'); return s && /sent/.test(s.textContent) })()",
                  15, what="the panel's 'sent'")
    assert len([f for f in sent_files() if f not in before]) == 1
    return (await p.js("document.querySelector('[data-pvt-trail-said]').textContent"))[:120]


SCENARIOS = [
    ('the bar holds no 🛰️ until she pins it', bar_holds_only_her_pins),
    ("the heart's row sends the trail in one tap", row_sends),
    ('her 📌 brings it to the bar, and lets it go', pin_brings_it_to_the_bar),
    ('her switch off: no row, no chip', switch_off),
    ('a drift turns it pink (a dot on the heart while unpinned)', drift_turns_it_pink),
    ("the panel's send keeps the trail too", panel_sends),
]

try:
    run(S, SCENARIOS)
finally:
    rhythm(False)
    knobs()
sys.exit(S.done())

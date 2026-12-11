"""🧪 page · "send the trail" in one tap (A55): the 🛰️ beside her ⏹ (desktop and phone), the file it keeps (600, no
words of hers), her switch, its pink edge after a drift, and the panel's own button (Ctrl+Alt+V)"""

import asyncio
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from check import Skip, Suite  # noqa: E402
from page import STATE, knobs, rhythm, run  # noqa: E402

S = Suite('page · the trail chip')
TRAILS = Path(STATE['app']) / 'petal-open-webui' / 'trails'
THREAD = "window.petalVoice ? window.petalVoice.thread : {state: 'none'}"
CHIP = "[data-petal-trail-send]"


def sent_files():
    return sorted(TRAILS.glob("*/*.json")) if TRAILS.exists() else []


async def speaking(p, text="[[single]] [[pace=60]] a garden story"):
    rhythm(False)
    try:
        await p.new_chat()
        await p.send(text)
        await p.until(f"(t => t.state === 'playing')({THREAD})", 60, what="her voice")
    finally:
        rhythm(True)


async def chip_sends(p):
    knobs(pace={"petal": 15}, rtf={"petal": 0.2})
    await speaking(p)
    await p.p.wait_for_selector(CHIP, state="visible", timeout=10000)
    before = set(sent_files())
    if p.device == "phone":
        await p.p.tap(CHIP)
    else:
        await p.p.click(CHIP)
    toast = await p.p.wait_for_selector("text=/the trail is on the rig/", timeout=15000)
    said = (await toast.inner_text())[:160]
    new = [f for f in sent_files() if f not in before]
    assert len(new) == 1, new
    doc = json.loads(new[0].read_text())
    assert doc["kind"] == "petal-trail-sent" and doc["trail"]["kind"] == "petal-trail", doc.keys()
    assert doc["page"]["phone"] is (p.device == "phone"), doc["page"]
    assert doc["rows"] and all("text" not in r for r in doc["rows"]), doc["rows"][:2]
    assert isinstance(doc["thread"], list) and doc["thread"], "her voice's last steps ride with it"
    mode = oct(new[0].stat().st_mode & 0o777)
    assert mode == "0o600", mode
    # no words of hers ride: the reply's sentences never appear in the file
    raw = new[0].read_text()
    assert "garden" not in raw and "petal holds a drop" not in raw, "a word of the reply leaked into the trail"
    return f"{said} · {new[0].parent.name}/{new[0].name} · {len(doc['trail']['moves'])} moves · incident={doc.get('incident')}"


async def chip_off(p):
    await p.js("localStorage.setItem('petal-trail-chip', 'off')")
    knobs(pace={"petal": 15}, rtf={"petal": 0.2})
    await p.p.reload()
    await speaking(p)
    await asyncio.sleep(1.0)
    stop = await p.p.query_selector("[data-petal-voice-stop]")
    chip = await p.p.query_selector(CHIP)
    assert stop is not None, "her ⏹ shows while she speaks"
    assert chip is None, "the 🛰️ stays hidden when she turned it off"
    await p.js("localStorage.removeItem('petal-trail-chip')")
    return "⏹ only"


async def chip_glows_after_a_drift(p):
    # nova speaks in a pace the rig doesn't know yet (far from the gate's profile, ≈ 9 letters, and from whatever the rig
    # last heard of her: the pace swings between runs): the first guess is far off, the lead drifts, the recorder
    # catches it, the 🛰️'s edge turns pink
    flip = Path(STATE['root']) / '.nova-pace'
    pace = 5 if (flip.read_text().strip() if flip.exists() else "16") == "16" else 16
    flip.write_text(str(pace))
    knobs(pace={"petal": 15, "nova": pace, "quick": 22}, rtf={"petal": 0.95, "nova": 0.95, "quick": 0.95})
    await speaking(p, "[[tags]] [[pace=60]] a story in voices")
    await p.p.wait_for_selector(CHIP, state="visible", timeout=10000)
    await p.until("window.petalVoice.trailLog.drift > 0", 60, every=0.2, what="a drift caught by the recorder")
    await p.p.wait_for_selector(f"{CHIP}[data-trail-odd]", timeout=5000)
    log = await p.js("window.petalVoice.trailLog")
    return f"drift={log['drift']} · {log['odd'][-1]['cause'][:120]}"


async def panel_sends(p):
    knobs(pace={"petal": 15}, rtf={"petal": 0.2})
    if p.device == "phone":
        raise Skip("the panel is Ctrl+Alt+V (desktop only)")
    await speaking(p)
    before = set(sent_files())
    await p.p.keyboard.press("Control+Alt+KeyV")
    btn = await p.p.wait_for_selector("[data-pvt-trail-send]", timeout=5000)
    await btn.click()
    await p.until("(() => { const s = document.querySelector('[data-pvt-trail-said]'); return s && /sent/.test(s.textContent) })()",
                  15, what="the panel's 'sent'")
    new = [f for f in sent_files() if f not in before]
    assert len(new) == 1, new
    return (await p.js("document.querySelector('[data-pvt-trail-said]').textContent"))[:120]


SCENARIOS = [
    ("the 🛰️ sends the trail in one tap", chip_sends),
    ("her switch off: no 🛰️", chip_off),
    ("its edge turns pink after a drift", chip_glows_after_a_drift),
    ("the panel's send keeps the trail too", panel_sends),
]

try:
    run(S, SCENARIOS)
finally:
    rhythm(False)
    knobs()
sys.exit(S.done())

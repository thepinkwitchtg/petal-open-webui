"""🧪 page · A-SMALL · her keyboard folds when she sends (desktop and phone, in her skin)

  (each in a chat already going: there the same field used to be focused again after every send)
  by the arrow        phone: her thumb taps the arrow, the field lets go (the keyboard folds) and stays let go while
                      Petal answers; hush still draws her reply whisper in it ·
                      desktop: a click on the arrow, the field focused again after the send, as before
  focus to the end    phone: a send that leaves the focus in the field until it's gone (a browser that doesn't move
                      focus to a tapped button): the field still lets go · desktop: Enter, the field keeps its focus
  the whisper rides   she writes over hush's whisper and sends: the whisper she answered rides with her message (its
                      pin record names it, in the new chat), whatever the device does with the focus"""

import asyncio
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from api import Api  # noqa: E402
from check import Suite  # noqa: E402
from page import knobs, model_knobs, rhythm, run  # noqa: E402

S = Suite('page · her keyboard folds on send')
A = Api()
PINS = Path(A.state['root']) / 'data' / 'petal' / 'hush-pins.jsonl'
READ = 'a quiet line while you read'
NOW = '(window.petalHush && window.petalHush.now ? window.petalHush.now() : null)'
FOCUSED = "!!(document.activeElement && document.activeElement.closest && document.activeElement.closest('#chat-input'))"
FIELD = """(() => {
    const g = document.querySelector('.petal-hush-glass .ph-words');
    if (g && g.textContent && getComputedStyle(g.closest('.petal-hush-glass')).visibility !== 'hidden') return g.textContent;
    const e = document.querySelector('#chat-input p.is-editor-empty');
    const c = e ? getComputedStyle(e, '::before').content : 'none';
    try { return c && c !== 'none' ? JSON.parse(c) : ''; } catch (_) { return c; }
})()"""
REPLY_WHOLE = f"(() => {{ const n = {NOW}; return n && !n.live && n.from === 'reply (petal, as she wrote it)' ? n : null; }})()"


def pins() -> list:
    return [json.loads(x) for x in PINS.read_text().splitlines() if x.strip()] if PINS.exists() else []


async def poll(fn, timeout: float, what: str):
    t0 = time.monotonic()
    while not (got := fn()):
        if time.monotonic() - t0 > timeout:
            raise TimeoutError(f'waited {timeout}s for {what}')
        await asyncio.sleep(0.1)
    return got


async def settled(p) -> None:
    """a new chat, hush's open line whole in the field: she writes once the page has settled"""
    model_knobs(whisper=READ, gauges=True)
    await p.new_chat()
    await p.until(f"(() => {{ const n = {NOW}; return n && n.mode === 'open' && !n.live && n.chars > 0 ? n : null; }})()", 30,
                  what='hush settled on the new chat (her open line whole)')


async def type_whole(p, text: str) -> None:
    """her words in the field, every letter landed: a burst typed this fast on a fresh page can lose a few letters (seen
    in a full run), so the field is read back and typed again before anything is sent (never half a message)"""
    got = None
    for _ in range(3):
        await p.js("document.querySelector('#chat-input').focus()")
        await p.p.keyboard.press('Control+A')
        await p.p.keyboard.press('Backspace')
        await p.p.keyboard.type(text, delay=2)
        got = await p.js("(document.querySelector('#chat-input')?.innerText ?? '').trim()")
        if got == text:
            return
    raise AssertionError(f'the field never held her whole message: {got!r}')


SENT = "!(document.querySelector('#chat-input')?.textContent ?? '').trim()"


async def leaves(p) -> None:
    """her message left the field · a send that didn't leave (seen once in a full run: her Enter on a fresh chat still
    settling, her words still in the field) gets her click on the arrow, as the harness's own send does"""
    try:
        await p.until(SENT, 3, what='her message sent')
    except TimeoutError:
        await p.js("document.getElementById('send-message-button')?.click()")
        await p.until(SENT, 10, what='her message sent (by the arrow)')


async def write(p, text: str) -> None:
    await type_whole(p, text)
    assert await p.js(FOCUSED), 'she writes in the field (focused)'


async def a_chat(p) -> str:
    """a chat already going (the bug lived there: the same field focused again after each send): her first message,
    Petal's reply, hush's reply whisper whole · → the chat's id"""
    await settled(p)
    await write(p, 'hello, a first question for the stand-in')
    await (p.p.tap('#send-message-button') if p.device == 'phone' else p.p.keyboard.press('Enter'))
    await leaves(p)  # (the first exchange only: the sends under test keep their own gesture)
    await sent(p, 'hello, a first question for the stand-in')
    await p.until("document.body.innerText.includes('A small answer from the stand-in')", 60, what='Petal’s first reply')
    await p.until(REPLY_WHOLE, 40, what='hush’s first reply whisper, whole')
    return await p.until("(location.pathname.match(/\\/c\\/([^/?#]+)/) || [])[1] || null", 20, what='the chat')


async def answered(p, before: int) -> None:
    """Petal's second reply, and hush's whisper for it whole"""
    await p.until(f"document.body.innerText.split('A small answer from the stand-in').length > {before}", 60,
                  what='Petal’s reply')
    await p.until(REPLY_WHOLE, 40, what='hush’s reply whisper, whole')


def replies(text: str) -> int:
    return text.count('A small answer from the stand-in')


async def sent(p, text: str) -> None:
    """her message in the chat, the field emptied, the send's own refocus (if any) given its moment"""
    await p.until(f"""(() => [...document.querySelectorAll('.user-message')].some((m) => m.innerText.includes({json.dumps(text)}))
        && !(document.querySelector('#chat-input')?.textContent ?? '').trim())()""", 30, what='her message sent')
    await p.p.wait_for_timeout(800)


async def by_the_arrow(p):
    await a_chat(p)
    seen = replies(await p.js('document.body.innerText')) + 1
    text = 'a quiet question for the stand-in'
    await write(p, text)
    await (p.p.tap('#send-message-button') if p.device == 'phone' else p.p.click('#send-message-button'))
    await sent(p, text)
    right_after = await p.js(FOCUSED)
    await answered(p, seen)
    n, whisper, later = await p.js(NOW), await p.js(FIELD), await p.js(FOCUSED)
    assert whisper == READ and n['mode'] == 'reply', f'hush draws her reply whisper in the field after the send: {whisper!r} {n}'
    if p.device == 'phone':
        assert not right_after and not later, f'the field let go and stays let go (focused: {right_after} · {later})'
        return 'her thumb on the arrow · the field let go (keyboard folded) · hush drew in it, then the reply whisper'
    assert right_after and later, f'the field focused again, as before (focused: {right_after} · {later})'
    return 'a click on the arrow · the field focused again, as before · hush drew in it'


async def focus_to_the_end(p):
    await a_chat(p)
    seen = replies(await p.js('document.body.innerText')) + 1
    text = 'a second quiet question for the stand-in'
    await write(p, text)
    if p.device == 'phone':  # a browser that leaves the focus in the field while the arrow is tapped
        await p.js("document.getElementById('send-message-button').click()")
    else:
        await p.p.keyboard.press('Enter')
    await sent(p, text)
    now = await p.js(FOCUSED)
    await answered(p, seen)
    later = await p.js(FOCUSED)
    if p.device == 'phone':
        assert not now and not later, f'the field let go even with the focus in it to the end (focused: {now} · {later})'
        return 'the focus in the field to the end · still let go'
    assert now and later, f'Enter keeps the field focused (focused: {now} · {later})'
    return 'Enter · the field keeps its focus'


async def the_whisper_rides(p):
    chat = await a_chat(p)
    before = len(pins())
    text = 'yes, petal, i hear you'
    await write(p, text)  # over her reply whisper: the whisper she answers is held
    await (p.p.tap('#send-message-button') if p.device == 'phone' else p.p.keyboard.press('Enter'))
    await sent(p, text)
    rows = await poll(lambda: [r for r in pins()[before:] if r.get('chat_id') == chat], 15, 'her pin record in this chat')
    focused = await p.js(FOCUSED)
    assert rows[-1].get('whisper') == READ, f'the whisper she answered rode with her send: {rows[-1].get("whisper")!r}'
    assert focused == (p.device != 'phone'), f'the focus, as this device keeps it: {focused}'
    return 'the whisper she answered rode with her message' + (' · the field let go' if p.device == 'phone' else ' · focused')


SCENARIOS = [
    ('by the arrow: her phone lets the field go, the desktop focuses it again', by_the_arrow),
    ('focus to the end: her phone still lets go, Enter on the desktop keeps it', focus_to_the_end),
    ('the whisper she answered rides with her send', the_whisper_rides),
]

knobs()
rhythm(False)
try:
    run(S, SCENARIOS, fresh_chat=False, storage={'theme': 'petal', 'petal-autoplay': 'off'})  # her skin: hush lives in it
finally:
    model_knobs()
sys.exit(S.done())

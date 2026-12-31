"""the edges as they are painted, for the page suites (A-SKIN-b · A-VIBES-e)

  planted()    a chat of these replies in her account, her short questions between them
  envelope()   a slow slide of the words under an edge: the most a letter ever shows in each row of pixels, which draws the
               fade itself
  dissolves()  those rows, from the edge inward: gone at the edge (or as much of it as her strength takes), whole past the
               reach, no step anywhere on the way"""

import base64
import time
import uuid

from page import B, call

LINES = '\n\n'.join(f'Bed {i} rests until spring, and the hedge keeps watch over it while the whole garden sleeps under its own dark. ' * 3 for i in range(16))
CODE = '```python\n' + '\n'.join(f'lantern_{i:02d} = wake("bed {i}", at={i * 3})  # and the hedge answers' for i in range(60)) + '\n```'

# the brightest a letter gets in each CSS row of a column of the page, over its own quiet ground: [row] → 0 … 765
ROWS = r"""async ([b64, x, w, y0, y1]) => {
  const img = new Image(); img.src = 'data:image/png;base64,' + b64; await img.decode(); const c = document.createElement('canvas'); c.width = img.width; c.height = img.height;
  const g = c.getContext('2d', { willReadFrequently: true }); g.drawImage(img, 0, 0); const k = img.width / innerWidth; const out = [];
  for (let y = y0; y < y1; y++) { const d = g.getImageData(Math.round(x * k), Math.round(y * k), Math.round(w * k), Math.max(1, Math.floor(k))).data; const v = [];
    for (let i = 0; i < d.length; i += 4) v.push(d[i] + d[i + 1] + d[i + 2]); v.sort((a, b) => a - b); out.push(v.at(-1) - v[v.length >> 2]); }
  return out; }"""
DIFF = r"""async ([a, b, [x, y, w, h]]) => {
  const at = async (s) => { const i = new Image(); i.src = 'data:image/png;base64,' + s; await i.decode(); const c = document.createElement('canvas'); c.width = i.width; c.height = i.height;
    const g = c.getContext('2d', { willReadFrequently: true }); g.drawImage(i, 0, 0); const k = i.width / innerWidth; return g.getImageData(Math.round(x * k), Math.round(y * k), Math.round(w * k), Math.round(h * k)).data; };
  const p = await at(a), q = await at(b); const steps = []; for (let i = 0; i < p.length; i += 4) steps.push(Math.max(Math.abs(p[i] - q[i]), Math.abs(p[i + 1] - q[i + 1]), Math.abs(p[i + 2] - q[i + 2])));
  steps.sort((m, n) => m - n); return [steps[Math.floor(steps.length * 0.999)], steps.at(-1)]; }"""
# where the conversation is cut: under the tab strip (or the phone's title row), and at the bar's top edge
CUTS = """(sel) => { const b = [...document.querySelectorAll(sel)].find((e) => e.checkVisibility()); const r = b.getBoundingClientRect(); const nav = document.querySelector('nav #navbar-bg-gradient-to-b');
  const title = nav && nav.checkVisibility() ? document.querySelector('nav').getBoundingClientRect().bottom : null;
  return { x: r.x, w: r.width, top: Math.round(title ?? r.y), foot: Math.round(r.bottom), title: title !== null }; }"""
PANE = "document.querySelector('#messages-container')"
SIDE = """[...document.querySelectorAll('#sidebar *')].find((x) => getComputedStyle(x).overflowY === 'auto' && x.checkVisibility() && x.scrollHeight > x.clientHeight + 40)"""


async def shot(p) -> str:
    return base64.b64encode(await p.p.screenshot(type='png')).decode()


async def tap(p, sel: str) -> None:
    await (p.p.locator(sel).last.tap() if p.device == 'phone' else p.p.locator(sel).last.click())


def planted(title: str, replies: list[str]) -> tuple[str, list[str]]:
    now = int(time.time()) - 3600
    turns = [x for i, r in enumerate(replies) for x in (('user', f'and bed {i}?'), ('assistant', r))]
    ids = [str(uuid.uuid4()) for _ in turns]
    hist = {ids[i]: {'id': ids[i], 'parentId': ids[i - 1] if i else None, 'childrenIds': [ids[i + 1]] if i + 1 < len(ids) else [], 'role': role, 'content': text,
                     'timestamp': now + 60 * i, **({'models': ['stub']} if role == 'user' else {'model': 'stub', 'done': True})} for i, (role, text) in enumerate(turns)}
    res = call('POST', '/api/v1/chats/new', {'chat': {'title': title, 'models': ['stub'], 'history': {'messages': hist, 'currentId': ids[-1]}, 'messages': list(hist.values())}})
    return res['id'], ids


async def opened(p, cid: str, last: str) -> None:
    await p.p.goto(f'{B}/c/{cid}', wait_until='domcontentloaded')
    await p.until(f"!!document.querySelector('#message-{last}')", 40, what='her chat')
    # a word from another chat may land over an edge while it's read (a title written, a reply done): it stands over
    # everything on purpose, and it isn't what is read here
    await p.js("(() => { const s = document.createElement('style'); s.textContent = '[data-sonner-toaster] { display: none !important; }'; document.head.append(s); })()")
    await p.p.wait_for_timeout(900)
    await p.js('document.activeElement?.blur()')


async def envelope(p, scroller: str, x: float, w: float, y0: int, y1: int, steps: int = 9, by: float = 5) -> list[float]:
    """the most a letter ever shows in each row, over a slow slide of the words (so every row meets a letter's strokes)"""
    best = [0.0] * (y1 - y0)
    for _ in range(steps):
        rows = await p.p.evaluate(ROWS, [await shot(p), x, w, y0, y1])
        best = [max(a, b) for a, b in zip(best, rows)]
        await p.js(f'(() => {{ const e = {scroller}; e.scrollTop += {by}; }})()')
        await p.p.wait_for_timeout(90)
    return best


def dissolves(rows: list[float], reach: int, name: str, white: float = 520, strength: float = 1.0) -> str:
    """rows from the edge inward: nothing at the edge (or what her strength leaves), whole past the dusk, and no step
    anywhere on the way"""
    full = max(rows)
    share = [r / full for r in rows]
    left = 1 - strength
    edge = share[: max(2, round(reach * 0.07))]  # the very edge: as much of a short dusk as of a long one
    assert full > white, f'{name}: her words are white past the dusk: {full:.0f} of 765'
    if strength == 1:
        assert max(edge) < 0.06, f'{name}: no letter at the very edge: {[round(s, 2) for s in share[:8]]}'
    else:
        assert abs(max(edge) - left) < 0.09, f'{name}: at the very edge {left:.0%} of a letter is left: {[round(s, 2) for s in share[:8]]}'
    assert max(share[reach - 2: reach + 10]) > 0.93, f'{name}: every letter whole past {reach} px: {[round(s, 2) for s in share[reach - 4: reach + 10]]}'
    smooth = [max(share[max(0, i - 2): i + 3]) for i in range(len(share))]  # (a row between two strokes reads a little low)
    step = max(b - a for a, b in zip(smooth, smooth[1:]))
    assert step < 0.17, f'{name}: they thin out without a step: the largest is {step:.2f}: {[round(s, 2) for s in smooth[:reach + 4]]}'
    half = next(i for i, s in enumerate(smooth) if s > left + strength / 2)
    assert reach * 0.3 < half < reach * 0.8, f'{name}: half way at {half} of {reach} px'
    return f'{name} half gone at {half} px of {reach}'


async def open_list(p) -> None:
    if not await p.js("document.querySelector('#sidebar')?.dataset.state === 'true'"):
        await (p.p.locator('button[aria-label="Open Sidebar"]:visible').first.tap() if p.device == 'phone' else p.p.locator('button[aria-label="Open Sidebar"]:visible').first.click())
        await p.p.wait_for_timeout(800)
    if p.device == 'desktop':
        await p.p.mouse.move(900, 450)
    await p.until(f'!!({SIDE})', 20, what='the list, longer than its room')


def enough_chats(n: int = 46) -> None:
    have = call('GET', '/api/v1/chats/?page=1') or []
    for i in range(max(0, n - len(have))):
        planted(f'lanterns by the water {i}', ['yes~'])

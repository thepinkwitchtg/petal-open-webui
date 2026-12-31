"""🧪 page · the dusk at the edges, hers to tune (A-VIBES-e · lily dec 31: "the edge fade feels too dark"), desktop and phone,
under her 🌸 theme · read from the page as it is painted (lib/edge_paint.py)

  as it began       nothing on the page and nothing in her account until she moves a dial · 💗 vibes says 56 px · 80 px · 100%,
                    and its two small windows are the page's own dusk at its true size
  strength          a slide under her finger: the page behind follows before she lets go, nothing saved · let go, it is hers,
                    saved once, and there after a reload · painted: that much of a letter goes at the very edge, no less and no
                    more, both ends, and the fade keeps its shape
  how far           the big − + go by 4 px, a tap on the line jumps · painted: words whole past the reach she set, top and foot
  clear air         a dusk that reaches far: the first line, a jump, a long code block's header and the last line all stand
                    past it · none at all: words whole to the edge, and nothing makes room for one any more
  her place         the words hold still under her eyes while the top grows; at its end a chat stays at its end, at its start
                    at its start
  each device       the other one's dials in one tap, saved apart, and this page doesn't move for them
  the list          the list of her chats follows in its own measure, both ends
  her picture       over a picture of hers the words thin out by her dials too, the picture whole
  still             no motion, and nothing changes while she's idle
  as it began, again  one tap: the page and her account hold nothing of it
  another theme     none of it
"""

import asyncio
import base64
import io
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from check import Suite  # noqa: E402
from edge_paint import CODE, CUTS, LINES, PANE, SIDE, dissolves, enough_chats, envelope, open_list, opened, planted, tap  # noqa: E402
from page import call, model_knobs, rhythm, run, settings  # noqa: E402

S = Suite('page · the dusk, hers to tune')
FIRST = {'top': 56, 'foot': 80, 'strength': 100}
MAX = {'top': 160, 'foot': 160, 'strength': 100}
SHEET = "document.getElementById('petal-dusk')"
SAYS = """(() => Object.fromEntries(['top', 'foot', 'strength'].map((k) => [k, parseInt(document.querySelector(`[data-petal-step-value="dusk-${k}"]`)?.textContent ?? '-1')])))()"""
# the dusk each edge of the page wears now, and the small windows', as computed
WORN = """(() => { const h = (s, ps) => { const e = document.querySelector(s); if (!e) return null; const c = getComputedStyle(e, ps); return c.content === 'none' ? null : Math.round(parseFloat(c.height)); };
  const nav = document.querySelector('nav #navbar-bg-gradient-to-b'), title = nav && nav.checkVisibility();
  return { top: title ? Math.round(-parseFloat(getComputedStyle(nav).bottom)) : h('#chat-pane', '::before'), foot: h('#messages-container + div', '::before'),
    windows: ['top', 'foot'].map((e) => h(`[data-petal-dusk-sample="${e}"]`, '::before')) }; })()"""


def dev(p) -> str:
    return 'phone' if p.device == 'phone' else 'pc'


def saved() -> dict | None:
    return ((call('GET', '/api/v1/users/user/settings') or {}).get('ui') or {}).get('petalDusk')


async def account(want, what: str, timeout: float = 8):
    t0, got = time.monotonic(), None
    while time.monotonic() - t0 < timeout:
        got = saved()
        if want(got):
            return got
        await asyncio.sleep(0.15)
    raise AssertionError(f'{what}: her account holds {json.dumps(got)}')


async def open_dusk(p) -> None:
    if not await p.p.query_selector('.phh-sheet'):
        await tap(p, '[data-petal-heart]')
    await p.p.wait_for_selector('.phh-sheet', state='visible', timeout=5000)
    if not await p.p.query_selector('[data-petal-vibes]'):
        await tap(p, '[data-petal-vibes-open]')
    await p.p.wait_for_selector('[data-petal-dusk]', state='attached', timeout=5000)
    await p.js("document.querySelector('[data-petal-dusk]').scrollIntoView({ block: 'start' })")
    await p.p.wait_for_timeout(350)


async def close_heart(p) -> None:
    await p.p.keyboard.press('Escape')
    await p.p.keyboard.press('Escape')
    await p.until("!document.querySelector('.phh-sheet')", 5, what='the heart closed')
    await p.js('document.activeElement?.blur()')


async def at(p, key: str, value: float) -> tuple[float, float]:
    """where on her slide a number is"""
    return tuple(await p.p.evaluate("""([k, v, max]) => { const s = document.querySelector(`[data-petal-dusk-slide="${k}"]`), r = s.getBoundingClientRect(), t = parseFloat(getComputedStyle(s).getPropertyValue('--thumb')) * 16;
        return [r.x + t / 2 + (r.width - t) * (v / max), r.y + r.height / 2]; }""", [key, value, MAX[key]]))


async def slide(p, key: str, to: int, held=None) -> None:
    """her finger (or her mouse) on the slide's own dot, moved a little at a time · held: looked at before she lets go"""
    now = (await p.js(SAYS))[key]
    (x0, y), (x1, _) = await at(p, key, now), await at(p, key, to)
    path = [x0 + (x1 - x0) * i / 10 for i in range(11)]
    if p.device == 'phone':
        cdp = await p.p.context.new_cdp_session(p.p)
        send = lambda kind, x=None: cdp.send('Input.dispatchTouchEvent', {'type': kind, 'touchPoints': [] if x is None else [{'x': x, 'y': y}]})  # noqa: E731
        await send('touchStart', path[0])
        for x in path[1:]:
            await send('touchMove', x)
            await p.p.wait_for_timeout(16)
        if held:
            await held()
        await send('touchEnd')
        await cdp.detach()
        return
    await p.p.mouse.move(path[0], y)
    await p.p.mouse.down()
    for x in path[1:]:
        await p.p.mouse.move(x, y)
        await p.p.wait_for_timeout(16)
    if held:
        await held()
    await p.p.mouse.up()


async def both_ends(p, top: int, foot: int, strength: float) -> str:
    """the conversation's two edges, as painted"""
    k = await p.p.evaluate(CUTS, '#messages-container')
    x, w = k['x'] + k['w'] * 0.62, k['w'] * 0.2
    out = []
    for name, reach, y0, y1 in (('the top', top, k['top'], k['top'] + top + 40), ('the foot', foot, k['foot'] - foot - 40, k['foot'])):
        await p.js(f'{PANE}.scrollTop = 700')
        await p.p.wait_for_timeout(350)
        rows = await envelope(p, PANE, x, w, y0, y1, 13)  # (past a paragraph's short last line and the gap under it)
        out.append(dissolves(rows if name == 'the top' else rows[::-1], reach, name, strength=strength))
    return ' · '.join(out)


# ── nothing until she moves one ──
async def as_it_began(p):
    settings(petalVibes=None, petalDusk=None)
    cid, ids = planted('as it began', [LINES])
    await opened(p, cid, ids[-1])
    assert await p.js(f'{SHEET} === null'), 'nothing on the page'
    await open_dusk(p)
    k = await p.js(WORN)
    assert await p.js(SAYS) == FIRST, f'the dials say where it starts: {await p.js(SAYS)}'
    assert k == {'top': 56, 'foot': 80, 'windows': [56, 80]}, f'the page, and the two small windows at the same true size: {k}'
    assert not await p.p.query_selector('[data-petal-dusk-first]'), 'nothing to bring back yet'
    who = await p.js("document.querySelector('[data-petal-dusk]').textContent.replace(/\\s+/g, ' ').trim()")
    assert who.startswith(f"the dusk at the edges · {'this phone' if p.device == 'phone' else 'this computer'}"), who
    big = await p.js("[...document.querySelectorAll('[data-petal-dusk-dial] :is(button, input)')].map((e) => Math.round(e.getBoundingClientRect().height))")
    assert len(big) == 9 and min(big) >= (44 if p.device == 'phone' else 36), f'big targets: {big}'
    await p.p.wait_for_timeout(900)
    assert saved() is None and await p.js(f'{SHEET} === null'), 'looking at them writes nothing'
    return f'56 px · 80 px · 100%, drawn by the skin alone · looking writes nothing · targets {min(big)} px and more'


# ── how strong ──
async def strength(p):
    settings(petalVibes=None, petalDusk=None)
    cid, ids = planted('how strong', [LINES, LINES])
    await opened(p, cid, ids[-1])
    await open_dusk(p)
    saves = []
    p.p.on('request', lambda r: saves.append(r.post_data) if r.url.endswith('/user/settings/update') else None)
    seen = {}

    async def held():
        await p.until(f"({SAYS}).strength === 50", 3, what='its number, as she slides')
        await p.p.wait_for_timeout(80)
        seen['page'] = await p.js("getComputedStyle(document.querySelector('#messages-container + div'), '::before').getPropertyValue('--dusk-k').trim()")
        seen['window'] = await p.js("getComputedStyle(document.querySelector('[data-petal-dusk-sample=foot]'), '::before').getPropertyValue('--dusk-k').trim()")
        await p.p.wait_for_timeout(900)
        seen['saves'] = len(saves)

    await slide(p, 'strength', 50, held)
    assert seen == {'page': '0.5', 'window': '0.5', 'saves': 0}, f'under her finger the page and the windows follow, nothing is saved: {seen}'
    mine = {'v': 1, dev(p): {**FIRST, 'strength': 50}}
    await account(lambda got: got == mine, 'let go: it is hers')
    assert len(saves) == 1 and json.loads(saves[0]) == {'ui': {'petalDusk': mine}}, f'saved once, and nothing else with it: {saves}'
    await opened(p, cid, ids[-1])
    await p.until(f'!!{SHEET}', 10, what='worn after a reload')
    said = await both_ends(p, 56, 80, 0.5)
    settings(petalDusk={'v': 1, dev(p): {**FIRST, 'strength': 0}})
    await opened(p, cid, ids[-1])
    await p.until(f'!!{SHEET}', 10, what='no dusk at all')
    k = await p.p.evaluate(CUTS, '#messages-container')
    x, w = k['x'] + k['w'] * 0.62, k['w'] * 0.2
    for name, y0, y1 in (('the top', k['top'] + 1, k['top'] + 41), ('the foot', k['foot'] - 41, k['foot'] - 1)):
        await p.js(f'{PANE}.scrollTop = 700')
        await p.p.wait_for_timeout(350)
        rows = await envelope(p, PANE, x, w, y0, y1)
        assert min(max(rows[max(0, i - 1): i + 2]) for i in range(len(rows))) > 0.9 * max(rows), f'{name}: whole right to the edge: {[round(r) for r in rows]}'
    settings(petalDusk=None)
    return f'under her finger the page follows, saved once when she lets go · half a letter left at the edge: {said} · at 0% every letter whole to the edge'


# ── how far ──
async def how_far(p):
    settings(petalVibes=None, petalDusk=None)
    cid, ids = planted('how far', [LINES, LINES])
    await opened(p, cid, ids[-1])
    await open_dusk(p)
    for _ in range(2):
        await tap(p, '[data-petal-step-down="dusk-top"]')
    await tap(p, '[data-petal-step-up="dusk-foot"]')
    assert await p.js(SAYS) == {'top': 48, 'foot': 84, 'strength': 100}, f'by 4 px: {await p.js(SAYS)}'
    x, y = await at(p, 'foot', 120)
    await (p.p.touchscreen.tap(x, y) if p.device == 'phone' else p.p.mouse.click(x, y))
    await p.until(f"({SAYS}).foot === 120", 3, what='a tap on the line, and it is there')
    x, y = await at(p, 'top', 104)
    await (p.p.touchscreen.tap(x, y) if p.device == 'phone' else p.p.mouse.click(x, y))
    await p.until(f"({SAYS}).top === 104", 3, what='and the top')
    k = await p.js(WORN)
    assert k == {'top': 104, 'foot': 120, 'windows': [104, 120]}, f'worn at once: {k}'
    await account(lambda got: got == {'v': 1, dev(p): {'top': 104, 'foot': 120, 'strength': 100}}, 'her reach')
    await close_heart(p)
    said = await both_ends(p, 104, 120, 1)
    settings(petalDusk={'v': 1, dev(p): {'top': 24, 'foot': 32, 'strength': 100}})
    await opened(p, cid, ids[-1])
    await p.until(f'!!{SHEET}', 10, what='a short one')
    short = await both_ends(p, 24, 32, 1)
    settings(petalDusk=None)
    return f'steps of 4, a tap on the line jumps · {said} · short: {short}'


# ── nothing rests under it ──
async def clear_air(p):
    settings(petalVibes=None)
    cid, ids = planted('clear air, far', [LINES, 'Here it is:\n\n' + CODE + '\n\nRun it before dusk.', LINES])
    out = []
    for name, dial in (('far', {'top': 160, 'foot': 160, 'strength': 100}), ('none', {'top': 160, 'foot': 160, 'strength': 0})):
        settings(petalDusk={'v': 1, dev(p): dial})
        await opened(p, cid, ids[-1])
        await p.until(f'!!{SHEET}', 10, what='her dusk')
        k = await p.p.evaluate(CUTS, '#messages-container')
        reach = dial['top'] if dial['strength'] else 0
        await p.js(f'{PANE}.scrollTop = 0')
        await p.p.wait_for_timeout(350)
        first = await p.js(f"document.querySelector('#message-{ids[0]} [data-petal-her] p').getBoundingClientRect().y")
        await p.js(f"document.querySelector('#message-{ids[4]}').scrollIntoView({{block: 'start'}})")
        await p.p.wait_for_timeout(350)
        jump = await p.js(f"document.querySelector('#message-{ids[4]} [data-petal-her]').getBoundingClientRect().y")
        await p.until(f"!!document.querySelector('#message-{ids[3]} [data-petal-code] :is(.cm-content, pre code)')", 30, what='the code')
        await p.js(f"(() => {{ const b = {PANE}, c = document.querySelector('#message-{ids[3]} [data-petal-code]').getBoundingClientRect(); b.scrollTop += c.y - {k['top']} + 430; }})()")
        await p.p.wait_for_timeout(350)
        code = await p.js(f"document.querySelector('#message-{ids[3]} [data-petal-code] > .sticky').getBoundingClientRect().y")
        await p.js(f'{PANE}.scrollTop = 1e7')
        await p.p.wait_for_timeout(350)
        last = await p.js(f"""(() => {{ const r = document.createRange(); r.selectNodeContents(document.querySelector('#message-{ids[-1]} .markdown-prose')); return {PANE}.getBoundingClientRect().bottom - Math.max(...[...r.getClientRects()].filter((x) => x.height > 4).map((x) => x.bottom)); }})()""")
        k0 = k['top']
        if dial['strength']:
            assert first - k0 >= reach, f'{name}: the first line rests past it: {first - k0:.0f} of {reach}'
            assert reach - 6 <= jump - k0 <= reach + 40, f'{name}: a jump lands past it, close to it: {jump - k0:.0f} of {reach}'
            assert reach - 22 <= code - k0 <= reach + 4, f'{name}: a code header waits below it: {code - k0:.0f} of {reach}'
            assert last >= dial['foot'], f'{name}: the last line stands above it: {last:.0f} of {dial["foot"]}'
        else:
            assert jump - k0 <= 24 and code - k0 <= 12, f'{name}: nothing makes room for a dusk that isn’t there: a jump {jump - k0:.0f}, a code header {code - k0:.0f}'
            assert 60 <= first - k0 <= 100 and 80 <= last <= 130, f'{name}: both ends as they began: {first - k0:.0f} · {last:.0f}'
        out.append(f'{name}: first line {first - k0:.0f}, a jump {jump - k0:.0f}, a code header {code - k0:.0f}, last line {last:.0f} px')
    settings(petalDusk=None)
    return ' · '.join(out)


# ── her words hold still ──
async def her_place(p):
    settings(petalVibes=None, petalDusk=None)
    cid, ids = planted('her place', [LINES, LINES])
    await opened(p, cid, ids[-1])
    out = []
    mark = f"document.querySelector('#message-{ids[2]}').getBoundingClientRect().top"
    left = f"(() => {{ const b = {PANE}; return [Math.round(b.scrollTop), Math.round(b.scrollHeight - b.clientHeight - b.scrollTop)]; }})()"
    for where, key in (('between', 'top'), ('at its end', 'foot'), ('at its start', 'top')):
        settings(petalDusk=None)
        await opened(p, cid, ids[-1])
        await p.js(f"{PANE}.scrollTop = {dict(zip(('between', 'at its end', 'at its start'), (600, 10 ** 7, 0)))[where]}")
        await p.p.wait_for_timeout(350)
        await open_dusk(p)
        before = await p.js(mark)
        moved = []

        async def held():
            moved.append(abs(await p.js(mark) - before))

        await slide(p, key, 160, held)
        await p.p.wait_for_timeout(250)
        moved.append(abs(await p.js(mark) - before))
        top, end = await p.js(left)
        if where == 'between':
            assert max(moved) < 1.5, f'between: her words hold still while the dusk reaches further: moved {moved}'
        elif where == 'at its end':
            assert end <= 1 and max(moved) > 60, f'at its end: it stays there, its last line above the dusk: {end} px left, lifted {moved}'
        else:
            assert top == 0 and max(moved) > 60, f'at its start: it stays there, its first line past the dusk: at {top}, lowered {moved}'
        out.append(f'{where} {max(moved):.0f}')
        await close_heart(p)
    settings(petalDusk=None)
    return 'her words moved, in px: ' + ' · '.join(out)


# ── each device its own ──
async def each_device(p):
    other = 'pc' if dev(p) == 'phone' else 'phone'
    settings(petalVibes=None, petalDusk={'v': 1, dev(p): {'top': 40, 'foot': 64, 'strength': 80}})
    cid, ids = planted('each device', [LINES])
    await opened(p, cid, ids[-1])
    await open_dusk(p)
    assert await p.js(SAYS) == {'top': 40, 'foot': 64, 'strength': 80}, await p.js(SAYS)
    here = await p.js(WORN)
    await tap(p, f'[data-petal-dusk-device="{other}"]')
    await p.until(f"({SAYS}).top === 56", 3, what='the other one, as it began')
    assert not await p.p.query_selector('[data-petal-dusk-first]'), 'that one was never moved'
    await tap(p, '[data-petal-step-down="dusk-strength"]')
    k = await p.js(WORN)
    assert (k['top'], k['foot']) == (here['top'], here['foot']) == (40, 64) and k['windows'] == [56, 80], f'this page stays, the windows show the other: {k}'
    assert await p.js("getComputedStyle(document.querySelector('#messages-container + div'), '::before').getPropertyValue('--dusk-k').trim()") == '0.8', 'its strength too'
    got = await account(lambda got: other in (got or {}), 'saved apart')
    assert got == {'v': 1, dev(p): {'top': 40, 'foot': 64, 'strength': 80}, other: {**FIRST, 'strength': 95}}, got
    settings(petalDusk=None)
    return f'the {other} at 95% from here, this one still 40 · 64 · 80%'


# ── the list follows ──
async def the_list(p):
    settings(petalVibes=None, petalDusk={'v': 1, dev(p): {'top': 112, 'foot': 120, 'strength': 100}})
    enough_chats()
    cid, ids = planted('the open one', ['Good.'])
    await opened(p, cid, ids[-1])
    await open_list(p)
    head = await p.js("document.querySelector('#sidebar .sidebar').getBoundingClientRect().bottom")
    foot = int(await p.js("[...document.querySelectorAll('#sidebar .sidebar')].at(-1).getBoundingClientRect().y"))
    out = []
    for name, reach, y0, y1 in (('the head', 88, int(head), int(head) + 128), ('the foot', 66, foot - 106, foot)):  # 44 px at the first 56 and 80
        await p.js(f'({SIDE}).scrollTop = 420')
        await p.p.wait_for_timeout(400)
        rows = await envelope(p, f'({SIDE})', 14, 120, y0, y1, 10, 4)
        out.append(dissolves(rows if name == 'the head' else rows[::-1], reach, name))
    settings(petalDusk=None)
    return ' · '.join(out)


# ── over a picture of hers ──
async def her_picture(p):
    from PIL import Image
    im = Image.new('RGB', (64, 48))
    im.putdata([(200 - y * 2, 110 + x // 2, 160 - y) for y in range(48) for x in range(64)])
    buf = io.BytesIO()
    im.save(buf, 'PNG')
    settings(petalVibes=None, petalDusk={'v': 1, dev(p): {'top': 40, 'foot': 112, 'strength': 60}}, backgroundImageUrl='data:image/png;base64,' + base64.b64encode(buf.getvalue()).decode())
    try:
        cid, ids = planted('her picture, her dusk', [LINES])
        await opened(p, cid, ids[-1])
        await p.until("!!document.querySelector('.bg-cover[style*=background-image]')", 10, what='her picture behind the chat')
        k = await p.p.evaluate(CUTS, '#messages-container')
        x, w = k['x'] + k['w'] * 0.62, k['w'] * 0.2
        out = []
        for name, reach, y0, y1 in ([] if k['title'] else [('the top', 40, k['top'], k['top'] + 80)]) + [('the foot', 112, k['foot'] - 152, k['foot'])]:
            await p.js(f'{PANE}.scrollTop = 500')
            await p.p.wait_for_timeout(350)
            rows = await envelope(p, PANE, x, w, y0, y1)
            out.append(dissolves(rows if name == 'the top' else rows[::-1], reach, name, 430, 0.6))
        return ' · '.join(out)
    finally:
        settings(backgroundImageUrl=None, petalDusk=None)


# ── still, and back in one tap ──
async def still_and_back(p):
    settings(petalVibes=None, petalDusk={'v': 1, dev(p): {'top': 96, 'foot': 40, 'strength': 70}})
    cid, ids = planted('still', [LINES])
    await opened(p, cid, ids[-1])
    await open_dusk(p)
    await p.p.wait_for_timeout(500)
    idle = await p.p.evaluate("""async () => { let n = 0; const mo = new MutationObserver((r) => { n += r.length; });
        for (const e of [document.head, document.querySelector('#chat-pane'), document.querySelector('.phh-sheet')]) mo.observe(e, { subtree: true, childList: true, attributes: true, characterData: true });
        await new Promise((ok) => setTimeout(ok, 1800)); mo.disconnect();
        const moving = [document.querySelector('#chat-pane'), document.querySelector('#sidebar'), document.querySelector('.phh-sheet')].flatMap((e) => e?.getAnimations({ subtree: true }) ?? []).filter((a) => a.playState === 'running').length;
        return [n, moving]; }""")
    assert idle == [0, 0], f'nothing changes, nothing moves: {idle}'
    await tap(p, '[data-petal-dusk-first]')
    await p.until(f'{SHEET} === null', 3, what='the page holds nothing of it')
    assert await p.js(SAYS) == FIRST and (await p.js(WORN))['windows'] == [56, 80], await p.js(WORN)
    await account(lambda got: got is None, 'nor her account')
    await p.until("!document.querySelector('[data-petal-dusk-first]')", 3, what='its chip gone')
    return 'idle: nothing changes, nothing moves · as it began in one tap, on the page and in her account'


async def another_theme(p):
    settings(petalDusk={'v': 1, 'pc': {'top': 120, 'foot': 120, 'strength': 50}, 'phone': {'top': 120, 'foot': 120, 'strength': 50}})
    cid, ids = planted('another theme, her dusk', [LINES])
    await opened(p, cid, ids[-1])
    k = await p.js("""(() => { const c = (s, ps) => { const e = document.querySelector(s); return e ? getComputedStyle(e, ps) : null; };
        return [c('#chat-pane', '::before').content, c('#messages-container + div', '::before').content, c('#messages-container').scrollPaddingTop, c("#chat-pane section[aria-labelledby='chat-conversation']").paddingTop]; })()""")
    settings(petalDusk=None)
    assert k == ['none', 'none', 'auto', '0px'], f'none of it: {k}'
    return 'no sheet, no room made: upstream’s own'


SCENARIOS = [
    ('🌘 as it began: nothing until she moves one', as_it_began),
    ('🌘 how strong: under her finger, then hers', strength),
    ('🌘 how far: words whole past her reach', how_far),
    ('🌘 clear air: nothing rests under a dusk that reaches far', clear_air),
    ('🌘 her place: her words hold still while it grows', her_place),
    ('🌘 each device its own', each_device),
    ('🌘 the list of her chats follows', the_list),
    ('🌘 over a picture of hers too', her_picture),
    ('🌘 still at rest, and back in one tap', still_and_back),
]
OTHER = [('🌘 another theme: none of it', another_theme)]

rhythm(False)
try:
    run(S, SCENARIOS, fresh_chat=False, storage={'theme': 'petal', 'petal-autoplay': 'off'})
    run(S, OTHER, fresh_chat=False, storage={'theme': 'dark', 'petal-autoplay': 'off'})
finally:
    model_knobs()
    settings(petalVibes=None, petalDusk=None)
sys.exit(S.done())

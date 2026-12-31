"""🧪 page · where words leave the screen (A-SKIN-b · lily dec 30: "nothing looks cut or stacked"), desktop and phone, under
her 🌸 theme · read from the page as it is painted: a reply slides under the edge a few pixels at a time, and the brightest
letter each row of pixels ever shows draws the fade itself

  the conversation  at its top and at its foot, on both screens: no letter at the very edge, every letter whole past the
                    dusk, and in between they thin out without a step · on her phone nothing ghosts behind the title
  no band           with the words hidden, the sheets on or off paint the very same room, to the last shade
  still             no motion, no click taken: a tap in the dusk reaches the words under it
  clear air         a jump to a message lands under the dusk, the line Petal is writing stands above the bar's, a long code
                    block's header waits below it with its buttons lit and no code over it; at rest its first line keeps
                    every letter, stuck, the lines thin out under it too
  her picture       a picture behind the chat stays whole, edge to edge: there the words thin out themselves
  another tab       a chat open in a second tab wears both edges too, and so does each side of a split
  the list          the same at the head and the foot of the list of her chats · at rest its head has none · scrolled,
                    nothing of a row (its ⋯ either) passes over the head · at its end the last chat rests in clear air
  another theme     none of it
"""

import base64
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from check import Suite  # noqa: E402
from edge_paint import CODE, CUTS, DIFF, LINES, PANE, ROWS, SIDE, dissolves, enough_chats, envelope, open_list, opened, planted, shot  # noqa: E402
from page import model_knobs, rhythm, run, settings  # noqa: E402

S = Suite('page · where words leave the screen')
TOP, FOOT, LIST = 56, 80, 44  # how far each dusk reaches (3.5rem · 5rem · 2.75rem), until she moves it (page/dusk.py)


async def conversation(p):
    settings(petalVibes=None, petalDusk=None)
    cid, ids = planted('the long beds', [LINES, LINES])
    await opened(p, cid, ids[-1])
    k = await p.p.evaluate(CUTS, '#messages-container')
    assert k['title'] == (p.device == 'phone'), f'her phone has a title row, her computer a tab strip: {k}'
    x, w = k['x'] + k['w'] * 0.62, k['w'] * 0.2  # Petal's words, clear of the arrow and the round button over the bar
    out = []
    await p.js(f'{PANE}.scrollTop = 700')
    await p.p.wait_for_timeout(400)
    top = await envelope(p, PANE, x, w, k['top'], k['top'] + TOP + 40)
    out.append(dissolves(top, TOP, 'the top'))
    await p.js(f'{PANE}.scrollTop = 700')
    await p.p.wait_for_timeout(400)
    foot = await envelope(p, PANE, x, w, k['foot'] - FOOT - 40, k['foot'])
    out.append(dissolves(foot[::-1], FOOT, 'the foot'))
    # nothing between the dusk and the bar either: letters end between two pixels, none may show in the crack
    if k['title']:  # nothing ghosts behind the title: the same row of the page, whatever slides under it
        a = await shot(p)
        await p.js(f'{PANE}.scrollTop += 11')
        await p.p.wait_for_timeout(250)
        most = (await p.p.evaluate(DIFF, [a, await shot(p), [0, 0, k['w'], k['top'] - 1]]))[1]
        assert most <= 6, f'no letter ghosts behind the title: {most}'
        out.append(f'behind the title nothing ({most})')
    # the dusk takes no click: the point in the middle of it is the words' own
    under = await p.js(f"[{k['top'] + 20}, {k['foot'] - 20}].map((y) => !!document.elementFromPoint({x + 10}, y)?.closest('#messages-container'))")
    assert under == [True, True], f'a tap in the dusk reaches the words: {under}'
    moving = await p.js("[...document.querySelectorAll('#chat-pane, #chat-pane > *, nav')].flatMap((e) => e.getAnimations().filter((a) => a.playState === 'running').map((a) => a.animationName ?? 'waapi'))")
    assert not moving, f'still: {moving}'
    return ' · '.join(out)


SHEETS = """html.petal #chat-pane::before, html.petal #chat-pane > * + div::before, html.petal #navbar-bg-gradient-to-b, html.petal #sidebar .sidebar-bg-gradient-to-b,
  html.petal #sidebar .sidebar-bg-gradient-to-t { display: none !important; }"""
QUIET = '#messages-container > *, #sidebar .overflow-y-auto > *, #chat-pane > * + div > * { visibility: hidden !important; }'


async def no_band(p):
    """a sheet nobody could find: with the words out of the way, the room paints the same with and without it"""
    settings(petalVibes=None, petalDusk=None)
    enough_chats()
    cid, ids = planted('the quiet room', [LINES])
    out = []
    for size in ([None] if p.device == 'phone' else [(1366, 900), (1920, 1080), (1366, 620)]):
        if size:
            await p.p.set_viewport_size({'width': size[0], 'height': size[1]})
        await opened(p, cid, ids[-1])
        for where in ('the chat', 'the list'):
            if where == 'the list':
                await open_list(p)
                await p.js(f'({SIDE}).scrollTop = 300')
            await p.js("(c) => { const s = document.createElement('style'); s.id = 'quiet'; s.textContent = c; document.head.append(s); }", QUIET)
            await p.p.wait_for_timeout(350)
            a = await shot(p)
            await p.js("(c) => { const s = document.createElement('style'); s.id = 'gone'; s.textContent = c; document.head.append(s); }", SHEETS)
            await p.p.wait_for_timeout(350)
            vw, vh = await p.js('[innerWidth, innerHeight]')
            most, edge = await p.p.evaluate(DIFF, [a, await shot(p), [0, 0, vw, vh]])
            assert most <= 2, f'{size} {where}: a band of {most} shades (its strongest pixel {edge})'
            out.append(f"{where} {size[0] if size else 'phone'} ({most})")
            await p.js("document.querySelectorAll('#quiet, #gone').forEach((e) => e.remove())")
    return 'the same room with or without the sheets, in shades: ' + ' · '.join(out)


async def clear_air(p):
    settings(petalVibes=None, petalDusk=None)
    cid, ids = planted('clear air', [LINES, 'Here it is:\n\n' + CODE + '\n\nRun it before dusk.', LINES])
    await opened(p, cid, ids[-1])
    k = await p.p.evaluate(CUTS, '#messages-container')
    clear = k['top'] + TOP
    # a jump to a message (the outline, a search's answer): its first line under the dusk, close to it
    await p.js(f"document.querySelector('#message-{ids[2]}').scrollIntoView({{block: 'start'}})")
    await p.p.wait_for_timeout(400)
    y = await p.js(f"document.querySelector('#message-{ids[2]} [data-petal-her]').getBoundingClientRect().y")
    assert clear - 6 <= y <= clear + 40, f'a jump lands in clear air: its words at {y:.0f}, the dusk ends at {clear}'
    # a long code block, at rest: its first line, right under its header, keeps every letter
    await p.until(f"!!document.querySelector('#message-{ids[3]} [data-petal-code] :is(.cm-content, pre code)')", 30, what='the code')
    await p.js(f"(() => {{ const b = {PANE}, c = document.querySelector('#message-{ids[3]} [data-petal-code]').getBoundingClientRect(); b.scrollTop += c.y - 220; }})()")
    await p.p.wait_for_timeout(400)
    line = await p.js(f"""(() => {{ const e = document.querySelector('#message-{ids[3]} [data-petal-code] > .sticky').getBoundingClientRect(); return [e.x + 2, e.bottom - 1, e.width - 4, 24]; }})()""")
    whole = await shot(p)
    await p.js("(() => { const s = document.createElement('style'); s.id = 'bare'; s.textContent = 'html.petal #chat-pane [data-petal-code] > .sticky::before { display: none !important; }'; document.head.append(s); })()")
    await p.p.wait_for_timeout(250)
    lost = (await p.p.evaluate(DIFF, [whole, await shot(p), line]))[1]
    await p.js("document.querySelector('#bare').remove()")
    assert lost <= 3, f'at rest nothing is taken from its first line: {lost} shades'
    # read to its middle: its header below the dusk, its buttons lit, no code over it
    await p.js(f"(() => {{ const b = {PANE}, c = document.querySelector('#message-{ids[3]} [data-petal-code]').getBoundingClientRect(); b.scrollTop += c.y - {k['top']} + 430; }})()")
    await p.p.wait_for_timeout(500)
    h = await p.js(f"""(() => {{ const e = document.querySelector('#message-{ids[3]} [data-petal-code] > .sticky'), r = e.getBoundingClientRect(), c = [...e.querySelectorAll('button')].at(-1).getBoundingClientRect();
        return {{ y: r.y, bottom: r.bottom, x: r.x, w: r.width, copy: [c.x, c.y, c.width, c.height] }}; }})()""")
    assert clear - 22 <= h['y'] <= clear + 4, f"its header waits below the dusk ({clear}): {h}"
    b64 = await shot(p)
    copy = max(await p.p.evaluate(ROWS, [b64, h['copy'][0], h['copy'][2], int(h['copy'][1]), int(h['copy'][1] + h['copy'][3])]))
    over = max(await p.p.evaluate(ROWS, [b64, h['x'] + h['w'] * 0.1, h['w'] * 0.4, k['top'] + 1, int(h['y'])]))
    assert copy > 300, f'its Copy is lit: {copy}'
    assert over < 24, f'no line of code over it: {over}'
    under = await envelope(p, PANE, h['x'] + h['w'] * 0.1, h['w'] * 0.4, int(h['bottom']) + 1, int(h['bottom']) + 42, 8, 3)
    assert max(under[:3]) < 0.4 * max(under) and max(under[14:]) > 0.93 * max(under), f'the lines thin out under it, none sliced: {[round(u) for u in under[:20]]}'
    # the line Petal is writing: above the bar's dusk the whole way
    await p.new_chat()
    await p.send('[[long]] [[pace=1]] the first bed')
    await p.until("document.querySelectorAll('[data-petal-say]').length === 1 && document.querySelector('[data-petal-say]').textContent.includes('number 20')", 60, what='a full page')
    await p.send('[[long]] [[pace=40]] and the next')
    gaps = []
    for _ in range(40):
        g = await p.js("""(() => { const says = document.querySelectorAll('[data-petal-say]'); if (says.length < 2) return null; const m = says[1].querySelector('.markdown-prose'); if (!m?.textContent.trim()) return null;
            const r = document.createRange(); r.selectNodeContents(m); const b = [...r.getClientRects()].filter((x) => x.height > 4).map((x) => x.bottom); return b.length ? document.querySelector('#messages-container').getBoundingClientRect().bottom - Math.max(...b) : null; })()""")
        if g is not None:
            gaps.append(g)
        await p.p.wait_for_timeout(90)
    assert len(gaps) > 12 and min(gaps) >= FOOT, f'the newest line stands above the dusk ({FOOT} px): {sorted(set(round(g) for g in gaps))}'
    return f"a jump lands at {y:.0f} (dusk to {clear}) · a code header at {h['y']:.0f}, Copy lit, nothing over it · Petal's newest line {min(gaps):.0f} px over the bar"


async def her_picture(p):
    """a picture of hers behind the chat: whole from edge to edge, with the words thinning out over it"""
    from PIL import Image  # (a small one, drawn here)
    import io
    im = Image.new('RGB', (64, 48))
    im.putdata([(200 - y * 2, 110 + x // 2, 160 - y) for y in range(48) for x in range(64)])
    buf = io.BytesIO()
    im.save(buf, 'PNG')
    settings(petalVibes=None, backgroundImageUrl='data:image/png;base64,' + base64.b64encode(buf.getvalue()).decode())
    try:
        cid, ids = planted('her picture', [LINES])
        await opened(p, cid, ids[-1])
        await p.until("!!document.querySelector('.bg-cover[style*=background-image]')", 10, what='her picture behind the chat')
        k = await p.p.evaluate(CUTS, '#messages-container')
        sheets = await p.js("[getComputedStyle(document.querySelector('#chat-pane'), '::before').content, getComputedStyle(document.querySelector('#messages-container + div'), '::before').content]")
        assert sheets == ['none', 'none'], f'no sheet over it: {sheets}'
        x, w = k['x'] + k['w'] * 0.62, k['w'] * 0.2
        out = []
        await p.js(f'{PANE}.scrollTop = 500')
        await p.p.wait_for_timeout(400)
        if not k['title']:  # (on her phone the header keeps the top, as upstream's does over a picture)
            out.append(dissolves(await envelope(p, PANE, x, w, k['top'], k['top'] + TOP + 40), TOP, 'the top', 430))
            await p.js(f'{PANE}.scrollTop = 500')
            await p.p.wait_for_timeout(300)
        out.append(dissolves((await envelope(p, PANE, x, w, k['foot'] - FOOT - 40, k['foot']))[::-1], FOOT, 'the foot', 430))
        # the picture itself, words hidden: the same with the mask or without it, no line where one ends
        await p.js("(c) => { const s = document.createElement('style'); s.id = 'quiet'; s.textContent = c; document.head.append(s); }", QUIET)
        await p.p.wait_for_timeout(300)
        a = await shot(p)
        await p.js("document.querySelector('#messages-container').style.setProperty('mask', 'none', 'important')")
        await p.p.wait_for_timeout(300)
        most, edge = await p.p.evaluate(DIFF, [a, await shot(p), [k['x'], k['top'] + 60 if k['title'] else 0, k['w'], k['foot'] - 60]])
        assert most <= 1, f'her picture whole: {most} (its strongest pixel {edge})'
        return ' · '.join(out) + f' · her picture whole ({most})'
    finally:
        settings(backgroundImageUrl=None)


async def another_tab(p):
    """her second chat, in a tab of its own, then beside the first (a computer's: her phone shows one at a time)"""
    if p.device == 'phone':
        return 'one chat at a time on a phone'
    settings(petalVibes=None, petalDusk=None)
    cid, ids = planted('the first tab', [LINES])
    await opened(p, cid, ids[-1])
    await p.p.locator('button[aria-label="New tab"]:visible').first.click()
    await p.p.get_by_text('New Chat', exact=True).last.click()
    field = '[id^="chat-tab-input-"][contenteditable=true]'
    await p.p.wait_for_selector(field, state='visible', timeout=20000)
    await p.p.wait_for_timeout(500)
    tab = "[id^='note-messages-']"
    for i in range(1, 5):  # enough of her words to slide a whole edge under
        await p.p.locator(field).first.click()
        await p.p.keyboard.type(f'[[long]] [[pace=1]] bed {i}', delay=3)
        await p.p.keyboard.press('Enter')
        await p.until(f"((document.querySelector(\"{tab}\")?.textContent ?? '').match(/number 20 of/g) ?? []).length === {i}", 60, what=f'her second chat, reply {i}')
        await p.p.wait_for_timeout(500)
    box = f'document.querySelector("{tab}")'
    out = []
    for split in (False, True):
        if split:
            await p.p.locator('button[aria-label="Split screen"]:visible').first.click()
            await p.p.wait_for_timeout(1200)
        k = await p.p.evaluate(CUTS, tab)
        assert k['w'] < 700 if split else k['w'] > 1000, k
        x, w = k['x'] + k['w'] * (0.62 if split else 0.58), k['w'] * 0.2
        # its second reply slid under the top, then under the bar
        await p.js(f"(() => {{ const b = {box}, r = b.querySelectorAll('[data-petal-say]')[1].getBoundingClientRect(); b.scrollTop += r.y - {k['top']} + 90; }})()")
        await p.p.wait_for_timeout(400)
        top = await envelope(p, box, x, w, k['top'], k['top'] + TOP + 40)
        await p.js(f"(() => {{ const b = {box}, r = b.querySelectorAll('[data-petal-say]')[1].getBoundingClientRect(); b.scrollTop += r.y - {k['foot']} + 170; }})()")
        await p.p.wait_for_timeout(400)
        foot = await envelope(p, box, x, w, k['foot'] - FOOT - 40, k['foot'])
        out.append(f"{'beside the first' if split else 'in its tab'}: {dissolves(top, TOP, 'the top')} · {dissolves(foot[::-1], FOOT, 'the foot')}")
    return ' · '.join(out)


async def the_list(p):
    settings(petalVibes=None, petalDusk=None)
    enough_chats()
    cid, ids = planted('the open one', ['Good.'])
    await opened(p, cid, ids[-1])
    await open_list(p)
    head = await p.js("(() => { const r = document.querySelector('#sidebar .sidebar').getBoundingClientRect(); return [r.x, r.bottom, r.width]; })()")
    seen = "getComputedStyle(document.querySelector('#sidebar .sidebar-bg-gradient-to-b')).visibility"
    assert await p.js(seen) == 'hidden', 'at rest, nothing over its head'
    rest = await shot(p)
    x, w = 14, 120  # the titles' own column
    await p.js(f'({SIDE}).scrollTop = 420')
    await p.p.wait_for_timeout(400)
    assert await p.js(seen) == 'visible'
    most = (await p.p.evaluate(DIFF, [rest, await shot(p), [0, 0, head[2] - 2, head[1] - 9]]))[1]
    assert most <= 8, f'scrolled, nothing of a row passes over the head, its ⋯ neither: {most}'
    y = int(head[1])
    top = await envelope(p, f'({SIDE})', x, w, y, y + LIST + 40, 10, 4)
    out = [f'over the head nothing ({most})', dissolves(top, LIST, 'the head')]
    foot_y = int(await p.js("[...document.querySelectorAll('#sidebar .sidebar')].at(-1).getBoundingClientRect().y"))
    await p.js(f'({SIDE}).scrollTop = 420')
    await p.p.wait_for_timeout(300)
    foot = await envelope(p, f'({SIDE})', x, w, foot_y - LIST - 40, foot_y, 10, 4)
    out.append(dissolves(foot[::-1], LIST, 'the foot'))
    # at its end (every chat loaded) the last one rests in clear air
    for _ in range(12):
        await p.js(f'({SIDE}).scrollTop = 1e7')
        await p.p.wait_for_timeout(350)
    last = await p.js("(() => { const r = [...document.querySelectorAll('#sidebar-chat-item')].at(-1).getBoundingClientRect(); return [r.y, r.bottom]; })()")
    if last[1] < foot_y:  # (a very long account goes on loading: its last row isn't here yet)
        assert last[1] <= foot_y - LIST + 6, f'the last chat rests above the dusk: {last} · the foot at {foot_y}'
        lit = max(await p.p.evaluate(ROWS, [await shot(p), x, w, int(last[0]), int(last[1])]))
        assert lit > 520, f'its title whole: {lit}'
        out.append(f'its last chat {foot_y - last[1]:.0f} px clear')
    return ' · '.join(out)


async def another_theme(p):
    cid, ids = planted('another theme', [LINES])
    await opened(p, cid, ids[-1])
    k = await p.js("""(() => { const c = (s, ps) => { const e = document.querySelector(s); return e ? getComputedStyle(e, ps) : null; };
        return [document.documentElement.classList.contains('petal'), c('#chat-pane', '::before').content, c('#messages-container + div', '::before').content, c('#messages-container').scrollPaddingTop]; })()""")
    assert k == [False, 'none', 'none', 'auto'], f'none of it: {k}'
    return 'no sheet, no padding: upstream’s own'


SCENARIOS = [
    ('🌆 the conversation: words dissolve at its top and at its foot', conversation),
    ('🌆 no band: the sheets are the room itself', no_band),
    ('🌆 clear air: a jump, a code header, the line Petal is writing', clear_air),
    ('🌆 a picture of hers behind the chat stays whole', her_picture),
    ('🌆 a second tab and a split wear the same edges', another_tab),
    ('🌆 the list of her chats: its head, its foot, its end', the_list),
]
OTHER = [('🌆 another theme: none of it', another_theme)]

rhythm(False)
try:
    run(S, SCENARIOS, fresh_chat=False, storage={'theme': 'petal', 'petal-autoplay': 'off'})
    run(S, OTHER, fresh_chat=False, storage={'theme': 'dark', 'petal-autoplay': 'off'})
finally:
    model_knobs()
    settings(petalVibes=None, petalDusk=None)
sys.exit(S.done())

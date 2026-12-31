"""🧪 page · how her entries are drawn (A-SKIN-b · lily dec 30: "not decided yet", so three to try and none chosen · A-DIARY,
dec 31: two quiet ones more, fine and contour, in her desktop's own violet line), desktop and phone, under her 🌸 theme

  none chosen     nothing saved, or a look saved before: her entries wear the strand she has, the page says nothing else
  the dial        💗 → vibes → me → my entries: six chips a thumb can't miss, each drawn by the very rule its entry wears ·
                  one tap and every entry on the page wears it, at the same size · kept with her look, there after a reload
                  · the strand again in one tap
  a look's own    a second look wears its own; switching looks switches it
  her words       white on every shape, as painted: the brightest ground under a letter still leaves 10:1 · her selection
                  the same tint · square, glass and blush read pink where the strand, fine and contour read violet
  the quiet line  fine and contour, as painted: one violet along the edge (her desktop's own), a pixel wide, seen on the
                  light it stands on and never a pink in it
  small windows   the search shows her words in the shape she chose, without a bubble
  her field too   (A-VIBES-e · lily dec 31: "cute, but only the strand matches the chat bar") each shape dresses the chat bar
                  and the edit box: the same corners, the same line, the same light as her entries, as computed and as
                  painted, their right edges one line down the page · nothing moves or grows with a shape · the strand and
                  the bar as they were · the small scene in vibes drawn by the same rule
  in her field    her typing in true white and the whisper stay easy to read on every shape, at rest and lit · a temporary
                  chat keeps its dashes, in the shape's own colour
  another theme   upstream's own bubble and bar, whatever she chose
"""

import asyncio
import base64
import json
import sys
import time
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from check import Suite  # noqa: E402
from looks import kept  # noqa: E402
from page import B, call, model_knobs, rhythm, run, settings  # noqa: E402

S = Suite('page · her entries, a shape for each')
WHITE = 'rgb(255, 255, 255)'
SELECT = 'rgba(255, 91, 247, 0.54)'
SHAPES = ['strand', 'fine', 'contour', 'square', 'glass', 'blush']
VIOLET = ('strand', 'fine', 'contour')
FINE = [74, 52, 92]  # --petal-fine, the line her desktop rules things with
# what makes each one itself, as computed: its corners, the light it wears, how many gradients its line is made of
FACTS = {'strand': ('0px 0px 18px', 'radial-gradient', 2), 'fine': ('0px 0px 18px', 'radial-gradient', 2),
         'contour': ('12px 12px 18px', 'radial-gradient', 0), 'square': ('0px', 'linear-gradient(270deg', 2),
         'glass': ('12px', 'linear-gradient(', 1), 'blush': ('22px 22px 6px', 'linear-gradient(200deg', 0)}
WORDS = ['yes', 'one low bench, yes. and I want it to feel like the garden kept a secret for me, somewhere between a lantern and a promise',
         'can you make `sunset.json` wake the lanterns?\n\n> a garden is a promise\n\n- the door first\n- then the water']
READ = r"""(sel) => { const e = document.querySelector(sel); if (!e) return null; const c = getComputedStyle(e), a = getComputedStyle(e, '::after'), r = e.getBoundingClientRect();
  return { ground: c.backgroundColor, image: c.backgroundImage, corners: c.borderRadius, shadow: c.boxShadow, lines: a.content === 'none' ? 0 : (a.backgroundImage.match(/linear-gradient/g) || []).length, flat: a.content === 'none' ? null : a.backgroundColor,
    clicks: a.content === 'none' ? 'none' : a.pointerEvents, ink: getComputedStyle(e.querySelector('p') ?? e).color, size: [Math.round(r.width * 10) / 10, Math.round(r.height * 10) / 10],
    words: ((q) => q && [q.x, q.y, q.width, q.height])(e.querySelector('.markdown-prose')?.getBoundingClientRect()) }; }"""
# the ground her words stand on, as painted (their own box, her letters hidden): its brightest pixel, and one near its strongest
GROUND = r"""async ([b64, [x, y, w, h]]) => {
  const img = new Image(); img.src = 'data:image/png;base64,' + b64; await img.decode(); const c = document.createElement('canvas'); c.width = img.width; c.height = img.height;
  const g = c.getContext('2d', { willReadFrequently: true }); g.drawImage(img, 0, 0); const k = img.width / innerWidth;
  const d = g.getImageData(Math.round(x * k), Math.round(y * k), Math.round(w * k), Math.round(h * k)).data; const px = [];
  for (let i = 0; i < d.length; i += 4) px.push([d[i], d[i + 1], d[i + 2]]); const sum = (p) => p[0] + p[1] + p[2]; px.sort((p, q) => sum(p) - sum(q));
  return { brightest: px.at(-1), strong: px[Math.floor(px.length * 0.95)] }; }"""


def lum(rgb: list[int]) -> float:
    lin = [(v / 255) / 12.92 if v / 255 <= 0.04045 else ((v / 255 + 0.055) / 1.055) ** 2.4 for v in rgb]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def contrast(a: list[int], b: list[int]) -> float:
    x, y = sorted((lum(a), lum(b)), reverse=True)
    return (x + 0.05) / (y + 0.05)


async def tap(p, sel: str) -> None:
    await (p.p.locator(sel).last.tap() if p.device == 'phone' else p.p.locator(sel).last.click())


def planted(title: str = 'her entries') -> tuple[str, list[str]]:
    now = int(time.time()) - 3600
    turns = [x for i, w in enumerate(WORDS) for x in (('user', w), ('assistant', f'The garden heard you, {i + 1}.'))]
    ids = [str(uuid.uuid4()) for _ in turns]
    hist = {ids[i]: {'id': ids[i], 'parentId': ids[i - 1] if i else None, 'childrenIds': [ids[i + 1]] if i + 1 < len(ids) else [], 'role': role, 'content': text,
                     'timestamp': now + 60 * i, **({'models': ['stub']} if role == 'user' else {'model': 'stub', 'done': True})} for i, (role, text) in enumerate(turns)}
    res = call('POST', '/api/v1/chats/new', {'chat': {'title': title, 'models': ['stub'], 'history': {'messages': hist, 'currentId': ids[-1]}, 'messages': list(hist.values())}})
    return res['id'], ids


async def opened(p, cid: str, last: str) -> None:
    await p.p.goto(f'{B}/c/{cid}', wait_until='domcontentloaded')
    await p.until(f"!!document.querySelector('#message-{last}')", 40, what='her chat')
    await p.p.wait_for_timeout(700)


async def open_vibes(p) -> None:
    if not await p.p.query_selector('.phh-sheet'):
        await tap(p, '[data-petal-heart]')
    await p.p.wait_for_selector('.phh-sheet', state='visible', timeout=5000)
    if not await p.p.query_selector('[data-petal-vibes]'):
        await tap(p, '[data-petal-vibes-open]')
    await p.p.wait_for_selector('[data-petal-entries]', state='visible', timeout=5000)


SAYS = "document.documentElement.getAttribute('data-petal-entry')"
DIAL = """[...document.querySelectorAll('[data-petal-entry-pick]')].map((b) => [b.dataset.petalEntryPick, b.getAttribute('aria-checked') === 'true'])"""


async def account(p, want, what: str, timeout: float = 10) -> dict:
    t0, got = time.monotonic(), {}
    while time.monotonic() - t0 < timeout:
        got = ((call('GET', '/api/v1/users/user/settings') or {}).get('ui') or {}).get('petalVibes') or {}
        if want({x.get('id'): x.get('entry') for x in got.get('looks') or []}, got.get('on')):
            return got
        await asyncio.sleep(0.2)
    raise AssertionError(f'{what}: her account holds {json.dumps(got)[:400]}')


def is_shape(k: dict, shape: str) -> None:
    corners, light, lines = FACTS[shape]
    assert k['corners'] == corners and k['image'].startswith(light) and k['lines'] == lines, f"{shape}: {k['corners']} · {k['image'][:40]} · {k['lines']} line(s)"
    assert k['ground'] == 'rgba(0, 0, 0, 0)' and k['clicks'] == 'none' and k['ink'] == WHITE, f'{shape}: no solid ground, no click taken, white words: {k}'
    assert (k['shadow'] != 'none') == (shape == 'blush'), f"{shape}: {k['shadow']}"
    assert (k['flat'] == f'rgb({FINE[0]}, {FINE[1]}, {FINE[2]})') == (shape == 'contour'), f"{shape}: one flat line, all around, is contour's: {k['flat']}"


async def none_chosen(p):
    out = []
    for name, saved in (('nothing saved', None), ('a look saved before', kept())):
        settings(petalVibes=saved)
        cid, ids = planted()
        await opened(p, cid, ids[-1])
        assert await p.js(SAYS) is None, f'{name}: the page says nothing'
        for i in (0, 2, 4):
            is_shape(await p.p.evaluate(READ, f'#message-{ids[i]} [data-petal-her]'), 'strand')
        await open_vibes(p)
        dial = await p.js(DIAL)
        assert dial == [[s, s == 'strand'] for s in SHAPES], f'{name}: six chips, the one she has pressed: {dial}'
        out.append(name)
    settings(petalVibes=None)
    return ' · '.join(out) + ': the strand, its chip pressed, nothing chosen for her'


async def the_dial(p):
    settings(petalVibes=None)
    cid, ids = planted()
    await opened(p, cid, ids[-1])
    first = {i: (await p.p.evaluate(READ, f'#message-{ids[i]} [data-petal-her]'))['size'] for i in (0, 2, 4)}
    await open_vibes(p)
    tall = await p.js("[...document.querySelectorAll('[data-petal-entry-pick]')].map((b) => { const r = b.getBoundingClientRect(); return [Math.round(r.width), Math.round(r.height)]; })")
    assert all(w >= 90 and h >= (52 if p.device == 'phone' else 44) for w, h in tall), f'big targets: {tall}'
    seen = []
    for shape in ('fine', 'contour', 'square', 'glass', 'blush', 'strand'):
        await tap(p, f'[data-petal-entry-pick="{shape}"]')
        await p.until(f"({SAYS} ?? 'strand') === '{shape}'", 3, what=f'{shape}, worn at once')
        for i in (0, 2, 4):  # one word · a long one · code, a quote and a list
            k = await p.p.evaluate(READ, f'#message-{ids[i]} [data-petal-her]')
            is_shape(k, shape)
            assert k['size'] == first[i], f'{shape}: no word moves: {k["size"]} was {first[i]}'
        # the chip never lies: it is drawn by the rule its entry wears
        chip, entry = await p.p.evaluate(READ, f'[data-petal-entry-sample="{shape}"]'), await p.p.evaluate(READ, f'#message-{ids[2]} [data-petal-her]')
        assert (chip['image'], chip['corners'], chip['shadow'], chip['lines']) == (entry['image'], entry['corners'], entry['shadow'], entry['lines']), f'{shape}: its chip: {chip}'
        assert await p.js(DIAL) == [[s, s == shape] for s in SHAPES], f'{shape}: its chip pressed, alone'
        note = await p.js("document.querySelector('[data-petal-entry-note]').textContent.trim()")
        assert note and note not in seen, f'{shape} in a few words: {note!r}'
        seen.append(note)
        if shape == 'glass':  # there after a reload, from her account
            await account(p, lambda looks, on: looks.get(on) == 'glass', 'kept with her look')
            await opened(p, cid, ids[-1])
            await p.until(f"{SAYS} === 'glass'", 10, what='glass, after a reload')
            is_shape(await p.p.evaluate(READ, f'#message-{ids[2]} [data-petal-her]'), 'glass')
            await open_vibes(p)
    await account(p, lambda looks, on: looks.get(on) == 'strand', 'the strand again')
    settings(petalVibes=None)
    return f"each worn at once by every entry, its chip the same drawing, no word moved · glass held after a reload · chips {tall[0]} · the strand again"


async def a_looks_own(p):
    settings(petalVibes=kept(entry='square'))
    cid, ids = planted()
    await opened(p, cid, ids[-1])
    await p.until(f"{SAYS} === 'square'", 10, what='the look she wears')
    await open_vibes(p)
    await tap(p, '[data-petal-look-add]')
    await p.until("document.querySelectorAll('[data-petal-look]').length === 2", 5, what='a second look')
    assert await p.js(SAYS) == 'square', 'a copy starts as the one she wore'
    await tap(p, '[data-petal-entry-pick="blush"]')
    await p.until(f"{SAYS} === 'blush'", 3, what='blush in the new look')
    got = await account(p, lambda looks, on: looks.get(on) == 'blush' and looks.get('petal') == 'square', "each look its own")
    await tap(p, '[data-petal-look="petal"]')
    await p.until(f"{SAYS} === 'square'", 3, what='her first look, its own shape')
    await tap(p, f'[data-petal-look="{got["on"]}"]')
    await p.until(f"{SAYS} === 'blush'", 3, what='and the second one’s')
    settings(petalVibes=None)
    return 'a second look in blush, the first still square, each worn with its look'


async def her_words(p):
    out = []
    for shape in SHAPES:
        settings(petalVibes=None if shape == 'strand' else kept(entry=shape))
        cid, ids = planted()
        await opened(p, cid, ids[-1])
        await p.until(f"({SAYS} ?? 'strand') === '{shape}'", 10, what=shape)
        tint = await p.js(f"(() => {{ const e = document.querySelector('#message-{ids[2]} [data-petal-her] p'), c = getComputedStyle(e, '::selection'); return [c.backgroundColor, c.color === getComputedStyle(e).color]; }})()")
        assert tint == [SELECT, True], f'{shape}: what she selects: {tint}'
        await p.js(f"document.querySelector('#message-{ids[2]}').scrollIntoView({{block: 'center'}})")
        await p.js("(() => { const s = document.createElement('style'); s.textContent = '[data-petal-her] > * { visibility: hidden !important; }'; document.head.append(s); })()")
        await p.p.wait_for_timeout(300)
        k = await p.p.evaluate(READ, f'#message-{ids[2]} [data-petal-her]')
        g = await p.p.evaluate(GROUND, [base64.b64encode(await p.p.screenshot(type='png')).decode(), k['words']])
        clear = contrast([255] * 3, g['brightest'])
        assert clear >= 10, f"{shape}: white on its brightest ground {g['brightest']}: {clear:.1f}:1"
        r, gg, b = g['strong']
        if shape in VIOLET:
            assert b > r + 6, f'{shape}: the strand’s own light is violet: {g}'
        else:
            assert r >= b - 5 and r > gg + 18, f'{shape}: pink, not only purple: {g}'
            assert b >= r - 14, f'{shape}: and cold: it never turns to wine: {g}'
        out.append(f"{shape} {g['strong']} {clear:.0f}:1")
    settings(petalVibes=None)
    return 'white on ' + ' · '.join(out)


# the line as painted: along the foot of her entry (its middle third) and down its right side, each device pixel read
LINE = r"""async ([b64, box]) => {
  const img = new Image(); img.src = 'data:image/png;base64,' + b64; await img.decode(); const c = document.createElement('canvas'); c.width = img.width; c.height = img.height;
  const g = c.getContext('2d', { willReadFrequently: true }); g.drawImage(img, 0, 0); const k = img.width / innerWidth;
  const at = (x, y) => [...g.getImageData(Math.round(x), Math.round(y), 1, 1).data].slice(0, 3); const [x, y, w, h] = box.map((v) => v * k);
  const foot = []; for (let d = -3 * k; d <= 3 * k; d++) foot.push(at(x + w * 0.62, y + h + d)); const side = []; for (let d = -3 * k; d <= 3 * k; d++) side.push(at(x + w + d, y + h * 0.55));
  return { foot, side, k }; }"""


async def the_quiet_line(p):
    out = []
    for shape in ('fine', 'contour'):
        settings(petalVibes=kept(entry=shape))
        cid, ids = planted()
        await opened(p, cid, ids[-1])
        await p.until(f"{SAYS} === '{shape}'", 10, what=shape)
        sel = f'#message-{ids[2]} [data-petal-her]'
        await p.js(f"document.querySelector('{sel}').scrollIntoView({{block: 'center'}})")
        await p.p.wait_for_timeout(300)
        box = await p.js(f"(() => {{ const r = document.querySelector('{sel}').getBoundingClientRect(); return [r.x, r.y, r.width, r.height]; }})()")
        got = await p.p.evaluate(LINE, [base64.b64encode(await p.p.screenshot(type='png')).decode(), box])
        for where in ('foot', 'side'):
            px = got[where]
            line = max(px, key=sum)
            assert all(abs(a - b) <= 6 for a, b in zip(line, FINE)), f'{shape}, its {where}: {line} is not her quiet violet {FINE}: {px}'
            wide = sum(all(abs(a - b) <= 6 for a, b in zip(q, FINE)) for q in px)
            assert wide <= round(got['k']) + 1, f'{shape}, its {where}: a pixel wide, no more ({wide} at {got["k"]}×)'
            inside = px[0]
            assert contrast(line, inside) >= 1.18, f'{shape}, its {where}: seen on the light it stands on: {line} over {inside}'
        out.append(f'{shape} {max(got["foot"], key=sum)}')
    settings(petalVibes=None)
    return ' · '.join(out)


async def small_windows(p):
    if p.device == 'phone':
        return "the search's preview is a computer's"
    out = []
    for shape, corners in (('fine', '0px 0px 14px'), ('contour', '10px 10px 14px'), ('square', '0px'), ('glass', '10px'), ('blush', '16px 16px 4.8px')):
        settings(petalVibes=kept(entry=shape))
        cid, ids = planted('the garden preview')
        await opened(p, cid, ids[-1])
        await p.until(f"{SAYS} === '{shape}'", 10, what=shape)
        await p.p.keyboard.press('Control+k')
        await p.p.wait_for_selector('.modal > [class~="shadow-3xl"]', state='visible', timeout=5000)
        await p.p.wait_for_timeout(400)
        await p.p.keyboard.type('garden preview')
        k = await p.until("""(() => { const h = document.querySelector('.modal [id^=chat-preview-] [data-petal-her]'); if (!h) return null; const c = getComputedStyle(h);
            return { ground: c.backgroundColor, corners: c.borderRadius, light: /^(?:linear|radial)-gradient/.test(c.backgroundImage) }; })()""", 12, what='her words in the small window')
        assert k == {'ground': 'rgba(0, 0, 0, 0)', 'corners': corners, 'light': True}, f'{shape} there too: {k}'
        out.append(f'{shape} {corners}')
        await p.p.keyboard.press('Escape')
        await p.p.wait_for_timeout(200)
    settings(petalVibes=None)
    return 'in the search: ' + ' · '.join(out)


# ── her field wears it too (A-VIBES-e) ──
BAR = '[data-petal-bar]'
FIELD = r"""(sel) => { const e = [...document.querySelectorAll(sel)].filter((x) => x.checkVisibility()).at(-1); if (!e) return null; const c = getComputedStyle(e), r = e.getBoundingClientRect();
  return { image: c.backgroundImage, clip: c.backgroundClip, corners: c.borderRadius, border: [c.borderTopStyle, c.borderTopWidth, c.borderTopColor], shadow: c.boxShadow,
    box: [r.x, r.y, r.width, r.height].map((v) => Math.round(v * 10) / 10), moving: e.getAnimations().length }; }"""
# the first light each bar wears, and how many layers draw it: its light, its ground, its frame
LIGHT = {'strand': ('linear-gradient(100deg', 3), 'fine': ('radial-gradient(97% 128% at 100% 100%', 3), 'contour': ('radial-gradient(97% 128% at 100% 100%', 3),
         'square': ('linear-gradient(', 6), 'glass': ('linear-gradient(', 3), 'blush': ('linear-gradient(200deg', 5)}
ROUND = {'strand': '24px', 'fine': '18px', 'contour': '12px 12px 18px', 'square': '0px', 'glass': '12px', 'blush': '22px 22px 6px'}
# across an edge, as painted: the pixels from 4 px outside to 6 px inside, at the middle of the right side, and at 62% of the top and the foot
ACROSS = r"""async ([b64, box]) => {
  const img = new Image(); img.src = 'data:image/png;base64,' + b64; await img.decode(); const c = document.createElement('canvas'); c.width = img.width; c.height = img.height;
  const g = c.getContext('2d', { willReadFrequently: true }); g.drawImage(img, 0, 0); const k = img.width / innerWidth;
  const at = (x, y) => [...g.getImageData(Math.round(x), Math.round(y), 1, 1).data].slice(0, 3); const [x, y, w, h] = box.map((v) => v * k); const run = (fn) => { const o = []; for (let d = -4 * k; d <= 6 * k; d++) o.push(fn(d)); return o; };
  return { side: run((d) => at(x + w - d, y + h * 0.5)), top: run((d) => at(x + w * 0.62, y + d)), foot: run((d) => at(x + w * 0.62, y + h - d)), k }; }"""


def layers(image: str) -> int:
    depth, n = 0, 1
    for ch in image:
        depth += (ch == '(') - (ch == ')')
        n += ch == ',' and depth == 0
    return n


def like(px: list, colour: list, by: int = 6) -> list:
    return [q for q in px if all(abs(a - b) <= by for a, b in zip(q, colour))]


async def her_field(p):
    out, first = [], None
    for shape in SHAPES:
        settings(petalVibes=None if shape == 'strand' else kept(entry=shape))
        cid, ids = planted()
        await opened(p, cid, ids[-1])
        await p.until(f"({SAYS} ?? 'strand') === '{shape}'", 10, what=shape)
        await p.js('document.activeElement?.blur()')
        if p.device == 'desktop':
            await p.p.mouse.move(700, 8)
        await p.p.wait_for_timeout(250)
        k, entry = await p.p.evaluate(FIELD, BAR), await p.p.evaluate(READ, f'#message-{ids[4]} [data-petal-her]')
        light, n = LIGHT[shape]
        assert k['image'].startswith(light) and layers(k['image']) == n and k['corners'] == ROUND[shape], f"{shape}: {k['corners']} · {layers(k['image'])} layers · {k['image'][:60]}"
        assert k['border'][:2] == ['solid', '1px'] and k['border'][2] == 'rgba(0, 0, 0, 0)' and not k['moving'], f'{shape}: a frame of light alone, still: {k["border"]}'
        if shape not in ('strand', 'fine'):  # (those two are an edge and its bend: a field needs all four corners)
            assert k['corners'] == entry['corners'], f'{shape}: the same corners as her entries: {k["corners"]} · {entry["corners"]}'
        first = first or k['box']
        assert k['box'] == first, f'{shape}: the bar itself never moves or grows: {k["box"]} was {first}'
        # her entries end where her field ends
        ends = await p.js(f"[...document.querySelectorAll('[data-petal-her]')].map((e) => Math.round(({k['box'][0] + k['box'][2]} - e.getBoundingClientRect().right) * 10) / 10)")
        assert set(ends) == ({6} if shape == 'strand' else {0}), f'{shape}: their right edges one line down the page (the strand where it was): {ends}'
        assert await p.js("document.documentElement.scrollWidth <= innerWidth && document.querySelector('#messages-container').scrollWidth <= document.querySelector('#messages-container').clientWidth"), f'{shape}: nothing runs past the side'
        # as painted: the line along her field is the line along her entry
        await p.js(f"document.querySelector('#message-{ids[2]}').scrollIntoView({{block: 'center'}})")
        await p.p.wait_for_timeout(300)
        b64 = base64.b64encode(await p.p.screenshot(type='png')).decode()
        box = await p.js(f"(() => {{ const r = document.querySelector('#message-{ids[2]} [data-petal-her]').getBoundingClientRect(); return [r.x, r.y, r.width, r.height]; }})()")
        mine, field = await p.p.evaluate(ACROSS, [b64, box]), await p.p.evaluate(ACROSS, [b64, k['box']])
        edge = lambda px: max(px, key=sum)  # noqa: E731
        if shape in ('fine', 'contour'):
            for where in ('side', 'foot') if shape == 'fine' else ('side', 'top', 'foot'):
                assert like(field[where], FINE, 9), f'{shape}, her field’s {where}: her quiet violet {FINE}: {field[where]}'
        elif shape == 'square':
            a, b = edge(mine['side']), edge(field['side'])
            assert max(abs(i - j) for i, j in zip(a, b)) <= 40 and sum(b) > 430, f'square: the lit line down both right sides: {a} · {b}'
            wide = len(like(field['side'], b, 40))
            assert 1.3 * field['k'] <= wide <= 2.5 * field['k'], f'square: two pixels wide on her field too: {wide} at {field["k"]}×'
        elif shape == 'glass':
            a, b = edge(mine['top']), edge(field['top'])
            assert 0.55 * sum(a) < sum(b) < sum(a) and sum(b) > sum(edge(field['foot'])) + 120, f'glass: her field’s top is lit too, quieter at rest: {a} · {b} (its foot {edge(field["foot"])})'
            await p.js("document.querySelector('#chat-input').focus()")  # and as bright as her entries’ when she writes
            await p.p.wait_for_timeout(300)
            lit = edge((await p.p.evaluate(ACROSS, [base64.b64encode(await p.p.screenshot(type='png')).decode(), k['box']]))['top'])
            assert max(abs(i - j) for i, j in zip(a, lit)) <= 30, f'glass: the same light along both tops as she writes: {a} · {lit}'
        elif shape == 'blush':
            for name, got in (('her entry', mine), ('her field', field)):
                inside = got['side'][-1]
                assert sum(edge(got['side'])) - sum(inside) <= 24, f'blush: no line on {name}: {edge(got["side"])} over {inside}'
        out.append(f"{shape} {k['corners']}")
    settings(petalVibes=None)
    return 'the bar and her entries, one shape: ' + ' · '.join(out) + f' · the bar {first[2]:.0f} × {first[3]:.0f} throughout'


async def the_scene(p):
    """the small entry over the small field, under the chips: the page's own two, drawn small"""
    settings(petalVibes=None)
    cid, ids = planted()
    await opened(p, cid, ids[-1])
    await open_vibes(p)
    for shape in SHAPES[1:] + SHAPES[:1]:
        await tap(p, f'[data-petal-entry-pick="{shape}"]')
        await p.until(f"document.querySelector('[data-petal-entry-scene]')?.dataset.petalEntryScene === '{shape}'", 3, what=f'the scene in {shape}')
        small, bar = await p.p.evaluate(FIELD, '[data-petal-bar-sample]'), await p.p.evaluate(FIELD, BAR)
        assert (small['image'], small['corners'], small['clip'], small['shadow'].split(', rgb')[0]) == (bar['image'], bar['corners'], bar['clip'], bar['shadow'].split(', rgb')[0]), f'{shape}: the small field: {small}\n{bar}'
        said = await p.p.evaluate(READ, '[data-petal-entry-scene] [data-petal-entry-sample]')
        entry = await p.p.evaluate(READ, f'#message-{ids[2]} [data-petal-her]')
        assert (said['image'], said['corners'], said['shadow'], said['lines']) == (entry['image'], entry['corners'], entry['shadow'], entry['lines']), f'{shape}: the small entry: {said}'
    settings(petalVibes=None)
    return f'{len(SHAPES)} shapes, each scene the page’s own entry and field'


async def in_her_field(p):
    out = []
    for shape in SHAPES:
        settings(petalVibes=None if shape == 'strand' else kept(entry=shape))
        cid, ids = planted()
        await opened(p, cid, ids[-1])
        await p.until(f"({SAYS} ?? 'strand') === '{shape}'", 10, what=shape)
        words = await p.until("(() => { const e = document.querySelector('#chat-input p'); if (!e) return null; const r = e.getBoundingClientRect(); return r.width > 100 ? [r.x, r.y, r.width, r.height] : null; })()", 10, what='her field')
        worst = 99.0
        for lit in (False, True):
            await p.js("document.querySelector('#chat-input').focus()" if lit else 'document.activeElement?.blur()')
            await p.js("(() => { document.getElementById('t-hide')?.remove(); const s = document.createElement('style'); s.id = 't-hide'; s.textContent = '#chat-input, .petal-hush-glass { visibility: hidden !important; }'; document.head.append(s); })()")
            await p.p.wait_for_timeout(300)
            g = await p.p.evaluate(GROUND, [base64.b64encode(await p.p.screenshot(type='png')).decode(), words])
            typed = contrast([255] * 3, g['brightest'])
            quiet = contrast([round(255 * 0.7 + v * 0.3) for v in g['brightest']], g['brightest'])
            assert typed >= 10 and quiet >= 5.5, f"{shape}{', lit' if lit else ''}: her typing {typed:.1f}:1, the whisper {quiet:.1f}:1 on {g['brightest']}"
            worst = min(worst, typed)
            await p.js("document.getElementById('t-hide').remove()")
        ink = await p.js("getComputedStyle(document.querySelector('#chat-input')).color")
        assert ink == WHITE, f'{shape}: her typing keeps its true white: {ink}'
        out.append(f'{shape} {worst:.0f}:1')
    settings(petalVibes=None)
    return 'white on every bar, at rest and lit: ' + ' · '.join(out)


async def edited_and_temporary(p):
    out = []
    for shape in ('fine', 'square', 'glass', 'blush', 'contour'):
        settings(petalVibes=kept(entry=shape))
        cid, ids = planted()
        await opened(p, cid, ids[-1])
        await p.until(f"{SAYS} === '{shape}'", 10, what=shape)
        await p.js("[...document.querySelectorAll('.edit-user-message-button')].at(-1).click()")
        await p.p.wait_for_selector('[data-petal-edit]', state='visible', timeout=8000)
        await p.p.wait_for_timeout(350)
        await p.js('document.activeElement?.blur()')
        if p.device == 'desktop':
            await p.p.mouse.move(700, 8)
        await p.p.wait_for_timeout(250)
        box, bar = await p.p.evaluate(FIELD, '[data-petal-edit]'), await p.p.evaluate(FIELD, BAR)
        assert (box['image'], box['corners']) == (bar['image'], bar['corners']), f'{shape}: the edit box is the bar’s own: {box["corners"]} · {box["image"][:80]}'
        await p.p.goto(f'{B}/?temporary-chat=true', wait_until='domcontentloaded')
        await p.p.wait_for_selector("[data-petal-bar='temporary']", state='visible', timeout=30000)
        await p.js('document.activeElement?.blur()')
        t = await p.p.evaluate(FIELD, "[data-petal-bar='temporary']")
        assert t['border'][:2] == ['dashed', '1px'] and t['border'][2] != 'rgba(0, 0, 0, 0)' and t['corners'] == ROUND[shape], f'{shape}: a temporary chat keeps its dashes: {t["border"]} {t["corners"]}'
        assert t['image'].startswith(LIGHT[shape][0]), f'{shape}: in the same light: {t["image"][:60]}'
        out.append(t['border'][2])
    assert len(set(out)) >= 2, f'dashes in each shape’s own colour: {out}'
    settings(petalVibes=None)
    return 'the edit box wears each shape · a temporary chat dashed in it'


async def another_theme(p):
    settings(petalVibes=kept(entry='glass'))
    cid, ids = planted()
    await opened(p, cid, ids[-1])
    k = await p.p.evaluate(READ, f'#message-{ids[2]} [data-petal-her]')
    assert k['ground'] != 'rgba(0, 0, 0, 0)' and k['image'] == 'none' and k['lines'] == 0, f"upstream's own bubble: {k}"
    bar = await p.p.evaluate(FIELD, BAR)
    assert bar['image'] == 'none' and bar['corners'] == '24px', f"and upstream's own bar: {bar}"
    settings(petalVibes=None)
    return f"bubble {k['ground']} and bar, none of the shapes"


SCENARIOS = [
    ('💅🏻 none chosen: her entries as she has them', none_chosen),
    ('💅🏻 the dial: one tap each, seen at once, kept', the_dial),
    ('💅🏻 a look has its own', a_looks_own),
    ('💅🏻 her words read white on every shape, pink where it says pink', her_words),
    ('💅🏻 fine and contour: one quiet violet line', the_quiet_line),
    ('💅🏻 the small windows wear it too', small_windows),
    ('💅🏻 her field wears it too: the same corners, line and light, one edge down the page', her_field),
    ('💅🏻 the small scene in vibes never lies', the_scene),
    ('💅🏻 in her field: her typing and the whisper read on every shape', in_her_field),
    ('💅🏻 the edit box and a temporary chat', edited_and_temporary),
]
OTHER = [('💅🏻 another theme: none of it', another_theme)]

rhythm(False)
try:
    run(S, SCENARIOS, fresh_chat=False, storage={'theme': 'petal', 'petal-autoplay': 'off'})
    run(S, OTHER, fresh_chat=False, storage={'theme': 'dark', 'petal-autoplay': 'off'})
finally:
    model_knobs()
    settings(petalVibes=None)
sys.exit(S.done())

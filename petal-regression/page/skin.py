"""🧪 page · the skin learned from her browser (A-SKIN · lily dec 29–30: OWUI and claude.ai as one window), desktop and
phone, under her 🌸 theme · every colour read from the page's own pixels or its computed styles

  the seam        the top edge is one flat colour across the whole window (rgb 9 7 15, where her browser's bar ends), her
                  wide screen too · the light rises lower, violet, under the glow behind her tabs on a wide one · it is painted in the room's own ground: no sheet laid
                  over the page, no blend, no blur
  woven           her words without a bubble, a strand down their edge (her other shapes: page/entries.py) · nothing beside
                  Petal's, at any width, at rest or while she writes: the thread that ran there is gone (A-SKIN-b), only
                  her waiting cursor is candy · every word stays white · where words leave the screen: page/edges.py
  the chat bar    obsidian under a faint pink to iris tint, in a hairline that wakes when she comes near · nothing behind
                  it blurred · her words and hush's whisper keep their colours, and read at least as clearly · a temporary
                  chat's stays dashed · the box she edits in wears the same frame, her words in it their own face
  what she selects  her best highlight tint and nothing else: the words keep their colour
  a long reply    candy dots, white numbers · headings step up from Petal's size on this device, whatever it is (upstream's
                  are fixed: past 16 px a small one read smaller than its own words) · in white, like every word
  a thought       opened, quieter than the reply it led to: a step smaller, in mist, on a plain line
  code            the deepest ground, never pure black, in a hairline frame · JetBrains Mono, brought by the page, only
                  the letters a chat draws fetched · code in a sentence stays white
  what floats     every menu and dialog on the ground her browser's menus wear, in the same hairline (the fork's own ⋯ too),
                  the row under her hand in their violet · the open chat in the sidebar a dark tile, the open tab's
                  own (A-SKIN-b), the hover still upstream's · the settings, over the whole window, in the same room
  the tab         Petal's simple square, the app's own icon, under every theme (A-SKIN-b: the ring is gone)
  another theme   none of it: her words in upstream's bubble, no seam
"""

import base64
import sys
import time
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from check import Suite  # noqa: E402
from looks import FIRST, kept  # noqa: E402
from page import B, call, model_knobs, rhythm, run, settings  # noqa: E402

S = Suite('page · the skin')
WHITE = 'rgb(255, 255, 255)'
SEAM = [9, 7, 15]
SELECT = 'rgba(255, 91, 247, 0.54)'
ROW = 'rgb(46, 27, 66)'  # the row under her hand in her browser's own menus
HEART = '[data-petal-heart]'

HERS = 'I walked the garden before breakfast and moved the lavender again, it leans on the south wall now and looks happy there'
PETAL = '''The violet gate is the heart of it. **Keep the pale roses** where they are, they set the hour for everything else.

> a garden is a promise kept by hand

The script reads `sunset.json` and wakes the lanterns before dark:

```python
def light_at(sunset, early=10):
    return sunset - early  # -- never later
```

---

| lantern | wakes |
|---|---|
| the door | 15:56 |
| the water | 16:06 |'''

# the median colour of each zone of the page as it is painted ({x, y, w, h} in CSS px)
PIXELS = r"""async ([b64, zones]) => {
  const img = new Image(); img.src = 'data:image/png;base64,' + b64; await img.decode();
  const c = document.createElement('canvas'); c.width = img.width; c.height = img.height;
  const g = c.getContext('2d', { willReadFrequently: true }); g.drawImage(img, 0, 0);
  const k = img.width / innerWidth; const mid = (a) => a.sort((x, y) => x - y)[a.length >> 1];
  return zones.map(({ x, y, w = 1, h = 1 }) => {
    const d = g.getImageData(Math.round(x * k), Math.round(y * k), Math.max(1, Math.round(w * k)), Math.max(1, Math.round(h * k))).data;
    const ch = [[], [], []]; for (let i = 0; i < d.length; i += 4) for (let j = 0; j < 3; j++) ch[j].push(d[i + j]);
    return ch.map(mid);
  });
}"""


async def paint(p, zones: list[dict]) -> list[list[int]]:
    shot = base64.b64encode(await p.p.screenshot(type='png')).decode()
    return await p.p.evaluate(PIXELS, [shot, zones])


def lum(rgb: list[int]) -> float:
    lin = [(v / 255) / 12.92 if v / 255 <= 0.04045 else ((v / 255 + 0.055) / 1.055) ** 2.4 for v in rgb]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def contrast(a: list[float], b: list[float]) -> float:
    x, y = sorted((lum(a), lum(b)), reverse=True)
    return (x + 0.05) / (y + 0.05)


def over(ink: list[int], alpha: float, ground: list[int]) -> list[float]:
    return [alpha * i + (1 - alpha) * g for i, g in zip(ink, ground)]


async def tap(p, sel: str) -> None:
    await (p.p.locator(sel).last.tap() if p.device == 'phone' else p.p.locator(sel).last.click())


def planted(title: str = 'the garden plan', more: int = 0, reply: str = PETAL, output: list | None = None) -> tuple[str, list[str]]:
    now = int(time.time()) - 3600
    turns = [('user', HERS), ('assistant', reply), ('user', 'and the wild corner?'), ('assistant', 'It stays wild. One low bench, nothing else.')]
    for i in range(more):
        turns += [('user', f'and bed number {i + 1}?'), ('assistant', f'Bed {i + 1} rests until spring. ' * 6)]
    ids = [str(uuid.uuid4()) for _ in turns]
    hist = {}
    for i, (role, text) in enumerate(turns):
        hist[ids[i]] = {'id': ids[i], 'parentId': ids[i - 1] if i else None, 'childrenIds': [ids[i + 1]] if i + 1 < len(ids) else [],
                        'role': role, 'content': text, 'timestamp': now + 60 * i,
                        **({'models': ['stub']} if role == 'user' else {'model': 'stub', 'done': True})}
    if output:
        hist[ids[1]]['output'] = output
    res = call('POST', '/api/v1/chats/new', {'chat': {'title': title, 'models': ['stub'], 'history': {'messages': hist, 'currentId': ids[-1]},
                                                       'messages': [hist[m] for m in ids]}})
    return res['id'], ids


async def opened(p, cid: str, last: str) -> None:
    await p.p.goto(f'{B}/c/{cid}', wait_until='domcontentloaded')
    await p.until(f"!!document.querySelector('#message-{last}')", 40, what='her chat')
    await p.p.wait_for_timeout(900)


# ── the seam, the room ───────────────────────────────────────────────────────────────────────────────────────────
OVERLAYS = r"""[...document.querySelectorAll('body, body *')].flatMap((e) => ['', '::before', '::after'].map((ps) => {
  const c = getComputedStyle(e, ps || null);
  if (ps && (c.content === 'none' || c.content === 'normal')) return null;
  const blend = c.mixBlendMode !== 'normal'; const blur = (c.backdropFilter || 'none') !== 'none';
  if (!blend && !blur) return null;
  const r = e.getBoundingClientRect(); if (r.width * r.height < innerWidth * innerHeight * 0.2 || c.visibility === 'hidden') return null;
  return `${e.tagName.toLowerCase()}${e.id ? '#' + e.id : ''}${ps} ${blend ? c.mixBlendMode : ''}${blur ? c.backdropFilter : ''}`; })).filter(Boolean)"""


async def the_seam(p):
    widths = [(393, 851)] if p.device == 'phone' else [(1366, 900), (2560, 1240)]
    out = []
    for w, h in widths:
        if p.device == 'desktop':
            await p.p.set_viewport_size({'width': w, 'height': h})
        await p.new_chat()
        await p.p.wait_for_timeout(900)
        xs = [0, 2, w * 0.1, w * 0.25, w * 0.5, w * 0.75, w - 3, w - 1]
        edge = await paint(p, [{'x': x, 'y': 0} for x in xs])
        far = [c for c in edge if max(abs(a - b) for a, b in zip(c, SEAM)) > 1]
        assert not far, f'{w}: one flat seam, edge to edge: {edge}'
        # the light, lower: read between the words of the room (medians), beside the seam's own dark
        light = {'x': 6, 'y': 205, 'w': 60, 'h': 60} if p.device == 'phone' else {'x': 150, 'y': 250, 'w': 90, 'h': 40}
        glow, near = await paint(p, [light, {'x': light['x'], 'y': 3, 'w': light['w'], 'h': 5}])
        assert sum(glow) > sum(near) + 25 and glow[2] > glow[0] > glow[1], f'{w}: the light rises lower, violet: {glow} over {near}'
        assert max(glow) < 90, f'{w}: a light in a dark room, never a wall of it: {glow}'
        if w >= 1536:  # her browser's glow peaks 300 px from the left: the light stands under it
            west, here, east = await paint(p, [{'x': x, 'y': 262, 'w': 24, 'h': 16} for x in (70, 288, 560)])
            assert sum(here) > sum(west) and sum(here) > sum(east), f'{w}: one light through both: {west} · {here} · {east}'
        sheets = await p.js(OVERLAYS)
        assert not sheets, f'{w}: no sheet of light over the page: {sheets}'
        assert await p.js("getComputedStyle(document.body, '::after').content") in ('none', 'normal')
        out.append(f'{w}: {edge[0]} → {glow}')
    one = await p.js("[getComputedStyle(document.documentElement).getPropertyValue('--petal-seam').trim(), document.querySelector('meta[name=\"theme-color\"]').content]")
    assert one == ['rgb(9 7 15)', '#09070f'], f'one seam colour, the window frame wears it too: {one}'
    return ' · '.join(out)


# ── her words on their strand, nothing beside Petal's ───────────────────────────────────────────────────────────────
WOVEN = r"""(id) => {
  const row = document.querySelector('#message-' + id); if (!row) return null;
  const her = row.querySelector('[data-petal-her]');
  if (her) { const c = getComputedStyle(her), a = getComputedStyle(her, '::after'), r = her.getBoundingClientRect(), q = her.querySelector('.markdown-prose').getBoundingClientRect();
    return { ground: c.backgroundColor, light: c.backgroundImage.startsWith('radial-gradient'), strand: a.content !== 'none' && a.backgroundImage.includes('linear-gradient'),
      ink: getComputedStyle(her.querySelector('p')).color, box: [r.x, r.y, r.right, r.bottom], room: Math.round((r.right - q.right) * 10) / 10, clicks: a.pointerEvents }; }
  const say = row.matches('[data-petal-say]') ? row : row.querySelector('[data-petal-say]'); const words = say.querySelector('.chat-assistant');
  const drawn = [say, words, ...words.querySelectorAll('.markdown-prose')].flatMap((e) => ['::before', '::after'].map((ps) => [e, ps]))
    .filter(([e, ps]) => !['none', 'normal'].includes(getComputedStyle(e, ps).content)).map(([e, ps]) => e.className.slice(0, 40) + ps);
  const w = document.createTreeWalker(words.querySelector('.markdown-prose'), NodeFilter.SHOW_TEXT, { acceptNode: (n) => (n.textContent.trim() ? 1 : 3) });
  const g = document.createRange(); g.selectNodeContents(w.nextNode()); const r = words.getBoundingClientRect(), pic = say.querySelector('.assistant-message-profile-image')?.getBoundingClientRect();
  return { drawn, words: g.getBoundingClientRect().x, box: [r.x, r.y, r.right, r.bottom], pic: pic ? [pic.x, pic.bottom] : null, pane: document.querySelector('#chat-pane').getBoundingClientRect().x,
    ink: getComputedStyle(words.querySelector('.markdown-prose p')).color,
    all: document.querySelector('#messages-container').getAnimations({ subtree: true }) // her display quotes keep their own twinkle
      .filter((x) => x.playState === 'running' && !x.effect?.target?.closest?.('.petal-quote')).map((x) => x.animationName || x.transitionProperty || 'waapi') };
}"""
# how far the brightest pixel of each row of a zone stands over that row's own median: a line down it would tower in every row
# (the room's light changes slowly along the zone, never across it)
SPIKE = r"""async ([b64, { x, y, w, h }]) => {
  const img = new Image(); img.src = 'data:image/png;base64,' + b64; await img.decode(); const c = document.createElement('canvas'); c.width = img.width; c.height = img.height;
  const g = c.getContext('2d', { willReadFrequently: true }); g.drawImage(img, 0, 0); const k = img.width / innerWidth; const W = Math.max(3, Math.round(w * k)), H = Math.max(1, Math.round(h * k));
  const d = g.getImageData(Math.round(x * k), Math.round(y * k), W, H).data; let most = 0;
  for (let r = 0; r < H; r++) { const v = []; for (let i = r * W * 4; i < (r + 1) * W * 4; i += 4) v.push(d[i] + d[i + 1] + d[i + 2]); v.sort((a, b) => a - b); most = Math.max(most, v.at(-1) - v[W >> 1]); }
  return most; }"""


async def beside(p, id_: str, say: dict) -> float:
    """the margin beside Petal's words, from under her picture down, as painted: the tallest spike in it"""
    x0 = say['pane'] + 1
    y0 = max(say['box'][1], 100 if p.device == 'phone' else 60, (say['pic'][1] + 6) if say['pic'] and say['pic'][0] < say['words'] - 20 else 0)
    y1 = min(say['box'][3], (await p.js('innerHeight')) - 220)
    assert say['words'] - 3 - x0 > 6 and y1 - y0 > 20, f'a margin to look at: {say}'
    shot = base64.b64encode(await p.p.screenshot(type='png')).decode()
    return await p.p.evaluate(SPIKE, [shot, {'x': x0, 'y': y0, 'w': say['words'] - 3 - x0, 'h': y1 - y0}])


async def woven(p):
    settings(petalVibes=None)
    cid, ids = planted(more=2)
    out = []
    for w in ([None] if p.device == 'phone' else [1366, 860]):  # her picture in the margin, then above her words
        if w:
            await p.p.set_viewport_size({'width': w, 'height': 900})
        await opened(p, cid, ids[-1])
        her = await p.p.evaluate(WOVEN, ids[0])
        assert her['ground'] == 'rgba(0, 0, 0, 0)' and her['light'] and her['strand'], f'no bubble, a pooled light, a strand: {her}'
        assert her['ink'] == WHITE and her['clicks'] == 'none' and 14 <= her['room'] <= 22, f'white words, room before their strand: {her}'
        # the strand as painted: a lit pink to iris, brighter than the ground beside it
        await p.js(f"document.querySelector('#message-{ids[0]}').scrollIntoView({{block: 'start'}})")
        await p.p.wait_for_timeout(300)
        her = await p.p.evaluate(WOVEN, ids[0])
        x1, y0, x2, y2 = her['box']
        mid = (y0 + y2) / 2
        strand, inside = await paint(p, [{'x': x2 - 1.5, 'y': mid, 'w': 1, 'h': 3}, {'x': x2 - 9, 'y': mid, 'w': 4, 'h': 3}])
        assert max(strand) > 150 and strand[2] > strand[1] and sum(strand) > sum(inside) + 150, f'her strand is lit: {strand} beside {inside}'
        # beside Petal's words: nothing drawn, nothing painted, nothing moving
        await p.js(f"document.querySelector('#message-{ids[1]} .chat-assistant').scrollIntoView({{block: 'center'}})")
        await p.p.wait_for_timeout(300)
        say = await p.p.evaluate(WOVEN, ids[1])
        assert not say['drawn'] and not say['all'] and say['ink'] == WHITE, f'no line of any kind beside her words, white, at rest: {say}'
        spike = await beside(p, ids[1], say)
        assert spike < 24, f'{w}: the margin beside her words is the quiet room: a spike of {spike} (a line there read over 250)'
        out.append(f"{w or 'phone'}: her strand {strand} · beside Petal's words nothing (spike {spike})")
    return ' · '.join(out)


async def while_petal_writes(p):
    settings(petalVibes=None)
    await p.new_chat()
    await p.send('[[long]] [[pace=60]] tell me slowly')
    k = await p.until("""(() => { const s = [...document.querySelectorAll('[data-petal-say]')].at(-1); const waits = s?.querySelector('.animate-cursor-pulse');
        if (!waits || (s.querySelector('.markdown-prose')?.textContent ?? '').length < 60) return null;
        const i = document.createElement('i'); i.style.color = 'var(--candy)'; s.append(i); const candy = getComputedStyle(i).color; i.remove();
        return { id: s.id.replace('message-', ''), cursor: getComputedStyle(waits).backgroundColor === candy, mark: s.hasAttribute('data-petal-writing') }; })()""", 60, what='her words, being written')
    assert k['cursor'] and not k['mark'], f'her waiting cursor in candy, no mark for a line that is gone: {k}'
    say = await p.p.evaluate(WOVEN, k['id'])
    assert not say['drawn'], f'nothing beside her words while she writes either: {say}'
    spike = await beside(p, k['id'], say)
    assert spike < 24, f'as painted: a spike of {spike}'
    return f'nothing beside her words while she writes (spike {spike}) · her cursor candy'


# ── what helps the eye through a long reply ─────────────────────────────────────────────────────────────────────
LONG_ONE = '''# the lantern

A braided wick burns slow and even.

## the numbers

Nine hours a night.

### before you light it

- fill it to the shoulder
- let the wick drink
  - longer in the cold

1. first the glass
2. then the flame

#### a small note

Keep a cloth near.'''
STEPS = r"""(id) => { const m = document.querySelector('#message-' + id + ' .markdown-prose'); const c = (e, ps) => getComputedStyle(e, ps || null); const px = (e) => parseFloat(c(e).fontSize);
  const words = px(m.querySelector('p')); const heads = ['h1', 'h2', 'h3', 'h4'].map((t) => m.querySelector(t));
  const probe = document.createElement('i'); probe.style.color = 'var(--candy)'; m.append(probe); const candy = c(probe).color; probe.remove();
  return { words, steps: heads.map((h) => Math.round((px(h) / words) * 100) / 100), inks: [...new Set(heads.map((h) => c(h).color))], first: c(heads[0]).marginTop, air: parseFloat(c(heads[1]).marginTop),
    dots: [...m.querySelectorAll('ul > li')].map((l) => c(l, '::marker').color === candy), numbers: c(m.querySelector('ol > li'), '::marker').color }; }"""


async def a_long_reply(p):
    device = 'phone' if p.device == 'phone' else 'pc'
    said = []
    for size in (None, 22):
        settings(petalVibes=kept(sizes={device: {'say': {'font': 'Inter', 'size': size, 'weight': 400}}}) if size else None)
        cid, ids = planted('a long reply', reply=LONG_ONE)
        await opened(p, cid, ids[-1])
        k = await p.p.evaluate(STEPS, ids[1])
        assert k['words'] == (size or FIRST[p.device]['say']), f"Petal's size on this device: {k}"
        assert k['steps'] == [1.5, 1.28, 1.12, 1.0], f'headings step up from the words they stand over: {k}'
        assert k['inks'] == [WHITE] and k['numbers'] == WHITE and k['dots'] and all(k['dots']), f'candy dots, every word and number white: {k}'
        assert k['first'] == '0px' and k['air'] > 12, f'a little air over a heading, none over the first: {k}'
        said.append(f"{k['words']:.0f} px: headings × {' · '.join(str(x) for x in k['steps'])}")
    settings(petalVibes=None)
    return ' · '.join(said) + ' · candy dots, white numbers'


async def a_thought(p):
    settings(petalVibes=None)
    say = 'Six millilitres, and a little over.'
    cid, ids = planted('a thought', reply=say, output=[
        {'type': 'reasoning', 'id': 'r1', 'status': 'completed', 'duration': 5, 'content': [{'type': 'output_text', 'text': 'Nine hours a night, seven nights.\n\n- eleven hours to a millilitre'}]},
        {'type': 'message', 'id': 'm1', 'role': 'assistant', 'status': 'completed', 'content': [{'type': 'output_text', 'text': say}]}])
    await opened(p, cid, ids[-1])
    await p.js(f"document.querySelector('#message-{ids[1]} .chat-assistant [aria-expanded=\"false\"]').click()")
    k = await p.until(f"""(() => {{ const r = document.querySelector('#message-{ids[1]} .chat-assistant'); const q = r.querySelector('blockquote'); if (!q) return null; const c = (e, ps) => getComputedStyle(e, ps || null);
        const said = [...r.querySelectorAll('.markdown-prose p')].at(-1), thought = q.querySelector('p'); const t = c(thought).color;
        const of = (v) => {{ const i = document.createElement('i'); i.style.color = `var(${{v}})`; r.append(i); const o = c(i).color; i.remove(); return o; }};
        return {{ step: Math.round((parseFloat(c(thought).fontSize) / parseFloat(c(said).fontSize)) * 100) / 100, mist: t === of('--mist'), reply: c(said).color,
          line: c(q).backgroundImage.includes(of('--edge-lit')), dots: c(q.querySelector('ul > li'), '::marker').color === of('--whisper') }}; }})()""", 10, what='her thought, opened')
    assert k == {'step': 0.88, 'mist': True, 'reply': WHITE, 'line': True, 'dots': True}, f'a thought stays quieter than the reply: {k}'
    return f"× {k['step']} of the reply's size, in mist, on a plain line · the reply white"


# ── the chat bar, the edit box ───────────────────────────────────────────────────────────────────────────────────
FRAME = r"""(sel) => { const e = document.querySelector(sel); if (!e) return null; const c = getComputedStyle(e), r = e.getBoundingClientRect();
  return { grads: (c.backgroundImage.match(/linear-gradient/g) || []).length, blur: c.backdropFilter || 'none', blend: c.mixBlendMode, border: c.borderTopWidth + ' ' + c.borderTopStyle,
    edge: c.borderTopColor, image: c.backgroundImage, box: [r.x, r.y, r.width, r.height] }; }"""
FIELD = r"""(() => { const f = document.querySelector('#chat-input'), q = f.querySelector('p'); const w = getComputedStyle(q, '::before');
  return { ink: getComputedStyle(q).color, whisper: q.classList.contains('is-editor-empty') ? [w.color, w.opacity] : null }; })()"""


async def the_bar(p):
    settings(petalVibes=None)
    await p.new_chat()
    await p.p.wait_for_timeout(600)
    await p.js("document.activeElement?.blur()")
    if p.device == 'desktop':
        await p.p.mouse.move(5, 300)
    await p.p.wait_for_timeout(250)
    k = await p.p.evaluate(FRAME, '[data-petal-bar]')
    assert k['grads'] == 3 and k['blur'] == 'none' and k['blend'] == 'normal' and k['border'] == '1px solid', f'tint, ground, hairline, no blur: {k}'
    x, y, w, h = k['box']
    # its ground as painted, left and right of the row (clear of the words and the buttons), and the frame's own edge
    left, right = await paint(p, [{'x': x + 14, 'y': y + 4, 'w': 40, 'h': 3}, {'x': x + w - 60, 'y': y + 4, 'w': 40, 'h': 3}])
    for g in (left, right):
        assert g[2] > g[0] > g[1] and 15 < sum(g) < 170, f'obsidian, leaning pink to iris: {left} → {right}'
    assert sum(right) > sum(left), f'the tint grows toward iris: {left} → {right}'
    f = await p.js(FIELD)
    assert f['ink'] == WHITE, f"her words' colour: {f}"
    if f['whisper']:
        assert f['whisper'] == [WHITE, '0.7'], f"hush's whisper keeps its ink and strength: {f}"
    worst = min(contrast([255] * 3, g) for g in (left, right))
    whisper = min(contrast(over([255] * 3, 0.7, g), g) for g in (left, right))
    assert worst > 14 and whisper > 7, f'her words {worst:.1f}:1, the whisper {whisper:.1f}:1'
    # she comes near: the hairline wakes, nothing else moves
    before = k['image']
    await tap(p, '#chat-input')
    await p.p.wait_for_timeout(250)
    near = await p.p.evaluate(FRAME, '[data-petal-bar]')
    assert near['image'] != before and near['grads'] == 3 and near['box'][2] == w, f'the hairline wakes when she comes near: {near}'
    said = f'ground {left} → {right} · her words {worst:.1f}:1 · whisper {whisper:.1f}:1'
    # a temporary chat: the same ground, its frame dashed
    await p.p.goto(B + '/?temporary-chat=true', wait_until='domcontentloaded')
    await p.p.wait_for_selector("[data-petal-bar='temporary']", timeout=30000)
    t = await p.p.evaluate(FRAME, '[data-petal-bar]')
    assert t['border'] == '1px dashed' and t['grads'] == 2 and t['blur'] == 'none', f'a temporary chat stays dashed: {t}'
    return said + ' · temporary dashed'


async def the_edit_box(p):
    settings(petalVibes=None)
    cid, ids = planted()
    await opened(p, cid, ids[-1])
    await p.js(f"document.querySelector('#message-{ids[0]} .edit-user-message-button').click()")
    await p.until(f"!!document.querySelector('#message-edit-{ids[0]}')", 10, what='her edit')
    k = await p.p.evaluate(FRAME, '[data-petal-edit]')
    assert k['grads'] == 3 and k['border'] == '1px solid' and k['blur'] == 'none', f"the bar's own frame: {k}"
    t = await p.js(f"(c => [c.fontFamily.split(',')[0].replace(/[\"']/g, ''), c.fontSize, c.color])(getComputedStyle(document.querySelector('#message-edit-{ids[0]}')))")
    assert t == ['Petal Josefin', '17px', WHITE], f'her words while she edits them: {t}'
    return f"the bar's frame · her words {t[0]} {t[1]}"


# ── what she selects ─────────────────────────────────────────────────────────────────────────────────────────────
async def selection(p):
    settings(petalVibes=None)
    cid, ids = planted()
    await opened(p, cid, ids[-1])
    got = await p.js(f"""(() => {{ const q = (s) => document.querySelector(s); const of = (e) => {{ const c = getComputedStyle(e, '::selection');
        return [c.backgroundColor, c.color === getComputedStyle(e).color]; }};
        return {{ petal: of(q('#message-{ids[1]} .markdown-prose p')), strong: of(q('#message-{ids[1]} .markdown-prose strong')), hers: of(q('#message-{ids[0]} .markdown-prose p')),
          field: of(q('#chat-input p')), code: of(q('#message-{ids[1]} .codespan, #message-{ids[1]} :not(pre) > code')) }}; }})()""")
    assert all(v == [SELECT, True] for v in got.values()), f'her highlight, and the words keep their colour: {got}'
    # as painted: a line of Petal's selected, its letters still white in the tint
    box = await p.js(f"""(() => {{ const e = document.querySelector('#message-{ids[3]} .markdown-prose p'); e.scrollIntoView({{block: 'center'}});
        const r = document.createRange(); r.selectNodeContents(e); const s = getSelection(); s.removeAllRanges(); s.addRange(r);
        const b = r.getClientRects()[0]; return [b.x, b.y, b.width, b.height]; }})()""")
    await p.p.wait_for_timeout(300)
    shot = base64.b64encode(await p.p.screenshot(type='png')).decode()
    seen = await p.p.evaluate("""async ([b64, [x, y, w, h]]) => { const i = new Image(); i.src = 'data:image/png;base64,' + b64; await i.decode();
        const c = document.createElement('canvas'); c.width = i.width; c.height = i.height; const g = c.getContext('2d'); g.drawImage(i, 0, 0);
        const k = i.width / innerWidth; const d = g.getImageData(x * k | 0, y * k | 0, w * k | 0, h * k | 0).data; let white = 0, pink = 0, n = 0;
        for (let j = 0; j < d.length; j += 4) { n++; const [r, gg, b] = [d[j], d[j + 1], d[j + 2]]; if (r > 235 && gg > 225 && b > 235) white++;
          if (r > 110 && b > 110 && gg < 90) pink++; } return { white, pink: pink / n }; }""", [shot, box])
    assert seen['white'] > 20 and seen['pink'] > 0.4, f'white letters in her tint: {seen}'
    return f"{SELECT} on her words, Petal's, her field and code · letters stay white ({seen['pink'] * 100:.0f} % tint)"


# ── code ─────────────────────────────────────────────────────────────────────────────────────────────────────────
async def code(p):
    settings(petalVibes=None)
    fetched = []
    p.p.on('request', lambda r: fetched.append(r.url.rsplit('/', 1)[-1]) if '/petal/fonts/JetBrains' in r.url else None)
    cid, ids = planted()
    await opened(p, cid, ids[-1])
    await p.until(f"!!document.querySelector('#message-{ids[1]} [data-petal-code] :is(.cm-content, pre code)')", 30, what='her code block')
    await p.js(f"document.querySelector('#message-{ids[1]} [data-petal-code]').scrollIntoView({{block: 'center'}})")
    await p.until("[...document.fonts].some((f) => f.family.replace(/[\"']/g, '') === 'JetBrains Mono' && f.status === 'loaded')", 15, what='JetBrains Mono, from the fork')
    k = await p.js(f"""(() => {{ const f = document.querySelector('#message-{ids[1]} [data-petal-code]'); const t = f.querySelector('.cm-content, pre code'); const c = getComputedStyle(f), i = getComputedStyle(t);
        const line = f.querySelector('.cm-activeLine'); const s = document.querySelector('#message-{ids[1]} .codespan, #message-{ids[1]} :not(pre) > code'); const r = f.getBoundingClientRect();
        return {{ grads: (c.backgroundImage.match(/linear-gradient/g) || []).length, border: c.borderTopWidth, face: i.fontFamily.split(',')[0].replace(/["']/g, ''), lig: i.fontVariantLigatures,
          line: line ? getComputedStyle(line).backgroundColor : 'none', inline: getComputedStyle(s).color, inlineFace: getComputedStyle(s).fontFamily.split(',')[0].replace(/["']/g, ''),
          box: [r.x, r.y, r.width, r.height] }}; }})()""")
    assert k['grads'] == 2 and k['border'] == '1px', f'one hairline frame: {k}'
    assert k['face'] == 'JetBrains Mono' and k['inlineFace'] == 'JetBrains Mono' and k['lig'] == 'none', f'its face, each sign as typed: {k}'
    assert k['line'] in ('none', 'rgba(0, 0, 0, 0)'), f'no line lit until she is in it: {k}'
    assert k['inline'] == WHITE, f'code in a sentence stays white: {k}'
    x, y, w, h = k['box']
    ground = (await paint(p, [{'x': x + 4, 'y': y + 4, 'w': w - 8, 'h': h - 8}]))[0]  # its median: the ground, whatever the letters
    assert sum(ground) >= 12 and ground[2] >= ground[0] and max(ground) < 40, f'the deepest ground, never pure black: {ground}'
    assert fetched and set(fetched) == {'JetBrainsMono-Variable.woff2'}, f'only the letters this chat draws: {fetched}'
    return f"JetBrains Mono ({len(fetched)} file) · ground {ground} · hairline · inline white"


# ── menus, the open chat in the list ─────────────────────────────────────────────────────────────────────────────
async def menus(p):
    settings(petalVibes=None)
    cid, ids = planted('her open chat')
    await opened(p, cid, ids[-1])
    await tap(p, '#chat-context-menu-button')
    await p.p.wait_for_timeout(500)
    m = await p.js(r"""(() => { const e = [...document.querySelectorAll('[class*="dark:bg-base-850"], [class*="dark:bg-gray-850"]')].filter((x) => /shadow-(lg|xl)/.test(x.className) && x.getBoundingClientRect().height > 80).at(-1);
        if (!e) return null; const c = getComputedStyle(e), r = e.getBoundingClientRect(); const row = e.querySelector('button, a, [role^=menuitem]');
        return { grads: (c.backgroundImage.match(/linear-gradient/g) || []).length, box: [r.x, r.y, r.width, r.height], ink: getComputedStyle(row).color }; })()""")
    assert m and m['grads'] == 2, f'a menu: its ground, its hairline: {m}'
    x, y, w, h = m['box']
    ground = (await paint(p, [{'x': x + w - 14, 'y': y + 8, 'w': 5, 'h': h - 16}]))[0]
    assert max(abs(a - b) for a, b in zip(ground, SEAM)) <= 2, f"her browser's menu ground: {ground}"
    said = f'menu {ground}'
    UNDER = '(e) => [getComputedStyle(e).backgroundColor, getComputedStyle(e).color]'
    rows = {}
    if p.device == 'desktop':
        share = p.p.locator('button:has-text("Share"), [role=menuitem]:has-text("Share")').last
        await share.hover()
        await p.p.wait_for_timeout(300)
        rows['a menu'] = await share.evaluate(UNDER)
    await p.p.keyboard.press('Escape')
    # the fork's own small menu (a reply's ⋯) and a dialog: the same frame, the same ground
    floats = {}
    await p.p.wait_for_timeout(300)
    await tap(p, '[id^=message-] .buttons button[data-row-more]')
    await p.p.wait_for_selector('.prm', state='visible', timeout=5000)
    floats['⋯'] = await p.p.evaluate(FRAME, '.prm')
    if p.device == 'desktop':
        await p.p.hover('.prm-item')
        await p.p.wait_for_timeout(200)
        rows['⋯'] = await p.p.locator('.prm-item').first.evaluate(UNDER)
    await p.p.keyboard.press('Escape')
    await p.until("!document.querySelector('.prm')", 5, what='the ⋯ closed')
    await tap(p, '#chat-context-menu-button')
    await p.p.wait_for_timeout(400)
    await tap(p, 'button:has-text("Delete"), [role=menuitem]:has-text("Delete")')
    await p.p.wait_for_selector('.modal > [class~="shadow-3xl"]', state='visible', timeout=5000)
    await p.p.wait_for_timeout(400)
    floats['a dialog'] = await p.p.evaluate(FRAME, '.modal > [class~="shadow-3xl"]')
    if p.device == 'desktop':  # her search: a found word in her tint, and her words in its small window without a bubble too
        await p.p.keyboard.press('Escape')
        await p.p.wait_for_timeout(300)
        await p.p.keyboard.press('Control+k')
        await p.p.wait_for_selector('.modal > [class~="shadow-3xl"]', state='visible', timeout=5000)
        await p.p.wait_for_timeout(500)
        floats['the search'] = await p.p.evaluate(FRAME, '.modal > [class~="shadow-3xl"]')
        await p.p.keyboard.type('garden')
        found = await p.until("""(() => { const m = document.querySelector('.modal mark'), h = document.querySelector('.modal [id^=chat-preview-] [data-petal-her]'); if (!m || !h) return null;
            const c = getComputedStyle(m), b = getComputedStyle(h), s = getComputedStyle(h, '::after');
            return { tint: c.backgroundColor, own: c.color === getComputedStyle(m.parentElement).color, ground: b.backgroundColor, corners: b.borderRadius, strand: (s.backgroundImage.match(/linear-gradient/g) || []).length }; })()""", 10, what='a found word and her words in the preview')
        assert found['tint'] == 'rgba(255, 91, 247, 0.54)' and found['own'], f'a found word: her tint, its own colour: {found}'
        assert found['ground'] == 'rgba(0, 0, 0, 0)' and found['corners'].startswith('0px 0px ') and found['strand'] == 2, f'her words in the preview: no bubble, their strand: {found}'
        for _ in range(12):  # (its colour eases in: read once it has settled)
            rows['the search'] = await p.p.locator('.modal [role=option][aria-selected=true]').first.evaluate(UNDER)
            if rows['the search'][0] == ROW:
                break
            await p.p.wait_for_timeout(100)
        said += ' · a found word in her tint, her words there on their strand'
    assert all(r[0] == ROW for r in rows.values()) and all(rows[k][1] == WHITE for k in rows if k != 'the search'), f'the row under her hand, white words on violet: {rows}'
    if rows:
        said += f" · the row under her hand {ROW} in {', '.join(rows)}"
    for name, f in floats.items():
        assert f['grads'] == 2 and f['border'] == '1px solid' and f['edge'] == 'rgba(0, 0, 0, 0)' and f['blur'] == 'none', f'{name}: the same frame: {f}'
    x, y, w, h = floats['the search' if p.device == 'desktop' else 'a dialog']['box']
    inside = (await paint(p, [{'x': x + 6, 'y': y + 6, 'w': w - 12, 'h': 6}]))[0]
    assert max(abs(a - b) for a, b in zip(inside, SEAM)) <= 2, f'a dialog stands on the same ground: {inside}'
    await p.p.keyboard.press('Escape')
    await p.p.wait_for_timeout(300)
    said += f" · {', '.join(floats)} in the same frame"
    if p.device == 'desktop':
        # the open chat in the list: the open tab's own tile, as painted, its title white · another row's hover still upstream's
        if not await p.js("document.querySelector('#sidebar')?.dataset.state === 'true'"):
            await p.p.locator('button[aria-label="Open Sidebar"]:visible').first.click()
            await p.p.wait_for_timeout(700)
        await p.p.mouse.move(900, 500)
        await p.p.wait_for_timeout(250)
        row = await p.until("""(() => { const e = document.querySelector('#sidebar-chat-item.selected'), t = document.querySelector('[data-panel-tab]'); if (!e || !t || e.getBoundingClientRect().x < 0) return null;
            const r = e.getBoundingClientRect(), q = t.getBoundingClientRect(); const other = [...document.querySelectorAll('#sidebar-chat-item:not(.selected)')].find((x) => x.checkVisibility());
            return { words: getComputedStyle(e.querySelector('div[dir=auto]')).color, row: [r.x, r.y, r.width, r.height], tab: [q.x, q.y, q.width, q.height],
              hover: [...(other?.classList ?? [])].filter((x) => x.includes('hover:bg')) }; })()""", 10, what='the open chat in the list')
        tile, tab = await paint(p, [{'x': row['row'][0] + 12, 'y': row['row'][1] + 3, 'w': row['row'][2] - 40, 'h': 3}, {'x': row['tab'][0] + 12, 'y': row['tab'][1] + 3, 'w': row['tab'][2] - 30, 'h': 2}])
        assert max(abs(a - b) for a, b in zip(tile, tab)) <= 3 and row['words'] == WHITE, f'the open chat is the open tab\'s tile, its title white: {tile} · the tab {tab} · {row}'
        assert max(tile) - min(tile) <= 10, f'dark, no violet in it: {tile}'
        assert any('dark:hover:bg-base-900' in x for x in row['hover']), f"the hover stays upstream's: {row['hover']}"
        said += f' · the open chat {tile}, as the open tab {tab}'
    return said


async def the_settings(p):
    """they open over the whole window: the same room, the same flat top edge, their list in its light"""
    await p.p.goto(B + '/settings/general', wait_until='domcontentloaded')
    await p.p.wait_for_selector('.petal-room #settings-tabs-container', timeout=30000)
    await p.p.wait_for_timeout(900)
    await p.js('document.activeElement?.blur()')  # opened by its address, its first button wears a keyboard's ring
    await p.p.wait_for_timeout(150)
    w = await p.js('innerWidth')
    xs = [1, w * 0.08, w * 0.3, w * 0.6, w - 2]
    edge = await paint(p, [{'x': x, 'y': 0} for x in xs])
    assert all(max(abs(a - b) for a, b in zip(c, SEAM)) <= 1 for c in edge), f'one flat seam here too: {edge}'
    glow = (await paint(p, [{'x': 8, 'y': 215, 'w': 60, 'h': 50} if p.device == 'phone' else {'x': 150, 'y': 250, 'w': 60, 'h': 40}]))[0]
    assert glow[2] > glow[0] > glow[1] and sum(glow) > sum(SEAM) + 25, f'the light runs through their list: {glow}'
    return f'{edge[0]} edge to edge → {glow}'


# ── the tab, and another theme ───────────────────────────────────────────────────────────────────────────────────
ICONS = "[...document.querySelectorAll('link[rel~=\"icon\"]')].map((l) => l.getAttribute('href'))"


async def the_tab(p):
    """Petal's simple square again, the app's own icon links, under her theme as under any other"""
    await p.new_chat()
    await p.p.wait_for_timeout(500)
    mine = await p.js(ICONS)
    assert mine and all('/static/favicon' in (h or '') for h in mine), f'her tab, every icon link the app\'s own: {mine}'
    kinds = sorted({h.rsplit('.', 1)[-1] for h in mine})
    assert kinds == ['ico', 'png', 'svg'], f'each its own file: {mine}'
    ok = await p.js("fetch('/static/favicon.png').then(async (r) => [r.status, r.headers.get('content-type'), (await r.blob()).size])")
    assert ok[0] == 200 and 'png' in ok[1] and ok[2] > 1000, f'its picture is here: {ok}'
    await p.js("(() => { localStorage.setItem('theme', 'dark'); window.applyTheme(); })()")
    others = await p.js(ICONS)
    await p.js("(() => { localStorage.setItem('theme', 'petal'); window.applyTheme(); })()")
    assert others == mine == await p.js(ICONS), f'no theme touches it: {mine} · {others}'
    # and in the conversation her picture stays round
    settings(petalVibes=None)
    cid, ids = planted()
    await opened(p, cid, ids[-1])
    round_ = await p.js(f"(() => {{ const i = document.querySelector('#message-{ids[1]} .assistant-message-profile-image'); const c = getComputedStyle(i), r = i.getBoundingClientRect(); return [parseFloat(c.borderRadius) >= r.width / 2, r.width === r.height]; }})()")
    assert round_ == [True, True], f'her picture in the chat, a circle: {round_}'
    return f"{len(mine)} link(s), the app's own ({ok[2]} bytes) · her picture in the chat still round"


async def another_theme(p):
    settings(petalVibes=None)
    cid, ids = planted()
    await opened(p, cid, ids[-1])
    k = await p.js(f"""(() => {{ const q = (s) => document.querySelector(s); const c = (e, ps) => getComputedStyle(e, ps); const her = q('#message-{ids[0]} [data-petal-her]');
        return {{ petal: document.documentElement.classList.contains('petal'), bubble: c(her).backgroundColor, light: c(her).backgroundImage, strand: c(her, '::after').content,
          room: c(q('[data-petal-room]')).backgroundImage, bar: c(q('[data-petal-bar]')).backgroundImage,
          select: c(q('#message-{ids[1]} .markdown-prose p'), '::selection').backgroundColor, icon: q('link[rel~="icon"]').getAttribute('href') }}; }})()""")
    assert not k['petal'] and k['bubble'] != 'rgba(0, 0, 0, 0)' and k['light'] == 'none', f"upstream's own bubble: {k}"
    assert k['strand'] in ('none', 'normal') and k['room'] == 'none' and k['bar'] == 'none', f'none of it: {k}'
    assert k['select'] != SELECT and '/static/favicon' in k['icon'], k
    return f"bubble {k['bubble']} · no strand, seam or tint · {k['icon']}"


SCENARIOS = [
    ('🌸 the seam: one flat colour edge to edge, the light lower, no sheet over the page', the_seam),
    ('🌸 woven: her words without a bubble, nothing beside Petal\'s', woven),
    ('🌸 nothing beside Petal\'s words while she writes either', while_petal_writes),
    ('🌸 a long reply: candy dots, headings that grow with Petal\'s size, every word white', a_long_reply),
    ('🌸 a thought, opened, stays quieter than the reply', a_thought),
    ('🌸 the chat bar: a tint, a hairline, her words and the whisper as clear', the_bar),
    ('🌸 the box she edits in wears the same frame', the_edit_box),
    ('🌸 what she selects: her tint, the words keep their colour', selection),
    ('🌸 code: the deepest ground, a hairline, its own face', code),
    ('🌸 menus, a dialog, the open chat in the list: one frame', menus),
    ('🌸 the settings stand in the same room', the_settings),
    ('🌸 her tab wears Petal\'s simple square', the_tab),
]
OTHER = [('🌸 another theme: none of it', another_theme)]

rhythm(False)
try:
    run(S, SCENARIOS, fresh_chat=False, storage={'theme': 'petal', 'petal-autoplay': 'off'})
    run(S, OTHER, fresh_chat=False, storage={'theme': 'dark', 'petal-autoplay': 'off'})
finally:
    model_knobs()
    settings(petalVibes=None)
sys.exit(S.done())

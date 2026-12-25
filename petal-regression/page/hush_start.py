"""🧪 page · a whisper she can read (A-VIBES-c · hush v0.30 · lily dec 24: the glass followed a long whisper down as it
typed, so its start moved away before she could read it), desktop (her field 18) and phone (20), in her skin

  at its start        a long whisper typing itself into the glass: every frame of it, the glass stays at the line's
                      start (no scroll on any arriving letter), the rest arriving below out of sight (the glass scrolls,
                      more waits below), the ink still fading in · whole: still at its start · then nothing redraws
                      while idle (no change in the glass, its place the same)
  her scroll kept     she scrolls herself while the line still types (her wheel, PageDown in her empty field; her
                      thumb on the phone, a real touch moving across the glass): every frame after, the glass stays
                      exactly where she put it while more of the line arrives below, whole too
  a new whisper       her next whisper (the reply whisper after Petal's reply, the same long words): back at its top,
                      every frame of it, though she had scrolled the one before
  outside her skin    under another theme the glass never draws (it showed her words plain under the field there, and
                      its rows moved the chat above it as they came and went: the trail suite's frame off its words):
                      her long whisper arrives, the dial holds it, her field keeps its one row, nothing of the glass"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from check import Suite  # noqa: E402
from page import knobs, model_knobs, rhythm, run, settings  # noqa: E402

S = Suite('page · a whisper she can read (glass at its start)')
LONG = ' '.join(f'line {i} of a long whisper that Petal writes in an important moment, every word of it hers.'
                for i in range(1, 15)) + ' the very last words 🌸'
FIELD_PX = {'desktop': '18px', 'phone': '20px'}
GLASS = "(() => { const h = window.petalHush; return h && h.glass ? h.glass() : null; })()"
NOW = "(window.petalHush && window.petalHush.now ? window.petalHush.now() : null)"
# every frame the glass changes, from the page's first frame on (installed before hush.js runs): its place, its size,
# what it holds, whether it scrolls, whether her line is still live · a test's own clock, never hush's
SAMPLER = r"""(() => {
  window.__glass = []; window.__mark = 0;
  const tick = () => {
    const e = document.querySelector('.petal-hush-glass');
    const h = window.petalHush;
    if (e && h && h.now) {
      const n = h.now();
      const row = { top: Math.round(e.scrollTop * 100) / 100, sh: e.scrollHeight, ch: e.clientHeight,
                    scrolls: 'phScroll' in e.dataset, chars: (e.textContent || '').length, live: !!n.live,
                    mode: n.mode || null, ink: e.querySelectorAll('.ph-ink').length, mark: window.__mark };
      const a = window.__glass, last = a[a.length - 1];
      if (!last || ['top', 'sh', 'ch', 'scrolls', 'chars', 'live', 'mode', 'mark'].some((k) => last[k] !== row[k])) a.push(row);
    }
    if (window.__glass.length < 6000) requestAnimationFrame(tick);
  };
  requestAnimationFrame(tick);
})();"""


async def pool_quiet(p) -> None:
    """her pool as the page receives it, with the linger asleep (no second whisper wakes in the middle of a test)"""
    async def fix(route):
        r = await route.fetch()
        data = await r.json()
        data.update(linger=False)
        await route.fulfill(response=r, json=data)
    await p.p.route('**/api/v1/tasks/petal_hush/pool', fix)


async def start(p, pace_ms: int) -> None:
    model_knobs(whisper=LONG, whisper_pace_ms=pace_ms)  # a word every pace_ms: the frames can be watched
    await pool_quiet(p)
    await p.p.context.add_init_script(SAMPLER)
    await p.new_chat()


async def field_px(p) -> str:
    return await p.js("(e => e ? getComputedStyle(e).fontSize : null)(document.querySelector('#chat-input p'))")


async def samples(p, since: int = 0) -> list:
    return (await p.js('window.__glass || []'))[since:]


async def scrolling_live(p, rows: float = 2, what: str = 'her long whisper typing, past the rows') -> dict:
    """the glass already scrolls and her line still types, with at least `rows` rows still to come below"""
    return await p.until(f"""(() => {{ const e = document.querySelector('.petal-hush-glass'); const n = {NOW};
        if (!e || !n || !n.live || !('phScroll' in e.dataset)) return null;
        const lh = parseFloat(getComputedStyle(e).lineHeight) || 24;
        return e.scrollHeight - e.clientHeight >= lh * {rows} ? {{ lh, sh: e.scrollHeight, ch: e.clientHeight }} : null; }})()""",
                         60, every=0.05, what=what)


async def whole(p, what='her whisper, whole') -> dict:
    return await p.until(f"(() => {{ const g = {GLASS}; const n = {NOW}; return g && n && !n.live && g.done === true && g.chars > 600 ? g : null; }})()",
                         90, every=0.1, what=what)


def typing(rows: list) -> list:
    return [r for r in rows if r['live']]


async def send_over_glass(p, text: str) -> None:
    """her words sent while the glass scrolls over her field: a tap on the glass gives her the field (the glass takes
    the pointer while it scrolls), her first letter hides it"""
    await (p.p.tap('.petal-hush-glass') if p.device == 'phone' else p.p.click('.petal-hush-glass'))
    await p.until("document.activeElement && document.activeElement.closest('#chat-input') ? 1 : null", 5, what='her field')
    await p.p.keyboard.type(text, delay=2)
    if p.device == 'phone':
        await p.p.tap('#send-message-button')
    else:
        await p.p.keyboard.press('Enter')
    await p.until("!(document.querySelector('#chat-input')?.textContent ?? '').trim() ? 1 : null", 10, what='her words sent')


# ── at its start, every frame ──
async def at_its_start(p):
    await start(p, 25)
    assert await field_px(p) == FIELD_PX[p.device], f'her field on this device: {await field_px(p)}'
    await scrolling_live(p)
    g = await whole(p)
    rows = typing(await samples(p))
    scrolled = [r for r in rows if r['scrolls']]
    assert len(rows) >= 10, f'her line typed in steps: {len(rows)} frames'
    assert scrolled, f'the glass scrolled while she wrote: {rows[-3:]}'
    moved = [r for r in rows if r['top'] > 0.5]
    assert not moved, f'the glass followed her line down: {moved[:3]}'
    below = [r for r in scrolled if r['sh'] > r['ch'] + 10]
    assert len({r['chars'] for r in below}) >= 3, f'the rest arrived below, out of sight, step by step: {below[-3:]}'
    assert any(r['ink'] for r in rows), 'her newest letters faded in (the ink stays)'
    assert g['top'] == 0 and g['above'] is False and g['below'] is True, f"whole: still at its start, the rest below: {g}"
    # nothing redraws while idle: the glass holds still (no change inside it, its place the same) · from the moment her
    # field's height has eased to the glass (260 ms)
    await p.p.wait_for_timeout(600)
    quiet = await p.js("""(async () => { const e = document.querySelector('.petal-hush-glass'); let n = 0;
        const mo = new MutationObserver((l) => { n += l.length; });
        mo.observe(e, { subtree: true, childList: true, attributes: true, characterData: true });
        const t0 = e.scrollTop; await new Promise((r) => setTimeout(r, 1500)); mo.disconnect();
        return { n, moved: e.scrollTop !== t0 }; })()""")
    assert quiet == {'n': 0, 'moved': False}, f'the glass at rest: {quiet}'
    return (f"{len(rows)} frames typed, {len(scrolled)} of them scrolling, every one at its start · field "
            f"{FIELD_PX[p.device]} · whole: at its start, the rest below · idle: nothing moved")


# ── her own scroll, kept while more arrives ──
async def her_scroll_kept(p):
    await start(p, 70)
    lay = await scrolling_live(p, rows=3)
    box = await p.js("(() => { const r = document.querySelector('.petal-hush-glass').getBoundingClientRect(); "
                     "return { x: r.left + r.width / 2, y: r.top + r.height / 2 }; })()")
    how = []
    if p.device == 'phone':
        # her thumb: a touch that moves up across the glass (the browser's own touch input, as her screen sends it)
        cdp = await p.p.context.new_cdp_session(p.p)
        x, y, reach = int(box['x']), int(box['y']), int(lay['lh'] * 1.5)
        await cdp.send('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': [{'x': x, 'y': y}]})
        for i in range(1, 11):
            await cdp.send('Input.dispatchTouchEvent', {'type': 'touchMove', 'touchPoints': [{'x': x, 'y': y - round(reach * i / 10)}]})
            await p.p.wait_for_timeout(16)
        await cdp.send('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []})
        how.append('her thumb')
    else:
        await p.p.mouse.move(box['x'], box['y'])
        await p.p.mouse.wheel(0, int(lay['lh'] * 1.5))
        how.append('her wheel')
    put = await p.until("(() => { const e = document.querySelector('.petal-hush-glass'); return e && e.scrollTop > 0 ? e.scrollTop : null; })()",
                        5, what='the glass where she put it')
    await p.p.wait_for_timeout(250)  # her wheel's own scroll settled
    put = await p.js("document.querySelector('.petal-hush-glass').scrollTop")
    await p.js('window.__mark = 1')
    n0 = (await p.js(NOW))['arrived']
    if p.device != 'phone':
        # her keys too: a click on the glass gives her the field, PageDown moves the glass by its rows less one
        await p.p.mouse.click(box['x'], box['y'])
        await p.until("document.activeElement && document.activeElement.closest('#chat-input') ? 1 : null", 5, what='her field')
        await p.until("document.querySelector('.petal-hush-glass') && 'phScroll' in document.querySelector('.petal-hush-glass').dataset "
                      "&& document.querySelector('#chat-input p.is-editor-empty') ? 1 : null", 5, what='her empty field, the glass up')
        before = put
        await p.p.keyboard.press('PageDown')
        put = await p.until(f"(() => {{ const e = document.querySelector('.petal-hush-glass'); return e.scrollTop > {before} + 1 ? e.scrollTop : null; }})()",
                            5, what='PageDown moved the glass')
        step = await p.js("(() => { const e = document.querySelector('.petal-hush-glass'); return e.clientHeight - (parseFloat(getComputedStyle(e).lineHeight) || 24); })()")
        assert abs((put - before) - step) <= 2 or put >= await p.js("(e => e.scrollHeight - e.clientHeight)(document.querySelector('.petal-hush-glass'))") - 1, \
            f'PageDown: its rows less one ({step:.1f}px): {before} → {put}'
        how.append('PageDown')
        await p.js('window.__mark = 2')
    g = await whole(p)
    after = [r for r in await samples(p) if r['mark'] == (2 if p.device != 'phone' else 1)]
    drift = [r for r in after if abs(r['top'] - put) > 0.75]
    assert not drift, f'the glass moved away from where she put it ({put}): {drift[:3]}'
    grew = [r for r in after if r['live']]
    assert len({r['chars'] for r in grew}) >= 2, f'more of her line arrived after she scrolled: {grew[-3:]}'
    assert abs(g['top'] - round(put)) <= 1 and g['kept'] is not None and abs(g['kept'] - round(put)) <= 1, f'whole: still where she put it: {put} · {g}'
    n1 = (await p.js(NOW))['chars']
    return f"{' + '.join(how)} → {put:.0f}px, kept for {len(after)} frames while her line grew ({n0} → {n1} chars arrived)"


# ── a new whisper, at its top again ──
async def new_whisper_at_top(p):
    await start(p, 15)
    await whole(p, 'her open whisper, whole')
    await p.js("(() => { const e = document.querySelector('.petal-hush-glass'); e.scrollTop = e.scrollHeight; e.dispatchEvent(new Event('scroll')); })()")
    first = await p.until(f"(() => {{ const g = {GLASS}; return g && g.top > 0 && g.above ? g : null; }})()", 5, what='she read the first one down')
    await p.js('window.__mark = 1')
    # her reply whisper comes after Petal's reply: the same long words (plain words of hers: a [[…]] in them would make
    # the stand-in answer her whisper with a scripted reply instead)
    await send_over_glass(p, 'her next words, plain')
    await p.until(f"(() => {{ const n = {NOW}; return n && n.mode === 'reply' && n.live ? n : null; }})()", 90, every=0.05,
                  what='her reply whisper, typing')
    g = await p.until(f"(() => {{ const g = {GLASS}; const n = {NOW}; return g && n && n.mode === 'reply' && !n.live && g.done === true && g.chars > 600 ? g : null; }})()",
                      120, every=0.1, what='her reply whisper, whole')
    rows = [r for r in await samples(p) if r['mark'] == 1 and r['mode'] == 'reply' and r['live']]
    assert rows and any(r['scrolls'] for r in rows), f'the new whisper typed into a scrolling glass: {rows[-3:]}'
    moved = [r for r in rows if r['top'] > 0.5]
    assert not moved, f'the new whisper did not start at its top: {moved[:3]}'
    assert g['top'] == 0 and g['below'] is True, f'whole: at its start: {g}'
    return f"the first read down to {first['top']}px · the next whisper {len(rows)} frames, every one at its top"


# ── outside her skin: no glass at all ──
async def outside_her_skin(p):
    await p.p.context.add_init_script("(() => { try { localStorage.setItem('theme', 'dark'); } catch (e) {} })();")
    model_knobs(whisper=LONG, whisper_pace_ms=10)
    await pool_quiet(p)
    await p.p.context.add_init_script(SAMPLER)
    await p.new_chat()
    assert not await p.js("document.documentElement.classList.contains('petal')"), 'another theme: no 🌸 skin on this page'
    h0 = await p.js("document.querySelector('#chat-input').getBoundingClientRect().height")
    g = await p.until(f"(() => {{ const g = {GLASS}; const n = {NOW}; return g && n && !n.live && n.chars > 600 ? g : null; }})()", 90,
                      every=0.1, what='her long whisper, whole (the dial holds it)')
    assert g['up'] is False and g['chars'] > 600, f'the dial holds her whole line, the glass never up: {g}'
    rows = await samples(p)
    assert not rows, f'no glass ever drew outside her skin: {rows[:2]}'
    assert await p.js("document.querySelector('.petal-hush-glass') === null"), 'no glass in her field at all'
    h1 = await p.js("document.querySelector('#chat-input').getBoundingClientRect().height")
    assert abs(h1 - h0) < 1, f'her field kept its one row: {h0} → {h1}'
    return f"{g['chars']} chars held by the dial · no glass · her field {h1:.0f}px, as it was"


SCENARIOS = [
    ('🌸 a long whisper types itself: the glass stays at its start, nothing moves at rest', at_its_start),
    ('🌸 her own scroll is kept while more of her line arrives', her_scroll_kept),
    ('🌸 a new whisper begins at its top again', new_whisper_at_top),
    ('🌸 outside her skin the glass never draws', outside_her_skin),
]

knobs()
rhythm(False)
settings(petalVibes=None)  # her look's first boot: her field 18 on a computer, 20 on a phone
try:
    run(S, SCENARIOS, fresh_chat=False, storage={'theme': 'petal', 'petal-autoplay': 'off'})  # her skin: hush lives in it
finally:
    model_knobs()
sys.exit(S.done())

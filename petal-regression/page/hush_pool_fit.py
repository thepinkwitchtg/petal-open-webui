"""🧪 page · her pool fitted to her field (A-VIBES-c · hush v0.30 · block 0.27), desktop and phone, in her skin

her one-row dials (max_chars 72 · max_chars_phone 44) were fitted at 15 px, and her field grew (18 on a computer, 20 on a
phone, whatever she sets in vibes): a row now holds max × fit_px ÷ her size characters, so a pool line fits its rows as
it did at 15

  at 15 · 18 · 24     (a phone: 15 · 20 · 24) her field at that size: the page fits the dials (72 → 72 · 60 · 45, a phone
                      44 → 44 · 33 · 27) · the longest line her grown field holds at that size shows, one character more
                      stays quiet · the line that shows takes the rows it took at 15 (within one), never more
  followed at once    a size she changes in 💗 vibes is followed the next time a line is chosen: the row shrinks with
                      it, the line that fitted before no longer does"""

import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from check import Suite  # noqa: E402
from page import knobs, model_knobs, rhythm, run, settings  # noqa: E402

S = Suite('page · her pool fitted to her field')
SIZES = {'desktop': [15, 18, 24], 'phone': [15, 20, 24]}
DEFAULT = {'desktop': 18, 'phone': 20}
HEART = '[data-petal-heart]'
FIT = "(() => { const h = window.petalHush; return h && h.fit ? h.fit() : null; })()"
NOW = "(window.petalHush && window.petalHush.now ? window.petalHush.now() : null)"
BASE = 'petal writes a long pool line for her grown field and every word of it is hers '


def line_of(n: int) -> str:
    """a line of exactly n characters, words and single spaces (one character each, nothing to mend or trim)"""
    s = (BASE * (n // len(BASE) + 2))[:n]
    return s[:-1] + 's' if s.endswith(' ') else s


def look_at(px: int) -> dict:
    sz = {'field': {'font': None, 'size': px, 'weight': 400}, 'say': {'font': None, 'size': 15}, 'her': {'font': None, 'size': 15}}
    return {'v': 2, 'on': 'petal', 'looks': [{
        'id': 'petal', 'name': 'Petal', 'font': 'Josefin Sans', 'normal': 300, 'bold': 700, 'pic': 32,
        'whisper': {'ink': '#ffffff', 'strength': 0.7}, 'voice': None, 'sizes': {'pc': sz, 'phone': sz},
        'inks': {'say': '#ffffff', 'her': '#ffffff'}}]}


async def tap(p, sel: str) -> None:
    await (p.p.tap(sel) if p.device == 'phone' else p.p.click(sel))


async def pool_at(p, px: int, said: dict) -> None:
    """her pool as the page receives it: live off for the open line, the linger asleep, and two lines of her own: the
    longest her grown field holds at px, and one character more (the server's own dials and rows, read as it sends them)"""
    phone = p.device == 'phone'

    async def fix(route):
        r = await route.fetch()
        data = await r.json()
        mx, fit = data['max_chars_phone' if phone else 'max_chars'], data.get('fit_px', 15)
        rows = data['grow_rows_phone' if phone else 'grow_rows']
        row = max(8, math.floor(mx * fit / px + 1e-9))
        said.update(max=mx, fit=fit, rows=rows, row=row, cap=row * rows)
        data.update(live=False, linger=False, mine=[line_of(row * rows), line_of(row * rows + 1)], petal=[], reply_lines=[])
        await route.fulfill(response=r, json=data)
    await p.p.unroute('**/api/v1/tasks/petal_hush/pool')
    await p.p.route('**/api/v1/tasks/petal_hush/pool', fix)


async def shown_at(p, px: int) -> dict:
    said: dict = {}
    settings(petalVibes=look_at(px))
    await pool_at(p, px, said)
    await p.new_chat()
    await p.until(f"(e => e && getComputedStyle(e).fontSize === '{px}px' ? 1 : null)(document.querySelector('#chat-input p'))", 20,
                  what=f'her field at {px}')
    n = await p.until(f"(() => {{ const n = {NOW}; return n && n.from === 'pool' && n.chars > 0 ? n : null; }})()", 30,
                      what=f'her pool line at {px}')
    f = await p.js(FIT)
    g = await p.until("""(() => { const g = window.petalHush.glass(); const e = document.querySelector('.petal-hush-glass');
        if (!g || !g.up || !e) return null; const lh = parseFloat(getComputedStyle(e).lineHeight);
        return { rows: Math.round(e.scrollHeight / lh), lh, scrolls: g.scrolls, h: e.clientHeight, sh: e.scrollHeight }; })()""",
                      10, what=f'her pool line in the glass at {px}')
    return {'px': px, 'said': said, 'chars': n['chars'], 'fit': f, 'glass': g}


async def fits_as_at_15(p):
    got = [await shown_at(p, px) for px in SIZES[p.device]]
    at15 = got[0]
    for k in got:
        s, f = k['said'], k['fit']
        assert f['field_px'] == k['px'] and f['fit_px'] == 15 and f['max_chars'] == s['max'], f'the dials as the pool sent them: {f}'
        assert f['row_chars'] == s['row'] and f['holds'] == s['cap'], f"a row at {k['px']}: {f} (want {s['row']} × {s['rows']})"
        assert (f['pool'], f['pool_of']) == (1, 2), f"at {k['px']}: the line her grown field holds shows, one character more stays quiet: {f}"
        assert k['chars'] == s['cap'], f"the line that shows is the longest that fits ({s['cap']}): {k['chars']}"
        assert abs(k['glass']['rows'] - at15['glass']['rows']) <= 1, \
            f"at {k['px']} it takes the rows it took at 15 (within one): {k['glass']} vs {at15['glass']}"
        assert k['glass']['rows'] <= max(s['rows'], at15['glass']['rows']), f"never more rows than her field grows to: {k['glass']}"
    assert at15['fit']['row_chars'] == at15['said']['max'], f"at 15 her dials are her dials: {at15['fit']}"
    try:
        return ' · '.join(f"{k['px']}px: {k['fit']['row_chars']}×{k['said']['rows']} = {k['said']['cap']} chars, {k['glass']['rows']} rows"
                          for k in got)
    finally:
        settings(petalVibes=None)


async def followed_at_once(p):
    px = DEFAULT[p.device]
    k = await shown_at(p, px)
    assert k['fit']['pool'] == 1, k['fit']
    if not await p.p.query_selector('.phh-sheet'):
        await tap(p, HEART)
    await p.p.wait_for_selector('.phh-sheet', state='visible', timeout=5000)
    if not await p.p.query_selector('[data-petal-vibes]'):
        await tap(p, '[data-petal-vibes-open]')
    await p.p.wait_for_selector('[data-petal-vibes]', state='visible', timeout=5000)
    await tap(p, '[data-petal-step-up=field]')
    want = max(8, math.floor(k['said']['max'] * 15 / (px + 1) + 1e-9))
    f = await p.until(f"(() => {{ const f = {FIT}; return f && f.field_px === {px + 1} ? f : null; }})()", 10, what=f'her field at {px + 1}')
    assert f['row_chars'] == want, f'the row follows her new size at once: {f} (want {want})'
    assert f['pool'] == 0 and f['pool_of'] == 2, f'the line that fitted at {px} no longer fits at {px + 1}: {f}'
    try:
        return f"{px}px: {k['fit']['row_chars']} a row, its line shows · a tap to {px + 1}px: {f['row_chars']} a row, that line quiet now"
    finally:
        settings(petalVibes=None)


SCENARIOS = [
    ('🌸 at her sizes, a pool line fits its rows as it did at 15', fits_as_at_15),
    ('🌸 a size she changes in vibes is followed at once', followed_at_once),
]

knobs()
rhythm(False)
model_knobs()
try:
    run(S, SCENARIOS, fresh_chat=False, storage={'theme': 'petal', 'petal-autoplay': 'off'})  # her skin: hush lives in it
finally:
    settings(petalVibes=None)
sys.exit(S.done())

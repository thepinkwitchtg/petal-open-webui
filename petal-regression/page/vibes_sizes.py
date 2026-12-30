"""🧪 page · her sizes, kind to her eyes on every device (A-VIBES-b · lily dec 24: 15 px strained her eye while she
typed; she fitted her PC field live at 18), desktop and phone, under her 🌸 skin

  first boot      this device's sizes (A-SKIN, the pairing): a computer's field 18 · 400 in the look's face, a phone's 20 ·
                  Petal's replies 16 in Inter, her messages 17 in the look's · every line at 1.625 of its size · her
                  name line follows Petal's size · the whisper in the field's face and size · both inks true white
  this device     💗 vibes shows this device's sizes first (field · Petal · me), each with its live sample line · one
                  tap a step, the page follows at once · the other device one tap away: its sizes saved, never worn here
  her field       its own face (any in the list, or the look's) and weight, inside that face's range · Petal's replies
                  and her bubbles keep the look's
  glass at 24     her field at 24 px: hush's glass in that size, its rows from her row, nothing cut off unseen, her
                  field holding it, the empty field's rest a hair under one row
  inks            Petal's ink and hers, one tap each · a dark one refused, quietly, her words kept readable
  v1 → v2         a look saved before sizes existed reads whole (its face, weights, picture) with the defaults, and a
                  tap writes it back as v2, nothing of hers lost
"""

import asyncio
import json
import math
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from check import Skip, Suite  # noqa: E402
from looks import FIRST, KEPT as SIZES, kept  # noqa: E402
from page import call, model_knobs, rhythm, run, settings  # noqa: E402

S = Suite('page · her sizes (vibes-b)')
HEART = '[data-petal-heart]'
WHITE = 'rgb(255, 255, 255)'
REPLIES = "document.querySelectorAll('[data-petal-say]').length"
DONE = "(n => [...document.querySelectorAll('button[aria-label=\"Good Response\"]')].length >= n)"
OTHER = {'desktop': SIZES['phone'], 'phone': SIZES['desktop']}
DEV = {'desktop': 'pc', 'phone': 'phone'}
LONG = ' '.join(f'line {i} of a long whisper that Petal writes in an important moment, every word of it hers.'
                for i in range(1, 15)) + ' the very last words 🌸'

SEEN = r"""(() => {
  const cs = (e, ...ks) => { if (!e) return null; const c = getComputedStyle(e); return Object.fromEntries(ks.map(k => [k, c[k]])); };
  const rows = [...document.querySelectorAll('[data-petal-say]')];
  const last = rows[rows.length - 1];
  const empty = document.querySelector('#chat-input p.is-editor-empty');
  return {
    say: cs(last && last.querySelector('.markdown-prose p'), 'fontSize', 'lineHeight', 'fontWeight', 'fontFamily', 'color'),
    name: cs(last && last.querySelector('[data-petal-name-line] > h3'), 'fontSize'),
    her: cs(document.querySelector('.chat-user .markdown-prose p'), 'fontSize', 'lineHeight', 'fontWeight', 'fontFamily', 'color'),
    field: cs(document.querySelector('#chat-input p'), 'fontSize', 'lineHeight', 'fontWeight', 'fontFamily', 'color'),
    whisper: empty ? cs2(empty) : null,
  };
  function cs2(p) { const b = getComputedStyle(p, '::before'); return { fontSize: b.fontSize, fontFamily: b.fontFamily }; }
})()"""


def face(family: str | None) -> str:
    return (family or '').split(',')[0].strip().strip('"\'')


def px(n: float) -> str:
    return f'{n:g}px'


async def tap(p, sel: str) -> None:
    await (p.p.tap(sel) if p.device == 'phone' else p.p.click(sel))


async def fresh(p, **ui) -> None:
    settings(**ui)
    await p.new_chat()


async def reply(p, text: str, n: int) -> None:
    await p.send(text)
    await p.until(f'{REPLIES} >= {n}', 60, what=f'her reply {n}')
    await p.until(f'{DONE}({n})', 90, what=f'her reply {n}, written whole')


async def open_vibes(p) -> None:
    if not await p.p.query_selector('.phh-sheet'):
        await tap(p, HEART)
    await p.p.wait_for_selector('.phh-sheet', state='visible', timeout=5000)
    if not await p.p.query_selector('[data-petal-vibes]'):
        await tap(p, '[data-petal-vibes-open]')
    await p.p.wait_for_selector('[data-petal-vibes]', state='visible', timeout=5000)


async def value(p, key: str) -> str:
    return (await p.js(f"document.querySelector('[data-petal-step-value={key}]')?.textContent.trim()")) or ''


async def fs(p, sel: str) -> str:
    return await p.js(f"(e => e ? getComputedStyle(e).fontSize : null)(document.querySelector({json.dumps(sel)}))")


async def account(p, want, what: str, timeout: float = 10):
    t0 = time.monotonic()
    got = None
    while time.monotonic() - t0 < timeout:
        got = ((call('GET', '/api/v1/users/user/settings') or {}).get('ui') or {})
        if want(got):
            return got
        await asyncio.sleep(0.25)
    raise AssertionError(f'{what}: her account holds {json.dumps(got.get("petalVibes"))[:400]}')


def look0(ui: dict) -> dict:
    v = ui.get('petalVibes') or {}
    return next((x for x in v.get('looks') or [] if x.get('id') == v.get('on')), {})


# ── first boot: this device's sizes ──
async def sizes_on_first_boot(p):
    await fresh(p, petalVibes=None)
    await reply(p, '[[rich]] her sizes', 1)
    k = await p.js(SEEN)
    z = FIRST[p.device]
    assert (k['field']['fontSize'], k['field']['lineHeight'], k['field']['fontWeight']) == (px(z['field']), px(z['field'] * 1.625), '400'), \
        f"her field at {z['field']}: {k['field']}"
    assert face(k['field']['fontFamily']) == 'Petal Josefin' and k['field']['color'] == WHITE, f"her field in the look's face, true white: {k['field']}"
    assert (k['say']['fontSize'], k['say']['lineHeight']) == (px(z['say']), px(z['say'] * 1.625)), f"Petal's replies at {z['say']}: {k['say']}"
    assert abs(float(k['name']['fontSize'].rstrip('px')) - z['say'] * 29 / 30) < 0.01, f"her name line follows: {k['name']}"
    assert (k['her']['fontSize'], k['her']['lineHeight'], k['her']['fontWeight']) == (px(z['her']), px(z['her'] * 1.625), '400'), \
        f"her bubbles at {z['her']}: {k['her']}"
    assert k['say']['color'] == WHITE and k['her']['color'] == WHITE, f"both inks true white: {k['say']['color']} {k['her']['color']}"
    assert face(k['her']['fontFamily']) == 'Petal Josefin' and face(k['say']['fontFamily']) == 'Inter', \
        f"her messages in the look's face, Petal's words in Inter: {k['her']} · {k['say']}"
    if k['whisper']:
        assert k['whisper']['fontSize'] == px(z['field']) and face(k['whisper']['fontFamily']) == 'Petal Josefin', \
            f"the whisper in the field's face and size: {k['whisper']}"
    return f"field {z['field']} · Petal {z['say']} (name {k['name']['fontSize']}) · hers {z['her']} · lines ×1.625"


# ── 💗 vibes: this device's sizes first, the other one tap away ──
async def this_device_first(p):
    await fresh(p, petalVibes=kept())
    await reply(p, '[[single]] a size of hers', 1)
    z, o, d = SIZES[p.device], OTHER[p.device], DEV[p.device]
    await open_vibes(p)
    head = await p.js("document.querySelector('[data-petal-sizes] span')?.textContent.trim()")
    mine = 'this phone' if p.device == 'phone' else 'this computer'
    assert mine in head, f'this device first: {head!r}'
    assert await p.js("document.querySelector('[data-petal-size-part=field]').dataset.device") == d
    assert (await value(p, 'field'), await value(p, 'say'), await value(p, 'her')) == (str(z['field']), str(z['say']), str(z['her']))
    await tap(p, '[data-petal-step-up=field]')
    await tap(p, '[data-petal-step-up=say]')
    await tap(p, '[data-petal-step-down=her]')
    assert (await value(p, 'field'), await value(p, 'say'), await value(p, 'her')) == (str(z['field'] + 1), str(z['say'] + 1), str(z['her'] - 1))
    live = (await fs(p, '#chat-input p'), await fs(p, '[data-petal-say] .markdown-prose p'), await fs(p, '.chat-user .markdown-prose p'))
    assert live == (px(z['field'] + 1), px(z['say'] + 1), px(z['her'] - 1)), f'the page follows each tap at once: {live}'
    samples = tuple([await fs(p, f'[data-petal-size-sample={k}]') for k in ('field', 'say', 'her')])
    assert samples == live, f'each sample line at its own size: {samples} vs {live}'
    # the other device: one tap, its own sizes · a step there is saved, never worn on this page
    await tap(p, '[data-petal-sizes-device]')
    assert await p.js("document.querySelector('[data-petal-size-part=field]').dataset.device") == ('pc' if d == 'phone' else 'phone')
    assert (await value(p, 'field'), await value(p, 'say'), await value(p, 'her')) == (str(o['field']), str(o['say']), str(o['her']))
    await tap(p, '[data-petal-step-up=field]')
    assert await value(p, 'field') == str(o['field'] + 1)
    assert await fs(p, '#chat-input p') == px(z['field'] + 1), "the other device's size is never worn here"
    od = 'pc' if d == 'phone' else 'phone'
    ui = await account(p, lambda u: (look0(u).get('sizes') or {}).get(od, {}).get('field', {}).get('size') == o['field'] + 1,
                       'both devices in her account')
    sz = look0(ui)['sizes']
    assert sz[d] == {'field': {'font': None, 'size': z['field'] + 1, 'weight': 400}, 'say': {'font': None, 'size': z['say'] + 1, 'weight': None},
                     'her': {'font': None, 'size': z['her'] - 1, 'weight': 400}}, sz  # A-VIBES-c · faces the look's · A-VIBES-d · weights at their start
    assert sz[od]['field']['size'] == o['field'] + 1 and sz[od]['say']['size'] == o['say'], sz
    assert (ui.get('petalVibes') or {}).get('v') == 2, 'saved as v2'
    try:
        return f"{mine} first · field {z['field']}→{z['field'] + 1} · Petal {z['say']}→{z['say'] + 1} · me {z['her']}→{z['her'] - 1} · the other field {o['field'] + 1}, kept apart"
    finally:
        settings(petalVibes=None)


# ── her field: its own face and weight ──
async def field_own_face(p):
    await fresh(p, petalVibes=kept())
    await reply(p, '[[single]] a face for her field', 1)
    await open_vibes(p)
    await tap(p, '[data-petal-field-font="Inter"]')
    k = await p.js(SEEN)
    assert face(k['field']['fontFamily']) == 'Inter', f"her field in Inter: {k['field']}"
    assert face(k['say']['fontFamily']) == 'Josefin Sans' and face(k['her']['fontFamily']) == 'Josefin Sans', \
        f"Petal's words and hers keep the look's face: {k['say']['fontFamily']} · {k['her']['fontFamily']}"
    for _ in range(10):
        if await p.js("document.querySelector('[data-petal-step-up=field-weight]').disabled"):
            break
        await tap(p, '[data-petal-step-up=field-weight]')
    assert await value(p, 'field-weight') == '900', f"Inter's weight reaches 900: {await value(p, 'field-weight')}"
    assert (await p.js("getComputedStyle(document.querySelector('#chat-input p')).fontWeight")) == '900'
    await tap(p, '[data-petal-field-font=""]')
    assert await value(p, 'field-weight') == '700', "back in the look's face (Josefin): its top is 700"
    k = await p.js(SEEN)
    assert face(k['field']['fontFamily']) == 'Josefin Sans' and k['field']['fontWeight'] == '700', k['field']
    try:
        return 'Inter 900 in her field alone · the look\'s again: Josefin 700'
    finally:
        settings(petalVibes=None)


# ── hush's glass with her field at 24 ──
async def glass_at_24(p):
    big = {'field': {'font': None, 'size': 24, 'weight': 400}, 'say': {'font': None, 'size': 15}, 'her': {'font': None, 'size': 15}}
    look = {'id': 'petal', 'name': 'Petal', 'font': 'Josefin Sans', 'normal': 300, 'bold': 700, 'pic': 32,
            'whisper': {'ink': '#ffffff', 'strength': 0.7}, 'voice': None, 'sizes': {'pc': big, 'phone': big},
            'inks': {'say': '#ffffff', 'her': '#ffffff'}}
    model_knobs(whisper=LONG)
    try:
        await fresh(p, petalVibes={'v': 2, 'pair': 1, 'on': 'petal', 'looks': [look]})
        await p.until("(() => { const g = window.petalHush && window.petalHush.glass ? window.petalHush.glass() : null; "
                      "return g && g.done === true && g.chars > 600 ? g : null; })()", 90, every=0.2, what='her long whisper in the glass')
        await p.p.wait_for_timeout(400)
        g = await p.js("""(() => { const e = document.querySelector('.petal-hush-glass'); const f = document.querySelector('[data-petal-hush-host] > #chat-input');
            const box = document.querySelector('#chat-input-container'); const c = getComputedStyle(e); const fc = getComputedStyle(f);
            const lh = parseFloat(getComputedStyle(f.querySelector('p')).lineHeight);
            return { size: c.fontSize, line: c.lineHeight, max: parseFloat(c.maxHeight), lh, rows: parseFloat(e.style.getPropertyValue('--p-hush-rows')),
                     h: e.getBoundingClientRect().height, sh: e.scrollHeight, ch: e.clientHeight, scrolls: 'phScroll' in e.dataset,
                     fieldH: f.getBoundingClientRect().height, minH: parseFloat(fc.minHeight),
                     boxH: box.clientHeight, boxSH: box.scrollHeight,
                     frame: parseFloat(fc.paddingTop) + parseFloat(fc.paddingBottom) + parseFloat(fc.borderTopWidth) + parseFloat(fc.borderBottomWidth) }; })()""")
        assert (g['size'], g['line']) == ('24px', '39px') and g['lh'] == 39, f'the glass at her 24: {g}'
        assert abs(g['max'] - math.ceil(g['rows'] * g['lh'])) <= 1, f'its rows from her row (39): {g}'
        assert g['h'] <= g['max'] + 0.5, f'never taller than her rows: {g}'
        assert g['sh'] <= g['ch'] + 1 or g['scrolls'], f'more words than rows: the glass scrolls, never cut off unseen: {g}'
        assert g['fieldH'] >= g['h'] - 0.5 and g['minH'] >= g['h'] - 0.5, f'her field holds the glass: {g}'
        assert g['boxSH'] <= g['boxH'] + 1, f'the field\'s own box holds it whole (nothing clipped there): {g}'
        await (p.p.tap('.petal-hush-glass') if p.device == 'phone' else p.p.click('.petal-hush-glass'))
        await p.until("document.activeElement && document.activeElement.closest('#chat-input') ? 1 : null", 5, what='her field')
        await p.p.keyboard.type('x')
        top = g['lh'] + g['frame'] - 0.9  # the rest is a hair under one row: wait past the ease, never mid-way
        rest = await p.until(f"""(() => {{ const f = document.querySelector('[data-petal-hush-host] > #chat-input');
            const m = f && parseFloat(getComputedStyle(f).minHeight); return f && m <= {top} ? {{ m, h: f.getBoundingClientRect().height }} : null; }})()""",
                             10, what='the field at rest')
        assert g['lh'] + g['frame'] - 2 <= rest['m'] <= g['lh'] + g['frame'], f"the empty field's rest: a hair under one row of 39: {rest} · {g}"
        assert rest['h'] >= g['lh'] - 0.5, f'one row of hers at 24 fits: {rest}'
        await p.p.keyboard.press('Backspace')
        return f"glass 24/39 · {g['rows']:.0f} rows ≤ {g['max']:.0f}px · {'scrolls' if g['scrolls'] else 'whole'} · rest {rest['m']:.0f}px"
    finally:
        model_knobs()
        settings(petalVibes=None)


# ── inks: Petal's and hers, a dark one refused ──
async def inks_and_refusal(p):
    if p.device == 'phone':
        raise Skip('the ink law is the same on every device (desktop holds it; the phone taps the same swatches)')
    await fresh(p, petalVibes=None)
    await reply(p, '[[single]] an ink of hers', 1)
    await open_vibes(p)
    await tap(p, '[data-petal-word-ink="say:#ffd1e8"]')
    k = await p.js(SEEN)
    assert k['say']['color'] == 'rgb(255, 209, 232)', f"Petal's ink, one tap: {k['say']['color']}"
    await p.p.fill('[data-petal-word-ink-any=her]', '#3b2a4a')
    note = await p.until("document.querySelector('[data-petal-ink-refused=her]')?.textContent.trim() || null", 5, what='the refusal')
    assert '#3b2a4a' in note and ':1' in note, note
    k = await p.js(SEEN)
    assert k['her']['color'] == WHITE, f'her words kept readable: {k["her"]["color"]}'
    await p.p.fill('[data-petal-word-ink-any=her]', '#e9d5ff')
    await p.until("document.querySelector('[data-petal-ink-refused=her]') ? null : 1", 5, what='the refusal gone')
    k = await p.js(SEEN)
    assert k['her']['color'] == 'rgb(233, 213, 255)', f'a light ink of any colour: {k["her"]["color"]}'
    ui = await account(p, lambda u: (look0(u).get('inks') or {}) == {'say': '#ffd1e8', 'her': '#e9d5ff'}, 'both inks kept')
    try:
        return f"Petal #ffd1e8 · hers #e9d5ff · #3b2a4a refused ({note.split('(')[-1].rstrip(')')})"
    finally:
        settings(petalVibes=None)


# ── a v1 look reads whole ──
async def v1_reads_whole(p):
    if p.device == 'phone':
        raise Skip('reading her saved looks is the same on every device (desktop holds it)')
    v1 = {'v': 1, 'on': 'prod', 'looks': [
        {'id': 'petal', 'name': 'Petal', 'font': 'Josefin Sans', 'normal': 300, 'bold': 700, 'pic': 32,
         'whisper': {'ink': '#ffffff', 'strength': 0.7}, 'voice': None},
        {'id': 'prod', 'name': 'production days', 'font': 'Inter', 'normal': 450, 'bold': 800, 'pic': 36,
         'whisper': {'ink': '#b8a7c9', 'strength': 0.9}, 'voice': None}]}
    try:
        await fresh(p, petalVibes=v1)
        await reply(p, '[[single]] an old look of hers', 1)
        got = await p.until("""(() => { const q = document.querySelector('[data-petal-say] .markdown-prose p');
            const i = document.querySelector('[data-petal-say] .assistant-message-profile-image');
            const f = document.querySelector('#chat-input p'); if (!q || !i || !f) return null; const c = getComputedStyle(q);
            const face = c.fontFamily.split(',')[0].trim().replace(/^["']|["']$/g, '');
            return face === 'Inter' ? { face, w: c.fontWeight, pic: i.getBoundingClientRect().width, field: getComputedStyle(f).fontSize,
              fieldFace: getComputedStyle(f).fontFamily.split(',')[0].trim().replace(/^["']|["']$/g, '') } : null; })()""",
                            20, what='her v1 look worn')
        assert got == {'face': 'Inter', 'w': '450', 'pic': 36, 'field': '18px', 'fieldFace': 'Inter'}, f'her v1 look, with the defaults: {got}'
        await open_vibes(p)
        await tap(p, '[data-petal-step-up=field]')
        ui = await account(p, lambda u: (u.get('petalVibes') or {}).get('v') == 2 and look0(u).get('sizes', {}).get('pc', {}).get('field', {}).get('size') == 19,
                           'written back as v2')
        prod = look0(ui)
        for k in ('name', 'font', 'normal', 'bold', 'pic', 'whisper', 'voice'):
            assert prod[k] == v1['looks'][1][k], f'{k}: {prod[k]!r} vs {v1["looks"][1][k]!r}'
        assert prod['sizes']['phone'] == {'field': {'font': None, 'size': 20, 'weight': 400}, 'say': {'font': None, 'size': 16, 'weight': None},
                                          'her': {'font': None, 'size': 16, 'weight': 400}}
        assert prod['inks'] == {'say': '#ffffff', 'her': '#ffffff'}
        assert [x['id'] for x in ui['petalVibes']['looks']] == ['petal', 'prod'], 'both looks kept'
        return f"v1 production days worn ({got['face']} {got['w']} · picture {got['pic']} · field {got['field']}) · a tap → v2, nothing lost"
    finally:
        settings(petalVibes=None)


SCENARIOS = [
    ('💅🏻 her sizes on first boot, this device\'s', sizes_on_first_boot),
    ('💅🏻 vibes: this device\'s sizes first, the other one tap away', this_device_first),
    ('💅🏻 her field: its own face and weight', field_own_face),
    ('💅🏻 hush\'s glass with her field at 24', glass_at_24),
    ('💅🏻 inks: Petal\'s and hers, a dark one refused', inks_and_refusal),
    ('💅🏻 a v1 look reads whole, a tap writes v2', v1_reads_whole),
]

rhythm(False)
try:
    run(S, SCENARIOS, fresh_chat=False, storage={'theme': 'petal'})
finally:
    model_knobs()
    settings(petalVibes=None)
sys.exit(S.done())

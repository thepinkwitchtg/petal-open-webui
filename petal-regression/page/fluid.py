"""🧪 page · A-FLUID (dec 31) · her taps answered at once again (lily, dec 31 18:50: "the issue of the thumbs hush not
reponding and the orbits/climax reporting slowly seems to be a regression from our improvement of queuing and instant user
feedback. this needs to be restore for fluidity")

every check below is tap-to-visible in the tap's own frame: the page's answer is in place before the next frame is drawn

  👍🏻 heard, held       with her voice reading and her words in the field, her thumb's tap shows the sign over her field
                        at once ("heard · her whisper waits for the field to empty and her voice to finish"), never a
                        toast · it leaves on its own
  👍🏻 heard, free       nothing holding it: the sign says she writes it now, and leaves when her whisper's first letters land
  ✧ drawn first         with her voice reading and her words in the field, her ✧ is lit and its menu open in the tap's
                        frame, held in the next tap's · one write a tap, the rig keeping what the page shows
  ✧ taken back          a write the rig refuses takes the mark back, with one quiet line (and one only)
  ✧ her diary           the diary's "orbit now" draws its row in the tap's frame; a refused "climax now" takes its row back
  🤫 leaving            only her send is her message leaving: her thumb, her ✧, her 💗 and a scroll never are (hush v0.35),
                        so a reply's whisper is never held back by them
  🤫 one line, no bar   lily, dec 31 20:53: "there are scrollbars showing up on PC in the field sometimes when I type only
                        one line" · a long whisper in the glass, then one line of hers: the box her words scroll in never
                        holds more than they do, up and down or sideways, as she types, nor while the field grows back
                        to the whisper once she erases it (the glass is cut at its host · hush v0.35 caps its width)
"""

import asyncio
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from check import Suite  # noqa: E402
from page import B, THREAD, call, knobs, model_knobs, run  # noqa: E402

S = Suite('page · fluid')
M = '/api/v1/petal/markers'
UP = 'button[aria-label="Good Response"]'
ORBIT = '[data-row-act="orbit"] button'  # the ✧ itself (in her ⋯ until a mark is on the reply, then on the row: ROW-TIDY)
MORE = '.buttons button[data-row-more]'
ORBIT_ITEM = '[data-row-more-item="orbit"]'
SIGN = '.petal-hush-sign'
IDS = "[...document.querySelectorAll('[data-petal-say]')].map((m) => m.id.replace(/^message-/, ''))"

# in her tap's own task, before the button's own handler: the next frame reads the page (is its answer in place?)
PROBE = """([sel, check]) => {
  window.__frame = null;
  const f = new Function('return (' + check + ')');
  const on = (e) => {
    if (!e.target?.closest?.(sel)) return;
    document.removeEventListener('click', on, true);
    const t0 = performance.now();
    requestAnimationFrame(() => { let ok = null; try { ok = f(); } catch (err) { ok = 'threw ' + err; } window.__frame = { ms: performance.now() - t0, ok }; });
  };
  document.addEventListener('click', on, true);
}"""


async def tap(p, sel: str) -> None:
    """her real tap (pointer and touch events as her hand makes them), without waiting for the page to hold still: hush
    types its whisper into her field as she reads, and the chat follows its foot meanwhile"""
    loc = p.p.locator(f'{sel} >> visible=true').first  # the one she sees (a reply's ⋯ may hold a copy, hidden)
    await (loc.tap(force=True) if p.device == 'phone' else loc.click(force=True))


async def in_frame(p, sel: str, check: str, what: str, tap_sel: str | None = None):
    """tap `sel` and read `check` in the next frame: her answer is there, or the check fails"""
    await p.js(PROBE, [sel, check])
    await tap(p, tap_sel or sel)
    got = await p.until('window.__frame', 5, what=f'{what}: the next frame')
    assert got['ok'] and not str(got['ok']).startswith('threw'), f'{what}: not in the tap\'s frame ({got})'
    return got


async def type_in(p, words: str) -> None:
    try:
        await p.p.click('#chat-input', timeout=4000)
    except Exception:  # noqa: BLE001 · a long whisper's glass over her field takes the pointer: her field by focus
        await p.js("document.querySelector('#chat-input')?.focus()")
    await p.p.keyboard.type(words, delay=5)
    await p.until("(document.querySelector('#chat-input')?.textContent ?? '').trim().length > 0", 5, what='her words in the field')


async def empty_field(p) -> None:
    await p.js("document.querySelector('#chat-input')?.focus()")
    await p.p.keyboard.press('Control+A')
    await p.p.keyboard.press('Backspace')
    await p.until("!(document.querySelector('#chat-input')?.textContent ?? '').trim()", 5, what='her field empty')


async def a_reply(p, words: str = '[[long]] tell me of the garden') -> str:
    before = await p.js(IDS)
    await p.send(words)
    rid = await p.until(f"(() => {{ const was = new Set({json.dumps(before)}); return {IDS}.filter((i) => !was.has(i)).pop() ?? null; }})()",
                        60, what='her reply')
    await p.until(f"!!document.querySelector('#message-{rid} {UP}')", 90, what='her reply, whole')
    return rid


async def reading(p, rid: str) -> None:
    await p.until(f"({THREAD}).message_id === '{rid}' && ({THREAD}).state === 'playing'", 60, what='her voice reading it')


async def orbit_from_more(p, rid: str, check: str, what: str):
    """her ✧ the way her hand finds it: the reply's ⋯, then orbit · climax, read in the next frame"""
    await tap(p, f'#message-{rid} {MORE}')
    await p.until("!!document.querySelector('[data-row-more-menu]')", 5, what='the ⋯')
    return await in_frame(p, ORBIT_ITEM, check, what)


def chat_id(p) -> str:
    return p.p.url.rstrip('/').split('/c/')[-1]


def kept_marks(cid: str, kind: str = 'orbit') -> list:
    return call('GET', f'{M}?kind={kind}&chat_id={cid}') or []


# ── 👍🏻 heard ────────────────────────────────────────────────────────────────────────────────────────────────────────
async def heard_held(p):
    knobs(pace={'petal': 6}, rtf={'petal': 0.1})  # her voice reads long enough to tap while it does
    model_knobs(whisper='the rain is soft on the roses tonight')
    await p.new_chat()
    rid = await a_reply(p)
    await reading(p, rid)
    await type_in(p, 'a few words of mine')
    got = await in_frame(p, f'#message-{rid} {UP}', f"document.querySelector('{SIGN}.on')?.textContent ?? null", 'her thumb, heard')
    says = got['ok']
    assert 'waits for the field to empty and her voice to finish' in says, says
    assert not await p.js("[...document.querySelectorAll('[data-sonner-toast]')].some((t) => t.textContent.includes('heard'))"), 'no toast'
    t = await p.js('window.petalHush?.thumbNow?.()')
    assert t and t['typing'] and t['listening'], f'kept for her: {t}'
    await p.until(f"!document.querySelector('{SIGN}.on')", 6, what='the sign leaves on its own')
    return f"in {got['ms']:.0f} ms · {says}"


async def heard_free(p):
    knobs(pace={'petal': 60}, rtf={'petal': 0.05})
    model_knobs(whisper='the rain is soft on the roses tonight')
    await p.new_chat()
    rid = await a_reply(p, '[[single]] hello')
    await p.until(f"({THREAD}).state !== 'playing' && ({THREAD}).state !== 'loading'", 60, what='her voice at rest')
    await asyncio.sleep(1.0)
    got = await in_frame(p, f'#message-{rid} {UP}', f"document.querySelector('{SIGN}.on')?.textContent ?? null", 'her thumb, heard')
    assert got['ok'] == 'heard · she writes it now', got
    await p.until(f"!document.querySelector('{SIGN}.on')", 8, what='the sign leaves (her whisper lands, or its time is up)')
    return f"in {got['ms']:.0f} ms · {got['ok']}"


# ── ✧ drawn first ───────────────────────────────────────────────────────────────────────────────────────────────────
async def orbit_first(p):
    knobs(pace={'petal': 6}, rtf={'petal': 0.1})
    await p.new_chat()
    rid = await a_reply(p)
    await reading(p, rid)
    await type_in(p, 'a few words of mine')
    writes = []
    p.p.on('request', lambda r: writes.append(time.monotonic()) if r.method == 'POST' and r.url.endswith(M) else None)
    btn = f'#message-{rid} {ORBIT}'
    lit = await orbit_from_more(p, rid, f"document.querySelector('{btn}')?.getAttribute('aria-pressed') === 'true' && !!document.querySelector('.pom')",
                                'her ✧, lit and its menu open')
    held = await in_frame(p, '.pom-choice', "document.querySelector('.pom-choice.on')?.textContent.includes('held') &&"
                          f" (document.querySelector('{btn} path')?.getAttribute('fill') ?? '').startsWith('url(')",
                          'held', tap_sel='.pom-choice >> nth=0')
    cid = chat_id(p)
    t0 = time.monotonic()
    while time.monotonic() - t0 < 10:
        kept = [m for m in kept_marks(cid) if m.get('message_id') == rid]
        if kept and kept[0].get('outcome') == 'held':
            break
        await asyncio.sleep(0.3)
    else:
        raise AssertionError(f'the rig keeps what the page shows ({kept})')
    assert len(writes) == 2, f'one write a tap ({len(writes)})'
    return f"✧ in {lit['ms']:.0f} ms · held in {held['ms']:.0f} ms · {len(writes)} writes · the rig keeps it"


async def refused(p):
    await p.new_chat()
    rid = await a_reply(p, '[[single]] hello')

    async def no(route):
        if route.request.method == 'POST':
            await route.fulfill(status=500, content_type='application/json', body=json.dumps({'detail': 'a stand-in refusal'}))
        else:
            await route.continue_()

    await p.p.route(f'**{M}', no)
    btn = f'#message-{rid} {ORBIT}'
    await orbit_from_more(p, rid, f"document.querySelector('{btn}')?.getAttribute('aria-pressed') === 'true'", 'her ✧, lit')
    await p.until(f"document.querySelector('{btn}')?.getAttribute('aria-pressed') === 'false'", 8, what='taken back')
    await p.until("[...document.querySelectorAll('[data-sonner-toast]')].some((t) => t.textContent.includes('✧ orbit · not kept'))", 5,
                  what='one quiet line')
    await asyncio.sleep(0.6)
    lines = await p.js("[...document.querySelectorAll('[data-sonner-toast]')].filter((t) => /not kept|✧ Error|✧ [A-Z]/.test(t.textContent)).length")
    assert lines == 1, f'one line only ({lines})'
    assert not await p.js("!!document.querySelector('.pom')"), 'its menu went with it'
    await p.p.unroute(f'**{M}')
    await asyncio.sleep(0.3)
    await tap(p, f'#message-{rid} {MORE}')
    await p.until("!!document.querySelector('[data-row-more-menu]')", 5, what='the ⋯')
    await tap(p, ORBIT_ITEM)
    await asyncio.sleep(2.0)
    assert await p.js(f"document.querySelector('{btn}')?.getAttribute('aria-pressed')") == 'true', 'kept once the rig is back'
    assert [m for m in kept_marks(chat_id(p)) if m.get('message_id') == rid], 'the rig keeps it'
    return 'lit at once · taken back · one line · kept once the rig is back'


async def diary_quick(p):
    await p.p.goto(B + '/diary', wait_until='domcontentloaded')
    await p.p.wait_for_selector('.pd-compose', timeout=30000)
    await p.until("!document.body.innerText.includes('opening the diary')", 30, what='her diary, read')
    orbits = "document.querySelectorAll('.pd-item[data-type=\"orbit\"]').length"
    climaxes = "document.querySelectorAll('.pd-item[data-type=\"climax\"]').length"
    n0 = await p.js(orbits)
    kept0 = len(call('GET', f'{M}?kind=orbit') or [])
    await p.p.wait_for_timeout(300)
    chip = '.pd-compose .pd-chip'
    got = await in_frame(p, chip, f'{orbits} === {n0 + 1}', 'orbit now, its row', tap_sel=f'{chip} >> text=orbit now')
    t0 = time.monotonic()
    while len(call('GET', f'{M}?kind=orbit') or []) != kept0 + 1:
        assert time.monotonic() - t0 < 10, 'the rig keeps it'
        await asyncio.sleep(0.3)
    await asyncio.sleep(1.0)  # the diary reads its stream again: the rig's row in place of the drawn one
    assert await p.js(orbits) == n0 + 1, 'one row, the rig’s'

    async def no(route):
        if route.request.method == 'POST':
            await route.fulfill(status=500, content_type='application/json', body=json.dumps({'detail': 'a stand-in refusal'}))
        else:
            await route.continue_()

    await p.p.route(f'**{M}', no)
    c0 = await p.js(climaxes)
    await in_frame(p, chip, f'{climaxes} === {c0 + 1}', 'climax now, its row', tap_sel=f'{chip} >> text=climax now')
    await p.until(f'{climaxes} === {c0}', 8, what='taken back')
    await p.until("[...document.querySelectorAll('[data-sonner-toast]')].some((t) => t.textContent.includes('climax · not kept'))", 5,
                  what='one quiet line')
    await p.p.unroute(f'**{M}')
    return f"orbit now in {got['ms']:.0f} ms · a refused climax taken back"


# ── 🤫 leaving ──────────────────────────────────────────────────────────────────────────────────────────────────────
async def leaving(p):
    await p.new_chat()
    rid = await a_reply(p, '[[single]] hello')
    if not await p.js("typeof window.petalHush?.leaving === 'function'"):
        raise AssertionError('hush v0.35 says when her message is leaving (petalHush.leaving)')
    goes = "window.petalHush.leaving().ms"
    await type_in(p, 'a few words of mine')
    for what, sels in (('her thumb', [f'#message-{rid} {UP}']), ('her ⋯ and her ✧', [f'#message-{rid} {MORE}', ORBIT_ITEM]),
                       ('her 💗', ['[data-petal-heart]'])):
        for sel in sels:
            if sel == ORBIT_ITEM:
                await p.until("!!document.querySelector('[data-row-more-menu]')", 5, what='the ⋯')
            await tap(p, sel)
            await asyncio.sleep(0.15)
            assert await p.js(goes) == 0, f'{what} is not her message leaving'
        if what == 'her 💗':
            await tap(p, sels[0])  # the sheet closes on her heart again
        else:
            await p.p.keyboard.press('Escape')
    await p.p.mouse.wheel(0, -300) if p.device == 'desktop' else await p.js("document.querySelector('#messages-container')?.scrollBy(0, -300)")
    await asyncio.sleep(0.15)
    assert await p.js(goes) == 0, 'a scroll is not her message leaving'
    await p.js("document.querySelector('#chat-input')?.focus()")
    if p.device == 'phone':
        await p.p.keyboard.press('Enter')  # a touch field's Enter writes a new line: the app never sends on it
        await asyncio.sleep(0.15)
        assert await p.js(goes) == 0, 'her phone’s Enter is a new line'
        await tap(p, '#send-message-button')
    else:
        await p.p.keyboard.press('Enter')
    left = await p.until(f'{goes} > 0 || !(document.querySelector("#chat-input")?.textContent ?? "").trim()', 3, what='her send')
    return f"only her send leaves ({'the arrow' if p.device == 'phone' else 'Enter'}) · {left}"


# ── 🤫 one line, no bar ─────────────────────────────────────────────────────────────────────────────────────────────
SPARE = """(() => { const b = document.querySelector('#chat-input-container'); return b ? [b.scrollHeight - b.clientHeight, b.scrollWidth - b.clientWidth] : null; })()"""


async def no_bar(p):
    model_knobs(whisper=' '.join(['the garden hums around you, slow and pink, and every petal leans toward your hands'] * 3))
    await p.new_chat()
    await a_reply(p, '[[single]] hello')
    await p.until("(() => { const g = document.querySelector('.petal-hush-glass'); return !!g && getComputedStyle(g).visibility === 'visible' &&"
                  " (g.textContent || '').length > 120; })()", 40, what='a long whisper in the glass')
    tall = await p.js("document.querySelector('.petal-hush-glass').getBoundingClientRect().height")
    worst = [0, 0]
    await type_in(p, 'just one little line')
    for _ in range(12):  # as she types and once the field has eased to her line
        worst = [max(a, b) for a, b in zip(worst, await p.js(SPARE))]
        await asyncio.sleep(0.05)
    await asyncio.sleep(0.5)
    worst = [max(a, b) for a, b in zip(worst, await p.js(SPARE))]
    assert worst[0] <= 1 and worst[1] <= 1, f'one line of hers, and the box holds {worst[0]} px more down, {worst[1]} px across'
    await empty_field(p)
    back = [0, 0]
    for _ in range(12):  # while the field grows back to the whisper's rows
        back = [max(a, b) for a, b in zip(back, await p.js(SPARE))]
        await asyncio.sleep(0.03)
    assert back[0] <= 1 and back[1] <= 1, f'growing back, the box held {back[0]} px more down, {back[1]} px across'
    return f'a {tall:.0f} px whisper · one line: {worst[0]} px spare down, {worst[1]} across · growing back: {back[0]} · {back[1]}'


HELD = [
    ('👍🏻 her thumb is heard, her voice reading, her words in the field', heard_held),
    ('✧ drawn first, her voice reading, her words in the field', orbit_first),
]
FREE = [
    ('👍🏻 her thumb is heard, nothing holding it', heard_free),
    ('✧ a refused mark goes back, with one quiet line', refused),
    ('✧ her diary’s quick marks', diary_quick),
    ('🤫 only her send is her message leaving', leaving),
    ('🤫 one line of hers, no scrollbar', no_bar),
]

knobs()
try:
    run(S, HELD, fresh_chat=False, storage={'theme': 'petal'})
    run(S, FREE, fresh_chat=False, storage={'theme': 'petal', 'petal-autoplay': 'off'})
finally:
    knobs()
    model_knobs()
sys.exit(S.done())

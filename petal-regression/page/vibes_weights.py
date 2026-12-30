"""🧪 page · a weight for each voice (A-VIBES-d · lily dec 25: her bubbles were drawn at a fixed 400 while Petal wore the
look's 300, so her words read thicker than Petal's at every size, and nothing could tune it), desktop and phone, under
her 🌸 skin

  read whole        a look saved before weights existed: Petal at the look's 300, her bubbles at their old 400, as
                    today · 💗 vibes shows Petal's weight as the look's (its chip pressed) and hers at 400 · opening
                    vibes writes nothing · her first tap writes the look back whole (Petal null · hers 400)
  each part         this device's Petal and me each step their own weight (the same big steppers as her field's), the
                    page follows at once (Petal's whole message, her name line too · her bubbles), each sample line
                    drawn at its weight · bold stays the look's bold in both · the other device's weights kept apart,
                    never worn here · nothing in vibes or the chat moves or redraws while she's idle
  the look's        a part whose chip is pressed follows the look's normal: one step of the look's normal moves it,
                    never a part with its own number · the chip brings a part back to the look's
  clamped           Petal's weight stops at Josefin's 100–700 (both steppers say so) · in Inter it climbs to 900 ·
                    back in the look's face it is 700 again
"""

import asyncio
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from check import Skip, Suite  # noqa: E402
from looks import kept  # noqa: E402
from page import call, model_knobs, rhythm, run, settings  # noqa: E402

S = Suite('page · a weight for each voice (vibes-d)')
HEART = '[data-petal-heart]'
REPLIES = "document.querySelectorAll('[data-petal-say]').length"
DONE = "(n => [...document.querySelectorAll('button[aria-label=\"Good Response\"]')].length >= n)"
DEV = {'desktop': 'pc', 'phone': 'phone'}
SIZE = {'desktop': {'say': 15, 'her': 15, 'field': 18}, 'phone': {'say': 16, 'her': 16, 'field': 20}}

WEIGHTS = r"""(() => {
  const w = (e) => (e ? getComputedStyle(e).fontWeight : null);
  const q = (s) => document.querySelector(s);
  const rows = [...document.querySelectorAll('[data-petal-say]')];
  const last = rows[rows.length - 1];
  const hers = [...document.querySelectorAll('.chat-user .markdown-prose')];
  const her = hers[hers.length - 1];
  return {
    say: w(last && last.querySelector('.markdown-prose p')),
    name: w(last && last.querySelector('[data-petal-name-line] > h3')),
    sayBold: w(last && last.querySelector('.markdown-prose strong')),
    her: w(her && her.querySelector('p')),
    herBold: w(her && her.querySelector('strong')),
    field: w(q('#chat-input p')),
    saySample: w(q('[data-petal-size-sample=say]')),
    herSample: w(q('[data-petal-size-sample=her]')),
    sayFollows: (b => (b ? b.getAttribute('aria-pressed') : null))(q('[data-petal-weight-follow=say]')),
    herFollows: (b => (b ? b.getAttribute('aria-pressed') : null))(q('[data-petal-weight-follow=her]')),
  };
})()"""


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


async def disabled(p, sel: str) -> bool:
    return bool(await p.js(f"!!document.querySelector({json.dumps(sel)})?.disabled"))


async def weights(p, want=None, what: str = 'the weights') -> dict:
    """the page's weights now · with `want`, waits (a step lands at once, a face may take a frame to load)"""
    if want is None:
        return await p.js(WEIGHTS)
    t0 = time.monotonic()
    k = None
    while time.monotonic() - t0 < 5:
        k = await p.js(WEIGHTS)
        if want(k):
            return k
        await asyncio.sleep(0.1)
    raise AssertionError(f'{what}: {k}')


async def account(p, want, what: str, timeout: float = 10):
    t0 = time.monotonic()
    got = None
    while time.monotonic() - t0 < timeout:
        got = ((call('GET', '/api/v1/users/user/settings') or {}).get('ui') or {})
        if want(got):
            return got
        await asyncio.sleep(0.25)
    raise AssertionError(f'{what}: her account holds {json.dumps(got.get("petalVibes"))[:500]}')


def look0(ui: dict) -> dict:
    v = ui.get('petalVibes') or {}
    return next((x for x in v.get('looks') or [] if x.get('id') == v.get('on')), {})


async def still(p, sel: str, secs: float = 2.0) -> dict:
    """what changed under `sel` while she's idle: DOM changes, running animations, how far it moved"""
    return await p.p.evaluate("""async ([sel, ms]) => {
        const el = document.querySelector(sel); if (!el) return {gone: true};
        const box = (e) => { const r = e.getBoundingClientRect(); return [r.x, r.y, r.width, r.height].map(Math.round).join(','); };
        const before = box(el); let n = 0;
        const mo = new MutationObserver((rs) => { n += rs.length; });
        mo.observe(el, {subtree: true, childList: true, attributes: true, characterData: true});
        await new Promise((r) => setTimeout(r, ms));
        mo.disconnect();
        return {mutations: n, animations: el.getAnimations({subtree: true}).length, moved: before !== box(el)};
    }""", [sel, int(secs * 1000)])


# ── a look saved before weights existed reads whole, today's look unchanged ──
BEFORE = {'v': 2, 'pair': 1, 'on': 'b', 'looks': [  # the pairing met (vibes_pair.py holds that one)
    {'id': 'b', 'name': 'before', 'font': 'Josefin Sans', 'normal': 300, 'bold': 700, 'pic': 32,
     'whisper': {'ink': '#ffffff', 'strength': 0.7}, 'voice': None,
     'sizes': {'pc': {'field': {'font': None, 'size': 18, 'weight': 400}, 'say': {'font': None, 'size': 15}, 'her': {'font': None, 'size': 15}},
               'phone': {'field': {'font': None, 'size': 20, 'weight': 400}, 'say': {'font': None, 'size': 16}, 'her': {'font': None, 'size': 16}}},
     'inks': {'say': '#ffffff', 'her': '#ffffff'}}]}


async def old_looks_read_whole(p):
    d, z = DEV[p.device], SIZE[p.device]
    od = 'phone' if d == 'pc' else 'pc'
    try:
        await fresh(p, petalVibes=BEFORE)
        await reply(p, '[[rich]] her **held** words', 1)
        k = await weights(p, lambda k: k['say'] == '300', "her saved look worn")
        assert (k['say'], k['name'], k['her']) == ('300', '300', '400'), f"today's look: Petal 300 (her name line too), hers 400: {k}"
        assert (k['sayBold'], k['herBold']) == ('700', '700'), f"bold at the look's bold: {k}"
        await open_vibes(p)
        k = await weights(p)
        assert (await value(p, 'say-weight'), await value(p, 'her-weight')) == ('300', '400'), 'the steppers show what the page draws'
        assert (k['sayFollows'], k['herFollows']) == ('true', 'false'), f"Petal the look's (chip pressed), hers her old 400: {k}"
        assert (k['saySample'], k['herSample']) == ('300', '400'), f'each sample at its weight: {k}'
        await p.p.wait_for_timeout(1200)  # past a save's breath: opening vibes writes nothing
        ui = (call('GET', '/api/v1/users/user/settings') or {}).get('ui') or {}
        assert ui.get('petalVibes') == BEFORE, f"opening vibes wrote nothing: {json.dumps(ui.get('petalVibes'))[:300]}"
        # her first tap (a size) writes the look back whole: weights at their start, nothing else moved
        await tap(p, '[data-petal-step-up=her]')
        ui = await account(p, lambda u: look0(u).get('sizes', {}).get(d, {}).get('her', {}).get('size') == z['her'] + 1, 'written back')
        got = look0(ui)
        for key in ('name', 'font', 'normal', 'bold', 'pic', 'whisper', 'voice', 'inks'):
            assert got[key] == BEFORE['looks'][0][key], f'{key}: {got[key]!r}'
        assert got['sizes'][d] == {'field': {'font': None, 'size': z['field'], 'weight': 400},
                                   'say': {'font': None, 'size': z['say'], 'weight': None},
                                   'her': {'font': None, 'size': z['her'] + 1, 'weight': 400}}, got['sizes'][d]
        assert got['sizes'][od]['say']['weight'] is None and got['sizes'][od]['her']['weight'] == 400, got['sizes'][od]
        k = await weights(p)
        assert (k['say'], k['her']) == ('300', '400'), f'a size step changes no weight: {k}'
        return "saved look: Petal 300 · hers 400 (bold 700) · vibes opened, nothing written · a tap writes it whole (null · 400)"
    finally:
        settings(petalVibes=None)


# ── each part its own weight, this device first, the other kept apart ──
async def each_part_here_and_there(p):
    d = DEV[p.device]
    od = 'phone' if d == 'pc' else 'pc'
    try:
        await fresh(p, petalVibes=kept())
        await reply(p, '[[rich]] her **held** words', 1)
        k = await weights(p, lambda k: k['say'] == '300', 'her look worn')
        assert (k['say'], k['her']) == ('300', '400'), f"her look, each part where it starts: {k}"
        await open_vibes(p)
        assert (await value(p, 'say-weight'), await value(p, 'her-weight')) == ('300', '400')
        # Petal: a step from the look's gives her own 350, at once, her name line too · hers untouched
        await tap(p, '[data-petal-step-up=say-weight]')
        k = await weights(p, lambda k: k['say'] == '350', "Petal's own weight")
        assert await value(p, 'say-weight') == '350' and k['sayFollows'] == 'false', k
        assert (k['name'], k['saySample'], k['her'], k['herSample']) == ('350', '350', '400', '400'), k
        # me: two steps down to 300, Petal's own kept
        await tap(p, '[data-petal-step-down=her-weight]')
        await tap(p, '[data-petal-step-down=her-weight]')
        k = await weights(p, lambda k: k['her'] == '300', 'her own weight')
        assert await value(p, 'her-weight') == '300' and k['herSample'] == '300' and k['say'] == '350', k
        assert (k['sayBold'], k['herBold']) == ('700', '700'), f"bold stays at the look's bold: {k}"
        assert k['field'] == '400', f'her field keeps its own weight: {k}'
        ui = await account(p, lambda u: (look0(u).get('sizes') or {}).get(d, {}).get('her', {}).get('weight') == 300, 'saved')
        sz = look0(ui)['sizes']
        assert (sz[d]['say']['weight'], sz[d]['her']['weight']) == (350, 300), sz[d]
        assert (sz[od]['say']['weight'], sz[od]['her']['weight']) == (None, 400), f"the other device's kept: {sz[od]}"
        # the other device: its own weights shown, a step there saved, never worn here
        await tap(p, '[data-petal-sizes-device]')
        assert await p.js("document.querySelector('[data-petal-size-part=say]').dataset.device") == od
        k = await weights(p)
        assert (await value(p, 'say-weight'), await value(p, 'her-weight')) == ('300', '400'), 'the other device starts as before'
        assert (k['sayFollows'], k['herFollows']) == ('true', 'false'), k
        await tap(p, '[data-petal-step-up=her-weight]')
        assert await value(p, 'her-weight') == '450'
        ui = await account(p, lambda u: (look0(u).get('sizes') or {}).get(od, {}).get('her', {}).get('weight') == 450, 'the other device saved')
        k = await weights(p)
        assert (k['say'], k['her']) == ('350', '300'), f"the other device's weight is never worn here: {k}"
        # nothing moves at rest: the heart's vibes and her bubble hold still (Petal's reply is still being read aloud
        # here, its words lit as her voice reads them: that is her listening, not rest, so it isn't watched)
        await tap(p, '[data-petal-sizes-device]')
        mine = await p.js("'#' + document.querySelector('.chat-user').closest('.user-message').id")
        quiet = (await still(p, '[data-petal-vibes]'), await still(p, mine, 1.5))
        assert all(q == {'mutations': 0, 'animations': 0, 'moved': False} for q in quiet), f'moved or redrew while idle: {quiet}'
        return f"{d}: Petal 300→350 (name too) · me 400→300 · bold 700 · {od} me 450 kept apart · still at rest"
    finally:
        settings(petalVibes=None)


# ── the look's normal moves every part that follows it ──
async def follows_the_look(p):
    try:
        await fresh(p, petalVibes=kept())
        await reply(p, '[[rich]] her **held** words', 1)
        await open_vibes(p)
        # hers back to the look's (300), Petal her own 400
        await tap(p, '[data-petal-weight-follow=her]')
        k = await weights(p, lambda k: k['her'] == '300', "her bubbles at the look's")
        assert k['herFollows'] == 'true' and await value(p, 'her-weight') == '300', k
        await tap(p, '[data-petal-step-up=say-weight]')
        await tap(p, '[data-petal-step-up=say-weight]')
        await weights(p, lambda k: k['say'] == '400', "Petal's own 400")
        # one step of the look's normal: her bubbles follow, Petal keeps her own
        await tap(p, '[data-petal-step-up=normal]')
        assert await value(p, 'normal') == '350'
        k = await weights(p, lambda k: k['her'] == '350', 'the look moved hers')
        assert (k['say'], await value(p, 'her-weight'), await value(p, 'say-weight')) == ('400', '350', '400'), k
        # Petal's chip: back to the look's (350)
        await tap(p, '[data-petal-weight-follow=say]')
        k = await weights(p, lambda k: k['say'] == '350', "Petal back at the look's")
        assert (k['sayFollows'], k['herFollows'], k['name']) == ('true', 'true', '350'), k
        d = DEV[p.device]
        ui = await account(p, lambda u: (look0(u).get('sizes') or {}).get(d, {}).get('say', {}).get('weight', 0) is None
                           and look0(u).get('normal') == 350, 'saved')
        sz = look0(ui)['sizes'][d]
        assert (sz['say']['weight'], sz['her']['weight']) == (None, None), sz
        return "hers to the look's (300) · Petal 400 her own · look 300→350: hers 350, Petal 400 · Petal's chip: 350"
    finally:
        settings(petalVibes=None)


# ── clamped to the part's face range ──
async def clamped(p):
    if p.device == 'phone':
        raise Skip('the range law is the same on every device (desktop holds it; the phone taps the same steppers)')
    try:
        await fresh(p, petalVibes=kept())
        await reply(p, '[[single]] her weights at their edges', 1)
        await open_vibes(p)
        for _ in range(12):
            if await disabled(p, '[data-petal-step-up=say-weight]'):
                break
            await tap(p, '[data-petal-step-up=say-weight]')
        assert await value(p, 'say-weight') == '700' and await disabled(p, '[data-petal-step-up=say-weight]'), "Josefin's top: 700"
        await weights(p, lambda k: k['say'] == '700', 'Petal at 700')
        for _ in range(14):
            if await disabled(p, '[data-petal-step-down=her-weight]'):
                break
            await tap(p, '[data-petal-step-down=her-weight]')
        assert await value(p, 'her-weight') == '100' and await disabled(p, '[data-petal-step-down=her-weight]'), "Josefin's floor: 100"
        await weights(p, lambda k: k['her'] == '100', 'hers at 100')
        # Petal in Inter: up to 900 · back in the look's face: 700 again
        await tap(p, '[data-petal-say-font="Inter"]')
        for _ in range(6):
            if await disabled(p, '[data-petal-step-up=say-weight]'):
                break
            await tap(p, '[data-petal-step-up=say-weight]')
        assert await value(p, 'say-weight') == '900', f"Inter reaches 900: {await value(p, 'say-weight')}"
        await weights(p, lambda k: k['say'] == '900', 'Petal at 900 in Inter')
        await tap(p, '[data-petal-say-font=""]')
        assert await value(p, 'say-weight') == '700', "back in the look's face: its top is 700"
        k = await weights(p, lambda k: k['say'] == '700', 'Petal back at 700')
        assert k['her'] == '100', k
        return "Petal 700 (Josefin's top) · hers 100 (its floor) · Inter 900 · the look's face again: 700"
    finally:
        settings(petalVibes=None)


SCENARIOS = [
    ('💅🏻 a look saved before weights reads whole, today\'s look unchanged', old_looks_read_whole),
    ('💅🏻 Petal and me: a weight each, this device\'s, the other kept apart', each_part_here_and_there),
    ('💅🏻 the look\'s normal moves the parts that follow it', follows_the_look),
    ('💅🏻 each weight inside its face\'s range', clamped),
]

rhythm(False)
try:
    run(S, SCENARIOS, fresh_chat=False, storage={'theme': 'petal'})
finally:
    model_knobs()
    settings(petalVibes=None)
sys.exit(S.done())

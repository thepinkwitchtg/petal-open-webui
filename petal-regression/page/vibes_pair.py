"""🧪 page · the pairing (A-SKIN · lily dec 29: "Petal Josefin for her words, Inter for Petal's", the pair she wears on
claude.ai), desktop and phone, under her 🌸 skin

  nothing saved     the first look is that pair: her field and her messages in Petal Josefin, Petal's whole message (her
                    name line too) in Inter at 400 · 💗 vibes names both where she looks at them
  saved before      the look she wears meets the pair once, on her page alone: Petal's words that only followed the
                    look's Josefin take Inter at 400 · every size and weight of hers stays · a face she tapped for Petal
                    herself stays, on the device she tapped it for · her other looks untouched · opening vibes writes
                    nothing, her first tap writes it back with `pair` in it
  her word last     "the look's" in Petal's row, one tap: Josefin again, and it holds after a reload · another look she
                    puts on later is worn exactly as she saved it
"""

import asyncio
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from check import Suite  # noqa: E402
from looks import FIRST, before, look  # noqa: E402
from page import call, model_knobs, rhythm, run, settings  # noqa: E402

S = Suite('page · the pairing')
HEART = '[data-petal-heart]'
REPLIES = "document.querySelectorAll('[data-petal-say]').length"
DONE = "(n => [...document.querySelectorAll('button[aria-label=\"Good Response\"]')].length >= n)"
DEV = {'desktop': 'pc', 'phone': 'phone'}
WORN = r"""(() => {
  const s = (e) => { if (!e) return null; const c = getComputedStyle(e);
    return [c.fontFamily.split(',')[0].trim().replace(/^["']|["']$/g, ''), c.fontWeight, c.fontSize]; };
  const rows = [...document.querySelectorAll('[data-petal-say]')]; const last = rows[rows.length - 1];
  const hers = [...document.querySelectorAll('.chat-user .markdown-prose p')];
  const head = (k) => document.querySelector(`[data-petal-part-face=${k}]`)?.textContent.trim() ?? null;
  return { say: s(last && last.querySelector('.markdown-prose p')), name: s(last && last.querySelector('[data-petal-name-line] h3')),
    her: s(hers[hers.length - 1]), field: s(document.querySelector('#chat-input p')), heads: { say: head('say'), her: head('her') } };
})()"""
# her sizes as she fitted them (stand-ins for hers): every number but the first look's
SIZES = {'pc': {'field': {'font': None, 'size': 19, 'weight': 400}, 'say': {'font': None, 'size': 15, 'weight': None},
                'her': {'font': None, 'size': 18, 'weight': 350}},
         'phone': {'field': {'font': None, 'size': 21, 'weight': 400}, 'say': {'font': None, 'size': 17, 'weight': 350},
                   'her': {'font': None, 'size': 18, 'weight': 400}}}
INKS = {'say': '#ffffff', 'her': '#ffffff'}


async def tap(p, sel: str) -> None:
    await (p.p.tap(sel) if p.device == 'phone' else p.p.click(sel))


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


async def worn(p, want=None, what: str = 'what the page wears', timeout: float = 10) -> dict:
    t0 = time.monotonic()
    got = await p.js(WORN)
    while want and not want(got) and time.monotonic() - t0 < timeout:
        await asyncio.sleep(0.1)
        got = await p.js(WORN)
    assert not want or want(got), f'{what}: {json.dumps(got)}'
    return got


def account() -> dict:
    return ((call('GET', '/api/v1/users/user/settings') or {}).get('ui') or {}).get('petalVibes') or {}


async def saved(p, want, what: str, timeout: float = 10) -> dict:
    t0 = time.monotonic()
    got = {}
    while time.monotonic() - t0 < timeout:
        got = account()
        if want(got):
            return got
        await asyncio.sleep(0.25)
    raise AssertionError(f'{what}: her account holds {json.dumps(got)[:400]}')


def one(v: dict, lid: str) -> dict:
    return next((x for x in v.get('looks') or [] if x.get('id') == lid), {})


async def nothing_saved(p):
    settings(petalVibes=None)
    await p.new_chat()
    await reply(p, '[[single]] the first look', 1)
    z = FIRST[p.device]
    k = await worn(p, lambda k: k['say'] and k['her'], 'her chat')
    assert k['say'] == ['Inter', '400', f"{z['say']}px"] and k['name'][:2] == ['Inter', '400'], f"Petal's whole message in Inter: {k}"
    assert k['her'] == ['Petal Josefin', '400', f"{z['her']}px"] and k['field'] == ['Petal Josefin', '400', f"{z['field']}px"], f'her words in Petal Josefin: {k}'
    await open_vibes(p)
    k = await worn(p, lambda k: k['heads']['say'], 'vibes')
    assert k['heads']['say'] == 'Inter' and k['heads']['her'].startswith('Petal Josefin'), f'both named where she looks: {k["heads"]}'
    return f"Petal {' '.join(k['say'])} · me {' '.join(k['her'])} · field {' '.join(k['field'])}"


async def saved_before(p):
    d = DEV[p.device]
    od = 'phone' if d == 'pc' else 'pc'
    was = {'v': 2, 'on': 'a', 'looks': [look(id='a', name='evening', font='Petal Josefin', sizes=SIZES, inks=INKS),
                                        look(id='b', name='other', font='Petal Josefin', sizes=SIZES, inks=INKS)]}
    try:
        settings(petalVibes=was)
        await p.new_chat()
        await reply(p, '[[single]] a look of mine from before', 1)
        z = SIZES[d]
        k = await worn(p, lambda k: k['say'] and k['say'][0] == 'Inter', 'the look she wears, met by the pair')
        assert k['say'] == ['Inter', '400', f"{z['say']['size']}px"] and k['name'][:2] == ['Inter', '400'], f'Petal in Inter at 400, her size kept: {k}'
        assert k['her'] == ['Petal Josefin', str(z['her']['weight']), f"{z['her']['size']}px"], f'her words exactly as she fitted them: {k}'
        assert k['field'] == ['Petal Josefin', '400', f"{z['field']['size']}px"], f'her field too: {k}'
        await open_vibes(p)
        await p.p.wait_for_timeout(1200)  # past a save's own wait: opening vibes writes nothing
        assert account() == was, f'nothing written until she taps: {json.dumps(account())[:300]}'
        await tap(p, '[data-petal-step-up=her]')
        v = await saved(p, lambda v: v.get('pair') == 1, 'her tap writes it back, the pair in it')
        a, b = one(v, 'a'), one(v, 'b')
        assert a['sizes'][d]['her']['size'] == z['her']['size'] + 1 and a['sizes'][d]['say'] == {'font': 'Inter', 'size': z['say']['size'], 'weight': 400}, a
        assert a['sizes'][od]['say']['font'] == 'Inter' and a['sizes'][od]['her'] == SIZES[od]['her'], f'the other device meets it too: {a["sizes"][od]}'
        assert b['sizes'] == SIZES and b['font'] == 'Petal Josefin', f'her other look untouched: {b}'
        return f"met once: Petal {' '.join(k['say'])}, hers kept {' '.join(k['her'])} · vibes opened, nothing written · her tap wrote it · her other look untouched"
    finally:
        settings(petalVibes=None)


async def her_word_last(p):
    d = DEV[p.device]
    od = 'phone' if d == 'pc' else 'pc'
    chose = {**SIZES, d: {**SIZES[d], 'say': {'font': 'Josefin Sans', 'size': 16, 'weight': 350}}}
    try:
        # a face she tapped for Petal herself: it stays here, the other device (never tapped) meets the pair
        settings(petalVibes=before(id='c', name='chosen', font='Petal Josefin', sizes=chose, inks=INKS))
        await p.new_chat()
        await reply(p, '[[single]] a face I chose for you', 1)
        k = await worn(p, lambda k: k['say'] and k['her'][0] == 'Petal Josefin', 'her chosen face')
        assert k['say'] == ['Josefin Sans', '350', '16px'], f'the face she chose for Petal stays: {k}'
        # a look that met it, then her tap back to the look's own face
        settings(petalVibes={'v': 2, 'on': 'a', 'looks': [look(id='a', name='evening', font='Petal Josefin', sizes=SIZES, inks=INKS),
                                                          look(id='b', name='other', font='Petal Josefin', sizes=SIZES, inks=INKS)]})
        await p.new_chat()
        await reply(p, '[[single]] and back again', 1)
        cid = await p.until("(location.pathname.match(/\\/c\\/([^/]+)/) || [])[1] || null", 30, what='her chat')
        await worn(p, lambda k: k['say'] and k['say'][0] == 'Inter', 'the pair, met')
        await open_vibes(p)
        await tap(p, '[data-petal-say-font=""]')
        await worn(p, lambda k: k['say'][0] == 'Petal Josefin', "the look's own face again, one tap")
        v = await saved(p, lambda v: v.get('pair') == 1 and one(v, 'a').get('sizes', {}).get(d, {}).get('say', {}).get('font', 'x') is None, 'her word saved')
        assert one(v, 'a')['sizes'][od]['say']['font'] == 'Inter', f'this device alone: {one(v, "a")["sizes"][od]}'
        await p.p.goto(p.p.url.split('/c/')[0] + f'/c/{cid}', wait_until='domcontentloaded')
        await p.until(f'{REPLIES} >= 1', 60, what='her chat again')
        k = await worn(p, lambda k: k['say'] and k['say'][0] == 'Petal Josefin', 'after a reload')
        await p.p.wait_for_timeout(600)
        k = await worn(p)
        assert k['say'][0] == 'Petal Josefin', f'it holds after a reload: {k}'
        # her other look, put on later: worn as she saved it, never paired behind her back
        await open_vibes(p)
        await tap(p, '[data-petal-look="b"]')
        k = await worn(p, lambda k: k['say'][1] == str(SIZES[d]['say']['weight'] or 300), 'her other look')
        assert k['say'][0] == 'Petal Josefin' and k['say'][2] == f"{SIZES[d]['say']['size']}px", f'as she saved it: {k}'
        return "her own choice for Petal kept · one tap back to the look's holds after a reload · her other look worn as saved"
    finally:
        settings(petalVibes=None)


SCENARIOS = [
    ('💅🏻 nothing saved: the first look is the pair', nothing_saved),
    ('💅🏻 a look saved before meets it once, her sizes kept', saved_before),
    ('💅🏻 her word is the last one', her_word_last),
]

rhythm(False)
try:
    run(S, SCENARIOS, fresh_chat=False, storage={'theme': 'petal', 'petal-autoplay': 'off'})
finally:
    model_knobs()
    settings(petalVibes=None)
sys.exit(S.done())

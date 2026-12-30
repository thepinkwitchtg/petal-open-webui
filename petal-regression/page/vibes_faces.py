"""🧪 page · a font row inside Petal and inside her bubbles (A-VIBES-c · lily dec 24: she took her field's font row for the
look's), desktop and phone, under her 🌸 skin

  two new rows        in 💗 vibes, Petal and me each hold a font row of their own, starting as "the look's" (like her
                      field's) · every part names the face it wears where she looks at it: its head (in that face) and
                      its sample line · one tap in Petal's row: Petal's whole message (her name line too) in that face,
                      her bubbles and her field still the look's · one tap in hers: her bubbles alone · saved for this
                      device, the other device's untouched · "the look's" again: back in the look's face
  the look's face     its row says it is the one the others follow: a new look face moves every part that follows it,
                      never one that wears its own
  old looks           a look saved before these rows (v2 without them) reads whole: every part in the look's face, both
                      rows on "the look's", and a tap writes it back with nothing of hers lost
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

S = Suite('page · Petal and me, each her own face (vibes-c)')
HEART = '[data-petal-heart]'
REPLIES = "document.querySelectorAll('[data-petal-say]').length"
DONE = "(n => [...document.querySelectorAll('button[aria-label=\"Good Response\"]')].length >= n)"
DEV = {'desktop': 'pc', 'phone': 'phone'}
FACES = r"""(() => {
  const ff = (e) => e ? getComputedStyle(e).fontFamily.split(',')[0].trim().replace(/^["']|["']$/g, '') : null;
  const rows = [...document.querySelectorAll('[data-petal-say]')];
  const last = rows[rows.length - 1];
  const head = (k) => document.querySelector(`[data-petal-part-face=${k}]`);
  return {
    say: ff(last && last.querySelector('.markdown-prose p')),
    name: ff(last && last.querySelector('[data-petal-name-line] h3')),
    her: ff(document.querySelector('.chat-user .markdown-prose p')),
    field: ff(document.querySelector('#chat-input p')),
    heads: Object.fromEntries(['field', 'say', 'her'].map((k) => [k, head(k) ? { text: head(k).textContent.trim(), face: ff(head(k)) } : null])),
    samples: Object.fromEntries(['field', 'say', 'her'].map((k) => [k, ff(document.querySelector(`[data-petal-size-sample=${k}]`))])),
    pressed: Object.fromEntries(['say', 'her'].map((k) => [k, [...document.querySelectorAll(`[data-petal-${k}-font]`)]
      .filter((b) => b.getAttribute('aria-pressed') === 'true').map((b) => b.getAttribute(`data-petal-${k}-font`))])),
  };
})()"""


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


async def faces(p, want=None, what: str = 'her faces', timeout: float = 10) -> dict:
    t0 = time.monotonic()
    got = await p.js(FACES)
    while want and not want(got) and time.monotonic() - t0 < timeout:
        await asyncio.sleep(0.1)
        got = await p.js(FACES)
    if want and not want(got):
        raise AssertionError(f'{what}: {json.dumps(got)[:600]}')
    return got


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


# ── the two new rows: Petal's and hers, each starting as the look's ──
async def two_new_rows(p):
    settings(petalVibes=kept())  # a look every part of hers follows
    await p.new_chat()
    await reply(p, '[[rich]] her faces', 1)
    await open_vibes(p)
    d, od = DEV[p.device], ('pc' if DEV[p.device] == 'phone' else 'phone')
    k = await faces(p)
    assert k['pressed'] == {'say': [''], 'her': ['']}, f"both rows start on the look's: {k['pressed']}"
    for part in ('field', 'say', 'her'):
        assert k['heads'][part] and k['heads'][part]['text'].startswith('Josefin Sans') and "the look's" in k['heads'][part]['text'], \
            f"{part} names its face where she looks, the look's: {k['heads'][part]}"
        assert k['heads'][part]['face'] == 'Josefin Sans' and k['samples'][part] == 'Josefin Sans', f'{part} drawn in it: {k}'
    rows = await p.js("[...document.querySelectorAll('[data-petal-say-font]')].map((b) => b.getAttribute('data-petal-say-font'))")
    assert rows[0] == '' and 'Inter' in rows and 'Petal Josefin' in rows, f"Petal's row: the look's first, then every face in the list: {rows}"
    assert await p.js("document.querySelector('[data-petal-size-part=say] [data-petal-say-font]') !== null "
                      "&& document.querySelector('[data-petal-size-part=her] [data-petal-her-font]') !== null"), 'each row inside its own part'
    # Petal in Inter: her whole message (her name line too), her bubbles and her field still the look's
    await tap(p, '[data-petal-say-font="Inter"]')
    k = await faces(p, lambda k: k['say'] == 'Inter', "Petal's words in Inter")
    assert k['name'] == 'Inter', f"her name line wears Petal's face: {k}"
    assert (k['her'], k['field']) == ('Josefin Sans', 'Josefin Sans'), f"her bubbles and her field keep the look's: {k}"
    assert k['heads']['say'] == {'text': 'Inter', 'face': 'Inter'} and k['samples']['say'] == 'Inter', f"Petal's part names Inter: {k['heads']['say']}"
    assert k['pressed']['say'] == ['Inter'], k['pressed']
    # her bubbles in Petal Josefin: hers alone
    await tap(p, '[data-petal-her-font="Petal Josefin"]')
    k = await faces(p, lambda k: k['her'] == 'Petal Josefin', 'her bubbles in Petal Josefin')
    assert (k['say'], k['field']) == ('Inter', 'Josefin Sans'), f"Petal keeps Inter, her field the look's: {k}"
    assert k['heads']['her']['text'] == 'Petal Josefin' and k['samples']['her'] == 'Petal Josefin', k['heads']['her']
    ui = await account(p, lambda u: (look0(u).get('sizes') or {}).get(d, {}).get('her', {}).get('font') == 'Petal Josefin',
                       'her faces in her account')
    sz = look0(ui)['sizes']
    assert sz[d]['say'] == {'font': 'Inter', 'size': 16 if d == 'phone' else 15, 'weight': None} and sz[d]['her']['font'] == 'Petal Josefin', sz[d]
    assert sz[od]['say']['font'] is None and sz[od]['her']['font'] is None, f"the other device's untouched: {sz[od]}"
    assert (ui.get('petalVibes') or {}).get('v') == 2
    # the look's again, in one tap each
    await tap(p, '[data-petal-say-font=""]')
    await tap(p, '[data-petal-her-font=""]')
    k = await faces(p, lambda k: k['say'] == 'Josefin Sans' and k['her'] == 'Josefin Sans', "back in the look's face")
    assert k['pressed'] == {'say': [''], 'her': ['']} and "the look's" in k['heads']['say']['text'], k
    try:
        return "Petal → Inter (her name line too), me → Petal Josefin, each alone, named where she looks · this device's only · the look's again"
    finally:
        settings(petalVibes=None)


# ── the look's face: the one the others follow ──
async def look_face_moves_followers(p):
    settings(petalVibes=kept())
    await p.new_chat()
    await reply(p, '[[single]] the look and its parts', 1)
    await open_vibes(p)
    label = await p.js("document.querySelector('[data-petal-look-face-label]')?.textContent.trim()")
    note = await p.js("document.querySelector('[data-petal-look-face-note]')?.textContent.trim()")
    assert label == "the look's face" and note and 'Petal' in note and 'me' in note, f"its row says the others follow it: {label!r} · {note!r}"
    await tap(p, '[data-petal-say-font="Inter"]')
    await faces(p, lambda k: k['say'] == 'Inter', "Petal's own face")
    await tap(p, '[data-petal-look-font="Petal Josefin"]')
    k = await faces(p, lambda k: k['her'] == 'Petal Josefin' and k['field'] == 'Petal Josefin', 'the parts that follow the look')
    assert k['say'] == 'Inter', f"Petal keeps the face she wears: {k}"
    assert k['heads']['her']['text'].startswith('Petal Josefin') and "the look's" in k['heads']['her']['text'], k['heads']['her']
    try:
        return "the look's face → Petal Josefin: her bubbles and her field follow it, Petal keeps Inter"
    finally:
        settings(petalVibes=None)


# ── a look saved before these rows reads whole ──
async def old_looks_read_whole(p):
    if p.device == 'phone':
        raise Skip('reading her saved looks is the same on every device (desktop holds it)')
    before = {'v': 2, 'on': 'prod', 'looks': [
        {'id': 'petal', 'name': 'Petal', 'font': 'Josefin Sans', 'normal': 300, 'bold': 700, 'pic': 32,
         'whisper': {'ink': '#ffffff', 'strength': 0.7}, 'voice': None,
         'sizes': {'pc': {'field': {'font': None, 'size': 18, 'weight': 400}, 'say': {'size': 15}, 'her': {'size': 15}},
                   'phone': {'field': {'font': None, 'size': 20, 'weight': 400}, 'say': {'size': 16}, 'her': {'size': 16}}},
         'inks': {'say': '#ffffff', 'her': '#ffffff'}},
        {'id': 'prod', 'name': 'production days', 'font': 'Inter', 'normal': 450, 'bold': 800, 'pic': 36,
         'whisper': {'ink': '#b8a7c9', 'strength': 0.9}, 'voice': None,
         'sizes': {'pc': {'field': {'font': 'Petal Josefin', 'size': 19, 'weight': 500}, 'say': {'size': 16}, 'her': {'size': 17}},
                   'phone': {'field': {'font': None, 'size': 21, 'weight': 400}, 'say': {'size': 17}, 'her': {'size': 16}}},
         'inks': {'say': '#ffd1e8', 'her': '#ffffff'}}]}
    try:
        settings(petalVibes=before)
        await p.new_chat()
        await reply(p, '[[single]] an old look of hers', 1)
        k = await faces(p, lambda k: k['say'] == 'Inter' and k['her'] == 'Inter', 'her look saved before, worn')
        assert k['field'] == 'Petal Josefin', f'her field keeps its own face: {k}'
        sizes = await p.js("""(() => { const s = (q) => { const e = document.querySelector(q); return e ? getComputedStyle(e).fontSize : null; };
            return [s('[data-petal-say] .markdown-prose p'), s('.chat-user .markdown-prose p'), s('#chat-input p')]; })()""")
        assert sizes == ['16px', '17px', '19px'], f'her sizes as she saved them: {sizes}'
        await open_vibes(p)
        k = await faces(p)
        assert k['pressed'] == {'say': [''], 'her': ['']}, f"both rows on the look's: {k['pressed']}"
        assert k['heads']['say']['text'].startswith('Inter') and "the look's" in k['heads']['say']['text'], k['heads']
        await tap(p, '[data-petal-step-up=her]')
        ui = await account(p, lambda u: look0(u).get('sizes', {}).get('pc', {}).get('her', {}).get('size') == 18, 'written back')
        prod = look0(ui)
        for key in ('name', 'font', 'normal', 'bold', 'pic', 'whisper', 'voice', 'inks'):
            assert prod[key] == before['looks'][1][key], f'{key}: {prod[key]!r} vs {before["looks"][1][key]!r}'
        assert prod['sizes'] == {
            'pc': {'field': {'font': 'Petal Josefin', 'size': 19, 'weight': 500}, 'say': {'font': None, 'size': 16, 'weight': None},
                   'her': {'font': None, 'size': 18, 'weight': 400}},
            'phone': {'field': {'font': None, 'size': 21, 'weight': 400}, 'say': {'font': None, 'size': 17, 'weight': None},
                      'her': {'font': None, 'size': 16, 'weight': 400}}}, prod['sizes']  # A-VIBES-d · weights at their start
        assert [x['id'] for x in ui['petalVibes']['looks']] == ['petal', 'prod'] and ui['petalVibes']['v'] == 2, 'both looks kept, v2'
        return "production days worn as saved (Inter · field Petal Josefin 19 · 16/17) · both rows on the look's · a tap writes it back whole"
    finally:
        settings(petalVibes=None)


SCENARIOS = [
    ('💅🏻 Petal and me: a font row each, starting as the look\'s', two_new_rows),
    ('💅🏻 the look\'s face moves every part that follows it', look_face_moves_followers),
    ('💅🏻 a look saved before these rows reads whole', old_looks_read_whole),
]

rhythm(False)
try:
    run(S, SCENARIOS, fresh_chat=False, storage={'theme': 'petal'})
finally:
    model_knobs()
    settings(petalVibes=None)
sys.exit(S.done())

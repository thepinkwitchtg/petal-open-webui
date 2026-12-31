"""🧪 page · A-DIARY · a strain added to her own table, as she taps it (desktop and phone, in her skin)

  the status panel   "＋ strain" beside her strains: a small sheet (its name, potency ×, lasts ×, a note), what her dose would
                     read as with it said as she types, kept in one tap · it's the one picked, at once, what she had typed
                     in the form still there, and the trip she sets wears it · ✎ opens the picked one in the same sheet
  her file           only that strain's own letters move, a copy kept first, no restart anywhere
  said, never bent   a name already there opens that one instead · one she changed by hand meanwhile is said with how it
                     reads now, and a second tap writes hers · a number that can't be one says why · Escape folds the
                     sheet first · undo puts her file back, letter for letter, and the pick returns to her usual
  her diary          "strains": every substance of her table, its strains, a first one for a substance with none · her
                     file saved by hand is read again when she comes back to the page · one that doesn't parse says where
  light              nothing in it moves, no blur, no blend · a thumb's size on the phone · never wider than its panel"""

import asyncio
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from api import Api  # noqa: E402
from check import Suite  # noqa: E402
from page import B, call, rhythm, run  # noqa: E402

S = Suite('page · her strains')
A = Api()
M = '/api/v1/petal/markers'
call('GET', f'{M}/now')  # (her garden is planted on the first look)
TABLE = A.app() / 'trip-markers' / 'substances.json'
STOOD = TABLE.read_bytes()
HAND = '''{
  "mushrooms": {
    "label": "mushies", "emoji": "🍄", "dose_unit": "g",
    "curve": [ { "dose": 3.5, "duration_h": 6 }, { "dose": 5, "duration_h": 8 } ],
    "tiers": [ { "from": 3.5, "label": "the first gate" }, { "from": 5, "label": "the deep garden" } ],
    "mine":  "a line only she reads",
    "strain_default": "b+",
    "strains": {
      "b+":  { "label": "b+", "potency": 1.0 },
      "pe":  { "label": "penis envy", "potency": null, "duration_x": null, "note": "stronger · lasts longer" }
    }
  },
  "lsd": { "label": "lsd", "emoji": "🌈", "dose_unit": "µg", "curve": [ { "dose": 50, "duration_h": 12 } ],
           "tiers": [ { "from": 50, "label": "low" } ] }
}
'''
SHEET = '[data-petal-strain-sheet]'
ADD = '[data-petal-strain-add]'


async def tap(p, sel: str) -> None:
    await (p.p.locator(sel).first.tap() if p.device == 'phone' else p.p.locator(sel).first.click())


async def write(p, label: str, text: str) -> None:
    """a field of the sheet, as she fills it: what stood there goes, her words come"""
    f = p.p.locator(f'{SHEET} input[aria-label="{label}"], {SHEET} input[aria-labelledby="{label}"]').first
    await f.click()
    await f.press('Control+A')
    await f.press('Backspace')
    if text:
        await f.type(text, delay=5)


def held(sub: str = 'mushrooms') -> dict:
    return json.loads(TABLE.read_text(encoding='utf-8'))[sub].get('strains') or {}


def fresh(fn):
    """a scenario that leaves her table as she wrote it, and nothing she's on (the next page opens on that)"""
    async def go(p):
        try:
            return await fn(p)
        finally:
            fresh_table()
    return go


def fresh_table() -> None:
    """her table as she wrote it, nothing she's on, no window open (an orbit another suite kept opens one)"""
    TABLE.write_text(HAND, encoding='utf-8')
    now = call('GET', f'{M}/now')
    for s in [now['status'], *now['also']]:
        if s:
            call('POST', M, {'kind': 'void', 'ref': s['id'], 'reason': 'never happened', 'via': 'owui'})
    for w in call('GET', f'{M}/now').get('integrations') or []:
        call('POST', M, {'kind': 'integration.end', 'ref': w['id'], 'via': 'owui'})


async def opened(p) -> None:
    """the trip chip, pinned on her bar: one tap, her form, mushies chosen, 3.5 g typed"""
    await p.p.wait_for_selector('.pmk-chip', timeout=20000)
    await tap(p, '.pmk-chip')
    await p.p.wait_for_selector('.pmk-form .pmk-sub', timeout=10000)
    await p.p.locator('.pmk-sub', has_text='mushies').click()
    await p.p.fill('.pmk-form .pmk-field.mono', '3.5')
    await p.until(f"!!document.querySelector('.pmk-form {ADD}')", 10, what='"＋ strain" beside her strains')


PICKED = "[...document.querySelectorAll('.pmk-strain.on')].map((b) => b.textContent.trim()).join('|')"
KEPT = "document.querySelector('[data-petal-strain-kept]')?.textContent.replace(/\\s+/g, ' ').trim()"
STILL = r"""(sel) => { const root = document.querySelector(sel); const all = [root, ...root.querySelectorAll('*')];
  const bad = all.filter((e) => { const c = getComputedStyle(e); return c.animationName !== 'none' || c.filter !== 'none' || (c.backdropFilter ?? 'none') !== 'none' || c.mixBlendMode !== 'normal'; });
  return { moving: root.getAnimations({ subtree: true }).length, heavy: bad.map((e) => e.className), wide: root.scrollWidth - root.clientWidth,
    small: [...root.querySelectorAll('button:not(.pst-link), input')].map((e) => Math.round(e.getBoundingClientRect().height)).filter((h) => h < 36).length }; }"""


async def add_and_pick(p):
    await opened(p)
    row = await p.js("[...document.querySelectorAll('.pmk-strain')].map((b) => b.textContent.trim())")
    assert row == ['b+', 'penis envy', '＋ strain'], f'her strains, and one more: {row}'
    pen = await p.js("""(() => { const b = document.querySelectorAll('[data-petal-strain-edit]'), r = b[0]?.getBoundingClientRect(), n = document.querySelector('.pmk-strain.on')?.getBoundingClientRect();
      const tall = [...document.querySelectorAll('.pmk-pair')].map((e) => Math.round(e.getBoundingClientRect().height * 2) / 2);
      return [b.length, b[0]?.getAttribute('aria-label'), Math.round(r.left - n.right), Math.round(r.top - n.top), Math.max(...tall) - Math.min(...tall), Math.round(r.width)]; })()""")
    assert pen[:5] == [1, 'edit b+', 0, 0, 0] and (p.device == 'desktop' or pen[5] >= 34), f'the picked one wears its ✎, one pill as tall as the others: {pen}'
    await tap(p, f'.pmk-form {ADD}')
    await p.p.wait_for_selector(SHEET, timeout=5000)
    assert await p.js("document.querySelector('.pst-head').textContent.replace(/\\s+/g, ' ').trim()") == '🍄 mushies · a new strain'
    await write(p, 'its name', 'Moonpetal')
    first = await p.until("document.querySelector('[data-petal-strain-reads]')?.textContent", 10, what='what it changes')
    assert first == 'not tuned yet, so it changes nothing', first
    for _ in range(4):
        await tap(p, f'{SHEET} [aria-label="a little more potent"]')
    await write(p, 'pst-lasts', '1,1')
    await write(p, 'a note', 'slow to rise')
    await p.until("document.querySelector('[data-petal-strain-reads]')?.textContent === '3.5 g reads as 4.9 g · the first gate · ~8.7h'", 10,
                  what='her dose, said with it')
    assert await p.js("document.querySelector('.pst-where').textContent.replace(/\\s+/g, ' ').trim()") == \
        'into your substances.json as “moonpetal” · a copy of it is kept first'
    still = await p.js(STILL, SHEET)
    assert not still['moving'] and not still['heavy'] and still['wide'] <= 0, still
    assert p.device == 'desktop' or not still['small'], f'a thumb’s size on the phone: {still}'
    assert TABLE.read_text(encoding='utf-8') == HAND, 'nothing written before she keeps it'
    await p.snap(f'strain-sheet-{p.device}')
    await tap(p, '[data-petal-strain-keep]')
    await p.until(f"!document.querySelector('{SHEET}') && ({PICKED}) === 'Moonpetal'", 10, what='the new strain, picked at once')
    assert held() == {**json.loads(HAND)['mushrooms']['strains'], 'moonpetal': {'label': 'Moonpetal', 'potency': 1.4, 'duration_x': 1.1, 'note': 'slow to rise'}}, held()
    assert TABLE.read_text(encoding='utf-8').startswith(HAND[: HAND.index('lasts longer" }') + 15]), 'her other lines as she wrote them'
    assert await p.js(KEPT) == 'Moonpetal is in your table now undo' and not await p.js("document.querySelectorAll('[data-sonner-toast]').length"), 'said in its place, no toast over her panel'
    assert await p.js("document.querySelector('.pmk-form .pmk-field.mono').value") == '3.5', 'what she had typed is still there'
    await p.until("document.querySelector('.pmk-preview')?.textContent.replace(/\\s+/g, ' ').includes('≈ 4.9 g')", 10, what='the form reads it')
    assert 'slow to rise' in await p.js("document.querySelector('.pmk-warn').textContent"), 'its note shows as the others do'
    await p.snap(f'strain-form-{p.device}')

    # from the keys: tab goes from field to field, ↑ steps the number (✎ the picked one, only what she changes moves)
    before = TABLE.read_text(encoding='utf-8')
    await tap(p, '[data-petal-strain-edit]')
    await p.p.wait_for_selector(f'{SHEET}[data-petal-strain-sheet="moonpetal"]', timeout=5000)
    await p.p.locator('[aria-labelledby="pst-potency"]').press('ArrowUp')
    await p.until("document.querySelector('[data-petal-strain-reads]')?.textContent.startsWith('3.5 g reads as 5.25 g · the deep garden')", 10, what='the tier it reaches')
    past = await p.js("document.querySelector('[data-petal-strain-past]')?.textContent.trim()")
    assert past == 'trips you logged with it keep their end; their tier is read with the new potency', past
    await tap(p, '[data-petal-strain-keep]')
    await p.until(f"!document.querySelector('{SHEET}') && document.querySelector('.pmk-preview')?.textContent.replace(/\\s+/g, ' ').includes('≈ 5.25 g')", 10, what='read anew at once')
    assert TABLE.read_text(encoding='utf-8') == before.replace('"potency": 1.4', '"potency": 1.5'), 'one number moved'

    await tap(p, '.pmk-form .pmk-go')
    await p.until("!document.querySelector('.pmk-panel')", 10, what='the trip, set')
    st = call('GET', f'{M}/now')['status']
    assert st and st['strain']['key'] == 'moonpetal' and st['dose_eff'] == 5.25 and st['tier']['label'] == 'the deep garden', st
    assert await p.js("document.querySelector('.pmk-chip .pmk-emoji').textContent") == '🍄'
    return 'Moonpetal × 1.4 · lasts × 1.1: picked at once · ✎ to × 1.5, one number moved · her trip wears it'


async def said_in_words(p):
    await opened(p)
    await tap(p, f'.pmk-form {ADD}')
    await write(p, 'its name', 'B+')
    await p.until("document.querySelector('[data-petal-strain-open]')?.parentElement.textContent.replace(/\\s+/g, ' ').trim() === 'b+ is already in your table open it'", 10, what='a name already there')
    assert await p.js("document.querySelector('[data-petal-strain-keep]').disabled"), 'never two of one name'
    await tap(p, '[data-petal-strain-open]')
    await p.until(f"document.querySelector('{SHEET}')?.dataset.petalStrainSheet === 'b+'", 5, what='that one, opened')
    assert not await p.js("document.querySelector('[data-petal-strain-wrong]')"), 'nothing left to say about its name'
    assert await p.js("document.querySelector('[aria-labelledby=\"pst-potency\"]').value") == '1', 'its own numbers'
    await write(p, 'pst-potency', '0')
    wrong = await p.until("document.querySelector('[data-petal-strain-wrong]')?.textContent", 10, what='why it can’t be')
    assert wrong.startswith('potency should be above 0'), wrong
    await tap(p, '[data-petal-strain-keep]')  # (kept anyway: said once, nothing written)
    await p.p.wait_for_timeout(500)
    twice = await p.js(f"document.querySelector('{SHEET}').textContent.split('should be above 0').length - 1")
    assert twice == 1 and TABLE.read_text(encoding='utf-8') == HAND, f'said once: {twice}'
    await write(p, 'pst-potency', '1.125')
    await tap(p, f'{SHEET} [aria-label="a little more potent"]')
    assert await p.js("document.querySelector('[aria-labelledby=\"pst-potency\"]').value") == '1.225', 'a step keeps every digit she typed'
    await p.p.keyboard.press('Escape')
    await p.until(f"!document.querySelector('{SHEET}') && !!document.querySelector('.pmk-form')", 5, what='Escape folds the sheet, her form stays')
    assert await p.js("document.querySelector('.pmk-form .pmk-field.mono').value") == '3.5' and TABLE.read_text(encoding='utf-8') == HAND

    # she saves the file by hand while the sheet is open: said, with how it reads now; again, and hers is written over it
    await p.p.locator('[data-petal-strain="pe"]').click()
    await tap(p, '[data-petal-strain-edit]')
    await p.p.wait_for_selector(f'{SHEET}[data-petal-strain-sheet="pe"]', timeout=5000)
    by_hand = HAND.replace('"penis envy", "potency": null', '"penis envy", "potency": 2')
    TABLE.write_text(by_hand, encoding='utf-8')
    await write(p, 'pst-potency', '1.6')
    await tap(p, '[data-petal-strain-keep]')
    said = await p.until("document.querySelector('[data-petal-strain-said]')?.textContent", 10, what='what stands there now')
    assert said == ('it changed in your file since you opened it: penis envy · potency × 2 · stronger · lasts longer. '
                    'keep it again to write yours over it'), said
    assert TABLE.read_text(encoding='utf-8') == by_hand, 'nothing written over it unasked'
    await tap(p, '[data-petal-strain-keep]')
    await p.until(f"!document.querySelector('{SHEET}')", 10, what='kept')
    assert TABLE.read_text(encoding='utf-8') == by_hand.replace('"potency": 2,', '"potency": 1.6,'), 'only that number'

    # undo · her file as it was, the pick back on her usual
    stood = TABLE.read_text(encoding='utf-8')
    await tap(p, f'.pmk-form {ADD}')
    await write(p, 'its name', 'Golden Teacher')
    await tap(p, '[data-petal-strain-keep]')
    await p.until(f"({PICKED}) === 'Golden Teacher'", 10, what='picked')
    assert await p.js(KEPT) == 'Golden Teacher is in your table now undo', 'said, with its undo'
    await tap(p, '[data-petal-strain-kept] button')
    await p.until(f"({PICKED}) === 'b+' && !document.querySelector('[data-petal-strain-kept]')", 10, what='taken back, her usual picked')
    assert TABLE.read_text(encoding='utf-8') == stood, 'letter for letter'
    # …and once the file moved, an undo takes nothing back
    await p.p.locator('[data-petal-strain="pe"]').click()
    await tap(p, '[data-petal-strain-edit]')
    await write(p, 'pst-lasts', '1.3')
    await tap(p, '[data-petal-strain-keep]')
    await p.until(f"({KEPT}) === 'penis envy is changed in your table undo'", 10, what='changed, said')
    TABLE.write_text(TABLE.read_text(encoding='utf-8') + '\n', encoding='utf-8')
    stood = TABLE.read_text(encoding='utf-8')
    await tap(p, '[data-petal-strain-kept] button')
    await p.until(f"({KEPT}) === 'your table changed since, so nothing was taken back'", 10, what='why not')
    assert TABLE.read_text(encoding='utf-8') == stood, 'as she left it'
    await p.p.keyboard.press('Escape')
    await p.until("!document.querySelector('.pmk-panel')", 5, what='Escape closes the panel')
    return 'a name there opens it · 0 says why · her hand edit said, then hers · undo to the letter'


ROWS = """[...document.querySelectorAll('[data-petal-strains-of]')].map((d) => [d.dataset.petalStrainsOf, d.querySelector('h2').textContent.replace(/\\s+/g, ' ').trim(),
  ...[...d.querySelectorAll('[data-petal-strain]')].map((r) => r.querySelector('.psn-what').textContent.replace(/\\s+/g, ' ').trim())])"""


async def her_diary(p):
    await p.p.goto(B + '/diary', wait_until='domcontentloaded')
    chip = '[data-petal-diary-view="strains"]'
    await p.until(f"document.querySelector('{chip}')?.textContent.replace(/\\s+/g, ' ').trim() === '🍄 strains'", 30, what='her strains, in her diary')
    await tap(p, chip)
    rows = await p.until(f"({ROWS}).length === 2 && {ROWS}", 10, what='her table')
    assert rows == [['mushrooms', '🍄 mushies', 'b+ · your usual potency × 1', 'penis envy not tuned yet · stronger · lasts longer'], ['lsd', '🌈 lsd']], rows
    foot = await p.js("[...document.querySelectorAll('[data-petal-strains] > .psn-dim')].at(-1).textContent.replace(/\\s+/g, ' ').trim()")
    assert foot == 'the rest of your table is yours to tune by hand: Petal-App-Data/trip-markers/substances.json', foot

    # the first strain of a substance with none
    await tap(p, f'[data-petal-strains-of="lsd"] {ADD}')
    await write(p, 'its name', 'white gel')
    await write(p, 'pst-potency', '1.2')
    await p.until("document.querySelector('[data-petal-strain-reads]')?.textContent === '50 µg reads as 60 µg · low · ~12h'", 10, what='her first tier, said with it')
    still = await p.js(STILL, SHEET)
    assert not still['moving'] and not still['heavy'] and still['wide'] <= 0 and (p.device == 'desktop' or not still['small']), still
    await p.snap(f'strain-diary-{p.device}')
    await tap(p, '[data-petal-strain-keep]')
    await p.until(f"({ROWS})[1]?.[2] === 'white gel potency × 1.2' && ({KEPT}) === 'white gel is in your table now undo'", 10, what='in her list at once')
    assert held('lsd') == {'white-gel': {'label': 'white gel', 'potency': 1.2, 'duration_x': None, 'note': None}} and held() == json.loads(HAND)['mushrooms']['strains']

    # one of hers, tuned
    await tap(p, '[data-petal-strain="pe"] .psn-edit')
    await write(p, 'pst-potency', '1,5')
    await tap(p, '[data-petal-strain-keep]')
    await p.until(f"({ROWS})[0]?.[3] === 'penis envy potency × 1.5 · stronger · lasts longer'", 10, what='tuned')

    # her file saved by hand while she was away: read again when she's back · one that doesn't parse says where
    now = TABLE.read_text(encoding='utf-8')
    TABLE.write_text(now.replace('"label": "b+"', '"label": "b plus"'), encoding='utf-8')
    back = "document.dispatchEvent(new Event('visibilitychange'))"
    await p.js(back)
    await p.until(f"({ROWS})[0]?.[2]?.startsWith('b plus')", 10, what='what she saved by hand')
    TABLE.write_text(now.replace('"b+":', '"b+"'), encoding='utf-8')
    await p.js(back)
    await p.until("document.querySelector('.psn-note')?.textContent === 'substances.json does not parse (line 9) — left untouched'", 10, what='where it stops')
    TABLE.write_text(now, encoding='utf-8')
    await p.js(back)
    await p.until(f"!document.querySelector('.psn-note') && ({ROWS})[0]?.[2]?.startsWith('b+')", 10, what='whole again')
    await tap(p, chip)
    await p.until("!document.querySelector('[data-petal-strains]') && !!document.querySelector('.pd-compose')", 5, what='her diary again')
    await asyncio.sleep(0.1)
    return 'mushies and lsd · a first strain for lsd · penis envy tuned · her hand-saved file read again'


SCENARIOS = [
    ('＋ strain in the status panel: said, kept, picked at once, worn', fresh(add_and_pick)),
    ('what can’t be is said, never bent · her hand edit, undo', fresh(said_in_words)),
    ('her diary: every substance, its strains', fresh(her_diary)),
]
rhythm(False)
fresh_table()
try:
    run(S, SCENARIOS, storage={'theme': 'petal', 'petal-autoplay': 'off', 'petal-heart-pins': json.dumps(['trip'])})
finally:
    fresh_table()
    TABLE.write_bytes(STOOD)
sys.exit(S.done())

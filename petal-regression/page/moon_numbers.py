"""🧪 page · A61 · the fusion check's numbers are hers, freeform: Settings → 🌸 Petal → 🌕 takes any whole number for
"1 in N at first" and "calming to 1 in N" (no dropdown), saves it (`petalFusion`), holds it inside its range (1–100,
up to 500, a floor never below the start) and shows what was kept · desktop and phone"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from check import Suite  # noqa: E402
from page import call, run, settings  # noqa: E402

S = Suite('page · moon numbers')
HEART = '[data-petal-heart]'
START, FLOOR = '#petal-fusion-start', '#petal-fusion-floor'


async def tap(p, sel):
    await (p.p.tap(sel) if p.device == 'phone' else p.p.click(sel))


async def open_moons(p):
    await p.new_chat()
    if not await p.p.query_selector('.phh-sheet'):
        await tap(p, HEART)
    await p.p.wait_for_selector('.phh-sheet', state='visible', timeout=5000)
    await tap(p, '.phh-foot')
    await p.p.wait_for_selector(START, timeout=15000)
    await p.p.evaluate(f"document.querySelector('{START}').scrollIntoView({{block: 'center'}})")


async def put(p, sel: str, value: str):
    await p.p.fill(sel, value)
    await p.p.press(sel, 'Tab')  # her change lands when she leaves the field (or presses Enter)


async def saved(p, want: dict):
    """what the rig kept of her numbers, once it matches (her settings, read back)"""
    got = None
    for _ in range(100):
        got = ((call('GET', '/api/v1/users/user/settings') or {}).get('ui') or {}).get('petalFusion')
        if got == want:
            return got
        await p.p.wait_for_timeout(100)
    raise AssertionError(f'saved {got}, want {want}')


async def numbers_are_freeform(p):
    settings(petalFusion={'on': True, 'start': 5, 'floor': 25})
    await open_moons(p)
    for sel in (START, FLOOR):
        tag = await p.js(f"document.querySelector('{sel}')?.tagName")
        kind = await p.js(f"document.querySelector('{sel}')?.type")
        assert (tag, kind) == ('INPUT', 'number'), (sel, tag, kind)
    await put(p, START, '7')
    await put(p, FLOOR, '33')
    await saved(p, {'on': True, 'start': 7, 'floor': 33})
    rate = call('GET', '/api/v1/petal/fusion/rate?on=true&start=7&floor=33') or {}
    assert (rate.get('start'), rate.get('floor')) == (7, 33), rate
    return 'start 7 · floor 33, saved'


async def numbers_hold_their_ranges(p):
    settings(petalFusion={'on': True, 'start': 5, 'floor': 25})
    await open_moons(p)
    await put(p, START, '250')  # past 100: held at 100, and the floor follows it up
    await saved(p, {'on': True, 'start': 100, 'floor': 100})
    assert await p.js(f"document.querySelector('{START}').value") == '100'
    assert await p.js(f"document.querySelector('{FLOOR}').value") == '100'
    await put(p, START, '3')
    await put(p, FLOOR, '9000')  # past 500: held at 500
    await saved(p, {'on': True, 'start': 3, 'floor': 500})
    assert await p.js(f"document.querySelector('{FLOOR}').value") == '500'
    await put(p, FLOOR, '2')  # below the start: the start
    await saved(p, {'on': True, 'start': 3, 'floor': 3})
    await put(p, START, '')  # an empty field keeps what it had
    await saved(p, {'on': True, 'start': 3, 'floor': 3})
    assert await p.js(f"document.querySelector('{START}').value") == '3'
    return '250 → 100 · 9000 → 500 · 2 → 3 · empty keeps 3'


SCENARIOS = [
    ('her moon numbers are freeform and saved', numbers_are_freeform),
    ('her moon numbers hold their ranges and show what was kept', numbers_hold_their_ranges),
]

try:
    run(S, SCENARIOS, fresh_chat=False)
finally:
    settings(petalFusion=None)
sys.exit(S.done())

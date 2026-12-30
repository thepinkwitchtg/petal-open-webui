"""🧪 page · the random pick still fires (A-SKIN · lily dec 30), desktop and phone: her rhythm in Settings → Petal decides
on her send, the two replies come, and her page can say why

  her share       22 % of her sends, by the page's own dice (held still here, one throw at a time): under 22 it asks her to
                  pick between two replies, over it a plain reply · right after a pick, never another
  every so often  every third turn since the last pick
  what holds it   her rhythm off · the console says each decision and keeps the count (`petalPick.tally`), numbers and
                  reasons only, for this page alone
"""

import asyncio
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from check import Suite  # noqa: E402
from page import call, rhythm, run, settings  # noqa: E402

S = Suite('page · the random pick')
# her page's dice, held still: every Math.random answers what this says while it says something
DICE = "(() => { const real = Math.random; window.__dice = null; Math.random = () => (window.__dice === null ? real() : window.__dice); })()"
PAIR = """(() => { const el = document.querySelector('[data-petal-pick]'); if (!el) return null;
  const ids = [...el.querySelectorAll('[data-pick-slot]')].map(s => s.querySelector('[id^=message-]')?.id?.slice(8));
  return ids.length === 2 && ids.every(Boolean) && ids.every((i) => document.querySelector(`[data-pick-this="${i}"]`)) ? ids : null; })()"""
LAST = 'window.petalPick.last'


async def ask(p, roll, n: int) -> dict:
    """her n-th message, sent while the dice say `roll` · → what her page decided, and whether two replies came"""
    before = await p.js("document.querySelectorAll('.chat-user').length")
    was = await p.js(f'({LAST})?.at ?? null')
    await p.p.evaluate('(r) => { window.__dice = r; }', roll)
    try:
        await p.send(f'[[single]] a small thing, number {n}')
        await p.until(f"document.querySelectorAll('.chat-user').length > {before}", 30, what=f'her message {n}')
        last = await p.until(f'(l => l ? l : null)({LAST})', 10, what=f'its decision (after {was})')
    finally:
        await p.js('window.__dice = null')
    if last['pick']:
        pair = await p.until(PAIR, 60, what=f'two replies to message {n}')
        return {'pick': True, 'why': last['why'], 'pair': pair}
    await p.until("(() => { const r = [...document.querySelectorAll('[data-petal-say]')].at(-1); return !!r && !!r.querySelector('button[aria-label=\"Good Response\"]')"
                  " && !document.querySelector('[data-petal-pick]'); })()", 60, what=f'one reply to message {n}')
    return {'pick': False, 'why': last['why']}


async def choose(p, mid: str) -> None:
    sel = f'[data-pick-this="{mid}"]'
    if p.device == 'phone':
        await p.p.evaluate(f"document.querySelector('{sel}').scrollIntoView({{block: 'nearest', inline: 'nearest'}})")
        await asyncio.sleep(0.15)
        await p.p.tap(sel)
    else:
        await p.p.click(sel)
    await p.until("!document.querySelector('[data-petal-pick]')", 15, what='her pick, taken')
    await p.p.wait_for_timeout(300)


async def her_share(p):
    settings(petalPick={'on': True, 'rhythm': 'share', 'share': 22})
    try:
        await p.p.add_init_script(DICE)
        await p.new_chat()
        a = await ask(p, 0.219, 1)
        assert a['pick'] and a['why'] == 'her share (22%)', f'under her share: a pick: {a}'
        await choose(p, a['pair'][0])
        b = await ask(p, 0.0, 2)
        assert not b['pick'] and b['why'] == 'never two picks in a row', f'right after a pick, never another: {b}'
        c = await ask(p, 0.22, 3)
        assert not c['pick'] and c['why'] == 'not this time (22%)', f'over her share: one reply: {c}'
        d = await ask(p, 0.05, 4)
        assert d['pick'] and d['why'] == 'her share (22%)', f'and it comes again: {d}'
        await choose(p, d['pair'][1])
        tally = await p.js('window.petalPick.tally')
        assert tally == {'her share (22%)': 2, 'never two picks in a row': 1, 'not this time (22%)': 1}, f'her console keeps the count: {tally}'
        return f"0.219 → a pick · right after → one · 0.22 → one · 0.05 → a pick · {json.dumps(tally)}"
    finally:
        rhythm(False)


async def every_third(p):
    settings(petalPick={'on': True, 'rhythm': 'every', 'every': 3})
    try:
        await p.new_chat()
        got = []
        for n in range(1, 4):
            got.append(await ask(p, None, n))
        assert [g['pick'] for g in got] == [False, False, True], f'every third turn: {got}'
        assert got[2]['why'] == 'turn 3 since the last pick (every 3)', got[2]
        await choose(p, got[2]['pair'][0])
        # her rhythm off: never, whatever the dice say
        settings(petalPick={'on': False, 'rhythm': 'share', 'share': 100})
        await p.new_chat()
        off = await ask(p, None, 1)
        assert not off['pick'] and off['why'] == 'her rhythm is off', off
        return f"turns 1, 2 one reply · 3 a pick · her rhythm off: '{off['why']}'"
    finally:
        rhythm(False)


SCENARIOS = [
    ('🍒 her share: 22 in 100 of her sends, never two in a row', her_share),
    ('🍒 every third turn · off means off', every_third),
]

rhythm(False)
try:
    run(S, SCENARIOS, fresh_chat=False, storage={'theme': 'petal', 'petal-autoplay': 'off'})
finally:
    rhythm(False)
sys.exit(S.done())

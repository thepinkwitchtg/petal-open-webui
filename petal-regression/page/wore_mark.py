"""🧪 page · what each reply wore (A60): a quiet mark by her name (0 included), who chose it in its hover · an arm's
pick stays blind while it's open (no mark on either side), then the reply she kept shows its value and, in its hover,
its sibling's · the moment chose the arm's strength (the stand-in decision service heard her words), home at 0 is an
arm too · desktop and phone"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
import standins  # noqa: E402
from check import Suite  # noqa: E402
from page import STATE, knobs, rhythm, run, settings  # noqa: E402

S = Suite('page · what replies wore')
PULL = standins.SHELF_STRING
PAIR = """(() => { const el = document.querySelector('[data-petal-pick]'); if (!el) return null;
  const ids = [...el.querySelectorAll('[data-pick-slot]')].map(s => s.querySelector('[id^=message-]')?.id?.slice(8));
  return ids.length === 2 && ids.every(Boolean) ? ids : null; })()"""
WORDS = "document.body.innerText.includes('The garden wakes')"


def decide(**k) -> None:
    p = Path(STATE['decide_knobs'])
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(k))


def asks() -> list:
    p = Path(STATE['decide_log'])
    return [json.loads(x) for x in p.read_text().splitlines() if x.strip()] if p.exists() else []


def mark_of(mid: str) -> str:
    return f"""(() => {{ const m = document.querySelector('#message-{mid} [data-petal-wore]');
      return m ? {{text: m.textContent.trim(), by: m.getAttribute('data-petal-wore'),
                   tip: m.getAttribute('data-petal-wore-tip')}} : null; }})()"""


async def keep(p, mid):
    sel = f'[data-pick-this="{mid}"]'
    if p.device == 'phone':  # one side at a time: her swipe to it, then her tap
        await p.p.evaluate(f"document.querySelector('{sel}').scrollIntoView({{block: 'nearest', inline: 'nearest'}})")
        await p.p.wait_for_timeout(150)
        await p.p.tap(sel)
    else:
        await p.p.click(sel)


async def a_reply_wears_it(p):
    rhythm(False)
    await p.new_chat()
    await p.send('[[single]] hello garden')
    await p.until(WORDS, 60, what='her reply')
    mid = await p.until("[...document.querySelectorAll('[id^=message-]')].map(e => e.id.slice(8))"
                        ".filter(x => /^[0-9a-f-]{36}$/.test(x)).pop() || null", 20, what='the reply')
    got = await p.until(mark_of(mid), 30, what='its mark')
    assert got['text'] == '0' and got['by'] == 'none' and got['tip'] == 'no pull · 0 · none', got
    return got['text']


async def arm_blind_then_both(p, mode: str, want_pulled: str):
    decide(mode=mode, value=0.12)
    # 🤍 A-ECHO · her arms wear a pull only with picks without heartstrings off (on by default: page/echo.py)
    settings(petalPick={'on': True, 'rhythm': 'every', 'every': 1, 'arms': {'pull': PULL, 'every': 1}, 'bare': False})
    await p.new_chat()
    n0 = len([x for x in asks() if x['path'] == '/ask'])
    await p.send(f'[[pick]] two little stories please, {p.device}')
    a, b = await p.until(PAIR, 40, what='the pick')
    await p.until(f"!!document.querySelector('[data-pick-this=\"{a}\"]') && !!document.querySelector('[data-pick-this=\"{b}\"]')",
                  40, what='her 💗 on both sides')
    blind = await p.js("document.querySelectorAll('[data-petal-pick] [data-petal-wore]').length")
    assert blind == 0, f'{blind} marks inside the open pick'
    mine = [x for x in asks() if x['path'] == '/ask'][n0:]
    assert len(mine) == 1 and mine[0]['body']['dial'] == f'pull:string:{PULL}' and mine[0]['body']['purpose'] == 'try', mine
    assert f'two little stories please, {p.device}' in mine[0]['body']['moment']['latest'], mine[0]['body']['moment']
    await keep(p, a)
    got = await p.until(mark_of(a), 30, what='the kept reply\'s mark')
    tip = got['tip'] or ''
    assert 'beside it:' in tip and want_pulled in tip and 'no pull · 0 · none' in tip, tip
    return tip


async def arm_moment(p):
    return await arm_blind_then_both(p, 'value', f'{PULL} · 0.12 · moment')


async def arm_home(p):
    return await arm_blind_then_both(p, 'zero', 'no pull · 0 · moment')


SCENARIOS = [
    ('a reply wears its value, quietly by her name', a_reply_wears_it),
    ('an arm the moment chose: blind while open, both values once she picked', arm_moment),
    ('home at 0 is an arm too: blind, then 0 and 0', arm_home),
]

standins.install_shelf(Path(STATE['app']))
knobs(pace={'petal': 30}, rtf={'petal': 0.2})
try:
    run(S, SCENARIOS, fresh_chat=False)
finally:
    knobs()
    decide()
    rhythm(False)
sys.exit(S.done())

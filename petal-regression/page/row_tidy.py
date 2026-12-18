"""🧪 page · ROW-TIDY (dec 17) · the reply's action row and its ⋯ (desktop and phone, in her skin)

  counted          the newest reply, with a sibling: thumbs, copy, regenerate, read aloud, edit, continue on one line, a ⋯
                   at the end, nothing past its edge (the old row: 15 buttons, 4 past the phone's edge)
  the ⋯            a tap opens it (on the phone a sheet at the bottom, a thumb's reach a row; on the desktop a panel by
                   the ⋯), the rarely used ones in it (what Petal received, replay, fork…), a tap outside closes it, Esc too
  the very button  "what Petal received" opens the eyes, "replay on…" opens the replay: the row's own buttons pressed
  her choice       from 💗 › the reply's row: what Petal received moves to the row (its ⋯ no longer holds it), kept on this
                   device across a reload, back to how it began · the ⋯'s last row opens the heart right there
  in sight         a reply set aside from ⋯ shows its eye on the row while it's aside, and one tap there brings it back
  keys             copy and regenerate moved into ⋯: her copy key still copies the reply, her regenerate key (in her
                   field) still regenerates it
  never wraps      every action on the row by her choice: still one line, nothing past the edge (on the phone what
                   doesn't fit waits in ⋯)"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from check import Skip, Suite  # noqa: E402
from page import knobs, model_knobs, rhythm, run  # noqa: E402

S = Suite('page · row tidy')
ROW = """(() => { const rows = [...document.querySelectorAll('[id^=message-] .buttons')].filter((r) =>
  r.querySelector('button[aria-label="Good Response"]')); return rows[rows.length - 1] || null; })()"""
COUNT = f"""(() => {{ const row = {ROW}; if (!row) return null; const rr = row.getBoundingClientRect();
  const btns = [...row.querySelectorAll('button')].filter((b) => b.getClientRects().length > 0);
  const past = btns.filter((b) => {{ const r = b.getBoundingClientRect(); return r.right > rr.right + 1 || r.left < rr.left - 1; }});
  return {{ buttons: btns.length, past: past.length, labels: btns.map((b) => b.getAttribute('aria-label')),
    overflow: row.scrollWidth > row.clientWidth + 1, lines: new Set(btns.map((b) => Math.round(b.getBoundingClientRect().top))).size,
    more: !!row.querySelector('button[data-row-more]') }}; }})()"""
MENU = """(() => { const m = document.querySelector('[data-row-more-menu]'); if (!m) return null; const r = m.getBoundingClientRect();
  const all = [...m.querySelectorAll('[data-row-more-item]')];
  return { items: all.map((b) => b.dataset.rowMoreItem),
    roles: all.map((b) => b.getAttribute('role') + (b.hasAttribute('aria-checked') ? ':' + b.getAttribute('aria-checked') : '')),
    top: Math.round(r.top), bottom: Math.round(r.bottom), left: Math.round(r.left), width: Math.round(r.width),
    vw: innerWidth, vh: innerHeight }; })()"""
EVERYDAY = {'Edit', 'Copy', 'Read Aloud', 'Good Response', 'Bad Response', 'Regenerate'}
RARE = {'What Petal received', 'Replay on', 'Fork chat', 'Orbit', 'Delete'}


async def placed(p, places: dict) -> None:
    """her choice, as kept on this device before the page opens (each scenario has its own fresh browser)"""
    await p.new_chat()
    await p.js(f"localStorage.setItem('petal-row-places', {json.dumps(json.dumps(places))})")


async def tap(p, sel: str) -> None:
    await (p.p.locator(sel).last.tap() if p.device == 'phone' else p.p.locator(sel).last.click())


async def a_reply(p, siblings: bool = True) -> str:
    model_knobs()
    await p.new_chat()
    await p.send('[[single]] a story for the row')
    await p.until("document.body.innerText.includes('The garden wakes')", 60, what='the reply')
    await p.until(COUNT, 60, what='the reply done')
    if siblings:
        await tap(p, '[id^=message-] .buttons button[aria-label="Regenerate"]')
        await p.p.wait_for_timeout(400)
        item = await p.p.query_selector('[role=menuitem]')
        if item:
            await (item.tap() if p.device == 'phone' else item.click())
        await p.until(f"(() => {{ const c = {COUNT}; return c && c.labels.includes('Next message') ? c : null; }})()", 60,
                      what='a second reply, done')
    await p.p.wait_for_timeout(300)
    return await p.js(f"{ROW}.closest('[id^=message-]').id.slice(8)")


async def open_more(p) -> dict:
    await tap(p, '[id^=message-] .buttons button[data-row-more]')
    return await p.until(MENU, 5, what='the ⋯ menu')


async def counted(p):
    await a_reply(p)
    c = await p.js(COUNT)
    shown = set(c['labels'])
    assert c['more'] and c['lines'] == 1 and not c['overflow'] and not c['past'], f'one line, nothing past its edge: {c}'
    assert EVERYDAY <= shown, f'the everyday ones stay on the row: {sorted(EVERYDAY - shown)}'
    assert not (RARE & shown), f'the rarely used ones wait in ⋯: {sorted(RARE & shown)}'
    return f"{c['buttons']} buttons on one line (⋯ included), nothing past its edge (the old row: 15, 4 past the phone's edge)"


async def the_menu(p):
    await a_reply(p)
    m = await open_more(p)
    for want in ('eyes', 'replay', 'fork', 'aside', 'orbit', 'delete', 'arrange'):
        assert want in m['items'], f'{want} waits in ⋯: {m["items"]}'
    for gone in ('copy', 'thumbs', 'regenerate', 'read', 'edit'):
        assert gone not in m['items'], f'{gone} lives on the row, not in ⋯: {m["items"]}'
    said = {'menuitem', 'menuitemcheckbox:true', 'menuitemcheckbox:false'}
    assert set(m['roles']) <= said, f'each item a menu item, the ones with a state saying it: {m["roles"]}'
    if p.device == 'phone':
        assert m['bottom'] >= m['vh'] - 60 and m['width'] >= m['vw'] - 24, f'a sheet at the bottom, within her thumb: {m}'
    else:
        assert 0 <= m['left'] and m['left'] + m['width'] <= m['vw'] and 0 <= m['top'] and m['bottom'] <= m['vh'], f'by the ⋯: {m}'
    if p.device == 'phone':  # her tap outside: on the veil over the chat
        await p.p.touchscreen.tap(int(m['vw'] / 2), 60)
    else:  # her click on the empty page beside the chat
        await p.p.mouse.click(m['vw'] - 30, int(m['vh'] / 2))
    await p.until("!document.querySelector('[data-row-more-menu]')", 5, what='a tap outside closes it')
    if p.device != 'phone':
        await open_more(p)
        await p.p.keyboard.press('Escape')
        await p.until("!document.querySelector('[data-row-more-menu]')", 5, what='Esc closes it')
    return f"{len(m['items']) - 1} in ⋯ · " + ('a sheet at the bottom' if p.device == 'phone' else 'a panel by the ⋯')


async def the_very_button(p):
    await a_reply(p)
    await open_more(p)
    await tap(p, '[data-row-more-item="eyes"]')
    await p.until("!!document.querySelector('[role=dialog][aria-label=\"what Petal received\"]')", 15, what='the eyes')
    await p.p.keyboard.press('Escape')
    await p.until("!document.querySelector('[role=dialog][aria-label=\"what Petal received\"]')", 10, what='the eyes closed')
    await open_more(p)
    await tap(p, '[data-row-more-item="replay"]')
    await p.until("!!document.querySelector('[data-petal-replay]')", 15, what='the replay')
    await p.p.keyboard.press('Escape')
    await p.until("!document.querySelector('[data-petal-replay]')", 10, what='the replay closed')
    return 'the eyes and the replay, each from ⋯'


async def her_choice(p):
    rid = await a_reply(p, siblings=False)
    await tap(p, 'button[data-petal-heart]')
    await tap(p, '[data-petal-heart-row="row"] button')
    await p.p.wait_for_selector('[data-petal-heart-sheet="row"]', timeout=5000)
    await tap(p, '[data-petal-row-place="eyes"]')
    eyes = f'#message-{rid} [data-row-act="eyes"]'
    await p.until(f"document.querySelector('{eyes}')?.dataset.rowIn === 'row'", 5, what='the eyes on the row')
    kept = await p.js("localStorage.getItem('petal-row-places')")
    assert json.loads(kept) == {'eyes': 'row'}, kept
    await p.p.keyboard.press('Escape')
    await p.p.reload(wait_until='domcontentloaded')
    await p.until(f"(() => {{ const b = document.querySelector('{eyes} button'); return b && b.getClientRects().length > 0; }})()", 30,
                  what='still on the row after a reload (this device)')
    m = await open_more(p)
    assert 'eyes' not in m['items'], m['items']
    await tap(p, '[data-row-more-item="arrange"]')  # ⋯'s last row: the heart, right on the reply's row
    await p.p.wait_for_selector('[data-petal-heart-sheet="row"]', timeout=5000)
    await tap(p, '[data-petal-row-reset]')
    await p.until(f"document.querySelector('{eyes}')?.dataset.rowIn === 'more'", 5, what='back to how it began')
    assert await p.js("localStorage.getItem('petal-row-places')") is None
    return 'eyes to the row from 💗, kept across a reload, back from ⋯ → 💗'


async def in_sight(p):
    rid = await a_reply(p, siblings=False)
    aside = f'#message-{rid} [data-row-act="aside"]'
    assert await p.js(f"document.querySelector('{aside}')?.dataset.rowIn") == 'more'
    await open_more(p)
    await tap(p, '[data-row-more-item="aside"]')
    await p.until(f"document.querySelector('{aside}')?.dataset.rowIn === 'row'", 10, what='aside: its eye in sight')
    await tap(p, f'{aside} button')  # one tap on the row brings it back
    await p.until(f"document.querySelector('{aside}')?.dataset.rowIn === 'more'", 10, what='back: the eye waits in ⋯ again')
    return 'set aside from ⋯ · its eye on the row while aside · brought back from the row'


COPIED = """(() => { window.__copied = []; Object.defineProperty(navigator, 'clipboard', { configurable: true, value: {
  writeText: async (t) => { window.__copied.push(String(t)); }, write: async () => { window.__copied.push('[rich]'); },
  readText: async () => '' } }); })()"""


async def keys(p):
    if p.device == 'phone':
        raise Skip('a desktop key: her phone has no keyboard here')
    await placed(p, {'copy': 'more', 'regenerate': 'more'})
    rid = await a_reply(p, siblings=False)
    for act in ('copy', 'regenerate'):
        w = f'#message-{rid} [data-row-act="{act}"]'
        assert await p.js(f"document.querySelector('{w}')?.dataset.rowIn") == 'more', act
        assert not await p.js(f"[...document.querySelectorAll('{w} button')].some((b) => b.getClientRects().length)"), \
            f'{act} waits in ⋯, out of sight'
    await p.js(COPIED)
    await p.p.click('#chat-input')
    await p.p.keyboard.press('Control+Shift+C')
    got = await p.until("(window.__copied || [])[0] || null", 5, what='her key copied the reply')
    assert 'The garden wakes' in got or got == '[rich]', got[:80]
    await p.p.click('#chat-input')  # her regenerate key works from her field
    await p.p.keyboard.press('Control+r')
    await p.until(f"(() => {{ const c = {COUNT}; return c && c.labels.includes('Next message') ? c : null; }})()", 60,
                  what='her key regenerated the reply (a sibling)')
    return 'copy and regenerate in ⋯ · her copy key copied the reply, her regenerate key regenerated it'


async def never_wraps(p):
    await placed(p, {k: 'row' for k in ('note', 'aside', 'flag', 'orbit', 'eyes', 'replay', 'info', 'fork', 'actions', 'delete')})
    await a_reply(p)
    c = await p.until(f"(() => {{ const c = {COUNT}; return c && !c.overflow ? c : null; }})()", 10, what='the row fitted')
    assert c['lines'] == 1 and not c['past'], f'one line, nothing past its edge: {c}'
    spilled = await p.js(f"[...{ROW}.querySelectorAll('[data-row-act][data-row-in=\"more\"]')].map((w) => w.dataset.rowAct)")
    if p.device == 'phone':
        assert spilled and c['more'], f'what does not fit waits in ⋯: {spilled}'
    return f"{c['buttons']} on one line · waiting in ⋯ for room: {', '.join(spilled) or 'nothing'}"


SCENARIOS = [
    ('counted: the everyday ones on one line, a ⋯ at the end', counted),
    ('the ⋯: the rarely used ones, in thumb reach, closed by a tap outside', the_menu),
    ('the very button: what Petal received and the replay from ⋯', the_very_button),
    ('her choice from 💗: kept on this device, back to how it began', her_choice),
    ('a mark in sight: a reply set aside shows its eye on the row', in_sight),
    ('keys: copy in ⋯ still copies by her key', keys),
    ('never wraps: every action on the row by her choice, still one line', never_wraps),
]

knobs()
rhythm(False)
try:
    run(S, SCENARIOS, fresh_chat=False, storage={'theme': 'petal', 'petal-autoplay': 'off'})
finally:
    model_knobs()
sys.exit(S.done())

"""🧪 page · her long messages fold (A-VIBES-d · lily dec 25: in creative chats she pastes a lot, and a long paste took
the whole screen every time she scrolled past it), desktop and phone, under her 🌸 skin

  a long paste     sent from her field: past 8 lines it shows its first 3 and a fourth dissolving in a gradient (never
                   cut), with one small word, "unfold" · a short one shows whole · Petal's replies never fold, however
                   long · copy gives the whole text
  its word         a word, not a button (A-SKIN, dec 29): no ground, no frame, as wide as its letters, a step quieter
                   than her words · its unseen reach still takes a thumb (44 px on the phone), and never her words'
  unfold · fold    one tap opens it whole, one more folds it again · each message remembers for the session (a page
                   loaded again keeps the open one open, the other still folded) · nothing moves or redraws at rest
  edit, then send  her edit holds the whole text · cancelled, the message stays open · sent, it folds again: the one
                   she sent and the one she edited (A-SKIN, dec 29), and it stays folded when Petal's reply lands
  a jump opens it  from search (?message=) and the diary (#id): the long message is open where she lands
  this chat's ⋯    "fold my long messages here": off shows it whole · on folds it though the heart says off · as the
                   heart says follows the heart again · saved for this chat alone
  the threshold    💗 vibes: off shows every message whole · on again folds · past 10 a 10-line message is whole, past
                   9 it folds
"""

import asyncio
import json
import sys
import time
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from check import Suite  # noqa: E402
from page import B, call, model_knobs, rhythm, run, settings  # noqa: E402

S = Suite('page · her long messages fold')
HEART = '[data-petal-heart]'
CID = "(location.pathname.match(/\\/c\\/([^/]+)/) || [])[1] || null"
COPIED = """(() => { window.__copied = []; Object.defineProperty(navigator, 'clipboard', { configurable: true, value: {
  writeText: async (t) => { window.__copied.push(String(t)); }, write: async () => { window.__copied.push('[rich]'); },
  readText: async () => '' } }); })()"""


def lines(n: int, tag: str) -> str:
    """her lines, each short enough for one row on a phone too (a 40-letter line wraps there: two rows)"""
    return '\n'.join(f'{tag} · line {i + 1} of her paste' for i in range(n))


def plant(tag: str, turns: list[tuple[str, str]]) -> tuple[str, list[str]]:
    """a chat of her turns and Petal's, saved the way the page saves one → (chat id, message ids in order)"""
    ids = [str(uuid.uuid4()) for _ in turns]
    base = int(time.time()) - 600
    hist = {}
    for i, (role, content) in enumerate(turns):
        hist[ids[i]] = {'id': ids[i], 'parentId': ids[i - 1] if i else None, 'childrenIds': [ids[i + 1]] if i + 1 < len(ids) else [],
                        'role': role, 'content': content, 'timestamp': base + 10 * i,
                        **({'models': ['stub']} if role == 'user' else {'model': 'stub', 'done': True})}
    chat = {'title': f'fold · {tag}', 'models': ['stub'], 'history': {'messages': hist, 'currentId': ids[-1]},
            'messages': [hist[m] for m in ids]}
    return call('POST', '/api/v1/chats/new', {'chat': chat})['id'], ids


async def tap(p, sel: str) -> None:
    await (p.p.tap(sel) if p.device == 'phone' else p.p.click(sel))


async def open_chat(p, cid: str, mid: str, query: str = '') -> None:
    await p.p.goto(f'{B}/c/{cid}{query}', wait_until='domcontentloaded')
    await p.until(f"!!document.querySelector('#message-{mid} .chat-user')", 30, what='her message')
    await p.p.wait_for_timeout(300)


async def state(p, mid: str) -> dict:
    """her message as she sees it: folded/open/none, its text box in lines, its small word"""
    return await p.js(f"""(() => {{ const m = document.querySelector('#message-{mid}'); if (!m) return null;
        const bubble = m.querySelector('[data-petal-fold]'); const text = m.querySelector('.chat-user .markdown-prose');
        const b = m.querySelector('[data-petal-fold-toggle]'); const c = text ? getComputedStyle(text) : null;
        const lh = c ? parseFloat(c.lineHeight) : 0; const h = text ? text.getBoundingClientRect().height : 0;
        return {{ fold: bubble ? bubble.dataset.petalFold : null, rows: lh ? Math.round(h / lh * 100) / 100 : 0,
                  mask: c ? (c.maskImage || c.webkitMaskImage || 'none') : null, button: b ? b.textContent.trim() : null,
                  expanded: b ? b.getAttribute('aria-expanded') : null, words: text ? text.textContent : '' }}; }})()""")


async def until_state(p, mid: str, fold, what: str, timeout: float = 8) -> dict:
    t0 = time.monotonic()
    k = None
    while time.monotonic() - t0 < timeout:
        k = await state(p, mid)
        if k and k['fold'] == fold:
            return k
        await asyncio.sleep(0.1)
    raise AssertionError(f'{what}: {k}')


async def toggle(p, mid: str) -> None:
    await tap(p, f'#message-{mid} [data-petal-fold-toggle]')


async def account(want, what: str, timeout: float = 10) -> dict:
    t0 = time.monotonic()
    got = None
    while time.monotonic() - t0 < timeout:
        got = ((call('GET', '/api/v1/users/user/settings') or {}).get('ui') or {})
        if want(got):
            return got
        await asyncio.sleep(0.25)
    raise AssertionError(f'{what}: her account holds {json.dumps(got.get("petalFold"))[:300]}')


async def still(p, sel: str, secs: float = 1.5) -> dict:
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


def folded_ok(k: dict, what: str) -> None:
    assert k['fold'] == 'folded' and abs(k['rows'] - 4) < 0.05, f'{what}: its first 3 lines and a fourth dissolving: {k}'
    assert k['mask'].count('rgba(0, 0, 0') >= 4 and 'gradient' in k['mask'], f'{what}: an eased fade, gone before the edge: {k["mask"]}'
    assert k['button'] == 'unfold' and k['expanded'] == 'false', f'{what}: one small word: {k}'


async def its_word(p, mid: str) -> dict:
    """the small word: its look (nothing of a button), its reach (what a finger may land on, asked of the page itself)"""
    return await p.js(f"""(() => {{ const b = document.querySelector('#message-{mid} [data-petal-fold-toggle]'); if (!b) return null;
        b.scrollIntoView({{block: 'center'}});
        const c = getComputedStyle(b), r = b.getBoundingClientRect(), her = b.closest('[data-petal-fold]');
        const words = getComputedStyle(her.querySelector('.markdown-prose p, .markdown-prose, [data-petal-her-words]'));
        const hit = (x, y) => {{ const e = document.elementFromPoint(x, y); return !!e && (e === b || b.contains(e)); }};
        const cx = r.x + r.width / 2, cy = r.y + r.height / 2; let up = 0, down = 0, left = 0, right = 0;
        while (up < 60 && hit(cx, cy - up - 1)) up++; while (down < 60 && hit(cx, cy + down + 1)) down++;
        while (left < 90 && hit(cx - left - 1, cy)) left++; while (right < 90 && hit(cx + right + 1, cy)) right++;
        return {{ ground: c.backgroundColor + ' ' + c.backgroundImage, border: c.borderTopWidth, shadow: c.boxShadow,
          size: parseFloat(c.fontSize), hers: parseFloat(words.fontSize), wide: r.width, bubble: her.getBoundingClientRect().width,
          reach: [left + right + 1, up + down + 1] }}; }})()""")


# ── a long paste folds, a short one doesn't, Petal's replies never ──
async def a_long_paste_folds(p):
    settings(petalVibes=None, petalFold=None)
    await p.new_chat()
    await p.js(COPIED)
    paste = '[[single]] ' + lines(14, 'paste')
    await tap(p, '#chat-input')
    await p.p.evaluate("""(t) => { const el = document.querySelector('#chat-input'); el.focus();
        const dt = new DataTransfer(); dt.setData('text/plain', t);
        el.dispatchEvent(new ClipboardEvent('paste', {clipboardData: dt, bubbles: true, cancelable: true})); }""", paste)
    await p.until("(document.querySelector('#chat-input')?.textContent ?? '').includes('line 14')", 5, what='her paste in her field')
    await (p.p.tap('#send-message-button') if p.device == 'phone' else p.p.keyboard.press('Enter'))
    cid = await p.until(CID, 30, what='her chat')
    mid = await p.until("(e => e ? e.closest('.user-message').id.slice(8) : null)(document.querySelector('.chat-user'))", 30, what='her message')
    k = await until_state(p, mid, 'folded', 'her long paste, folded')
    folded_ok(k, 'her paste')
    assert 'line 14 of her paste' in k['words'], 'the whole text is in the page, only folded out of sight'
    w = await its_word(p, mid)
    assert w['ground'] == 'rgba(0, 0, 0, 0) none' and w['border'] == '0px' and w['shadow'] == 'none', f'a word, not a button: {w}'
    assert w['wide'] < 60 and w['wide'] < w['bubble'] / 3 and w['size'] <= w['hers'] - 3, f'as wide as its letters, smaller than hers: {w}'
    if p.device == 'phone':
        assert w['reach'][0] >= 44 and w['reach'][1] >= 40, f"a thumb's reach, unseen: {w}"
    await p.until("[...document.querySelectorAll('button[aria-label=\"Good Response\"]')].length >= 1", 90, what="Petal's reply")
    # copy: the whole text
    await p.js(f"document.querySelector('#message-{mid} button[aria-label=\"Copy\"]').click()")
    copied = await p.until('window.__copied && window.__copied.length ? window.__copied[window.__copied.length - 1] : null', 5, what='copied')
    stored = [m for m in (call('GET', f'/api/v1/chats/{cid}')['chat']['history']['messages']).values() if m['id'] == mid][0]['content']
    assert copied == stored and 'line 14' in copied and copied.count('\n') == 13, f'copy gives the whole text: {copied[-80:]!r}'
    # a short message shows whole
    await p.send('[[single]] a short one of hers')
    await p.until("document.querySelectorAll('.chat-user').length >= 2", 30, what='her short message')
    short = await p.js("[...document.querySelectorAll('.chat-user')].at(-1).closest('.user-message').id.slice(8)")
    await p.until("[...document.querySelectorAll('button[aria-label=\"Good Response\"]')].length >= 2", 90, what="Petal's second reply")
    k2 = await state(p, short)
    assert k2['fold'] is None and k2['button'] is None, f'a short message shows whole: {k2}'
    # Petal's replies never fold, however long
    lid, ids = plant('petal-long', [('user', 'hello'), ('assistant', lines(30, 'petal'))])
    await p.p.goto(f'{B}/c/{lid}', wait_until='domcontentloaded')
    await p.until(f"!!document.querySelector('#message-{ids[1]}[data-petal-say] .markdown-prose')", 30, what="Petal's long reply")
    assert await p.js(f"!document.querySelector('#message-{ids[1]} [data-petal-fold], #message-{ids[1]} [data-petal-fold-toggle]')"), \
        "Petal's reply never folds"
    return (f"14-line paste: 3 rows and a fourth dissolving · 'unfold' {w['size']:g} px, {w['wide']:.0f} px wide, reach {w['reach'][0]}×{w['reach'][1]} · "
            f"copy whole ({len(copied)} chars) · short whole · Petal's 30 lines whole")


# ── unfold, fold, remembered for the session ──
async def expand_fold_remembered(p):
    settings(petalVibes=None, petalFold=None)
    cid, ids = plant('session', [('user', lines(12, 'first')), ('assistant', 'the garden wakes'),
                                 ('user', lines(15, 'second')), ('assistant', 'and holds')])
    u1, u2 = ids[0], ids[2]
    await open_chat(p, cid, u1)
    folded_ok(await until_state(p, u1, 'folded', 'the first, folded'), 'the first')
    folded_ok(await until_state(p, u2, 'folded', 'the second, folded'), 'the second')
    await toggle(p, u1)
    k = await until_state(p, u1, 'open', 'the first, open')
    assert k['rows'] > 11 and k['mask'] == 'none' and k['button'] == 'fold' and k['expanded'] == 'true', f'open whole: {k}'
    quiet = await still(p, f'#message-{u1}')
    assert quiet == {'mutations': 0, 'animations': 0, 'moved': False}, f'open, it holds still: {quiet}'
    await toggle(p, u1)
    folded_ok(await until_state(p, u1, 'folded', 'folded again'), 'folded again')
    quiet = await still(p, f'#message-{u1}')
    assert quiet == {'mutations': 0, 'animations': 0, 'moved': False}, f'folded, it holds still: {quiet}'
    await toggle(p, u1)
    await until_state(p, u1, 'open', 'open again')
    # the page loaded again in this tab: the first still open, the second still folded
    await p.p.reload(wait_until='domcontentloaded')
    await p.until(f"!!document.querySelector('#message-{u2} .chat-user')", 30, what='her chat again')
    await p.p.wait_for_timeout(400)
    assert (await state(p, u1))['fold'] == 'open', 'remembered open for the session'
    folded_ok(await state(p, u2), 'the second, still folded')
    return 'both folded · open (12 rows, no fade, still) · fold · open · reloaded: open stays open, the other folded'


# ── edit opens it, sending folds it again ──
async def edit_then_send(p):
    settings(petalVibes=None, petalFold=None)
    cid, ids = plant('edit', [('user', '[[single]] ' + lines(11, 'edit me')), ('assistant', 'the garden wakes'),
                              ('user', '[[single]] ' + lines(10, 'send me')), ('assistant', 'and holds')])
    u1, u2 = ids[0], ids[2]
    await open_chat(p, cid, u1)
    await until_state(p, u1, 'folded', 'the first, folded')
    await p.js(f"document.querySelector('#message-{u1} .edit-user-message-button').click()")
    area = await p.until(f"(t => t ? t.value : null)(document.querySelector('#message-edit-{u1}'))", 10, what='her edit')
    assert area.endswith('edit me · line 11 of her paste') and area.count('\n') == 10, f'her edit holds the whole text: {area[-60:]!r}'
    await tap(p, '#close-edit-message-button')
    k = await until_state(p, u1, 'open', 'cancelled, it stays open')
    assert k['rows'] > 10, k
    # sent: the edited message (a new one beside it) starts folded, and the one she edited folds again too
    await until_state(p, u2, 'folded', 'the second, folded')
    await p.js(f"document.querySelector('#message-{u2} .edit-user-message-button').click()")
    await p.until(f"!!document.querySelector('#message-edit-{u2}')", 10, what='her second edit')
    await p.p.fill(f'#message-edit-{u2}', '[[single]] ' + lines(10, 'sent again') + '\nand one more line of hers')
    await tap(p, '#confirm-edit-message-button')
    new = await p.until(f"""(() => {{ const e = [...document.querySelectorAll('.user-message')].find(m => m.textContent.includes('sent again'));
        return e ? e.id.slice(8) : null; }})()""", 30, what='the edited message, sent')
    assert new != u2, 'sent as a new message beside the old one'
    folded_ok(await until_state(p, new, 'folded', 'the one she sent, folded'), 'the one she sent')
    await p.until("[...document.querySelectorAll('button[aria-label=\"Good Response\"]')].length >= 2", 90, what="Petal's new reply")
    folded_ok(await state(p, new), "still folded when Petal's reply lands")
    assert (await state(p, new))['words'].rstrip().endswith('and one more line of hers'), 'her whole edit is there, folded out of sight'
    # the version she edited, one step back: folded as well (editing had opened it)
    await p.js(f"document.querySelector('#message-{new} button[aria-label=\"Previous message\"]').click()")
    await p.until(f"!!document.querySelector('#message-{u2} .chat-user')", 20, what='the version she edited')
    folded_ok(await until_state(p, u2, 'folded', 'the one she edited, folded again'), 'the one she edited')
    return 'edit holds all 11 lines · cancel → open · sent → folded, still folded after the reply · the edited one folded too'


# ── a jump to it (search, the diary) opens it ──
async def jump_opens(p):
    settings(petalVibes=None, petalFold=None)
    turns = [('user', lines(12, 'found')), ('assistant', lines(10, 'petal'))]
    for i in range(4):
        turns += [('user', f'a turn after {i}'), ('assistant', lines(8, f'more {i}'))]
    turns += [('user', lines(13, 'diary')), ('assistant', 'the end')]
    cid, ids = plant('jump', turns)
    u1, ud = ids[0], ids[-2]
    await open_chat(p, cid, ud, f'?message={u1}')
    k = await until_state(p, u1, 'open', 'search: open where she lands')
    seen = await p.js(f"""(() => {{ const r = document.querySelector('#message-{u1}').getBoundingClientRect();
        return r.bottom > 0 && r.top < innerHeight; }})()""")
    assert seen and k['rows'] > 11, f'in sight, whole: {k}'
    await p.p.goto(f'{B}/c/{cid}#{ud}', wait_until='domcontentloaded')
    await p.until(f"!!document.querySelector('#message-{ud} .chat-user')", 30, what='the diary jump')
    k = await until_state(p, ud, 'open', 'the diary: open where she lands')
    assert k['rows'] > 12, k
    assert (await state(p, u1))['fold'] == 'open', 'the first jump remembered'
    return 'search ?message= → open, in sight · diary #id → open · both remembered'


# ── this chat's ⋯ ──
async def menu_open(p) -> None:
    await tap(p, '#chat-context-menu-button')
    await p.p.wait_for_selector('[data-petal-fold-chat-row]', state='visible', timeout=5000)


async def menu_pick(p, key: str) -> None:
    """the chat's ⋯, then one chip: three chips in the menu itself (a tap on her phone), no submenu"""
    await menu_open(p)
    await tap(p, f'[data-petal-fold-chat={key}]')


async def chat_word(p):
    settings(petalVibes=None, petalFold=None)
    cid, ids = plant('menu', [('user', lines(12, 'here')), ('assistant', 'the garden wakes')])
    u1 = ids[0]
    await open_chat(p, cid, u1)
    await until_state(p, u1, 'folded', 'as the heart says: folded')
    await menu_pick(p, 'off')
    k = await until_state(p, u1, None, 'off here: whole')
    assert k['button'] is None and k['rows'] > 11, k
    ui = await account(lambda u: ((u.get('petalFold') or {}).get('chats') or {}).get(cid) == 'off', 'off for this chat')
    assert ui['petalFold']['on'] is True, 'the heart untouched'
    # the heart off, this chat on: folded here all the same
    settings(petalFold={'on': False, 'lines': 8, 'chats': {cid: 'off'}})
    await open_chat(p, cid, u1)
    await menu_pick(p, 'on')
    folded_ok(await until_state(p, u1, 'folded', 'on here, though the heart says off'), 'on here')
    await account(lambda u: ((u.get('petalFold') or {}).get('chats') or {}).get(cid) == 'on', 'on for this chat')
    await menu_open(p)
    pressed = await p.until("(b => b ? b.getAttribute('aria-checked') : null)(document.querySelector('[data-petal-fold-chat=on]'))", 5, what='its word')
    heart = await p.js("document.querySelector('[data-petal-fold-chat=heart]').getAttribute('aria-label')")
    others = await p.js("[...document.querySelectorAll('[data-petal-fold-chat]')].map(b => b.dataset.petalFoldChat + ':' + b.getAttribute('aria-checked'))")
    assert pressed == 'true' and 'off' in heart, f'its word pressed, the heart says off: {pressed} · {heart!r}'
    assert others == ['on:true', 'off:false', 'heart:false'], others
    await tap(p, '[data-petal-fold-chat=heart]')
    await until_state(p, u1, None, 'as the heart says (off): whole')
    ui = await account(lambda u: cid not in ((u.get('petalFold') or {}).get('chats') or {}), 'given back to the heart')
    return "off here: whole · on here (heart off): folded · as the heart says: whole · saved per chat"


# ── the threshold in 💗 vibes, or off ──
async def threshold(p):
    settings(petalVibes=None, petalFold=None)
    cid, ids = plant('threshold', [('user', lines(10, 'ten')), ('assistant', 'the garden wakes'),
                                   ('user', lines(20, 'twenty')), ('assistant', 'and holds')])
    u10, u20 = ids[0], ids[2]
    await open_chat(p, cid, u10)
    await until_state(p, u10, 'folded', 'ten lines, past 8: folded')
    await tap(p, HEART)
    await p.p.wait_for_selector('.phh-sheet', state='visible', timeout=5000)
    await tap(p, '[data-petal-vibes-open]')
    await p.p.wait_for_selector('[data-petal-fold-off]', state='attached', timeout=5000)
    await p.p.evaluate("document.querySelector('[data-petal-look-step=fold]').scrollIntoView({block: 'center'})")
    val = lambda: p.js("document.querySelector('[data-petal-step-value=fold]').textContent.trim()")  # noqa: E731
    assert await val() == '8' and await p.js("document.querySelector('[data-petal-fold-off]').getAttribute('aria-pressed')") == 'false'
    await tap(p, '[data-petal-fold-off]')
    await until_state(p, u10, None, 'off: whole')
    await until_state(p, u20, None, 'off: twenty lines whole too')
    note = await p.js("document.querySelector('[data-petal-fold-note]').textContent")
    assert 'whole' in note, note
    await tap(p, '[data-petal-fold-off]')
    await until_state(p, u10, 'folded', 'on again: folded')
    await tap(p, '[data-petal-step-up=fold]')
    await tap(p, '[data-petal-step-up=fold]')
    assert await val() == '10'
    await until_state(p, u10, None, 'past 10: ten lines whole')
    await until_state(p, u20, 'folded', 'twenty still folded')
    await tap(p, '[data-petal-step-down=fold]')
    await until_state(p, u10, 'folded', 'past 9: folded again')
    ui = await account(lambda u: (u.get('petalFold') or {}).get('lines') == 9, 'her threshold saved')
    assert ui['petalFold']['on'] is True, ui['petalFold']
    return 'off: both whole · on: folded · 10: ten whole, twenty folded · 9: ten folded · saved {on, 9}'


SCENARIOS = [
    ('🪭 a long paste folds, a short one doesn\'t, Petal never', a_long_paste_folds),
    ('🪭 unfold · fold · remembered for the session', expand_fold_remembered),
    ('🪭 editing opens it, sending folds it again', edit_then_send),
    ('🪭 a jump to it opens it (search, the diary)', jump_opens),
    ('🪭 this chat\'s ⋯: on · off · as the heart says', chat_word),
    ('🪭 the threshold in vibes, or off', threshold),
]

rhythm(False)
try:
    run(S, SCENARIOS, fresh_chat=False, storage={'theme': 'petal'})
finally:
    model_knobs()
    settings(petalVibes=None, petalFold=None)
sys.exit(S.done())

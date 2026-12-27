"""🧪 page · A-MEND-b (dec 24) · A-MEND-c (dec 25) · a mend kept with its reply's data, desktop and phone, in her skin

  ✂️ quiet by default   a reply the auto-✂️ mended shows nothing of it in the chat: no ✂️ by its name line, no diff ·
                        its stamp is the same (petal_mend {of, v: 2, marks}) · still: nothing in the message moves or
                        redraws while she's idle, its name line a whole reply's height
  ✂️ kept in its ⋯      its ⋯ holds "✂️ mended · 3" on top: one tap shows what changed right there (what was there, what
                        is now, a little of her words around each place: the marks put in lit, in mono, never dimmed),
                        still while open, one tap folds it · the chat itself never shows it
  ✂️ her switch         the 💗's "show mends in the chat" (off by default) brings back the quiet ✂️ by its name line at
                        once (one tap there: what changed, under the name line) · kept across a reload, on and off, her
                        other mend switches untouched
  ✂️ no mend, nothing   a whole reply and the original of a mend hold no ✂️ line in their ⋯ and wear no mark, the
                        switch on or off
  ✂️ her own ✂️          the copy her tap makes keeps its mend in its ⋯ too, and no toast says so
  ✂️ the dec 24 shapes  a reply with a ** beside a voice's closing tag, a lone ** mid-line and one before a tag is mended
                        so nothing shows as **** or ** any more, every voice tag kept byte for byte (MEND_V 2)
  ✂️ heard, then mended her voice reads a broken reply as it is written, the auto-✂️ copy comes once she lets go, and
                        the copy is never spoken again"""

import asyncio
import json
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from check import Suite  # noqa: E402
from page import B, call, knobs, rhythm, run, settings  # noqa: E402

S = Suite('page · mend mark')
NEWEST = """(() => { const b = [...document.querySelectorAll('button[aria-label="Good Response"]')];
    const m = b.length && b[b.length - 1].closest('[id^=message-]'); return m ? m.id.slice(8) : null; })()"""
CID = "(location.pathname.match(/\\/c\\/([^/]+)/) || [])[1] || null"
TAGS = re.compile(r'</?voice[^<>\n]*>', re.I)
MENU = '[data-row-more-menu]'
LINE = f'{MENU} [data-row-more-item="mended"]'
HEART = '[data-petal-heart]'
SHOW = '[data-petal-mend-show]'


async def tap(p, sel: str) -> None:
    await (p.p.tap(sel) if p.device == 'phone' else p.p.click(sel))


def messages(cid: str) -> dict:
    return ((call('GET', f'/api/v1/chats/{cid}') or {}).get('chat') or {}).get('history', {}).get('messages', {})


def her_mend() -> dict:
    return (((call('GET', '/api/v1/users/user/settings') or {}).get('ui') or {}).get('petalMend') or {})


async def until(test, what: str, timeout: float = 20, every: float = 0.25):
    t0 = time.monotonic()
    last = None
    while time.monotonic() - t0 < timeout:
        last = test()
        if last:
            return last
        await asyncio.sleep(every)
    raise TimeoutError(f'{what} (last: {str(last)[:300]})')


def mend_pair(cid: str):
    msgs = messages(cid)
    for mid, m in msgs.items():
        of = (m.get('petal_mend') or {}).get('of')
        if of and (msgs.get(of) or {}).get('petal_mend', {}).get('copy') == mid:
            return of, mid
    return None


async def reply_to(p, text: str, words: str, after: str | None = None) -> str:
    await p.send(text)
    await p.until(f"document.body.innerText.includes({json.dumps(words)})", 60, what='the reply')
    newest = NEWEST if after is None else f"(() => {{ const n = {NEWEST}; return n && n !== {json.dumps(after)} ? n : null; }})()"
    return await p.until(newest, 30, what='her thumbs (the reply whole)')


def mark(mid: str) -> str:
    return f'#message-{mid} [data-petal-name-line] [data-petal-mend-mark]'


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


async def mended_chat(p) -> tuple[str, str, str, str]:
    """a whole reply, then a broken one the auto-✂️ mends → (chat id, whole reply, original, copy)"""
    first = await reply_to(p, '[[single]] hello first', 'The garden wakes')
    await reply_to(p, '[[brokenlong]] hold me close', 'the garden sleeps', after=first)
    cid = await p.until(CID, 30, what='the chat id')
    orig, copy = await until(lambda: mend_pair(cid), 'the copy, saved')
    await p.until(f"!!document.querySelector('#message-{copy}')", 15, what='the copy shown')
    return cid, first, orig, copy


async def open_more(p, mid: str) -> None:
    sel = f'#message-{mid} [data-row-more]'
    await p.until(f"!!document.querySelector('{sel}')", 10, what='its ⋯')
    await p.js(f"document.querySelector('{sel}').scrollIntoView({{block: 'center'}})")
    # an older reply's ⋯ shows on a hover only: her tap reaches it as a click on the button itself
    await p.js(f"document.querySelector('{sel}').click()")
    await p.p.wait_for_selector(MENU, state='visible', timeout=5000)


async def close_more(p) -> None:
    if await p.p.query_selector(MENU):
        await p.p.keyboard.press('Escape')
        await p.p.wait_for_selector(MENU, state='detached', timeout=5000)


async def open_heart(p):
    if not await p.p.query_selector('.phh-sheet'):
        await tap(p, HEART)
    await p.p.wait_for_selector('.phh-sheet', state='visible', timeout=5000)


async def close_heart(p):
    if await p.p.query_selector('.phh-sheet'):
        await p.p.keyboard.press('Escape')
        await p.p.wait_for_selector('.phh-sheet', state='detached', timeout=5000)


# ── ✂️ quiet by default ─────────────────────────────────────────────────────────────────────────────────────────────
async def quiet_by_default(p):
    cid, first, orig, copy = await mended_chat(p)
    st = messages(cid)[copy]['petal_mend']
    assert st == {'of': orig, 'v': 2, 'marks': 3}, st  # the stamp L and MR read, the same as before
    assert messages(cid)[orig]['petal_mend'] == {'copy': copy, 'v': 2}
    await asyncio.sleep(0.8)
    shown = await p.js("[document.querySelectorAll('[data-petal-mend-mark]').length, document.querySelectorAll('[data-petal-mend-diff]').length]")
    assert shown == [0, 0], f'nothing of the mend in the chat by default: {shown}'
    quiet = await still(p, f'#message-{copy}')
    assert quiet == {'mutations': 0, 'animations': 0, 'moved': False}, f'it moved or redrew while idle: {quiet}'
    lines = await p.js(f"""[document.querySelector('#message-{first} [data-petal-name-line]').getBoundingClientRect().height,
                           document.querySelector('#message-{copy} [data-petal-name-line]').getBoundingClientRect().height]""")
    assert abs(lines[0] - lines[1]) < 0.5, f'the name lines differ: {lines}'
    return f'no mark · no diff · stamp {st}'


# ── ✂️ kept in its ⋯ ────────────────────────────────────────────────────────────────────────────────────────────────
async def kept_in_more(p):
    cid, first, orig, copy = await mended_chat(p)
    await open_more(p, copy)
    line = await p.js(f"(() => {{ const b = document.querySelector('{LINE}'); return b ? [b.innerText.replace(/\\s+/g, ' ').trim(), "
                      "b.getAttribute('aria-expanded'), b === document.querySelector('" + MENU + " [data-row-more-item]')] : null; })()")
    assert line and line[0].startswith('mended · 3') and line[1] == 'false' and line[2], f'its line on top: {line}'
    assert await p.js(f"!!document.querySelector('{LINE} .prm-ico svg')"), 'its outline picture beside its words (A-NOEMOJI)'
    await tap(p, LINE)
    panel = f'{MENU} [data-petal-mend-diff]'
    await p.until(f"!!document.querySelector('{panel}')", 5, what='what changed, in its ⋯')
    told = await p.js(f"""[...document.querySelectorAll('{panel} [data-petal-mend-change]')].map((c) => ({{
        was: c.querySelector('[data-petal-mend-was]').textContent, now: c.querySelector('[data-petal-mend-now]').textContent,
        lit: [...c.querySelectorAll('[data-petal-mend-piece]')].map((x) => x.dataset.petalMendPiece + ':' + x.textContent) }}))""")
    assert len(told) == 2, told
    assert told[0]['was'] == '**_I hold you through the night' and told[0]['now'] == '**_I hold you through the night_**', told[0]
    assert told[0]['lit'] == ['new:_**'] and told[1]['lit'] == ['new:*'], told
    assert told[1]['was'] == 'and then *the garden sleeps.' and told[1]['now'] == 'and then *the garden sleeps.*', told[1]
    assert await p.js(f"document.querySelector('{LINE}').getAttribute('aria-expanded')") == 'true'
    assert not await p.js(f"!!document.querySelector('#message-{copy} [data-petal-mend-diff]')"), 'the chat itself shows nothing'
    quiet = await still(p, MENU, 1.5)
    assert quiet == {'mutations': 0, 'animations': 0, 'moved': False}, f'open, it moved or redrew: {quiet}'
    inks = await p.js(f"[...document.querySelectorAll('{panel}, {panel} *')].map((e) => getComputedStyle(e).opacity)")
    assert set(inks) == {'1'}, inks
    face = await p.js(f"getComputedStyle(document.querySelector('{panel} [data-petal-mend-was]')).fontFamily")
    assert 'mono' in face.lower() or 'menlo' in face.lower() or 'consolas' in face.lower(), f'her raw marks read in mono: {face}'
    await tap(p, LINE)
    await p.until(f"!document.querySelector('{panel}')", 5, what='folded again')
    assert await p.js(f"document.querySelector('{LINE}').getAttribute('aria-expanded')") == 'false'
    assert await p.js(f"!!document.querySelector('{MENU}')"), 'folding it keeps its ⋯ open'
    await close_more(p)
    return f"✂️ mended · 3 · {len(told)} places · {[t['lit'][0] for t in told]}"


# ── ✂️ her switch ───────────────────────────────────────────────────────────────────────────────────────────────────
async def her_switch(p):
    settings(petalMend=None)
    try:
        cid, first, orig, copy = await mended_chat(p)
        assert not await p.js(f"!!document.querySelector('{mark(copy)}')"), 'quiet to begin with'
        await open_heart(p)
        assert await p.js(f"document.querySelector('{SHOW}').getAttribute('aria-pressed')") == 'false', 'off by default'
        await tap(p, SHOW)
        await p.until(f"document.querySelector('{SHOW}').getAttribute('aria-pressed') === 'true'", 5, what='on')
        sub = await p.js(f"document.querySelector('{SHOW}').innerText")
        await close_heart(p)
        got = await p.until(f"(() => {{ const m = document.querySelector('{mark(copy)}'); return m ? m.dataset.petalMendMark : null; }})()",
                            10, what='the ✂️ back by its name at once')
        assert got == '3', got
        assert not await p.js(f"!!document.querySelector('#message-{first} [data-petal-mend-mark]')"), 'a whole reply wears none'
        saved = await until(lambda: her_mend().get('show') is True and her_mend(), 'kept in her settings')
        assert saved.get('auto', True) is not False and saved.get('off', []) == [], f'her other mend switches untouched: {saved}'
        # one tap on the mark: what changed, under the name line (today's quiet mark, for watching live)
        await tap(p, mark(copy))
        await p.until(f"!!document.querySelector('#message-{copy} [data-petal-mend-diff]')", 5, what='what changed by its name')
        await tap(p, mark(copy))
        await p.until(f"!document.querySelector('#message-{copy} [data-petal-mend-diff]')", 5, what='folded')
        # a reload keeps it on
        await p.p.goto(f'{B}/c/{cid}', wait_until='domcontentloaded')
        await p.until(f"!!document.querySelector('{mark(copy)}')", 30, what='still on after a reload')
        await open_heart(p)
        assert await p.js(f"document.querySelector('{SHOW}').getAttribute('aria-pressed')") == 'true'
        await tap(p, SHOW)
        await p.until(f"document.querySelector('{SHOW}').getAttribute('aria-pressed') === 'false'", 5, what='off')
        await close_heart(p)
        await p.until(f"!document.querySelector('{mark(copy)}')", 10, what='quiet again at once')
        await until(lambda: her_mend().get('show') is False, 'off kept in her settings')
        # and a reload keeps it off
        await p.p.goto(f'{B}/c/{cid}', wait_until='domcontentloaded')
        await p.until(f"!!document.querySelector('#message-{copy}')", 30, what='the chat again')
        await asyncio.sleep(1.0)
        assert not await p.js(f"!!document.querySelector('{mark(copy)}')"), 'still off after a reload'
        await open_heart(p)
        assert await p.js(f"document.querySelector('{SHOW}').getAttribute('aria-pressed')") == 'false'
        await close_heart(p)
        return f'on → ✂️ {got} · kept across a reload · off → quiet, kept · “{sub.strip()[:60]}”'
    finally:
        settings(petalMend=None)


# ── ✂️ no mend, nothing ─────────────────────────────────────────────────────────────────────────────────────────────
async def no_mend_nothing(p):
    settings(petalMend={'show': True})  # even with the switch on
    try:
        await p.new_chat()
        cid, first, orig, copy = await mended_chat(p)
        await p.until(f"!!document.querySelector('{mark(copy)}')", 10, what="the copy's mark (switch on)")
        assert not await p.js(f"!!document.querySelector('#message-{first} [data-petal-mend-mark]')"), 'a whole reply wears none'
        await open_more(p, first)
        assert not await p.js(f"!!document.querySelector('{LINE}')"), "a whole reply's ⋯ holds no ✂️ line"
        await close_more(p)
        await tap(p, f'#message-{copy} .previous-message-button')
        await p.until(f"!!document.querySelector('#message-{orig}')", 10, what='the original')
        assert not await p.js(f"!!document.querySelector('#message-{orig} [data-petal-mend-mark]')"), 'the original wears none'
        await open_more(p, orig)
        assert not await p.js(f"!!document.querySelector('{LINE}')"), "the original's ⋯ holds no ✂️ line"
        await close_more(p)
        return 'a whole reply and the original: nothing'
    finally:
        settings(petalMend=None)


# ── ✂️ her own ✂️ ───────────────────────────────────────────────────────────────────────────────────────────────────
async def her_own(p):
    settings(petalMend={'auto': False})  # her tap, not the auto-✂️ (the page reads her settings as it loads)
    try:
        await p.new_chat()
        rid = await reply_to(p, '[[broken]] mend me', 'the garden sleeps')
        scissors = f'#message-{rid} [data-row-act="mend"] button'
        await p.until(f"!!document.querySelector('{scissors}')", 10, what='the ✂️ on her row')
        await tap(p, scissors)
        copy = await p.until(f"(() => {{ const n = {NEWEST}; return n && n !== {json.dumps(rid)} ? n : null; }})()", 10,
                             what='the copy, selected')
        await asyncio.sleep(0.6)
        toasts = await p.js("[...document.querySelectorAll('[data-sonner-toast]')].map((t) => t.innerText)")
        assert not [t for t in toasts if 'mended' in t], f'no toast: {toasts}'
        assert not await p.js(f"!!document.querySelector('{mark(copy)}')"), 'quiet by default'
        await open_more(p, copy)
        line = await p.js(f"document.querySelector('{LINE}')?.innerText.replace(/\\s+/g, ' ').trim() ?? null")
        assert line and 'mended · 3' in line, line
        await close_more(p)
        cid = await p.until(CID, 30, what='the chat id')
        st = await until(lambda: (messages(cid).get(copy) or {}).get('petal_mend'), 'the copy, saved')
        assert st == {'of': rid, 'v': 2, 'marks': 3}, st
        return f'{line} · no toast'
    finally:
        settings(petalMend=None)


# ── ✂️ the dec 24 shapes ────────────────────────────────────────────────────────────────────────────────────────────
async def dec24_shapes(p):
    await reply_to(p, '[[brokentags]] sing me two voices', 'and a stray')
    cid = await p.until(CID, 30, what='the chat id')
    orig, copy = await until(lambda: mend_pair(cid), 'the copy, saved')
    msgs = messages(cid)
    o, c = msgs[orig]['content'], msgs[copy]['content']
    assert TAGS.findall(c) == TAGS.findall(o) and len(TAGS.findall(c)) == 5, (TAGS.findall(o), TAGS.findall(c))
    want = o
    for was, now in (('the low line **</voice>', 'the low line </voice>'), ('a stray ** in the middle', 'a stray  in the middle'),
                     ('**_hold me close</voice>', '**_hold me close_**</voice>'), ('and a stray ** </voice>', 'and a stray  </voice>')):
        assert want.count(was) == 1, (was, o)
        want = want.replace(was, now)
    assert c == want, (o, c)
    assert msgs[copy]['petal_mend'] == {'of': orig, 'v': 2, 'marks': 5}, msgs[copy]['petal_mend']
    await p.until(f"!!document.querySelector('#message-{copy}')", 15, what='the copy shown')
    shown = await p.js(f"document.querySelector('#message-{copy} .chat-assistant').innerText")
    assert '*' not in shown and 'voice' not in shown, f'nothing shows as ** or **** any more: {shown!r}'
    held = await p.js(f"[...document.querySelectorAll('#message-{copy} strong em, #message-{copy} em strong')].map((e) => e.textContent)")
    assert 'hold me close' in held, held
    await open_more(p, copy)
    line = await p.js(f"document.querySelector('{LINE}')?.innerText.replace(/\\s+/g, ' ').trim() ?? null")
    assert line and 'mended · 5' in line, line
    await close_more(p)
    return f'tags kept · {line} · {shown[:60]!r}'


# ── ✂️ heard, then mended ───────────────────────────────────────────────────────────────────────────────────────────
async def heard_then_mended(p):
    knobs(pace={'petal': 30}, rtf={'petal': 0.5})
    await p.send('[[brokenlong]] [[pace=30]] read me as you write')
    rid = await p.until("(() => { const m = [...document.querySelectorAll('[id^=message-]')].map(e => e.id.slice(8))"
                        ".filter(x => /^[0-9a-f-]{36}$/.test(x)); return m.length ? m[m.length - 1] : null; })()", 30, what='the reply')
    asks, t0 = [], time.monotonic()
    pair = None
    while time.monotonic() - t0 < 90:
        th = await p.thread()
        asks.append((th.get('seq'), th.get('state'), th.get('message_id')))
        cid = await p.js(CID)
        pair = cid and mend_pair(cid)
        if pair:
            break
        await asyncio.sleep(0.15)
    assert pair, f'no copy came ({asks[-4:]})'
    orig, copy = pair
    assert orig == rid
    assert [a for a in asks if a[2] == rid and a[1] in ('loading', 'playing')], 'her voice read it as it was written'
    seq = max(a[0] or 0 for a in asks)
    await p.until(f"!!document.querySelector('#message-{copy}')", 15, what='the copy shown')
    after, t1 = [], time.monotonic()
    while time.monotonic() - t1 < 6:
        th = await p.thread()
        after.append((th.get('seq'), th.get('state'), th.get('message_id')))
        await asyncio.sleep(0.1)
    again = [a for a in after if a[2] == copy or (a[0] or 0) > seq]
    assert not again, f'the copy was spoken again: {again[:4]}'
    why = (await p.auto())['why']
    assert any('a mended copy of a reply her voice took' in w for w in why), why[-6:]
    return f'{len([a for a in asks if a[2] == rid])} looks while she heard it · the copy quiet for 6 s'


SCENARIOS = [
    ('✂️ quiet by default: no mark, no diff in the chat', quiet_by_default),
    ('✂️ kept in its ⋯: one tap shows what changed, one tap folds it', kept_in_more),
    ('✂️ her 💗 switch brings the mark back, kept across a reload', her_switch),
    ('✂️ no mend, nothing: a whole reply and the original', no_mend_nothing),
    ('✂️ her own ✂️ keeps its mend in its ⋯, no toast', her_own),
    ('✂️ the dec 24 shapes mend whole (MEND_V 2)', dec24_shapes),
]
VOICE = [
    ('✂️ heard as it was written, then mended: never spoken again', heard_then_mended),
]

knobs()
rhythm(False)
settings(petalMend=None)
try:
    run(S, SCENARIOS, storage={'theme': 'petal', 'petal-autoplay': 'off'})
    run(S, VOICE, storage={'theme': 'petal'})
finally:
    knobs()
    settings(petalMend=None)
    rhythm(False)
sys.exit(S.done())

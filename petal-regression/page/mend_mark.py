"""🧪 page · A-MEND-b (dec 24) · the ✂️ by a mended reply's name, the mender v2 on her page, her voice and a mend, desktop
and phone, in her skin

  ✂️ its mark           a reply the auto-✂️ mended wears a quiet ✂️ beside its name line with how many marks were mended
                        (its stamp petal_mend {of, v: 2, marks}) · the original (one tap away) and a whole reply wear
                        none · still: nothing in the message moves or redraws while she's idle, no animation on it · on
                        the phone its tap room keeps the name line's height
  ✂️ one tap            the mark opens what changed (what was there, what is now, a little of her words around each
                        place: the marks put in lit, the ones taken out struck), a second tap folds it · still while open
  ✂️ her own ✂️          the copy her tap makes wears it too, and no toast says so (a mark, not a toast)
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
from page import call, knobs, rhythm, run, settings  # noqa: E402

S = Suite('page · mend mark')
NEWEST = """(() => { const b = [...document.querySelectorAll('button[aria-label="Good Response"]')];
    const m = b.length && b[b.length - 1].closest('[id^=message-]'); return m ? m.id.slice(8) : null; })()"""
CID = "(location.pathname.match(/\\/c\\/([^/]+)/) || [])[1] || null"
TAGS = re.compile(r'</?voice[^<>\n]*>', re.I)


async def tap(p, sel: str) -> None:
    await (p.p.tap(sel) if p.device == 'phone' else p.p.click(sel))


def messages(cid: str) -> dict:
    return ((call('GET', f'/api/v1/chats/{cid}') or {}).get('chat') or {}).get('history', {}).get('messages', {})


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


# ── ✂️ its mark ─────────────────────────────────────────────────────────────────────────────────────────────────────
async def its_mark(p):
    first = await reply_to(p, '[[single]] hello first', 'The garden wakes')
    await reply_to(p, '[[brokenlong]] hold me close', 'the garden sleeps', after=first)
    cid = await p.until(CID, 30, what='the chat id')
    orig, copy = await until(lambda: mend_pair(cid), 'the copy, saved')
    st = messages(cid)[copy]['petal_mend']
    assert st == {'of': orig, 'v': 2, 'marks': 3}, st
    got = await p.until(f"(() => {{ const m = document.querySelector('{mark(copy)}'); return m ? m.dataset.petalMendMark : null; }})()",
                        15, what='the ✂️ by its name')
    assert got == '3', got
    face = await p.js(f"(() => {{ const m = document.querySelector('{mark(copy)}'); return [m.innerText.replace(/\\s+/g, ''), "
                      "m.getAttribute('aria-expanded'), m.getAttribute('aria-label')]; })()")
    assert face[0] == '✂️3' and face[1] == 'false' and '3 marks mended' in face[2], face
    assert not await p.js(f"!!document.querySelector('#message-{first} [data-petal-mend-mark]')"), 'a whole reply wears none'
    quiet = await still(p, f'#message-{copy}')
    assert quiet == {'mutations': 0, 'animations': 0, 'moved': False}, f'it moved or redrew while idle: {quiet}'
    ink = await p.js(f"getComputedStyle(document.querySelector('{mark(copy)}')).opacity")
    assert ink == '1', f'its ink is never dimmed: {ink}'
    # its name line keeps a whole reply's height (on the phone too, its tap room given back by its margin)
    lines = await p.js(f"""[document.querySelector('#message-{first} [data-petal-name-line]').getBoundingClientRect().height,
                           document.querySelector('#message-{copy} [data-petal-name-line]').getBoundingClientRect().height,
                           document.querySelector('{mark(copy)}').getBoundingClientRect().height]""")
    assert abs(lines[0] - lines[1]) < 0.5, f'the name line grew: {lines}'
    if p.device == 'phone':
        assert lines[2] >= 27.5, f'her thumb needs its room: {lines}'
    # the original, one tap away, wears none
    await tap(p, f'#message-{copy} .previous-message-button')
    await p.until(f"!!document.querySelector('#message-{orig}')", 10, what='the original')
    assert not await p.js(f"!!document.querySelector('#message-{orig} [data-petal-mend-mark]')"), 'the original wears none'
    return f'✂️ {got} · still · name line {lines[1]:.1f} px'


# ── ✂️ one tap ──────────────────────────────────────────────────────────────────────────────────────────────────────
async def one_tap(p):
    await reply_to(p, '[[brokenlong]] hold me close', 'the garden sleeps')
    cid = await p.until(CID, 30, what='the chat id')
    _, copy = await until(lambda: mend_pair(cid), 'the copy, saved')
    await p.until(f"!!document.querySelector('{mark(copy)}')", 15, what='the ✂️')
    await tap(p, mark(copy))
    panel = f'#message-{copy} [data-petal-mend-diff]'
    await p.until(f"!!document.querySelector('{panel}')", 5, what='what changed')
    told = await p.js(f"""[...document.querySelectorAll('{panel} [data-petal-mend-change]')].map((c) => ({{
        was: c.querySelector('[data-petal-mend-was]').textContent, now: c.querySelector('[data-petal-mend-now]').textContent,
        lit: [...c.querySelectorAll('[data-petal-mend-piece]')].map((x) => x.dataset.petalMendPiece + ':' + x.textContent) }}))""")
    assert len(told) == 2, told
    # a line only a little longer than the window shows whole: the mark the closer answers is in sight
    assert told[0]['was'] == '**_I hold you through the night' and told[0]['now'] == '**_I hold you through the night_**', told[0]
    assert told[0]['lit'] == ['new:_**'], told[0]
    assert told[1]['was'] == 'and then *the garden sleeps.' and told[1]['now'] == 'and then *the garden sleeps.*', told[1]
    assert told[1]['lit'] == ['new:*'], told[1]
    assert await p.js(f"document.querySelector('{mark(copy)}').getAttribute('aria-expanded')") == 'true'
    quiet = await still(p, f'#message-{copy}', 1.5)
    assert quiet == {'mutations': 0, 'animations': 0, 'moved': False}, f'open, it moved or redrew: {quiet}'
    # her eyes: every word in it keeps its full ink
    inks = await p.js(f"[...document.querySelectorAll('{panel}, {panel} *')].map((e) => getComputedStyle(e).opacity)")
    assert set(inks) == {'1'}, inks
    face = await p.js(f"getComputedStyle(document.querySelector('{panel} [data-petal-mend-was]')).fontFamily")
    assert 'mono' in face.lower() or 'menlo' in face.lower() or 'consolas' in face.lower(), f'her raw marks read in mono: {face}'
    await tap(p, mark(copy))
    await p.until(f"!document.querySelector('{panel}')", 5, what='folded again')
    assert await p.js(f"document.querySelector('{mark(copy)}').getAttribute('aria-expanded')") == 'false'
    return f"{len(told)} places · {[t['lit'][0] for t in told]}"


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
        got = await p.until(f"(() => {{ const m = document.querySelector('{mark(copy)}'); return m ? m.dataset.petalMendMark : null; }})()",
                            15, what='the ✂️ by its name')
        assert got == '3', got
        await asyncio.sleep(0.6)
        toasts = await p.js("[...document.querySelectorAll('[data-sonner-toast]')].map((t) => t.innerText)")
        assert not [t for t in toasts if 'mended' in t], f'a mark, not a toast: {toasts}'
        cid = await p.until(CID, 30, what='the chat id')
        st = await until(lambda: (messages(cid).get(copy) or {}).get('petal_mend'), 'the copy, saved')
        assert st == {'of': rid, 'v': 2, 'marks': 3}, st
        return f'✂️ {got} · no toast'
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
    got = await p.js(f"document.querySelector('{mark(copy)}').dataset.petalMendMark")
    assert got == '5', got
    return f'tags kept · {got} marks · {shown[:60]!r}'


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
    ('✂️ the copy wears its ✂️ and its count, still', its_mark),
    ('✂️ one tap shows what changed, a second folds it', one_tap),
    ('✂️ her own ✂️ wears it too, no toast', her_own),
    ('✂️ the dec 24 shapes mend whole (MEND_V 2)', dec24_shapes),
]
VOICE = [
    ('✂️ heard as it was written, then mended: never spoken again', heard_then_mended),
]

knobs()
rhythm(False)
try:
    run(S, SCENARIOS, storage={'theme': 'petal', 'petal-autoplay': 'off'})
    run(S, VOICE, storage={'theme': 'petal'})
finally:
    knobs()
    settings(petalMend=None)
    rhythm(False)
sys.exit(S.done())

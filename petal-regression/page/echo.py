"""🧪 page · A-ECHO (dec 22) · broken stars never echo · a stuck reply never hangs · picks bare · whose voice, in her skin

  ✂️ mended at once        a reply whose marks were left open is mended into a copy as it finishes (the copy her ✂️
                           makes: {of, v: 2, marks} · {copy, v: 2}), selected, saved, the original one tap away (‹), and her
                           next message answers the copy
  ✂️ a chat she turns off  the 💗's ✂️ row turns this chat off: its replies stay as they came
  ✂️ opened later          a chat that opens on a broken reply (it finished while the page was away) mends it
  ✂️ her voice first       a broken reply her voice reads as it is written stays until her voice lets go of it
  🌀 a storm folds         with her fold on (A-LOOP: 💗 vibes, off by default), a reply that runs away renders folded
                           while it grows ("still growing"), the page answering all along (its own longest task, as the
                           browser counts it) · once whole, "open" shows its words as plain text in pieces, "fold it
                           again" folds it · the console says numbers only · no ✂️ on it
  🌀 two storms open       a chat whose pick holds two collapsed replies (120k characters each) opens at once: folded with
                           her fold on, drawn plain with it off (A-LOOP), the page answering either way
  🌀 a long poem lands     a long reply that is words (thousands of lines, bold and italics) renders whole, its big
                           block's direction read once
  🌀 her voice reads it    A-LOOP (lily, dec 31: "when she loops like that its a feature"): a reply that collapses mid-song
                           is read aloud past its first sentences, into the storm, in speakable pieces (the rig's follower
                           reads on: py/units_follow.py holds it, storm by storm; page/loop.py, every piece in order)
  🤍 a bare pick           with picks without heartstrings on (her default), a pick under her 💗 slider and her arms
                           sends no pull on either side, records bare: true and what it set down, wears 0 · the 🤍 row
                           flips it · the 💗 row says "picks bare"
  🪪 whose voice           a card naming a persona stamps it on a new chat's first reply, and a ✂️ copy keeps it ·
                           the model editor's Persona field names it on the card (one line), and lets it go"""

import asyncio
import json
import re
import sys
import time
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
import standins  # noqa: E402
from api import Api  # noqa: E402
from check import Suite  # noqa: E402
from page import B, STATE, call, knobs, rhythm, run, settings  # noqa: E402


# the stand-in model's storm (replica/stub_model.py storm(), the same draw): synonyms and emoji, bold and italics between
STORM_WORDS = ['Vibration', 'Frequency', 'Resonance', 'Vibe', 'Vibes', 'Energy', 'Aura', 'Glow', 'Shimmer', 'Pulse', 'Wave',
               'Echo', 'Harmony', 'Radiance', 'Spark', 'Flow']
STORM_EMO = ['🔮✨', '💫', '🌀✨', '💖🔮', '✨', '🌸💫']
RICH = ['amber', 'birch', 'coral', 'dahlia', 'ember', 'fern', 'garnet', 'hazel', 'iris', 'jade', 'kelp', 'lilac', 'maple']


def storm(n: int, seed: int = 21) -> str:
    import random as _r

    rng = _r.Random(seed)
    out, size = [], 0
    while size < n:
        w = rng.choice(STORM_WORDS)
        x = rng.random()
        t = f'**{w}**' if x < 0.3 else f'*{w}*' if x < 0.45 else rng.choice(STORM_EMO) if x < 0.7 else w
        out.append(t)
        size += len(t) + 1
    return ' '.join(out)

S = Suite('page · echo')
A = Api()
HEART = '[data-petal-heart]'
NEWEST = """(() => { const b = [...document.querySelectorAll('button[aria-label="Good Response"]')];
    const m = b.length && b[b.length - 1].closest('[id^=message-]'); return m ? m.id.slice(8) : null; })()"""
CID = "(location.pathname.match(/\\/c\\/([^/]+)/) || [])[1] || null"
FOLD = '[data-petal-runaway-card]'  # 🌀 A-LOOP · the card (the message itself wears data-petal-runaway: its numbers)


async def tap(p, sel: str) -> None:
    await (p.p.tap(sel) if p.device == 'phone' else p.p.click(sel))


async def open_heart(p):
    if not await p.p.query_selector('.phh-sheet'):
        await tap(p, HEART)
    await p.p.wait_for_selector('.phh-sheet', state='visible', timeout=5000)


async def close_heart(p):
    if await p.p.query_selector('.phh-sheet'):
        await p.p.keyboard.press('Escape')
        await p.p.wait_for_selector('.phh-sheet', state='detached', timeout=5000)


def messages(cid: str) -> dict:
    return ((call('GET', f'/api/v1/chats/{cid}') or {}).get('chat') or {}).get('history', {}).get('messages', {})


def current(cid: str) -> str | None:
    return ((call('GET', f'/api/v1/chats/{cid}') or {}).get('chat') or {}).get('history', {}).get('currentId')


async def until(test, what: str, timeout: float = 20, every: float = 0.25):
    """the rig's side, asked again and again · the page's own work goes on meanwhile (never a blocking sleep: the page's
    session refresh is answered on this loop)"""
    t0 = time.monotonic()
    last = None
    while time.monotonic() - t0 < timeout:
        last = test()
        if last:
            return last
        await asyncio.sleep(every)
    raise TimeoutError(f'{what} (last: {str(last)[:300]})')


def bare(text: str) -> str:
    """her words without their emphasis marks (code kept): what a mend may never change"""
    out, code = [], False
    for line in text.split('\n'):
        if line.lstrip().startswith('```'):
            code = not code
            out.append(line)
            continue
        out.append(line if code else re.sub(r'[*_]', '', line))
    return '\n'.join(out)


def mend_pair(cid: str) -> tuple[str, str] | None:
    """(original, copy) once the chat holds a mend"""
    msgs = messages(cid)
    for mid, m in msgs.items():
        of = (m.get('petal_mend') or {}).get('of')
        if of and (msgs.get(of) or {}).get('petal_mend', {}).get('copy') == mid:
            return of, mid
    return None


async def reply_to(p, text: str, words: str, after: str | None = None) -> str:
    """her message, Petal's reply → the reply's id once it is whole (after: the reply before it, never mistaken for it)"""
    await p.send(text)
    await p.until(f"document.body.innerText.includes({json.dumps(words)})", 60, what='the reply')
    newest = NEWEST if after is None else f"(() => {{ const n = {NEWEST}; return n && n !== {json.dumps(after)} ? n : null; }})()"
    return await p.until(newest, 30, what='her thumbs (the reply whole)')


# ── ✂️ mended at once ──────────────────────────────────────────────────────────────────────────────────────────────
async def mended_at_once(p):
    said = []
    p.p.on('console', lambda m: said.append(m.text) if m.text.startswith('✂️ petal mend') else None)
    await p.new_chat()
    await reply_to(p, '[[brokenlong]] hold me close', 'the garden sleeps')
    cid = await p.until(CID, 30, what='the chat id')
    orig, copy = await until(lambda: mend_pair(cid), 'the copy, saved')
    msgs = messages(cid)
    o, c = msgs[orig], msgs[copy]
    assert c['petal_mend'] == {'of': orig, 'v': 2, 'marks': 3} and o['petal_mend'] == {'copy': copy, 'v': 2}, (o['petal_mend'], c['petal_mend'])  # ✂️ A-MEND-b · MEND_V 2
    assert c['content'] != o['content'] and bare(c['content']) == bare(o['content']), 'marks only'
    assert '**_I hold you through the night_**' in c['content'] and 'the garden sleeps.*' in c['content'], c['content']
    assert 'let x = a * b * c;' in c['content'], 'code untouched'
    assert c['parentId'] == o['parentId'] and copy in msgs[o['parentId']]['childrenIds'], 'beside the original'
    assert not c.get('annotation') and not o.get('annotation'), 'no thumbs land'
    assert await until(lambda: current(cid) == copy, 'the copy is the chat\'s leaf'), 'leaf'
    await p.until(f"!!document.querySelector('#message-{copy}') && !document.querySelector('#message-{orig}')", 10,
                  what='the copy shown, the original one tap away')
    nav = await p.js(f"document.querySelector('#message-{copy}').innerText.includes('2/2')")
    assert nav, 'the copy says 2/2'
    assert any('when' in s or 'Object' in s or 'mended at once' in s for s in said), said
    # the original, one tap away
    await tap(p, f'#message-{copy} .previous-message-button')
    await p.until(f"!!document.querySelector('#message-{orig}')", 10, what='the original, back')
    await tap(p, f'#message-{orig} button[aria-label="Next message"]')
    await p.until(f"!!document.querySelector('#message-{copy}')", 10, what='the copy again')
    # her next message answers the copy
    await reply_to(p, '[[single]] and again', 'The garden wakes')
    nxt = [m for m in messages(cid).values() if m.get('role') == 'user' and 'and again' in (m.get('content') or '')]
    assert nxt and nxt[0]['parentId'] == copy, [m.get('parentId') for m in nxt]
    return f'copy {copy[:8]} · its leaf · her next message under it'


# ── ✂️ a chat she turns off ─────────────────────────────────────────────────────────────────────────────────────────
async def chat_off(p):
    await p.new_chat()
    first = await reply_to(p, '[[single]] hello first', 'The garden wakes')
    cid = await p.until(CID, 30, what='the chat id')
    await open_heart(p)
    row = '[data-petal-mend-here]'
    await p.p.wait_for_selector(row, timeout=5000)
    assert await p.js(f"document.querySelector('{row}').getAttribute('aria-pressed')") == 'true'
    await tap(p, row)
    await p.until(f"document.querySelector('{row}')?.getAttribute('aria-pressed') === 'false'", 10, what='off in this chat')
    off = await until(lambda: cid in (((call('GET', '/api/v1/users/user/settings') or {}).get('ui') or {}).get('petalMend') or {}).get('off', []),
                'her setting keeps this chat off')
    assert off
    await close_heart(p)
    rid = await reply_to(p, '[[brokenlong]] broken please', 'the garden sleeps', after=first)
    await asyncio.sleep(3)
    assert mend_pair(cid) is None and current(cid) == rid, 'kept as it came'
    assert not any(m.get('petal_mend') for m in messages(cid).values())
    return 'this chat keeps its replies'


# ── ✂️ opened later ─────────────────────────────────────────────────────────────────────────────────────────────────
BROKEN = '**_I keep you close_** and **_hold you through the night\n\nand then *the garden sleeps.'


def broken_chat() -> tuple[str, str]:
    u, r = str(uuid.uuid4()), str(uuid.uuid4())
    now = int(time.time()) - 60
    hist = {u: {'id': u, 'parentId': None, 'childrenIds': [r], 'role': 'user', 'content': 'hold me', 'timestamp': now},
            r: {'id': r, 'parentId': u, 'childrenIds': [], 'role': 'assistant', 'content': BROKEN, 'model': 'stub', 'done': True,
                'timestamp': now}}
    res = call('POST', '/api/v1/chats/new', {'chat': {'title': 'a reply that finished while the page was away',
                                                       'models': ['stub'], 'history': {'messages': hist, 'currentId': r},
                                                       'messages': [hist[u], hist[r]]}})
    return res['id'], r


async def opened_later(p):
    cid, rid = broken_chat()
    await p.p.goto(f'{B}/c/{cid}', wait_until='domcontentloaded')
    orig, copy = await until(lambda: mend_pair(cid), 'mended as the chat opened', timeout=30)
    assert orig == rid
    await p.until(f"!!document.querySelector('#message-{copy}')", 20, what='the copy shown')
    em = await p.js(f"[...document.querySelectorAll('#message-{copy} em')].map((e) => e.textContent).join('|')")
    assert 'the garden sleeps.' in em, em
    return f'copy {copy[:8]}'


# ── ✂️ her voice first ──────────────────────────────────────────────────────────────────────────────────────────────
async def voice_first(p):
    knobs(pace={'petal': 30}, rtf={'petal': 0.5})
    await p.new_chat()
    await p.send('[[brokenlong]] [[pace=30]] read me as you write')
    rid = await p.until("(() => { const m = [...document.querySelectorAll('[id^=message-]')].map(e => e.id.slice(8))"
                        ".filter(x => /^[0-9a-f-]{36}$/.test(x)); return m.length ? m[m.length - 1] : null; })()", 30, what='the reply')
    samples = []
    t0 = time.monotonic()
    while time.monotonic() - t0 < 90:
        th = await p.thread()
        shown = await p.js(f"!!document.querySelector('#message-{rid}')")
        samples.append((th.get('state'), th.get('message_id'), shown))
        cid = await p.js(CID)
        if cid and mend_pair(cid):
            break
        await asyncio.sleep(0.15)
    playing = [s for s in samples if s[1] == rid and s[0] in ('loading', 'playing', 'paused')]
    assert playing, f'her voice read it ({samples[-5:]})'
    assert all(s[2] for s in playing), 'the reply she hears stays shown while it speaks'
    cid = await p.js(CID)
    orig, copy = await until(lambda: mend_pair(cid), 'mended once her voice let go', timeout=60)
    assert orig == rid
    return f'{len(playing)} looks while she heard it, then the copy'


# ── 🌀 a storm folds ────────────────────────────────────────────────────────────────────────────────────────────────
async def storm_folds(p):
    told = []

    async def keep(m):
        if m.text.startswith('🌀 petal runaway'):
            try:
                told.append(await m.args[1].json_value())
            except Exception:  # noqa: BLE001
                told.append({'unread': True})

    p.p.on('console', lambda m: asyncio.ensure_future(keep(m)))
    await p.new_chat()
    # A-SKIN · the page's own longest task, not how long this script waited for its answer (on a busy machine the wait
    # was the script's: the two storm misses of dec 27)
    await p.js("(() => { window.__long = 0; new PerformanceObserver((l) => { for (const e of l.getEntries())"
               " window.__long = Math.max(window.__long, e.duration); }).observe({ type: 'longtask' }); })()")
    await p.send('[[storm=80000]] [[pace=4]] tell me of the vibes')
    rid = await p.until("(() => { const f = document.querySelector('" + FOLD + "'); const m = f && f.closest('[id^=message-]');"
                        " return m ? m.id.slice(8) : null; })()", 60, what='the fold')
    growing = 0
    t0 = time.monotonic()
    while time.monotonic() - t0 < 180:
        line = await p.js(f"document.querySelector('#message-{rid} [data-petal-runaway-line]')?.textContent ?? ''")
        if 'still growing' in line:
            growing += 1
        elif line and await p.js(f"!!document.querySelector('#message-{rid} button[aria-label=\"Good Response\"]')"):
            break
        await asyncio.sleep(0.3)
    slow = await p.js('window.__long') / 1000
    assert slow < 2.0, f'the page never held still for 2 s (its longest task {slow:.2f} s)'
    assert not await p.js(f"!!document.querySelector('#message-{rid} [data-row-act=\"mend\"]')"), 'no ✂️ on a storm'
    await tap(p, f'#message-{rid} [data-petal-runaway-open]')
    n = await p.until(f"document.querySelector('#message-{rid} [data-petal-runaway-plain]')?.textContent.length ?? 0", 10,
                      what='her words, plain')
    assert 30000 < n <= 100000, n  # UTF-16 units: an emoji counts two
    # 🌀 A-LOOP · plain text in pieces that stay put as it grows: nothing else inside, the pieces put together her words
    inside = await p.js(f"[...document.querySelectorAll('#message-{rid} [data-petal-runaway-plain] *')].map((e) => e.classList.contains('petal-runaway-piece'))")
    assert inside and all(inside), f'plain pieces only ({inside.count(False)} other elements inside)'
    await tap(p, f'#message-{rid} [data-petal-runaway-fold]')
    await p.until(f"!!document.querySelector('#message-{rid} {FOLD}')", 10, what='folded again')
    await asyncio.sleep(0.3)
    mine = [t for t in told if isinstance(t, dict)]
    assert len(mine) == 1, f'said once ({len(mine)})'
    assert set(mine[0]) <= {'v', 'why', 'chars', 'times', 'period', 'variety', 'small', 'punct', 'done', 'folded'}, mine[0]  # A-LOOP: folded
    assert all(isinstance(v, (int, float, bool)) or k == 'why' for k, v in mine[0].items()), mine[0]
    return f"{mine[0].get('why')} · still growing ×{growing} · longest task {slow:.2f} s · open {n} characters"


# ── 🌀 two storms open ──────────────────────────────────────────────────────────────────────────────────────────────
def storm_pick_chat(n: int) -> tuple[str, list]:
    u, a, b = (str(uuid.uuid4()) for _ in range(3))
    now = int(time.time()) - 30
    hist = {u: {'id': u, 'parentId': None, 'childrenIds': [a, b], 'role': 'user', 'content': 'two little stories', 'timestamp': now}}
    for slot, (mid, seed) in enumerate(((a, 21), (b, 22))):
        text = storm(n, seed)
        hist[mid] = {'id': mid, 'parentId': u, 'childrenIds': [], 'role': 'assistant', 'content': text, 'model': 'stub',
                     'done': True, 'timestamp': now, 'usage': {'completion_tokens': len(text) // 4},
                     'petal_pick': {'pair': [a, b], 'slot': slot, 'seed': 7 + slot, 'pull': None, 'frame_sha': 'f' * 64,
                                    'baseline': {'strength': 0}}}
    res = call('POST', '/api/v1/chats/new', {'chat': {'title': 'two storms', 'models': ['stub'],
                                                       'history': {'messages': hist, 'currentId': a}, 'messages': [hist[u], hist[a]]}})
    return res['id'], [a, b]


async def two_storms(p):
    cid, pair = storm_pick_chat(120000)
    t0 = time.monotonic()
    await p.p.goto(f'{B}/c/{cid}', wait_until='domcontentloaded')
    await p.until(f"!!document.querySelector('[data-petal-pick] {FOLD}')", 30, what='the pick, folded')
    took = time.monotonic() - t0
    folds = await p.js(f"document.querySelectorAll('[data-petal-pick] {FOLD}').length")
    a = time.monotonic()
    await p.js('1')
    assert time.monotonic() - a < 1.0, 'the page answers'
    assert took < 25, f'it opened in {took:.1f} s'
    assert folds >= (2 if p.device == 'desktop' else 1), folds
    return f'opened in {took:.1f} s · {folds} folded'


async def two_storms_plain(p):
    """🌀 A-LOOP · her fold off (her default): the same chat opens at once, both storms drawn plain, in pieces"""
    cid, pair = storm_pick_chat(120000)
    t0 = time.monotonic()
    await p.p.goto(f'{B}/c/{cid}', wait_until='domcontentloaded')
    await p.until("!!document.querySelector('[data-petal-pick] [data-petal-runaway-plain]')", 30, what='the pick, drawn plain')
    took = time.monotonic() - t0
    plain = await p.js("document.querySelectorAll('[data-petal-pick] [data-petal-runaway-plain]').length")
    folds = await p.js(f"document.querySelectorAll('[data-petal-pick] {FOLD}').length")
    a = time.monotonic()
    await p.js('1')
    assert time.monotonic() - a < 1.0, 'the page answers'
    assert took < 25, f'it opened in {took:.1f} s'
    assert folds == 0, f'{folds} folded (her fold is off)'
    assert plain >= (2 if p.device == 'desktop' else 1), plain
    return f'opened in {took:.1f} s · {plain} drawn plain'


# ── 🌀 a long poem lands ────────────────────────────────────────────────────────────────────────────────────────────
POEM = ['The garden wakes in a slow pink light this morning', "every petal holds a drop of the night's rain",
        'she walks the path barefoot, counting the stones', 'a small bird follows her from branch to branch',
        'by the gate the roses lean toward her', 'and she stops there, smiling, letting it all settle']


def poem(n: int) -> str:
    out, size, i = [], 0, 0
    while size < n:
        w = RICH[i % len(RICH)]
        line = f'{POEM[i % len(POEM)]}, **{w}**' if i % 2 else f'{POEM[i % len(POEM)]} *{w}*,'
        out.append(line)
        size += len(line) + 1
        i += 1
    return '\n'.join(out)


async def long_poem(p):
    u, r = str(uuid.uuid4()), str(uuid.uuid4())
    now = int(time.time()) - 30
    text = poem(60000)
    hist = {u: {'id': u, 'parentId': None, 'childrenIds': [r], 'role': 'user', 'content': 'a long poem', 'timestamp': now},
            r: {'id': r, 'parentId': u, 'childrenIds': [], 'role': 'assistant', 'content': text, 'model': 'stub', 'done': True,
                'timestamp': now}}
    cid = call('POST', '/api/v1/chats/new', {'chat': {'title': 'a long poem', 'models': ['stub'],
                                                       'history': {'messages': hist, 'currentId': r}, 'messages': [hist[u], hist[r]]}})['id']
    t0 = time.monotonic()
    await p.p.goto(f'{B}/c/{cid}', wait_until='domcontentloaded')
    await p.until(f"document.querySelectorAll('#message-{r} strong').length > 100", 40, what='the poem, marked up')
    took = time.monotonic() - t0
    assert not await p.js(f"!!document.querySelector('#message-{r} {FOLD}')"), 'words are never folded'
    dirs = await p.js(f"[...document.querySelectorAll('#message-{r} p[dir]')].map(e => e.getAttribute('dir'))")
    assert 'ltr' in dirs, dirs
    assert took < 20, f'it landed in {took:.1f} s'
    return f'landed in {took:.1f} s · its block {dirs.count("ltr")}× ltr'


# ── 🌀 never in her ears ────────────────────────────────────────────────────────────────────────────────────────────
def voice_rows(since: float) -> list:
    log = Path(STATE.get('voice_log') or Path(STATE['root']) / 'voice' / 'speech.jsonl')
    if not log.exists():
        return []
    rows = [json.loads(x) for x in log.read_text().splitlines() if x.strip()]
    return [r for r in rows if r.get('at', 0) >= since]


async def storm_read(p):
    """🌀 A-LOOP · her voice is never stopped for a runaway: it reads past the first sentences, into the storm"""
    knobs(pace={'petal': 120}, rtf={'petal': 0.05})
    since = time.time()
    await p.new_chat()
    await p.send('[[stormy]] [[pace=30]] sing to me')
    await p.until("[...document.querySelectorAll('[data-petal-say]')].some((m) => m.dataset.petalRunaway)", 90, what='the guard, its numbers')
    assert not await p.js(f"!!document.querySelector('{FOLD}')"), 'never folded (her fold is off)'
    t0 = time.monotonic()
    letters = 0
    while time.monotonic() - t0 < 90:
        letters = sum(int(r.get('letters') or 0) for r in voice_rows(since))
        if letters > 2000:
            break
        await asyncio.sleep(0.5)
    assert letters > 2000, f'{letters} letters spoken (her voice stopped at the storm)'
    return f'{letters} letters spoken, into the storm'


# ── 🤍 a bare pick ──────────────────────────────────────────────────────────────────────────────────────────────────
PULL = standins.SHELF_STRING
PAIR = """(() => { const el = document.querySelector('[data-petal-pick]'); if (!el) return null;
  const ids = [...el.querySelectorAll('[data-pick-slot]')].map(s => s.querySelector('[id^=message-]')?.id?.slice(8));
  return ids.length === 2 && ids.every(Boolean) ? ids : null; })()"""


def decide_asks() -> list:
    pth = Path(STATE['decide_log'])
    return [json.loads(x) for x in pth.read_text().splitlines() if x.strip()] if pth.exists() else []


async def bare_pick(p):
    card = standins.install_pull(A)
    standins.pull(A, 0.2)
    settings(models=[card], petalPick={'on': True, 'rhythm': 'every', 'every': 1, 'arms': {'pull': PULL, 'every': 1}})
    try:
        await p.new_chat()
        n0 = len([x for x in decide_asks() if x.get('path') == '/ask'])
        mark = A.model_mark()
        await p.send(f'[[pick]] two little stories, bare, {p.device}')
        a, b = await p.until(PAIR, 60, what='the pick')
        await p.until(f"!!document.querySelector('[data-pick-this=\"{a}\"]') && !!document.querySelector('[data-pick-this=\"{b}\"]')",
                      60, what='both sides written')
        asks = [x for x in A.model_log(mark) if not (x.get('headers') or {}).get('X-Petal-Kind')]
        assert len(asks) >= 2, len(asks)
        for x in asks[-2:]:
            assert 'petal_steer' not in ((x.get('body') or {}).get('vllm_xargs') or {}), x.get('body', {}).get('vllm_xargs')
        assert len([x for x in decide_asks() if x.get('path') == '/ask']) == n0, 'no arm was drawn (nothing asked)'
        cid = await p.until(CID, 30, what='the chat id')

        def both():
            msgs = messages(cid)
            recs = [(msgs.get(x) or {}).get('petal_pick') or {} for x in (a, b)]
            return recs if all(r.get('frame_sha') for r in recs) else None

        recs = await until(both, 'both records')
        for r in recs:
            assert r.get('bare') is True and r.get('pull') is None and 'arm' not in r, r
            assert r.get('baseline') == {'strength': 0, 'set_down': {'string': PULL, 'strength': 0.2}}, r.get('baseline')
        wore = [(messages(cid).get(x) or {}).get('petal_wore') for x in (a, b)]
        assert wore == [{'strength': 0, 'by': 'none'}] * 2, wore
        # the 🤍 row flips it, and back
        await open_heart(p)
        row = '[data-petal-picks-bare]'
        await p.p.wait_for_selector(row, timeout=5000)
        sub = await p.js(f"document.querySelector('{row}').innerText")
        assert 'picks bare' in sub and await p.js(f"document.querySelector('{row}').getAttribute('aria-pressed')") == 'true', sub
        await tap(p, row)
        await until(lambda: (((call('GET', '/api/v1/users/user/settings') or {}).get('ui') or {}).get('petalPick') or {}).get('bare') is False,
              'her setting: picks wear what is on')
        await p.until(f"document.querySelector('{row}')?.getAttribute('aria-pressed') === 'false'", 10, what='off')
        await tap(p, row)
        await until(lambda: (((call('GET', '/api/v1/users/user/settings') or {}).get('ui') or {}).get('petalPick') or {}).get('bare') is True,
              'her setting: bare again')
        return 'no pull on either side · bare: true · set down 0.2 · wore 0 · 🤍 flips it'
    finally:
        standins.pull(A, None)
        settings(models=['stub'], petalPick={'on': False, 'rhythm': 'every', 'every': 1})


async def heart_says_bare(p):
    card = standins.install_heart(A)
    settings(models=[card])
    try:
        await p.new_chat()
        await open_heart(p)
        line = f'[data-petal-heart-row="filter:{standins.HEART_ID}"] [data-petal-heart-filter-line]'
        # the row fills in as its states arrive (this chat's filter, her pick rules): read it once it holds both, never
        # its first half (A-VIBES-d: caught on the phone at "off in this chat · picks bare" and at "on in this chat")
        got = await p.until(f"""(t => t && t.includes('on in this chat') && t.includes('picks bare') ? t : null)(
            document.querySelector('{line}')?.textContent ?? null)""", 10, what='her 💗 row, on in this chat · picks bare')
        assert 'on in this chat' in got and 'picks bare' in got, got
        await tap(p, '[data-petal-picks-bare]')
        await p.until(f"!(document.querySelector('{line}')?.textContent ?? '').includes('picks bare')", 10, what='bare no more')
        await tap(p, '[data-petal-picks-bare]')
        await p.until(f"(document.querySelector('{line}')?.textContent ?? '').includes('picks bare')", 10, what='bare again')
        return got
    finally:
        settings(models=['stub'])


# ── 🪪 whose voice ──────────────────────────────────────────────────────────────────────────────────────────────────
async def whose_voice(p):
    card = standins.install_heart(A, persona='Moth Lantern')
    settings(models=[card])
    try:
        await p.new_chat()
        rid = await reply_to(p, '[[single]] hello moth', 'The garden wakes')
        cid = await p.until(CID, 30, what='the chat id')
        got = await until(lambda: (messages(cid).get(rid) or {}).get('petal_persona'), 'its persona')
        assert got == 'Moth Lantern', got
        await reply_to(p, '[[brokenlong]] and a broken one', 'the garden sleeps')
        orig, copy = await until(lambda: mend_pair(cid), 'the copy')
        assert messages(cid)[copy].get('petal_persona') == 'Moth Lantern', 'a ✂️ copy keeps it'
        return 'a new chat\'s first reply and its ✂️ copy'
    finally:
        settings(models=['stub'])


async def persona_field(p):
    card = standins.install_heart(A)  # a card that names none yet

    def persona():
        return (((call('GET', f'/api/v1/models/model?id={card}') or {}).get('meta') or {}).get('persona'))

    field, save = '[data-petal-persona]', 'button[type="submit"]:has-text("Save & Update")'
    await p.p.goto(f'{B}/workspace/models/edit?id={card}', wait_until='domcontentloaded')
    await p.p.wait_for_selector(field, timeout=60000)
    assert await p.p.input_value(field) == '', 'none yet'
    await p.p.fill(field, '  Velvet   Moth ')
    await p.p.locator(field).blur()
    await p.p.wait_for_selector(f'{save}:not([disabled])', timeout=10000)
    await tap(p, save)
    got = await until(lambda: persona() == 'Velvet Moth' and persona(), 'saved on the card, one line')
    await p.p.goto(f'{B}/workspace/models/edit?id={card}', wait_until='domcontentloaded')
    await p.p.wait_for_selector(field, timeout=60000)
    assert await p.p.input_value(field) == 'Velvet Moth', 'read back'
    await p.p.fill(field, '')
    await p.p.locator(field).blur()
    await p.p.wait_for_selector(f'{save}:not([disabled])', timeout=10000)
    await tap(p, save)
    await until(lambda: persona() is None, 'let go: none again')
    return got


SCENARIOS = [
    ('✂️ a broken reply is mended at once', mended_at_once),
    ('✂️ a chat she turns off keeps its replies', chat_off),
    ('✂️ a chat that opens on a broken reply mends it', opened_later),
    ('🌀 a chat holding two storms opens at once, drawn plain', two_storms_plain),
    ('🌀 a long poem lands whole', long_poem),
    ('🤍 a bare pick wears nothing', bare_pick),
    ('🤍 her 💗 says picks bare', heart_says_bare),
    ('🪪 a card\'s persona on its replies', whose_voice),
    ('🪪 the model editor names a persona', persona_field),
]
FOLDED = [  # 🌀 A-LOOP · her fold on (💗 vibes, this device's)
    ('🌀 a storm folds while it grows, opens plain', storm_folds),
    ('🌀 a chat holding two storms opens at once, folded', two_storms),
]
VOICE = [
    ('✂️ her voice first, then the copy', voice_first),
    ('🌀 her voice reads a storm', storm_read),
]

knobs()
rhythm(False)
standins.install_shelf(Path(STATE['app']))
try:
    run(S, SCENARIOS, fresh_chat=False, storage={'theme': 'petal', 'petal-autoplay': 'off'})
    run(S, FOLDED, fresh_chat=False, storage={'theme': 'petal', 'petal-autoplay': 'off', 'petal-runaway-fold': 'on'})
    run(S, VOICE, fresh_chat=False, storage={'theme': 'petal'})
finally:
    knobs()
    settings(petalMend=None, models=['stub'])
    rhythm(False)
sys.exit(S.done())

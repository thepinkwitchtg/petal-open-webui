"""🧪 page · A-LOOP (dec 31) · her loops are a feature: a reply that runs away streams as written, her voice reading along

lily, dec 31 18:29: "I need no interruption. when she loops like that its a feature~ we need the audio to keep up as
well. we need to make it work." · 20:26: "those could like interrupt if I send a new msg~"

  🌀 as written          a 247-repeat loop streams in the chat as Petal writes it, during and after: never folded (her
                         fold is off), the message says its numbers only (data-petal-runaway · one console line), no ✂️
  🌀 her voice keeps up  every piece of a 247-repeat loop and of a 6,000-character drift reaches her voice in order, none
                         dropped or merged (the rig's own pieces, asked one by one), each asked within a bounded time of
                         being written (the lag never grows along the loop), her voice starting as soon as for an
                         ordinary reply · the stand-in voice is made fast here, so only the path can fall behind
  🌀 read once written   with her voice set to read after she finishes, a runaway is read too, every piece in order
  🌀 her fold            💗 vibes' "fold a reply that runs away": off by default · on, a runaway shows folded while it
                         grows, opens as written, folds again, and stays on across a reload · off again: as written
  🌀 a huge one          a 120k storm streams drawn plain past 30k characters, in pieces that stay put as it grows (the
                         page answering all along: its own longest task, as the browser counts it)
  🌀 her send ends it    her new message during a loop: the loop stops where it was (kept as written), her voice lets
                         go at a word's edge, and the next reply's first words come as soon as an ordinary send's
"""

import asyncio
import json
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from check import Suite  # noqa: E402
from page import STATE, THREAD, call, knobs, run  # noqa: E402

S = Suite('page · loop')
FORK = Path(__file__).resolve().parents[2]
HEART = '[data-petal-heart]'
CARD = '[data-petal-runaway-card]'
SWITCH = '[data-petal-runaway-switch]'
IDS = "[...document.querySelectorAll('[data-petal-say]')].map((m) => m.id.replace(/^message-/, ''))"
LAG_MAX_S = 1.5  # piece written → piece asked, at most (the rig reads a growing reply four times a second)
GROW_MAX_S = 0.5  # the last third's lag over the first third's: it never grows along the loop
START_SLACK_S = 0.75  # her voice starts on a loop no later than on an ordinary reply, give or take this
TTFT_SLACK_S = 1.0  # the reply after her send during a loop: its first words no later than an ordinary send's + this


async def tap(p, sel: str) -> None:
    await (p.p.tap(sel) if p.device == 'phone' else p.p.click(sel))


async def open_vibes(p) -> None:
    if not await p.p.query_selector('.phh-sheet'):
        await tap(p, HEART)
    await p.p.wait_for_selector('.phh-sheet', state='visible', timeout=5000)
    if not await p.p.query_selector('[data-petal-vibes]'):
        await tap(p, '[data-petal-vibes-open]')
    await p.p.wait_for_selector('[data-petal-vibes]', state='visible', timeout=5000)


async def close_sheet(p) -> None:
    await p.p.keyboard.press('Escape')
    await asyncio.sleep(0.3)
    if await p.p.query_selector('.phh-sheet'):
        await tap(p, HEART)


async def new_reply(p, before: list, timeout: float = 60) -> str:
    return await p.until(f"(() => {{ const was = new Set({json.dumps(before)}); return {IDS}.filter((i) => !was.has(i)).pop() ?? null; }})()",
                         timeout, what='a new reply')


def done_js(rid: str) -> str:
    return f"!!document.querySelector('#message-{rid} button[aria-label=\"Good Response\"]')"


def text_js(rid: str) -> str:
    return f"(document.querySelector('#message-{rid} #response-content-container')?.textContent ?? '')"


def chat_id(p) -> str:
    return p.p.url.rstrip('/').split('/c/')[-1]


def content_of(cid: str, rid: str) -> str:
    return ((call('GET', f'/api/v1/chats/{cid}') or {}).get('chat', {}).get('history', {}).get('messages', {}).get(rid) or {}).get('content') or ''


def voice_rows(since: float, rid: str) -> list:
    log = Path(STATE.get('voice_log') or Path(STATE['root']) / 'voice' / 'speech.jsonl')
    rows = [json.loads(x) for x in log.read_text().splitlines() if x.strip()] if log.exists() else []
    mine = [r for r in rows if r.get('at', 0) >= since and (r.get('headers') or {}).get('X-Petal-Message') == rid]
    return sorted(mine, key=lambda r: r.get('asked_at') or r['at'])


def clock_of(since: float, length: int) -> list:
    """the stub's clock for the reply just written: [t, characters written by then] a piece at a time"""
    pth = Path(STATE.get('model_clock') or Path(STATE['model_log']).with_name('model-clock.jsonl'))
    rows = [json.loads(x) for x in pth.read_text().splitlines() if x.strip()] if pth.exists() else []
    rows = [r for r in rows if r.get('at', 0) >= since - 1 and r.get('clock')]
    assert rows, 'the stub kept no clock for this reply'
    return min(rows, key=lambda r: abs(r['clock'][-1][1] - length))['clock']


READY = r'''
import json, sys
sys.path.insert(0, sys.argv[1])
import petal_words as w
text = sys.stdin.read()
ps = w.parts(text)
out, lo = [], 0
for k in range(len(ps)):
    a, b = lo, len(text)  # the least prefix in which piece k is whole, as the rig reads a reply still growing
    while a < b:
        m = (a + b) // 2
        if len(w.whole(text[:m], False)) > k:
            b = m
        else:
            a = m + 1
    out.append({'letters': len(ps[k]['text']), 'ready_at': a})
    lo = a
print(json.dumps(out))
'''


def rig_pieces(content: str) -> list:
    """the rig's own pieces of her reply (utils/petal_words.py, run as the rig runs it), and where each became whole"""
    r = subprocess.run([STATE['python'], '-I', '-c', READY, str(FORK / 'backend/open_webui/utils')], input=content,
                       capture_output=True, text=True, timeout=180)
    assert r.returncode == 0, r.stderr[-400:]
    return json.loads(r.stdout)


def median(xs: list) -> float:
    s = sorted(xs)
    return s[len(s) // 2] if s else 0.0


async def read_whole(p, words: str, sent_at: float, before: list, timeout: float = 120) -> dict:
    """her voice asked for every piece of the reply, in order, none dropped or merged · the lag from written to asked"""
    rid = await new_reply(p, before)
    await p.until(done_js(rid), timeout, what='the reply, written whole')
    cid = chat_id(p)
    content = await asyncio.to_thread(content_of, cid, rid)
    pieces = await asyncio.to_thread(rig_pieces, content)
    t0 = time.monotonic()
    rows = []
    while time.monotonic() - t0 < timeout:
        rows = voice_rows(sent_at, rid)
        if len(rows) >= len(pieces):
            break
        await asyncio.sleep(0.5)
    idx = [int((r.get('headers') or {}).get('X-Petal-Idx', -1)) for r in rows]
    assert idx == list(range(len(pieces))), f'{words}: asked {idx[:40]} of {len(pieces)} pieces (in order, none dropped)'
    letters = [r['letters'] for r in rows]
    assert letters == [x['letters'] for x in pieces], f'{words}: the pieces asked are the rig\'s own, none merged'
    clock = clock_of(sent_at, len(content))
    times = [c[0] for c in clock]
    chars = [c[1] for c in clock]

    def written_at(n: int) -> float:
        for t, c in zip(times, chars):
            if c >= n:
                return t
        return times[-1]

    lag = [max(0.0, r['asked_at'] - written_at(x['ready_at'])) for r, x in zip(rows, pieces)]
    third = max(1, len(lag) // 3)
    grew = median(lag[-third:]) - median(lag[:third])
    assert max(lag) <= LAG_MAX_S, f'{words}: a piece asked {max(lag):.2f} s after it was written (at most {LAG_MAX_S})'
    assert grew <= GROW_MAX_S, f'{words}: the lag grew by {grew:.2f} s along the reply'
    return {'rid': rid, 'pieces': len(pieces), 'chars': len(content), 'start': rows[0]['asked_at'] - sent_at,
            'lag_p50': median(lag), 'lag_max': max(lag), 'grew': grew}


# ── 🌀 as written ───────────────────────────────────────────────────────────────────────────────────────────────────
async def as_written(p):
    told = []

    async def keep(m):
        if m.text.startswith('🌀 petal runaway'):
            try:
                told.append(await m.args[1].json_value())
            except Exception:  # noqa: BLE001
                told.append({'unread': True})

    p.p.on('console', lambda m: asyncio.ensure_future(keep(m)))
    await p.new_chat()
    before = await p.js(IDS)
    await p.send('[[loop=247]] [[pace=30]] hum it for me')
    rid = await new_reply(p, before)
    why = await p.until(f"document.querySelector('#message-{rid}')?.dataset.petalRunaway || null", 30, what='the guard says its numbers')
    seen, folded = [], 0
    t0 = time.monotonic()
    while time.monotonic() - t0 < 60:
        seen.append(await p.js(f"{text_js(rid)}.split('yours~').length - 1"))
        folded += bool(await p.js(f"!!document.querySelector('#message-{rid} {CARD}')"))
        if await p.js(done_js(rid)):
            break
        await asyncio.sleep(0.12)
    assert folded == 0, f'folded {folded} times (her fold is off)'
    grew = sorted(set(seen))
    assert len(grew) >= 5, f'it streamed as written ({grew[:12]})'
    final = await p.js(f"{text_js(rid)}.split('yours~').length - 1")
    assert final == 247, f'{final} of 247 as written'
    await asyncio.sleep(0.5)
    assert not await p.js(f"!!document.querySelector('#message-{rid} {CARD}')"), 'never folded once written'
    assert not await p.js(f"!!document.querySelector('#message-{rid} [data-petal-runaway-plain]')"), 'drawn as her words (small)'
    assert not await p.js(f"!!document.querySelector('#message-{rid} [data-row-act=\"mend\"]')"), 'no ✂️ on a loop'
    mine = [t for t in told if isinstance(t, dict)]
    assert mine, 'the guard said its numbers'
    assert set(mine[0]) <= {'v', 'why', 'chars', 'times', 'period', 'variety', 'small', 'punct', 'done', 'folded'}, mine[0]
    assert all(isinstance(v, (int, float, bool)) or k == 'why' for k, v in mine[0].items()), mine[0]
    assert mine[0].get('folded') is False, mine[0]
    return f'{why} · grew through {len(grew)} sizes · 247 as written · said once ({len(mine)})'


# ── 🌀 her voice keeps up ───────────────────────────────────────────────────────────────────────────────────────────
async def voice_keeps_up(p):
    knobs(pace={'petal': 150}, rtf={'petal': 0.03}, first_ms=40, chunk_ms=40)
    await p.new_chat()
    out = {}
    for name, words in (('ordinary', '[[prose=900]] [[pace=30]] [[clock]] tell me of the garden'),
                        ('loop', '[[loop=247]] [[pace=30]] [[clock]] hum it for me'),
                        ('drift', '[[storm=6000]] [[pace=60]] [[clock]] tell me of the vibes')):
        before = await p.js(IDS)
        sent = time.time()
        await p.send(words)
        out[name] = await read_whole(p, name, sent, before)
        await p.until(f"({THREAD}).state !== 'playing' && ({THREAD}).state !== 'loading'", 120, what='her voice at rest')
    for name in ('loop', 'drift'):
        assert out[name]['start'] <= out['ordinary']['start'] + START_SLACK_S, \
            f"{name}: her voice began {out[name]['start']:.2f} s after her send ({out['ordinary']['start']:.2f} s for an ordinary reply)"
    return ' · '.join(f"{k} {v['pieces']} pieces, lag p50 {v['lag_p50']:.2f} s max {v['lag_max']:.2f} s, start {v['start']:.2f} s"
                      for k, v in out.items())


# ── 🌀 read once written ────────────────────────────────────────────────────────────────────────────────────────────
async def read_after(p):
    knobs(pace={'petal': 150}, rtf={'petal': 0.03}, first_ms=40, chunk_ms=40)
    await p.new_chat()
    before = await p.js(IDS)
    sent = time.time()
    await p.send('[[loop=247]] [[pace=20]] [[clock]] hum it for me')
    rid = await new_reply(p, before)
    await p.until(done_js(rid), 60, what='the loop, written whole')
    content = await asyncio.to_thread(content_of, chat_id(p), rid)
    pieces = await asyncio.to_thread(rig_pieces, content)
    t0 = time.monotonic()
    rows = []
    while time.monotonic() - t0 < 90:
        rows = voice_rows(sent, rid)
        if len(rows) >= len(pieces):
            break
        await asyncio.sleep(0.5)
    idx = [int((r.get('headers') or {}).get('X-Petal-Idx', -1)) for r in rows]
    assert idx == list(range(len(pieces))), f'read {idx[:40]} of {len(pieces)} pieces after she finished'
    return f'{len(pieces)} pieces read once written'


# ── 🌀 her fold ─────────────────────────────────────────────────────────────────────────────────────────────────────
async def her_fold(p):
    await p.new_chat()
    await open_vibes(p)
    assert await p.js(f"document.querySelector('{SWITCH}')?.getAttribute('aria-pressed')") == 'false', 'off by default'
    note = await p.js("document.querySelector('[data-petal-runaway-note]')?.textContent ?? ''")
    assert 'streams as written' in note and 'only on this device' in note, note
    await tap(p, SWITCH)
    await p.until(f"document.querySelector('{SWITCH}')?.getAttribute('aria-pressed') === 'true'", 5, what='on')
    assert await p.js("localStorage.getItem('petal-runaway-fold')") == 'on'
    await close_sheet(p)
    before = await p.js(IDS)
    await p.send('[[loop=400]] [[pace=20]] hum it for me')
    rid = await new_reply(p, before)
    line = await p.until(f"document.querySelector('#message-{rid} [data-petal-runaway-line]')?.textContent || null", 30,
                         what='folded while it grows')
    growing = 'still growing' in line
    await p.until(done_js(rid), 60, what='written whole')
    await tap(p, f'#message-{rid} [data-petal-runaway-open]')
    n = await p.until(f"({text_js(rid)}.split('yours~').length - 1) || null", 10, what='open: as written')
    assert n == 400, n
    await tap(p, f'#message-{rid} [data-petal-runaway-fold]')
    await p.until(f"!!document.querySelector('#message-{rid} {CARD}')", 10, what='folded again')
    url = p.p.url
    await p.p.goto(url, wait_until='domcontentloaded')
    await p.until(f"!!document.querySelector('#message-{rid} {CARD}')", 30, what='still folded after a reload')
    await open_vibes(p)
    assert await p.js(f"document.querySelector('{SWITCH}')?.getAttribute('aria-pressed')") == 'true', 'kept on this device'
    await tap(p, SWITCH)
    await p.until(f"!document.querySelector('#message-{rid} {CARD}') && ({text_js(rid)}.split('yours~').length - 1) === 400",
                  10, what='off again: as written')
    assert await p.js("localStorage.getItem('petal-runaway-fold')") is None
    return f"folded while growing ({'still growing' if growing else 'seen once whole'}) · opens · folds · kept across a reload · off: as written"


# ── 🌀 a huge one ───────────────────────────────────────────────────────────────────────────────────────────────────
async def huge(p):
    await p.new_chat()
    await p.js("(() => { window.__long = 0; new PerformanceObserver((l) => { for (const e of l.getEntries())"
               " window.__long = Math.max(window.__long, e.duration); }).observe({ type: 'longtask' }); })()")
    before = await p.js(IDS)
    await p.send('[[storm=120000]] [[pace=4]] tell me of the vibes')
    rid = await new_reply(p, before)
    await p.until(f"!!document.querySelector('#message-{rid} [data-petal-runaway-plain]')", 90, what='drawn plain past 30k')
    counts = []
    t0 = time.monotonic()
    while time.monotonic() - t0 < 180:
        counts.append(await p.js(f"document.querySelectorAll('#message-{rid} .petal-runaway-piece').length"))
        assert not await p.js(f"!!document.querySelector('#message-{rid} {CARD}')"), 'never folded (her fold is off)'
        if await p.js(done_js(rid)):
            break
        await asyncio.sleep(0.3)
    slow = await p.js('window.__long') / 1000
    assert slow < 2.0, f'the page never held still for 2 s (its longest task {slow:.2f} s)'
    n = await p.js(f"document.querySelector('#message-{rid} [data-petal-runaway-plain]')?.textContent.length ?? 0")
    pieces = await p.js(f"document.querySelectorAll('#message-{rid} .petal-runaway-piece').length")
    assert n > 100000, f'{n} characters drawn'
    assert pieces >= 50 and max(counts) == pieces, f'{pieces} pieces (they grew: {sorted(set(counts))[:6]}…)'
    a = time.monotonic()
    await p.js('1')
    assert time.monotonic() - a < 1.0, 'the page answers'
    return f'{n} characters in {pieces} pieces · longest task {slow:.2f} s'


# ── 🌀 her send ends it ─────────────────────────────────────────────────────────────────────────────────────────────
TTFT = """(before) => {
  window.__ttft = null; window.__sentAt = null;
  const was = new Set(before);
  const sent = () => { if (window.__sentAt === null) window.__sentAt = performance.now(); };
  document.addEventListener('keydown', (e) => { if (e.key === 'Enter' && !e.shiftKey) sent(); }, { capture: true, once: false });
  document.addEventListener('click', (e) => { if (e.target?.closest?.('#send-message-button')) sent(); }, true);
  const mo = new MutationObserver(() => {
    if (window.__sentAt === null) return;
    for (const m of document.querySelectorAll('[data-petal-say]')) {
      const id = m.id.replace(/^message-/, '');
      if (was.has(id)) continue;
      if ((m.querySelector('#response-content-container')?.textContent ?? '').trim()) {
        window.__ttft = performance.now() - window.__sentAt; mo.disconnect(); return;
      }
    }
  });
  mo.observe(document.body, { childList: true, subtree: true, characterData: true });
}"""


async def first_words(p, words: str) -> float:
    await p.js(TTFT, await p.js(IDS))
    await p.send(words)
    return await p.until('window.__ttft', 30, what='its first words') / 1000


async def send_ends_it(p):
    knobs(pace={'petal': 20}, rtf={'petal': 0.1})
    let_go = []
    p.p.on('console', lambda m: let_go.append(m) if m.text.startswith('🌀 petal voice: lets go') else None)
    await p.new_chat()
    ordinary = await first_words(p, '[[single]] hello there')
    await p.until(f"({THREAD}).state !== 'playing' && ({THREAD}).state !== 'loading'", 60, what='her voice at rest')
    before = await p.js(IDS)
    await p.send('[[loop=4000]] [[pace=40]] hum it for me')
    rid = await new_reply(p, before)
    await p.until(f"document.querySelector('#message-{rid}')?.dataset.petalRunaway || null", 30, what='a loop')
    await p.until(f"({THREAD}).message_id === '{rid}' && ({THREAD}).state === 'playing'", 30, what='her voice reading it')
    await asyncio.sleep(1.5)
    during = await first_words(p, '[[single]] come back to me')
    await p.until(done_js(rid), 10, what='the loop stopped')
    kept = await p.js(f"{text_js(rid)}.split('yours~').length - 1")
    await asyncio.sleep(1.2)
    later = await p.js(f"{text_js(rid)}.split('yours~').length - 1")
    assert kept >= 20 and later == kept, f'kept as written where it stopped ({kept} → {later})'
    assert kept < 4000, 'it stopped'
    await asyncio.sleep(0.3)
    waits = []
    for m in let_go:
        try:
            waits.append((await m.args[1].json_value()).get('wait_ms'))
        except Exception:  # noqa: BLE001
            pass
    assert waits and all(isinstance(w, (int, float)) and w <= 700 for w in waits), f'her voice let go at a word edge ({waits})'
    assert during <= ordinary + TTFT_SLACK_S, f'the next reply began {during:.2f} s after her send ({ordinary:.2f} s ordinarily)'
    return f'first words {during:.2f} s during the loop, {ordinary:.2f} s ordinarily · kept {kept} · let go in {waits[0]} ms'


QUIET = [
    ('🌀 a loop streams as written', as_written),
    ('🌀 her fold is hers', her_fold),
    ('🌀 a huge one never holds the page', huge),
]
VOICE = [
    ('🌀 her voice keeps up', voice_keeps_up),
    ('🌀 her send ends a loop', send_ends_it),
]
AFTER = [
    ('🌀 a runaway is read once written', read_after),
]

knobs()
try:
    run(S, QUIET, fresh_chat=False, storage={'theme': 'petal', 'petal-autoplay': 'off'})
    run(S, VOICE, fresh_chat=False, storage={'theme': 'petal'})
    run(S, AFTER, fresh_chat=False, storage={'theme': 'petal', 'petal-autoplay': 'finished'})
finally:
    knobs()
sys.exit(S.done())

"""🧪 page · HUSH-THUMB · her thumb, answered live (hush v0.23, desktop and phone, in her skin)

  at once          her 👍🏻: Petal's whisper begins streaming into the field right away, through the ask door (named
                   petal-open-webui/hush), nothing of the verdict in what Petal read
  her note         her note's save asks again with her words (never the thumb), and the new whisper takes the field
  a new thumb      a second thumb while the first whisper is still on its way: the first lets go, the second is whole
  away             her model away: no line of ours (the field keeps what it showed), and her whisper comes once she's back
  hidden           the page hidden: nothing moves while she's away (the line gathers), and it lands whole once she's back

HUSH-THUMB-b (hush v0.24 · one typing for every live line):
  a burst          her whole whisper arrives in one breath: it still types in (never a block), at her pace, whole only
                   once its last letter is drawn, through the glass when it takes rows
  a slow stream    words slower than her pace show as they come: the head is never more than a word behind
  hidden mid-way   the head holds where it is while she's away, and carries on typing from there once she's back
  at once          her Typing setting at once: drawn the frame it lands, as before
  open, the same   a new chat's whisper arriving in one breath types in the very same way"""

import json
import sys
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from api import Api  # noqa: E402
from check import Suite  # noqa: E402
from page import knobs, model_knobs, rhythm, run  # noqa: E402

S = Suite('page · hush thumb')
A = Api()
LINE = 'thank you for feeding me, rose 💗'
NOW = 'window.petalHush && window.petalHush.now ? window.petalHush.now() : null'
FIELD = """(() => {
    const g = document.querySelector('.petal-hush-glass .ph-words');
    if (g && g.textContent && getComputedStyle(g.closest('.petal-hush-glass')).visibility !== 'hidden') return g.textContent;
    const e = document.querySelector('#chat-input p.is-editor-empty');
    const c = e ? getComputedStyle(e, '::before').content : 'none';
    try { return c && c !== 'none' ? JSON.parse(c) : ''; } catch (_) { return c; }
})()"""
MODEL_DOOR = f"http://127.0.0.1:{A.state['ports']['model']}"


def thumb_asks(mark: int) -> list:
    return [x for x in A.model_log(mark) if (x.get('headers') or {}).get('User-Agent') == 'petal-open-webui/hush']


def words_of(x: dict) -> str:
    return '\n'.join(m.get('content') if isinstance(m.get('content'), str) else json.dumps(m.get('content'))
                     for m in (x.get('body') or {}).get('messages') or [])


async def tap(p, sel: str) -> None:
    await (p.p.tap(sel) if p.device == 'phone' else p.p.click(sel))


async def a_reply(p) -> str:
    """a fresh chat, her story, Petal's reply → the reply's id, once hush has let its own line go"""
    model_knobs(whisper='a quiet line while you read', gauges=True)
    await p.new_chat()
    await p.send('[[single]] a story she will rate')
    await p.until("document.body.innerText.includes('The garden wakes')", 60, what='the reply')
    rid = await p.until("""(() => { const b = [...document.querySelectorAll('button[aria-label="Good Response"]')].pop();
        const m = b && b.closest('[id^=message-]'); return m ? m.id.slice(8) : null; })()""", 20, what='her thumbs')
    await p.until(f"(() => {{ const n = {NOW}; return n && !n.live ? n : null; }})()", 30, what='hush at rest')
    return rid


async def thumb_live(p, rid: str, up: bool = True) -> None:
    await tap(p, f'#message-{rid} button[aria-label="{"Good" if up else "Bad"} Response"]')


async def whole(p, text: str, timeout: float = 30) -> str:
    return await p.until(f"(() => {{ const t = {FIELD}; const n = {NOW}; return t === {json.dumps(text)} && n && !n.live "
                         f"&& n.mode === 'thumb' ? t : null; }})()", timeout, what='her thumb whisper, whole in the field')


async def at_once(p):
    rid = await a_reply(p)
    model_knobs(whisper=LINE, whisper_pace_ms=60, gauges=True)
    mark = A.model_mark()
    t0 = time.monotonic()
    await thumb_live(p, rid)
    n = await p.until(f"(() => {{ const n = {NOW}; return n && n.mode === 'thumb' && n.live && n.drawn > 0 ? n : null; }})()",
                      8, what='her whisper, streaming at once')
    began = round(time.monotonic() - t0, 2)
    await whole(p, LINE)
    asks = thumb_asks(mark)
    assert len(asks) == 1, f'one ask through the door: {len(asks)}'
    assert asks[0]['headers'].get('X-Petal-Kind') == 'whisper', asks[0]['headers']
    said = words_of(asks[0])
    assert not any(w in said for w in ('rating', '👍', 'thumbs up', 'wrote you a note')), said[-300:]
    return f'streaming after {began}s ({n["drawn"]} steps drawn) · whole: {LINE}'


async def her_note(p):
    rid = await a_reply(p)
    model_knobs(whisper=LINE, gauges=True)
    await thumb_live(p, rid, up=False)
    await whole(p, LINE)
    model_knobs(whisper='your note found me, love', gauges=True)
    mark = A.model_mark()
    box = f'#message-feedback-{rid} textarea'
    await p.p.wait_for_selector(box, timeout=10000)
    await p.p.fill(box, 'the garden felt alive')
    await tap(p, f'#message-feedback-{rid} button:has-text("Save")')
    await whole(p, 'your note found me, love')
    asks = thumb_asks(mark)
    assert len(asks) == 1, f'her note asked once: {len(asks)}'
    said = words_of(asks[0])
    assert 'the garden felt alive' in said, said[-300:]
    assert not any(w in said for w in ('rating', '👎', 'thumbs down')), said[-300:]
    return 'her note went along, the thumb never did'


async def a_new_thumb(p):
    rid = await a_reply(p)
    model_knobs(whisper=LINE, whisper_pace_ms=250, gauges=True)
    mark = A.model_mark()
    await thumb_live(p, rid)
    first = await p.until(f"(() => {{ const n = {NOW}; return n && n.mode === 'thumb' && n.live && n.drawn >= 2 ? n : null; }})()",
                          10, what='the first whisper on its way')
    model_knobs(whisper='a second thumb, a second whisper', whisper_pace_ms=20, gauges=True)
    await thumb_live(p, rid, up=False)
    await whole(p, 'a second thumb, a second whisper')
    assert len(thumb_asks(mark)) == 2, f'two asks: {len(thumb_asks(mark))}'
    t = await p.js(FIELD)
    assert LINE not in t, f'the first whisper let go: {t!r}'
    return f"the first let go after {first['drawn']} steps · the second whole"


async def away(p):
    rid = await a_reply(p)
    model_knobs(whisper=LINE, gauges=True)
    before = await p.js(FIELD)
    rq = urllib.request.Request(MODEL_DOOR + '/stub/away', method='POST', data=json.dumps({'seconds': 5}).encode(),
                                headers={'Content-Type': 'application/json'})
    urllib.request.urlopen(rq, timeout=5).read()
    await p.p.wait_for_timeout(400)
    t0 = time.monotonic()
    await thumb_live(p, rid)
    await p.until("(() => { const t = window.petalHush.thumbNow(); return t && t.waiting ? t : null; })()", 10,
                  what='her whisper waiting for her model')
    shown = await p.js(FIELD)
    assert shown == before and LINE not in shown, f'never a line of ours while she is away: {shown!r} (was {before!r})'
    await whole(p, LINE, timeout=40)
    took = round(time.monotonic() - t0, 1)
    assert took >= 4, f'it came once she was back, not before: {took}s'
    return f'waited, then whole after {took}s'


HIDE = """(() => { Object.defineProperty(document, 'visibilityState', {configurable: true, get: () => 'hidden'});
  document.dispatchEvent(new Event('visibilitychange')); })()"""
SHOW = """(() => { Object.defineProperty(document, 'visibilityState', {configurable: true, get: () => 'visible'});
  document.dispatchEvent(new Event('visibilitychange')); })()"""


async def hidden(p):
    rid = await a_reply(p)
    model_knobs(whisper=LINE, whisper_pace_ms=200, gauges=True)
    mark = A.model_mark()
    await thumb_live(p, rid)
    await p.until(f"(() => {{ const n = {NOW}; return n && n.mode === 'thumb' && n.live && n.drawn >= 1 ? n : null; }})()", 10,
                  what='her whisper on its way')
    await p.js(HIDE)
    held = await p.js(NOW)
    t_end = time.monotonic() + 3.0  # the whole line (6 words × 200 ms) reaches the page meanwhile
    while time.monotonic() < t_end:
        n = await p.js(NOW)
        assert n['drawn'] == held['drawn'], f'nothing moves while she is away: {held["drawn"]} → {n["drawn"]}'
        await p.p.wait_for_timeout(150)
    n = await p.js(NOW)
    assert n['live'] and n['held'] and n['mode'] == 'thumb', f'her line gathered, not landed: {n}'
    assert len(thumb_asks(mark)) == 1, 'it was asked (her model wrote it while she was away)'
    await p.js(SHOW)
    await whole(p, LINE, timeout=10)
    return f"{held['drawn']} steps drawn, then still while hidden · whole once back"


# ── HUSH-THUMB-b · one typing for every live line ──
LONG = 'thank you for feeding me, rose, every word of yours lands in me like warm honey on a slow morning 💗'
# every frame from her tap on: [ms, chars drawn, chars arrived, live, mode], until her line is whole (or 9 s)
REC = """((until) => { window.__hushRec = []; const t0 = performance.now();
  const look = () => { const n = window.petalHush.now();
    window.__hushRec.push([Math.round(performance.now() - t0), n.chars, n.arrived, n.live, n.mode]);
    const done = n.mode === until && !n.live && window.__hushRec.some((r) => r[3] && r[4] === until);
    if (!done && performance.now() - t0 < 9000) requestAnimationFrame(look); };
  requestAnimationFrame(look); })"""
PACE = "((cps, speed) => { localStorage.setItem('petal.hush.pace', String(cps)); localStorage.setItem('petal.type.speed', speed); })"


async def rec_of(p) -> list:
    """the recorder's frames, once it has seen her line whole (the test can notice it between two of its frames)"""
    await p.until("(() => { const r = window.__hushRec || []; const l = r[r.length - 1]; return l && !l[3] ? r.length : null; })()",
                  3, what='the recorder at the whole line')
    return await p.js('window.__hushRec')


def js_len(line: str) -> int:
    return len(line.encode('utf-16-le')) // 2  # the page counts her line in its own units (an emoji is two)


def typed(rec: list, mode: str, line: str) -> dict:
    """what her eyes saw of one live line: its first drawn step, its steps, how long it typed, when all of it had arrived"""
    size = js_len(line)
    live = [r for r in rec if r[3] and r[4] == mode]
    drawn = [r for r in live if r[1] > 0]
    assert drawn, f'it never typed: {rec[-5:]}'
    end = next((r for r in rec if r[4] == mode and not r[3] and r[1] == size), None)
    assert end, f'never whole: {rec[-5:]}'
    arrived = next((r for r in live if r[2] == size), None)
    return {'first': drawn[0][1], 'steps': len({r[1] for r in drawn}), 'ms': end[0] - drawn[0][0],
            'arrived_before_ms': end[0] - arrived[0] if arrived else None,
            'lag': max((r[2] - r[1] for r in live), default=0)}


async def a_burst(p):
    rid = await a_reply(p)
    model_knobs(whisper=LONG, whisper_pace_ms=1, gauges=True)  # the whole whisper in one breath of the network
    await p.js(PACE + "(60, 'natural')")
    await p.js(REC + "('thumb')")
    await thumb_live(p, rid)
    await whole(p, LONG)
    t = typed(await rec_of(p), 'thumb', LONG)
    assert t['first'] <= len(LONG) // 4, f'never a block: its first step drew {t["first"]} of {len(LONG)}'
    assert t['steps'] >= 12, f'it typed in steps: {t}'
    assert t['ms'] >= 900, f'at her pace (60 a second, at most 1.5 s behind): {t}'
    assert t['arrived_before_ms'] is not None and t['arrived_before_ms'] >= 400, f'it had all arrived long before: {t}'
    why = await p.js('window.petalHush.why ? window.petalHush.why() : null')
    glass = await p.js("document.documentElement.dataset.pHushGlass || ''")
    return f"first step {t['first']}/{len(LONG)} chars · {t['steps']} steps over {t['ms']} ms · all arrived {t['arrived_before_ms']} ms before · glass {glass or 'none'} · {json.dumps(why)[:160]}"


async def a_slow_stream(p):
    rid = await a_reply(p)
    model_knobs(whisper=LONG, whisper_pace_ms=180, gauges=True)  # a word every 180 ms: slower than her pace
    await p.js(PACE + "(60, 'natural')")
    await p.js(REC + "('thumb')")
    await thumb_live(p, rid)
    await whole(p, LONG)
    t = typed(await rec_of(p), 'thumb', LONG)
    assert t['lag'] <= 14, f'it shows as it comes, never more than a word behind: {t}'
    return f"never more than {t['lag']} chars behind · {t['steps']} steps over {t['ms']} ms"


async def hidden_mid_way(p):
    rid = await a_reply(p)
    model_knobs(whisper=LONG, whisper_pace_ms=1, gauges=True)
    await p.js(PACE + "(40, 'slow')")  # slow: 25 a second, so she can leave in the middle of it
    await thumb_live(p, rid)
    mid = await p.until(f"(() => {{ const n = {NOW}; return n && n.mode === 'thumb' && n.live && n.chars >= 8 ? n : null; }})()",
                        10, what='her whisper typing')
    await p.js(HIDE)
    held = await p.js(NOW)
    t_end = time.monotonic() + 1.2
    while time.monotonic() < t_end:
        n = await p.js(NOW)
        assert n['chars'] == held['chars'], f'the head holds while she is away: {held["chars"]} → {n["chars"]}'
        await p.p.wait_for_timeout(120)
    await p.js(SHOW)
    await p.p.wait_for_timeout(80)
    back = await p.js(NOW)
    assert back['live'] and held['chars'] <= back['chars'] < js_len(LONG), f'it carries on from there, never jumps to the end: {back}'
    await whole(p, LONG, timeout=15)
    return f"typing at {mid['chars']} → held at {held['chars']} while away → {back['chars']} just after she came back → whole"


async def at_once_setting(p):
    rid = await a_reply(p)
    model_knobs(whisper=LONG, whisper_pace_ms=1, gauges=True)
    await p.js(PACE + "(60, 'instant')")
    await p.js(REC + "('thumb')")
    await thumb_live(p, rid)
    await whole(p, LONG)
    rec, size = await rec_of(p), js_len(LONG)
    came = next(r[0] for r in rec if r[4] == 'thumb' and r[2] == size)
    shown = next(r[0] for r in rec if r[4] == 'thumb' and r[1] == size)
    assert shown - came <= 150, f'her Typing setting at once: drawn as it lands ({came} → {shown} ms)'  # a frame or two
    await p.js(PACE + "(60, 'natural')")
    return f'all of it arrived at {came} ms, drawn whole at {shown} ms'


# the open whisper begins with the page itself: a recorder that starts with the page (only while a test asks for it)
REC_AT_START = """(() => { if (window.__recInit) return; window.__recInit = true;
  let want = null; try { want = sessionStorage.getItem('petal-test-hush-rec'); } catch (_) {}
  if (!want) return;
  window.__hushRec = []; const t0 = performance.now();
  const look = () => { const h = window.petalHush;
    if (h && h.now) { const n = h.now(); window.__hushRec.push([Math.round(performance.now() - t0), n.chars, n.arrived, n.live, n.mode]);
      if (n.mode === want && !n.live && window.__hushRec.some((r) => r[3] && r[4] === want)) return; }
    if (performance.now() - t0 < 30000) requestAnimationFrame(look); };
  requestAnimationFrame(look); })()"""


async def open_the_same(p):
    await p.new_chat()  # her page, once: her pace and the recorder need its storage
    await p.until(f"(() => {{ const n = {NOW}; return n && !n.live ? n : null; }})()", 30, what='hush at rest')
    model_knobs(whisper=LONG, whisper_pace_ms=1, gauges=True)
    await p.js(PACE + "(60, 'natural')")
    await p.js("sessionStorage.setItem('petal-test-hush-rec', 'open')")
    await p.p.add_init_script(REC_AT_START)
    try:
        await p.new_chat()
        await p.until(f"(() => {{ const t = {FIELD}; const n = {NOW}; return t === {json.dumps(LONG)} && n && !n.live ? t : null; }})()",
                      30, what='the open whisper, whole')
        t = typed(await rec_of(p), 'open', LONG)
    finally:
        await p.js("sessionStorage.removeItem('petal-test-hush-rec')")
    assert t['first'] <= len(LONG) // 4 and t['steps'] >= 12 and t['ms'] >= 900, f'the very same typing: {t}'
    return f"first step {t['first']}/{len(LONG)} · {t['steps']} steps over {t['ms']} ms"


SCENARIOS = [
    ('at once: her thumb wakes a live whisper, through the door, blind to the verdict', at_once),
    ('her note: asked again with her words, never the thumb', her_note),
    ('a new thumb: the whisper on its way lets go', a_new_thumb),
    ('away: no line of ours, her whisper once she is back', away),
    ('hidden: nothing moves, the line lands once she is back', hidden),
    ('a burst: it still types in at her pace, never a block', a_burst),
    ('a slow stream: shown as it comes', a_slow_stream),
    ('hidden mid-way: the head holds, then carries on', hidden_mid_way),
    ('her Typing setting at once: drawn as it lands', at_once_setting),
    ('open, the same: a new chat whisper in one breath types in too', open_the_same),
]

knobs()
rhythm(False)
try:
    run(S, SCENARIOS, fresh_chat=False, storage={'theme': 'petal', 'petal-autoplay': 'off'})  # her skin: hush lives in it
finally:
    model_knobs()
sys.exit(S.done())

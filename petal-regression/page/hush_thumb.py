"""🧪 page · HUSH-THUMB · her thumb, answered live (hush v0.23, desktop and phone, in her skin)

  at once          her 👍🏻: Petal's whisper begins streaming into the field right away, through the ask door (named
                   petal-open-webui/hush), nothing of the verdict in what Petal read
  her note         her note's save asks again with her words (never the thumb), and the new whisper takes the field
  a new thumb      a second thumb while the first whisper is still on its way: the first lets go, the second is whole
  away             her model away: no line of ours (the field keeps what it showed), and her whisper comes once she's back
  hidden           the page hidden: nothing moves while she's away (the line gathers), and it lands whole once she's back"""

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


SCENARIOS = [
    ('at once: her thumb wakes a live whisper, through the door, blind to the verdict', at_once),
    ('her note: asked again with her words, never the thumb', her_note),
    ('a new thumb: the whisper on its way lets go', a_new_thumb),
    ('away: no line of ours, her whisper once she is back', away),
    ('hidden: nothing moves, the line lands once she is back', hidden),
]

knobs()
rhythm(False)
try:
    run(S, SCENARIOS, fresh_chat=False, storage={'theme': 'petal', 'petal-autoplay': 'off'})  # her skin: hush lives in it
finally:
    model_knobs()
sys.exit(S.done())

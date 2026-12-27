"""🧪 page · HUSH-THUMB-c · her thumb's whisper lets go (hush v0.25, desktop and phone, in her skin)

her linger's quiet set to hush's shortest (5 s, the pool's linger_after) so the loop's turns can be watched · A-BLOOM
(hush v0.28): a whisper is held at least as long as her voice would take to say it, so a long line (the stand-in's
whisper written from the story) holds past that quiet, and the checks read the hold the loop says (need_s · speak_s):

  it holds, then goes on   her thumb's whisper stays through the quiet like any whisper, then the linger comes (in her
                           chat, after it), and the loop carries on (the next quiet armed, twice as long)
  a new thumb              a second thumb while the first whisper holds: its whisper takes the field and the quiet
                           starts over from it (no linger on the first one's clock)
  no line, the linger      a thumb that brings no line (her model's door failing): the field goes back to the whisper
                           it showed, and the quiet it had goes on (then the linger)
  no line, the reading     a thumb that brings no line while her reply is being read: the reading wait goes on with the
                           time it had left, then the reply whisper
  a reply being written    her thumb on an older reply while Petal writes a newer one: the thumb's whisper shows, and
                           the newer reply still gets its own whisper once she's done (no linger before it) · desktop:
                           an older reply's thumbs show on hover"""

import asyncio
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from api import Api  # noqa: E402
from check import Skip, Suite  # noqa: E402
from page import knobs, model_knobs, rhythm, run  # noqa: E402

S = Suite('page · the thumb lets go')
A = Api()
QUIET = 5  # seconds: hush's shortest linger_after
LINE = 'thank you for feeding me, rose 💗'
SECOND = 'a second thumb, a second whisper'
READ = 'a quiet line while you read'
NOW = '(window.petalHush && window.petalHush.now ? window.petalHush.now() : null)'
LOOP = '(window.petalHush && window.petalHush.loop ? window.petalHush.loop() : null)'
THUMB = '(window.petalHush && window.petalHush.thumbNow ? window.petalHush.thumbNow() : null)'
FIELD = """(() => {
    const g = document.querySelector('.petal-hush-glass .ph-words');
    if (g && g.textContent && getComputedStyle(g.closest('.petal-hush-glass')).visibility !== 'hidden') return g.textContent;
    const e = document.querySelector('#chat-input p.is-editor-empty');
    const c = e ? getComputedStyle(e, '::before').content : 'none';
    try { return c && c !== 'none' ? JSON.parse(c) : ''; } catch (_) { return c; }
})()"""
GATE = {'status': 500}  # her model's door failing: every ask answered 500 before any turn begins


def whisper_asks(mark: int) -> list:
    """every whisper asked of her model since the mark (thumb, linger, reply alike)"""
    return [x for x in A.model_log(mark) if (x.get('headers') or {}).get('X-Petal-Kind') == 'whisper']


async def quick_quiet(p, read_base: float | None = None, read_cps: float | None = None) -> None:
    """her linger's quiet at hush's shortest (the pool's own answer, changed on its way to the page: nothing of the rig's
    hush.json is touched) · read_base / read_cps: the reading wait after her reply"""
    async def fix(route):
        r = await route.fetch()
        data = await r.json()
        data.update(linger=True, linger_after=QUIET, linger_max=3, linger_growth=2, linger_floor_s=0)  # A-HUSH-b · no floor here
        if read_base is not None:
            data['reply_read_base'] = read_base
        if read_cps is not None:
            data['reply_read_cps'] = read_cps
        await route.fulfill(response=r, json=data)
    await p.p.route('**/api/v1/tasks/petal_hush/pool', fix)


async def type_whole(p, text: str) -> None:
    """her words in the field, every letter landed: a burst typed this fast on a fresh page can lose a few letters (seen
    in a full run), so the field is read back and typed again before anything is sent (never half a message)"""
    got = None
    for _ in range(3):
        await p.js("document.querySelector('#chat-input').focus()")
        await p.p.keyboard.press('Control+A')
        await p.p.keyboard.press('Backspace')
        await p.p.keyboard.type(text, delay=2)
        got = await p.js("(document.querySelector('#chat-input')?.innerText ?? '').trim()")
        if got == text:
            return
    raise AssertionError(f'the field never held her whole message: {got!r}')


SENT = "!(document.querySelector('#chat-input')?.textContent ?? '').trim()"


async def leaves(p) -> None:
    """her message left the field · a send that didn't leave (seen once in a full run: her Enter on a fresh chat still
    settling, her words still in the field) gets her click on the arrow, as the harness's own send does"""
    try:
        await p.until(SENT, 3, what='her message sent')
    except TimeoutError:
        await p.js("document.getElementById('send-message-button')?.click()")
        await p.until(SENT, 10, what='her message sent (by the arrow)')


async def say(p, text: str) -> None:
    """her next message, written as she would: the field taken by focus (on the phone a long whisper's glass lies over
    the field and a tap on it writes too, which a pointer test can't see through), then sent"""
    await type_whole(p, text)
    if p.device == 'phone':
        await p.p.tap('#send-message-button')
    else:
        await p.p.keyboard.press('Enter')
    await leaves(p)


async def tap(p, sel: str) -> None:
    await (p.p.tap(sel) if p.device == 'phone' else p.p.click(sel))


REPLY_WHOLE = f"(() => {{ const n = {NOW}; return n && !n.live && n.from === 'reply (petal, as she wrote it)' ? n : null; }})()"
NEWEST = """((k) => { const b = [...document.querySelectorAll('button[aria-label="Good Response"]')];
    const m = b.length >= k && b[b.length - 1].closest('[id^=message-]'); return m ? m.id.slice(8) : null; })"""


async def a_reply(p) -> str:
    """a fresh chat, her story, Petal's reply → the reply's id, once hush's own line for it is whole (the stand-in
    writes it from the chat: her markers make it the story itself, so it's known by where it came from)"""
    model_knobs(whisper=READ, gauges=True)
    await p.new_chat()
    await p.until(f"(() => {{ const n = {NOW}; return n && n.mode === 'open' && !n.live && n.chars > 0 ? n : null; }})()", 30,
                  what='hush settled on the new chat (her open line whole)')  # she writes once the page has settled
    await say(p, '[[single]] a story she will rate')
    await p.until("document.body.innerText.includes('The garden wakes')", 60, what='the reply')
    rid = await p.until(NEWEST + '(1)', 20, what='her thumbs')
    await p.until(REPLY_WHOLE, 40, what='the reply whisper, whole')
    return rid


async def thumb_live(p, rid: str, up: bool = True) -> None:
    await tap(p, f'#message-{rid} button[aria-label="{"Good" if up else "Bad"} Response"]')


async def whole(p, text: str, mode: str = 'thumb', timeout: float = 30) -> dict:
    return await p.until(f"(() => {{ const t = {FIELD}; const n = {NOW}; return t === {json.dumps(text)} && n && !n.live "
                         f"&& n.mode === {json.dumps(mode)} ? n : null; }})()", timeout, what=f'{text!r}, whole in the field')


def held_for(lg: dict, quiet: float) -> float:
    """A-BLOOM · the quiet a whisper is held for: her quiet, or her speaking time for the line when that's longer"""
    return max(quiet, lg.get('speak_s') or 0)


async def lingers(p, timeout: float = 25) -> float:
    """waits for the loop's linger to begin (the field's line comes from 'linger 1') → when it began · a whisper held
    for her speaking time is waited for that long too"""
    lp = await p.js(LOOP)
    lg = (lp or {}).get('linger') or {}
    timeout = max(timeout, (lg.get('need_s') or 0) + 20)
    await p.until(f"(() => {{ const n = {NOW}; return n && (n.from || '').startsWith('linger 1') ? n : null; }})()", timeout,
                  every=0.03, what='the linger after her thumb whisper')
    return time.monotonic()


async def lingered(p, timeout: float = 40) -> dict:
    """the linger whole in her chat (written from the chat, so known by where it came from)"""
    return await p.until(f"(() => {{ const n = {NOW}; return n && !n.live && n.mode === 'reply' && (n.from || '').startsWith('linger 1') "
                         f"? n : null; }})()", timeout, what='the linger, whole')


async def settled(p, mark: int) -> None:
    """her thumb was asked at her model's door (since the mark) and is let go: no line came"""
    t0 = time.monotonic()
    while not [x for x in A.model_log(mark) if (x.get('headers') or {}).get('User-Agent') == 'petal-open-webui/hush']:
        if time.monotonic() - t0 > 15:
            raise TimeoutError('her thumb was never asked')
        await asyncio.sleep(0.05)
    await p.until(f'!{THUMB}', 15, what='her thumb let go')


async def holds_then_goes_on(p):
    await quick_quiet(p)
    rid = await a_reply(p)
    model_knobs(whisper=LINE, gauges=True)
    await thumb_live(p, rid)
    await whole(p, LINE)
    t_whole = time.monotonic()
    lp = await p.js(LOOP)
    assert lp and lp['linger'] and lp['linger']['count'] == 0 and lp['linger']['need_s'] == QUIET and lp['linger']['in_chat'], \
        f'the quiet is armed from her thumb whisper, as after any whisper: {lp}'
    mark = A.model_mark()
    await p.p.wait_for_timeout(int((QUIET - 2) * 1000))
    n, t = await p.js(NOW), await p.js(FIELD)
    assert n['mode'] == 'thumb' and t == LINE and not whisper_asks(mark), f'it holds through the quiet: {n} {t!r}'
    held = round(await lingers(p) - t_whole, 1)
    await lingered(p)
    assert QUIET - 1.6 <= held <= QUIET + 8, f'it held the quiet, then the loop went on: {held}s'  # armed as her line is whole at the server (≤ 1.5 s before its last letter is drawn)
    assert len(whisper_asks(mark)) == 1, f'one linger asked: {len(whisper_asks(mark))}'
    lp = await p.js(LOOP)
    lg = lp['linger'] or {}
    assert lg.get('count') == 1 and abs(lg['need_s'] - held_for(lg, QUIET * 2)) <= 0.5, \
        f'the loop carries on (twice her quiet, or her speaking time for the linger’s line): {lp}'
    return f"held {held}s (her quiet {QUIET} s) · then linger 1 in her chat · the next quiet armed ({lg['need_s']} s, her voice {lg.get('speak_s')} s)"


async def a_new_thumb_starts_it_over(p):
    await quick_quiet(p)
    rid = await a_reply(p)
    model_knobs(whisper=LINE, gauges=True)
    await thumb_live(p, rid)
    await whole(p, LINE)
    t1 = time.monotonic()
    await p.p.wait_for_timeout(int((QUIET - 2) * 1000))  # inside the quiet
    model_knobs(whisper=SECOND, gauges=True)
    await thumb_live(p, rid, up=False)
    await whole(p, SECOND)
    t2 = time.monotonic()
    lp = await p.js(LOOP)
    assert lp['linger'] and lp['linger']['count'] == 0 and lp['linger']['quiet_s'] <= 1, f'the quiet starts over: {lp}'
    mark = A.model_mark()
    t3 = await lingers(p)
    await lingered(p)
    second, first = round(t3 - t2, 1), round(t3 - t1, 1)
    assert second >= QUIET - 1.6, f'the linger waited a whole quiet after her second whisper: {second}s'
    assert first >= QUIET + 1.5, f'never on the first whisper’s clock: {first}s after it'
    assert len(whisper_asks(mark)) == 1, f'one linger: {len(whisper_asks(mark))}'
    return f'second thumb {round(t2 - t1, 1)}s into the quiet · the linger {second}s after it ({first}s after the first)'


async def no_line_the_linger(p):
    await quick_quiet(p)
    rid = await a_reply(p)
    before = await p.js(FIELD)
    lp = await p.js(LOOP)
    assert lp['linger'] and lp['linger']['count'] == 0, f'the reply whisper’s quiet: {lp}'
    model_knobs(whisper=LINE, gateway=GATE, gauges=True)
    mark = A.model_mark()
    await thumb_live(p, rid)
    await settled(p, mark)
    model_knobs(whisper=LINE, gauges=True)  # her model's door answers again
    t = await p.js(FIELD)
    lp = await p.js(LOOP)
    assert t == before, f'the field went back to what it showed: {t[:60]!r} (was {before[:60]!r})'
    assert lp['linger'] and lp['linger']['count'] == 0 and not lp['linger']['asking'], f'the quiet goes on: {lp}'
    t0 = time.monotonic()
    went = round(await lingers(p) - t0, 1)
    await lingered(p)
    return f'no line came · the field kept its whisper · the linger {went}s later'


async def no_line_the_reading(p):
    await quick_quiet(p, read_base=7, read_cps=200)  # her reading wait about 7 s
    await a_reply(p)  # a chat's first whisper comes as it opens; her next message is read first
    await say(p, '[[single]] another story to read')
    rid = await p.until(NEWEST + '(2)', 60, what='her thumbs on the newer reply')
    rd = await p.until(f'(() => {{ const l = {LOOP}; return l && l.reading ? l.reading : null; }})()', 15, every=0.03,
                       what='the reading wait')
    model_knobs(whisper=LINE, gateway=GATE, gauges=True)
    mark = A.model_mark()
    await thumb_live(p, rid)
    await settled(p, mark)
    back = await p.js(LOOP)
    model_knobs(whisper=READ, gauges=True)
    assert back['reading'] and back['reading']['need_s'] <= rd['need_s'], f'the reading wait goes on, with the time it had left: {back}'
    t0 = time.monotonic()
    await p.until(REPLY_WHOLE, 40, what='the reply whisper, after the reading')
    return f"reading {rd['need_s']} s · her thumb brought no line · {back['reading']['need_s']} s left · the reply whisper {round(time.monotonic() - t0, 1)}s later"


async def a_reply_being_written(p):
    if p.device == 'phone':
        raise Skip('an older reply’s thumbs show on hover: a desktop gesture here')
    await quick_quiet(p, read_base=0, read_cps=200)
    rid = await a_reply(p)
    await say(p, '[[single]] [[pace=200]] another story, slowly')  # ~14 s of Petal writing
    await p.until(f'(() => {{ const l = {LOOP}; return l && l.reply ? l : null; }})()', 15, what='the newer reply’s ask, waiting')
    model_knobs(whisper=LINE, gauges=True)
    await p.p.hover(f'#message-{rid}')
    await p.p.click(f'#message-{rid} button[aria-label="Good Response"]')
    await whole(p, LINE)
    lp = await p.js(LOOP)
    assert lp['reply'], f'the newer reply keeps its whisper’s ask: {lp}'
    mark = A.model_mark()
    await p.until(REPLY_WHOLE, 60, what='her newer reply’s own whisper')
    asks = whisper_asks(mark)
    assert len(asks) == 1, f'no linger before it, one reply whisper: {len(asks)}'
    return 'her thumb’s whisper showed while Petal wrote · then the newer reply’s own whisper'


SCENARIOS = [
    ('it holds through her quiet, then the linger: the loop goes on', holds_then_goes_on),
    ('a new thumb: its whisper takes the field and the quiet starts over', a_new_thumb_starts_it_over),
    ('no line: the field goes back and its quiet goes on', no_line_the_linger),
    ('no line while she reads: the reading wait goes on, then the reply whisper', no_line_the_reading),
    ('a reply being written keeps its whisper', a_reply_being_written),
]

knobs()
rhythm(False)
try:
    run(S, SCENARIOS, fresh_chat=False, storage={'theme': 'petal', 'petal-autoplay': 'off'})  # her skin: hush lives in it
finally:
    model_knobs()
sys.exit(S.done())

"""🧪 page · A-DIARY · A-VIBES-e · a whisper is kept until she can see it (hush v0.34, desktop and phone, in her skin)

lily dec 31: thumbs pressed while Petal spoke aloud and she was typing brought nothing · her field and her voice are both
moving while she taps, so the whisper waits for them instead of letting go (every order of it: hush_evenings.py):

  she writes and listens   her 👍🏻 while her voice reads and her words are in the field: kept, and petalHush.status() says
                           "waiting: field not empty · her voice speaking" · her voice ends: still kept (her words are
                           there), nothing asked of her model · her field empties: Petal writes it, live
  early in a reading       her 👍🏻 mid-voice, before her reading wait has run out: her thumb's whisper and the reply's own
                           both come due as her voice ends, and hers comes (the reply's took the field from it before)
  her message leaves       her 👍🏻 while she writes, then she sends: it comes in the empty field while Petal writes, and
                           the newer reply's own whisper follows as ever
  her first letter first   she begins to write before the whisper's first letter: kept, the field says what it said, and
                           it's asked again once the field is empty
  too old                  kept longer than her queue stays fresh (queue_fresh_minutes): it lets go, nothing is asked
  taken back               her same 👍🏻 again while it waits: let go, nothing is asked

and the reply's own whisper (A-VIBES-e): a few letters typed and erased while Petal wrote cost it its whisper, though the
field was empty again (her writing session outlives the letters she erases):

  letters, gone            typed and erased while Petal writes: her reply's whisper comes as it always does, asked once
  letters, still there     her words are in the field as Petal finishes and her reading wait runs out: kept, petalHush.status()
                           says "waiting: field not empty", nothing asked · once they're gone it's asked, once, live
  her letters, sent        the reply's whisper waits under her words, and she sends them: it's over, nothing asked for it · the
                           newer reply has its own"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from api import Api  # noqa: E402
from check import Suite  # noqa: E402
from page import THREAD, knobs, model_knobs, rhythm, run  # noqa: E402

S = Suite('page · whispers kept')
A = Api()
LINE = 'thank you for feeding me, rose 💗'
READ = 'a quiet line while you read'
NOW = '(window.petalHush && window.petalHush.now ? window.petalHush.now() : null)'
LOOP = '(window.petalHush && window.petalHush.loop ? window.petalHush.loop() : null)'
THUMB = '(window.petalHush && window.petalHush.thumbNow ? window.petalHush.thumbNow() : null)'
STATUS = 'window.petalHush.status()'
FIELD = """(() => {
    const g = document.querySelector('.petal-hush-glass .ph-words');
    if (g && g.textContent && getComputedStyle(g.closest('.petal-hush-glass')).visibility !== 'hidden') return g.textContent;
    const e = document.querySelector('#chat-input p.is-editor-empty');
    const c = e ? getComputedStyle(e, '::before').content : 'none';
    try { return c && c !== 'none' ? JSON.parse(c) : ''; } catch (_) { return c; }
})()"""
EMPTY = "!!document.querySelector('#chat-input p.is-editor-empty')"
# every frame something changes: what the field shows, where it came from, whether her words are in it
SAMPLER = r"""(() => {
  window.__hk = [];
  const tick = () => {
    try {
      const n = window.petalHush && window.petalHush.now ? window.petalHush.now() : null;
      const row = { t: Date.now(), from: n ? n.from : null, mode: n ? n.mode : null, live: !!(n && n.live), empty: %s, text: %s };
      const a = window.__hk, last = a[a.length - 1];
      if (!last || ['from', 'mode', 'live', 'empty', 'text'].some((k) => last[k] !== row[k])) a.push(row);
    } catch (e) {}
    if (window.__hk.length < 30000) requestAnimationFrame(tick);
  };
  requestAnimationFrame(tick);
})();""" % (EMPTY, FIELD)
VOICE = {'pace': {'petal': 25}, 'rtf': {'petal': 0.2}}  # a reply of six sentences reads for about 16 s
QUIET_VOICE = "(() => { try { localStorage.setItem('petal-autoplay', 'off'); } catch (_) {} })();"  # nothing read aloud here
NEWEST = """((k) => { const b = [...document.querySelectorAll('button[aria-label="Good Response"]')];
    const m = b.length >= k && b[b.length - 1].closest('[id^=message-]'); return m ? m.id.slice(8) : null; })"""
REPLY_WHOLE = f"(() => {{ const n = {NOW}; return n && !n.live && n.from === 'reply (petal, as she wrote it)' ? n : null; }})()"


def asks(mark: int, thumb: bool | None = None) -> list:
    """the whispers asked of her model since the mark · thumb: only her thumb's (True: they go through their own door)"""
    got = [x for x in A.model_log(mark) if (x.get('headers') or {}).get('X-Petal-Kind') == 'whisper']
    if thumb is None:
        return got
    return [x for x in got if ((x.get('headers') or {}).get('User-Agent') == 'petal-open-webui/hush') is thumb]


async def begin(p, aloud: bool = True, **pool) -> None:
    """a fresh new chat, hush settled · pool: her dials as the page receives them (nothing of the rig's hush.json is
    touched) · aloud False: nothing is read to her here"""
    async def fix(route):
        r = await route.fetch()
        data = await r.json()
        data.update({'linger': False, 'reply_read_cps': 400, **pool})
        await route.fulfill(response=r, json=data)
    await p.p.route('**/api/v1/tasks/petal_hush/pool', fix)
    await p.p.context.add_init_script(SAMPLER)
    if not aloud:
        await p.p.context.add_init_script(QUIET_VOICE)
    model_knobs(whisper=READ, gauges=True)
    await p.new_chat()
    await p.until(f"(() => {{ const n = {NOW}; return n && n.mode === 'open' && !n.live && n.chars > 0 ? n : null; }})()", 40,
                  what='hush settled on the new chat (her open line whole)')


async def write(p, text: str) -> None:
    """her words in the field, every letter landed, not sent"""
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


async def send(p) -> None:
    sent = "!(document.querySelector('#chat-input')?.textContent ?? '').trim()"
    await p.js("document.querySelector('#chat-input').focus()")
    if p.device == 'phone':
        await p.p.tap('#send-message-button')
    else:
        await p.p.keyboard.press('Enter')
    try:
        await p.until(sent, 3, what='her message sent')
    except TimeoutError:
        await p.js("document.getElementById('send-message-button')?.click()")
        await p.until(sent, 10, what='her message sent (by the arrow)')


async def erase(p) -> float:
    """her words erased → when the field was empty (the page's clock)"""
    await p.js("document.querySelector('#chat-input').focus()")
    await p.p.keyboard.press('Control+A')
    await p.p.keyboard.press('Backspace')
    await p.until(EMPTY, 5, what='her field empty')
    return await p.js('Date.now()')


async def thumbs(p, k: int = 1) -> str:
    return await p.until(NEWEST + f'({k})', 60, what='her thumbs on the reply')


async def tap_thumb(p, rid: str) -> None:
    sel = f'#message-{rid} button[aria-label="Good Response"]'
    await (p.p.tap(sel) if p.device == 'phone' else p.p.click(sel))


async def a_reply(p, story: str) -> str:
    """her story, Petal's reply, and the reply's own whisper whole → the reply's id"""
    await write(p, f'[[single]] {story}')
    await send(p)
    rid = await thumbs(p)
    await p.until(REPLY_WHOLE, 40, what='the reply whisper, whole')
    return rid


async def whole(p, timeout: float = 30) -> dict:
    return await p.until(f"(() => {{ const t = {FIELD}; const n = {NOW}; return t === {json.dumps(LINE)} && n && !n.live "
                         f"&& n.mode === 'thumb' ? n : null; }})()", timeout, what='her thumb whisper, whole in the field')


async def kept(p, **want) -> dict:
    """her thumb's whisper is kept, and thumbNow says what for"""
    t = await p.until(f"(() => {{ const t = {THUMB}; return t && !t.asking ? t : null; }})()", 5, what='her thumb whisper kept')
    assert all(t.get(k) is v for k, v in want.items()), f'kept for what holds it: {t} (wanted {want})'
    return t


async def voice_ends(p) -> float:
    await p.until(f"(t => t.state === 'ended' || t.state === 'idle')({THREAD})", 90, every=0.1, what='her voice to its end')
    return await p.js('Date.now()')


async def rows(p, since: float = 0) -> list:
    return [r for r in await p.js('window.__hk || []') if r['t'] >= since]


# ── she writes while Petal speaks, and taps her thumb ──
async def writing_and_listening(p):
    await begin(p)
    off = float(await p.js('window.petalHush.listening().offset_s') or 0)
    await write(p, '[[single]] a story she answers as she hears it')
    await send(p)
    rid = await thumbs(p)
    await p.until(f"(t => t.state === 'playing' && t.message_id === {json.dumps(rid)})({THREAD})", 30, what='her voice reading her reply')
    model_knobs(whisper=LINE, gauges=True)
    await write(p, 'one moment, love')
    mark = A.model_mark()
    await tap_thumb(p, rid)
    await kept(p, typing=True, listening=True)
    both = await p.js(STATUS)
    assert both == 'waiting: field not empty · her voice speaking', both
    await voice_ends(p)
    await p.p.wait_for_timeout(int((off + 1.2) * 1000))
    await kept(p, typing=True, listening=False)
    one = await p.js(STATUS)
    assert one == 'waiting: field not empty', one
    assert not asks(mark), f'nothing asked while her words are in the field: {len(asks(mark))}'
    t0 = await erase(p)
    await whole(p)
    first = next(r['t'] for r in await rows(p, t0) if r['mode'] == 'thumb')
    assert first - t0 >= 450, f'never in the moment between erasing and writing again: {first - t0} ms'
    assert len(asks(mark)) == 1 and len(asks(mark, thumb=True)) == 1, f'asked once, live: {len(asks(mark))}'
    after = await p.js(STATUS)
    assert not after.startswith('waiting'), after
    return f"{both!r} · then {one!r} · written {round((first - t0) / 1000, 2)} s after her field emptied"


# ── her thumb early in a reading: two whispers due as her voice ends, hers comes ──
async def early_in_a_reading(p):
    await begin(p, reply_read_base=6)  # the reading wait runs out while her voice still reads
    await write(p, 'a few words to begin with')  # a chat's first whisper comes as it opens: her next message is read first
    await send(p)
    await thumbs(p)
    await p.until(REPLY_WHOLE, 40, what='the first reply heard, its whisper whole')
    await write(p, '[[single]] a story she rates at its first line')
    await send(p)
    rid = await thumbs(p, 2)
    await p.until(f"(() => {{ const l = {LOOP}; const t = {THREAD}; return l && l.reading && t.state === 'playing' ? l : null; }})()", 20,
                  every=0.03, what='the reading wait, her voice reading')
    model_knobs(whisper=LINE, gauges=True)
    mark = A.model_mark()
    t_tap = await p.js('Date.now()')
    await tap_thumb(p, rid)
    await kept(p, typing=False, listening=True)
    assert (await p.js(STATUS)) == 'waiting: her voice speaking', await p.js(STATUS)
    await p.until(f"(() => {{ const l = {LOOP}; return l && !l.reading ? l : null; }})()", 15, what='the reading wait run out')
    st = await p.thread()
    assert st['state'] == 'playing', f'her voice still read when the reading wait ran out: {st}'
    t_end = await voice_ends(p)
    await whole(p)
    await p.p.wait_for_timeout(2500)
    n, rs = await p.js(NOW), await rows(p, t_tap)
    assert n['mode'] == 'thumb', f'it stays: {n}'
    others = [r for r in rs if (r['from'] or '').startswith('reply (petal')]
    assert not others, f'the reply whisper never took the field from it: {others[:2]}'
    assert len(asks(mark)) == 1 and len(asks(mark, thumb=True)) == 1, f'one whisper asked, her thumb’s: {len(asks(mark))}'
    first = next(r['t'] for r in rs if r['mode'] == 'thumb')
    return f"tapped in her reading wait · her whisper {round((first - t_end) / 1000, 1)} s after her voice, the reply's gave way"


# ── she sends what she was writing ──
async def her_message_leaves(p):
    await begin(p, aloud=False, reply_read_base=1)
    rid = await a_reply(p, 'a story she rates while she writes back')
    model_knobs(whisper=LINE, gauges=True)
    await write(p, '[[single]] [[pace=200]] another story, slowly')  # ~14 s of Petal writing
    mark = A.model_mark()
    await tap_thumb(p, rid)
    await kept(p, typing=True, listening=False)
    await send(p)
    t0 = await p.js('Date.now()')
    await whole(p, 12)
    took = round((await p.js('Date.now()') - t0) / 1000, 1)
    lp = await p.js(LOOP)
    assert lp['reply'], f'it came while Petal still writes (her newer reply’s ask waits): {lp}'
    assert len(asks(mark, thumb=True)) == 1, f'her thumb asked once: {len(asks(mark, thumb=True))}'
    await p.until(REPLY_WHOLE, 60, what='the newer reply’s own whisper')
    assert len(asks(mark, thumb=False)) == 1, f'then the newer reply’s own whisper: {len(asks(mark, thumb=False))}'
    return f"whole {took} s after her message left, Petal still writing · then the newer reply's own"


# ── her first letter comes before the whisper's ──
async def her_letter_first(p):
    await begin(p, aloud=False)
    rid = await a_reply(p, 'a story she answers at once')
    said = await p.js(FIELD)
    model_knobs(whisper=LINE, whisper_pace_ms=2000, gauges=True)  # its first word two seconds away
    mark = A.model_mark()
    await tap_thumb(p, rid)
    await p.until(f"(() => {{ const t = {THUMB}; return t && t.asking ? t : null; }})()", 5, what='her whisper asked')
    await p.until(f"(() => {{ const n = {NOW}; return n && n.live && n.mode === 'thumb' && !n.chars ? n : null; }})()", 5,
                  what='nothing of it drawn yet')
    await p.js("document.querySelector('#chat-input').focus()")
    await p.p.keyboard.type('hm')
    await p.until(f'!({EMPTY})', 5, what='her letters in the field')
    t_typed = await p.js('Date.now()')
    await kept(p, typing=True)
    assert (await p.js(STATUS)) == 'waiting: field not empty', await p.js(STATUS)
    model_knobs(whisper=LINE, gauges=True)
    await erase(p)
    await whole(p)
    seen = [r for r in await rows(p, t_typed) if r['empty']]
    assert seen[0]['mode'] != 'thumb' and seen[0]['text'] == said, \
        f'the field says what it said until it comes: {seen[:2]} (was {said[:60]!r})'
    assert len(asks(mark, thumb=True)) == 2, f'asked, let go unseen, asked again: {len(asks(mark, thumb=True))}'
    return 'let go before a letter of it showed · the field said what it said · whole once it was empty'


# ── kept longer than her queue stays fresh ──
async def too_old(p):
    await begin(p, aloud=False, queue_fresh_minutes=0.05)  # three seconds here (her dial: 15 minutes)
    rid = await a_reply(p, 'a story she rates and forgets')
    said = await p.js(FIELD)
    model_knobs(whisper=LINE, gauges=True)
    await write(p, 'a long, long letter')
    mark = A.model_mark()
    await tap_thumb(p, rid)
    await kept(p, typing=True)
    await p.p.wait_for_timeout(3400)
    await erase(p)
    await p.p.wait_for_timeout(1600)
    assert (await p.js(THUMB)) is None, f'it let go: {await p.js(THUMB)}'
    assert not asks(mark), f'nothing asked: {len(asks(mark))}'
    t = await p.js(FIELD)
    assert t == said, f'the field says what it said: {t[:60]!r} (was {said[:60]!r})'
    return 'let go once older than her queue stays fresh · nothing asked, the field kept its words'


# ── her thumb taken back while it waits ──
async def taken_back(p):
    await begin(p, aloud=False)
    rid = await a_reply(p, 'a story she rates, then not')
    said = await p.js(FIELD)
    model_knobs(whisper=LINE, gauges=True)
    await write(p, 'one moment, love')
    mark = A.model_mark()
    await tap_thumb(p, rid)
    await kept(p, typing=True)
    await p.p.wait_for_timeout(700)  # past a double tap (two quick taps are one)
    await tap_thumb(p, rid)
    await p.until(f'!{THUMB}', 5, what='her thumb taken back')
    await erase(p)
    await p.p.wait_for_timeout(1600)
    assert not asks(mark), f'nothing asked: {len(asks(mark))}'
    t = await p.js(FIELD)
    assert t == said, f'the field says what it said: {t[:60]!r} (was {said[:60]!r})'
    return 'let go with her thumb · nothing asked'


# ── a few letters while Petal writes, and none of them stay ──
async def letters_gone(p):
    await begin(p, aloud=False, reply_read_base=1)
    await a_reply(p, 'a story to begin with')  # a chat's first whisper comes as it opens
    await write(p, '[[single]] [[pace=90]] another story, slowly')
    mark = A.model_mark()
    await send(p)
    await p.p.wait_for_timeout(1500)
    await p.js("document.querySelector('#chat-input').focus()")
    await p.p.keyboard.type('oh wai', delay=40)
    await p.until(f'!({EMPTY})', 5, what='her letters in the field')
    for _ in range(6):
        await p.p.keyboard.press('Backspace')
    await p.until(EMPTY, 5, what='her field empty again')
    lp = await p.js(LOOP)
    assert lp['reply'] and not lp['reply_kept'], f'Petal still writes (her reply’s ask waits for her): {lp}'
    await thumbs(p, 2)
    n = await p.until(REPLY_WHOLE, 40, what='the reply’s own whisper')
    assert n['mode'] == 'reply' and len(asks(mark, thumb=False)) == 1, f'asked once, as ever: {n} · {len(asks(mark))}'
    return 'six letters typed and erased while Petal wrote · the whisper came, asked once'


# ── her letters still there when it's due ──
async def letters_there(p):
    await begin(p, aloud=False, reply_read_base=1)
    await a_reply(p, 'a story to begin with')
    await write(p, '[[single]] another story')
    mark = A.model_mark()
    await send(p)
    await p.js("document.querySelector('#chat-input').focus()")
    await p.p.keyboard.type('oh wait', delay=30)
    await thumbs(p, 2)
    await p.until(f"(() => {{ const l = {LOOP}; return l && l.reply_kept ? l : null; }})()", 30, what='her reply’s whisper due, and kept')
    st = await p.js(STATUS)
    assert st == 'waiting: field not empty', st
    await p.p.wait_for_timeout(1200)
    assert not asks(mark), f'nothing asked under her words: {len(asks(mark))}'
    t0 = await erase(p)
    await p.until(f"(window.__hk || []).some((r) => r.t >= {t0} && r.mode === 'reply' && r.live)", 10, what='the reply’s own whisper asked')
    await p.until(REPLY_WHOLE, 30, what='and whole')
    first = next(r['t'] for r in await rows(p, t0) if r['mode'] == 'reply' and r['live'])
    assert 450 <= first - t0 < 2500, f'asked just after her field empties: {first - t0} ms'
    assert len(asks(mark, thumb=False)) == 1 and len(asks(mark)) == 1, f'asked once: {len(asks(mark))}'
    lp = await p.js(LOOP)
    assert not lp['reply_kept'] and not (await p.js(STATUS)).startswith('waiting'), lp
    return f'{st!r} · asked {round((first - t0) / 1000, 2)} s after her field emptied'


# ── her letters become her next message ──
async def letters_sent(p):
    await begin(p, aloud=False, reply_read_base=1)
    await a_reply(p, 'a story to begin with')
    await write(p, '[[single]] another story')
    mark = A.model_mark()
    await send(p)
    await write(p, '[[single]] and one more')
    await thumbs(p, 2)
    await p.until(f"(() => {{ const l = {LOOP}; return l && l.reply_kept ? l : null; }})()", 30, what='her reply’s whisper due, and kept')
    await send(p)
    await thumbs(p, 3)
    lp = await p.js(LOOP)
    assert not lp['reply_kept'], f'the reply before her message is over: {lp}'
    assert not asks(mark, thumb=False) or lp['reply'] or (await p.js(NOW))['mode'] == 'reply', 'only the newer reply’s own'
    await p.until(REPLY_WHOLE, 40, what='the newer reply’s own whisper')
    assert len(asks(mark, thumb=False)) == 1, f'one whisper asked, the newer reply’s: {len(asks(mark))}'
    return "her letters sent · the reply before is over, the newer one's own came"


SCENARIOS = [
    ('she writes and listens: kept, and status says why', writing_and_listening),
    ('early in a reading: her thumb comes, the reply gives way', early_in_a_reading),
    ('her message leaves: it comes while Petal writes', her_message_leaves),
    ('her first letter comes first: kept, never lost', her_letter_first),
    ('too old: it lets go, nothing asked', too_old),
    ('taken back while it waits: nothing asked', taken_back),
    ('letters typed and erased while Petal writes: her reply’s whisper comes', letters_gone),
    ('letters still there when it is due: kept, then asked once they are gone', letters_there),
    ('letters sent: that reply’s is over, the newer one has its own', letters_sent),
]

knobs()
rhythm(False)
try:
    knobs(**VOICE)
    run(S, SCENARIOS, fresh_chat=False, storage={'theme': 'petal'})  # her skin: hush lives in it
finally:
    knobs()
    model_knobs()
sys.exit(S.done())

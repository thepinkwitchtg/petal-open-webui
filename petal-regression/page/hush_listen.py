"""🧪 page · A-HUSH-b · never mid listening (hush v0.31, desktop and phone, in her skin, her voice reading aloud)

lily dec 27: "she also hushes mid listening" · every hush path waits until her voice has finished plus her speak offset
(the pool's speak.offset_s), watched frame by frame (a sampler installed before hush.js runs: her voice's state, what
hush's field holds and where it came from, what waits on her voice):

  a reply read aloud     her reply read to her as Petal writes it (autoplay): the reply whisper never appears while her
                         voice plays; it comes once her voice has finished, no sooner than her offset after the end
  a linger due mid-way   her quiet runs out while she has her reply read again (the 🔊 on it): the linger waits, said
                         (the loop's linger listening), and comes only once her voice has finished plus her offset
  her thumb mid-way      her 👍🏻 while her voice reads: the thumb's whisper waits the same way
  a line giving way      her voice begins while a whisper is still writing itself in (her 🔊 tapped mid-line): the line
                         stops appearing at once, the field shows what it said before, and a fresh whisper comes once
                         her voice has finished plus her offset
  her voice elsewhere    her voice reading where this page can't hear it (the stand-in voice holding a reading by hand:
                         another tab, her phone): the server holds the ask, the page keeps its field exactly as it was
                         (no blink: it looks at the listening door, nothing asked of her model) and the open line comes
                         once her voice says the reading is over"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from api import Api  # noqa: E402
from check import Suite  # noqa: E402
from page import THREAD, knobs, model_knobs, rhythm, run  # noqa: E402

S = Suite('page · never mid listening')
A = Api()
AFTER = 'a soft line once her voice is done'
NOW = '(window.petalHush && window.petalHush.now ? window.petalHush.now() : null)'
LOOP = '(window.petalHush && window.petalHush.loop ? window.petalHush.loop() : null)'
FIELD_JS = """(() => {
    const g = document.querySelector('.petal-hush-glass .ph-words');
    if (g && g.textContent && getComputedStyle(g.closest('.petal-hush-glass')).visibility !== 'hidden') return g.textContent;
    const e = document.querySelector('#chat-input p.is-editor-empty');
    const c = e ? getComputedStyle(e, '::before').content : 'none';
    try { return c && c !== 'none' ? JSON.parse(c) : ''; } catch (_) { return c; }
})"""
# every frame something changes, from the page's first frame on: her voice's state, what hush's field holds and where
# it came from, what waits on her voice, the linger's own word (a test's own clock: Date.now, as hush's)
SAMPLER = r"""(() => {
  window.__hl = [];
  // her voice's own word, the moment it changes (the event hush hears): the sampler's frames can come late on a busy
  // frame, this never does
  window.__hv = [];
  addEventListener('petal:voice', (e) => { try { window.__hv.push({ t: Date.now(), state: e.detail.state, seq: e.detail.seq }); } catch (_) {} });
  const field = %s;
  const tick = () => {
    try {
      const h = window.petalHush, v = window.petalVoice;
      const n = h && h.now ? h.now() : null;
      const lp = h && h.loop ? h.loop() : null;
      const row = { t: Date.now(), state: v && v.thread ? v.thread.state : 'none', mid: v && v.thread ? v.thread.message_id : null,
                    from: n ? n.from : null, mode: n ? n.mode : null, live: !!(n && n.live), text: field(),
                    waits: lp && lp.listening ? lp.listening.join(',') : '',
                    lv: !!(lp && lp.linger && lp.linger.listening) };
      const a = window.__hl, last = a[a.length - 1];
      if (!last || ['state', 'mid', 'from', 'mode', 'live', 'text', 'waits', 'lv'].some((k) => last[k] !== row[k])) a.push(row);
    } catch (e) {}
    if (window.__hl.length < 30000) requestAnimationFrame(tick);
  };
  requestAnimationFrame(tick);
})();""" % FIELD_JS
SOUNDING = ('playing', 'loading', 'paused')
VOICE = {'pace': {'petal': 25}, 'rtf': {'petal': 0.2}}  # a reply of six sentences reads for about 16 s


async def pool_fix(p, **over) -> None:
    """her pool as the page receives it, changed on its way (nothing of the rig's hush.json is touched)"""
    async def fix(route):
        r = await route.fetch()
        data = await r.json()
        speak = over.get('speak')
        data.update({k: v for k, v in over.items() if k != 'speak'})
        if isinstance(speak, dict):
            data['speak'] = {**(data.get('speak') or {}), **speak}
        await route.fulfill(response=r, json=data)
    await p.p.route('**/api/v1/tasks/petal_hush/pool', fix)


async def begin(p, **pool) -> None:
    await pool_fix(p, **pool)
    await p.p.context.add_init_script(SAMPLER)
    await p.new_chat()
    await p.until(f"(() => {{ const n = {NOW}; return n && n.mode === 'open' && !n.live && n.chars > 0 ? n : null; }})()", 40,
                  what='hush settled on the new chat (her open line whole)')


async def say(p, text: str) -> None:
    got = None
    for _ in range(3):
        await p.js("document.querySelector('#chat-input').focus()")
        await p.p.keyboard.press('Control+A')
        await p.p.keyboard.press('Backspace')
        await p.p.keyboard.type(text, delay=2)
        got = await p.js("(document.querySelector('#chat-input')?.innerText ?? '').trim()")
        if got == text:
            break
    assert got == text, f'the field never held her whole message: {got!r}'
    if p.device == 'phone':
        await p.p.tap('#send-message-button')
    else:
        await p.p.keyboard.press('Enter')
    try:
        await p.until("!(document.querySelector('#chat-input')?.textContent ?? '').trim()", 3, what='her message sent')
    except TimeoutError:
        await p.js("document.getElementById('send-message-button')?.click()")
        await p.until("!(document.querySelector('#chat-input')?.textContent ?? '').trim()", 10, what='her message sent (by the arrow)')


async def rows(p) -> list:
    return await p.js('window.__hl || []')


async def voice_events(p) -> list:
    return await p.js('window.__hv || []')


async def offset_s(p) -> float:
    return float((await p.js("window.petalHush.listening().offset_s")) or 0)


def reading_of(ev: list, since_t: float) -> tuple[float, float]:
    """her voice's reading after since_t → (its first sound, its end), by her voice's own events (the moment each change
    happened): the first that sounds, the first after it that no longer does"""
    t0 = next((e['t'] for e in ev if e['t'] >= since_t and e['state'] in SOUNDING), None)
    assert t0 is not None, f'her voice never sounded: {ev[-6:]}'
    t1 = next((e['t'] for e in ev if e['t'] > t0 and e['state'] not in SOUNDING), None)
    assert t1 is not None, f'her voice never finished: {ev[-6:]}'
    return t0, t1


def lines_from(rs: list, prefix: str, since_t: float = 0) -> list:
    return [r for r in rs if r['t'] >= since_t and (r['from'] or '').startswith(prefix)]


async def newest_reply(p) -> str:
    return await p.until("""(() => { const b = [...document.querySelectorAll('button[aria-label="Good Response"]')];
        const m = b.length && b[b.length - 1].closest('[id^=message-]'); return m ? m.id.slice(8) : null; })()""", 30,
                         what='her reply, with its thumbs')


async def read_through(p, sent_at: float) -> tuple[float, float]:
    """her reply on the page and her voice reading it to its end → (its first sound, its end)"""
    await p.until("document.body.innerText.includes('The garden wakes')", 60, what='her reply')
    await p.until(f"(t => ['playing', 'loading'].includes(t.state))({THREAD})", 60, what='her voice reading her reply')
    await p.until(f"(t => t.state === 'ended' || t.state === 'idle')({THREAD})", 150, every=0.2, what='her voice to its end')
    return reading_of(await voice_events(p), sent_at)


async def reply_whisper(p) -> None:
    await p.until(f"(() => {{ const n = {NOW}; return n && !n.live && n.from === 'reply (petal, as she wrote it)' ? n : null; }})()", 40,
                  what='the reply whisper, whole')


def after_quiet(rs: list, prefix: str, t_end: float, off: float, what: str) -> float:
    """the first frame of a line from `prefix` after her voice's end came no sooner than her offset after it → its time
    (a line while her voice read is the `during` check's to find)"""
    got = lines_from(rs, prefix, t_end)
    assert got, f'{what} never came'
    first = got[0]['t']
    assert first >= t_end + off * 1000 - 120, f'{what} came {round((first - t_end) / 1000, 2)} s after her voice ended (offset {off} s)'
    return first


# ── a reply read aloud: its whisper waits for her voice ──
async def a_reply_read_aloud(p):
    model_knobs(whisper=AFTER)
    await begin(p, linger=False, reply_read_cps=400)  # her reading wait: her 2 s beat, the reply itself read fast
    off = await offset_s(p)
    t_send = await p.js('Date.now()')
    await say(p, '[[single]] a story read to her')
    t0, t_end = await read_through(p, t_send)
    await reply_whisper(p)
    rs = await rows(p)
    during = [r for r in rs if t0 <= r['t'] < t_end]
    assert not [r for r in during if (r['from'] or '').startswith('reply (petal')], \
        f'a reply whisper appeared while her voice read: {[r for r in during if (r["from"] or "").startswith("reply (petal")][:2]}'
    assert any('reply' in (r['waits'] or '').split(',') for r in during), f'the reply whisper waited on her voice: {during[-3:]}'
    first = after_quiet(rs, 'reply (petal', t_end, off, 'the reply whisper')
    # a whisper begun the moment before her voice started (the stand-in writes her reply in a blink, so her voice can
    # begin after it): it gave way as her voice began (the during check above), then came again after
    early = lines_from([r for r in rs if t_send <= r['t'] < t0], 'reply (petal')
    return (f"her voice read {round((t_end - t0) / 1000, 1)} s · the reply whisper {round((first - t_end) / 1000, 2)} s after "
            f"(offset {off} s){' · one begun as her voice started gave way' if early else ''}")


# ── a linger due while she listens ──
async def a_linger_due_mid_way(p):
    model_knobs(whisper=AFTER)
    # the stand-in writes her chat's whispers from the story itself (six sentences): her pace set quick here, so its
    # speaking time doesn't hold the linger past her voice's reading
    await begin(p, linger=True, linger_after=3, linger_floor_s=0, linger_max=3, linger_growth=1, reply_read_cps=400,
                speak={'s_per_char': 0.005})
    off = await offset_s(p)
    t_send = await p.js('Date.now()')
    await say(p, '[[single]] a story she hears twice')
    await read_through(p, t_send)
    await reply_whisper(p)
    rid = await newest_reply(p)
    lp = await p.js(LOOP)
    need = ((lp or {}).get('linger') or {}).get('need_s')
    assert need is not None and need <= 6, f'the linger armed after the reply whisper: {lp}'
    t_tap = await p.js('Date.now()')
    await p.js(f"document.getElementById('speak-button-{rid}').click()")  # her 🔊 on the reply: read again
    await p.until(f"(t => t.state === 'playing' && t.message_id === {json.dumps(rid)})({THREAD})", 30, what='her voice reading it again')
    await p.until(f"(() => {{ const l = {LOOP}; return l && l.linger && l.linger.listening ? l : null; }})()", 30,
                  what='the linger due, waiting for her voice')
    await p.until(f"(t => t.state === 'ended' || t.state === 'idle')({THREAD})", 150, every=0.2, what='her voice to its end again')
    await p.until(f"(() => {{ const n = {NOW}; return n && (n.from || '').startsWith('linger 1') ? n : null; }})()", 40,
                  what='the linger, once she has heard it')
    await p.until("(window.__hl || []).some((r) => (r.from || '').startsWith('linger 1'))", 5,
                  what='the sampler’s own frame of it')  # A-DIARY · hush says it a frame before the sampler can (seen once in a full run)
    rs = await rows(p)
    t0, t_end = reading_of(await voice_events(p), t_tap)
    during = [r for r in rs if t0 <= r['t'] < t_end]
    assert not lines_from(during, 'linger'), f'a linger appeared while her voice read: {lines_from(during, "linger")[:2]}'
    assert any(r['lv'] for r in during), 'the linger said it waited for her voice'
    first = after_quiet(rs, 'linger 1', t_end, off, 'the linger')
    waited = round((t_end - t_tap) / 1000 - need, 1)
    return f"due {need} s after the reply whisper · it waited {waited} s more for her voice · came {round((first - t_end) / 1000, 2)} s after (offset {off} s)"


# ── her thumb while she listens ──
async def her_thumb_mid_way(p):
    model_knobs(whisper=AFTER)
    await begin(p, linger=False, reply_read_cps=400)
    off = await offset_s(p)
    t_send = await p.js('Date.now()')
    await say(p, '[[single]] a story she rates as she hears it')
    await read_through(p, t_send)
    await reply_whisper(p)
    rid = await newest_reply(p)
    t_tap = await p.js('Date.now()')
    await p.js(f"document.getElementById('speak-button-{rid}').click()")
    await p.until(f"(t => t.state === 'playing' && t.message_id === {json.dumps(rid)})({THREAD})", 30, what='her voice reading it again')
    await p.p.wait_for_timeout(1200)
    sel = f'#message-{rid} button[aria-label="Good Response"]'
    await (p.p.tap(sel) if p.device == 'phone' else p.p.click(sel))
    await p.until(f"(() => {{ const l = {LOOP}; return l && (l.listening || []).includes('thumb') ? l : null; }})()", 15,
                  what='her thumb whisper waiting for her voice')
    await p.until(f"(t => t.state === 'ended' || t.state === 'idle')({THREAD})", 150, every=0.2, what='her voice to its end again')
    await p.until(f"(() => {{ const n = {NOW}; return n && n.mode === 'thumb' && !n.live ? n : null; }})()", 40,
                  what='her thumb whisper, once she has heard it')
    rs = await rows(p)
    t0, t_end = reading_of(await voice_events(p), t_tap)
    during = [r for r in rs if t0 <= r['t'] < t_end]
    assert not [r for r in during if r['mode'] == 'thumb'], f'a thumb whisper appeared while her voice read: {[r for r in during if r["mode"] == "thumb"][:2]}'
    first = after_quiet(rs, 'thumb (petal', t_end, off, 'the thumb whisper')
    return f"her 👍🏻 mid-way · the thumb whisper {round((first - t_end) / 1000, 2)} s after her voice (offset {off} s)"


# ── her voice begins while a line is appearing ──
async def a_line_gives_way(p):
    model_knobs(whisper=AFTER, whisper_pace_ms=300)  # a word every 300 ms: the reply whisper (six sentences) writes slowly
    await begin(p, linger=False, reply_read_cps=400)
    off = await offset_s(p)
    t_send = await p.js('Date.now()')
    await say(p, '[[single]] a story she hears again mid-whisper')
    await read_through(p, t_send)
    await p.until(f"(() => {{ const n = {NOW}; return n && n.live && n.from === 'reply (petal, as she writes it)' && n.drawn > 20 ? n : null; }})()", 40,
                  what='the reply whisper writing itself in')
    rid = await newest_reply(p)
    before = [r for r in await rows(p) if r['from'] != 'reply (petal, as she writes it)']
    was = before[-1]['text'] if before else ''
    model_knobs(whisper=AFTER)  # the fresh whisper after her voice comes at the stand-in's own pace
    t_tap = await p.js('Date.now()')
    await p.js(f"document.getElementById('speak-button-{rid}').click()")
    await p.until(f"(t => t.state === 'playing' && t.message_id === {json.dumps(rid)})({THREAD})", 30, what='her voice reading it again')
    n = await p.js(NOW)
    assert not n['live'] and n['from'] != 'reply (petal, as she writes it)', f'the line gave way: {n} · {await p.js("window.petalHush.listening()")}'
    await p.until(f"(t => t.state === 'ended' || t.state === 'idle')({THREAD})", 150, every=0.2, what='her voice to its end again')
    await reply_whisper(p)
    rs = await rows(p)
    t0, t_end = reading_of(await voice_events(p), t_tap)
    gone = next((r for r in rs if r['t'] >= t0 and not r['live']), None)
    assert gone and gone['t'] - t0 <= 250, f'the line stopped appearing as her voice began: {gone} (voice at {t0})'
    assert gone['text'] == was, f'the field went back to what it said: {gone["text"]!r} (was {was!r})'
    during = [r for r in rs if t0 + 250 <= r['t'] < t_end]
    assert not lines_from(during, 'reply (petal'), f'a reply whisper appeared while her voice read: {lines_from(during, "reply (petal")[:2]}'
    first = after_quiet([r for r in rs if r['t'] >= t_end], 'reply (petal', t_end, off, 'the fresh reply whisper')
    return (f"gave way {gone['t'] - t0} ms after her voice began, the field back to what it said · a fresh whisper "
            f"{round((first - t_end) / 1000, 2)} s after (offset {off} s)")


# ── her voice reading where this page can't hear it ──
async def her_voice_elsewhere(p):
    model_knobs(whisper=AFTER)
    asks = {'completions': 0, 'listening': 0}

    def seen(req):
        for k in asks:
            if f'/petal_hush/{k}' in req.url:
                asks[k] += 1
    p.p.on('request', seen)
    knobs(**VOICE, reading_now=1)  # another tab, her phone: a reading in flight that this page's voice thread knows nothing of
    try:
        await pool_fix(p, linger=False)
        await p.p.context.add_init_script(SAMPLER)
        mark = A.model_mark()
        await p.new_chat()
        await p.until("(() => { const h = window.petalHush; const l = h && h.listening ? h.listening() : null; "
                      "return l && (l.elsewhere || []).includes('open') ? l : null; })()", 30, what='her open line waiting (the server said she listens)')
        t_held = await p.js('Date.now()')
        await p.p.wait_for_timeout(7000)
        rs = [r for r in await rows(p) if r['t'] >= t_held]
        held = [x for x in A.model_log(mark) if (x.get('headers') or {}).get('X-Petal-Kind') == 'whisper']
        assert not held, f'her model was asked while she listened elsewhere: {len(held)}'
        assert len({r['text'] for r in rs}) <= 1, f'her field changed while it waited (a blink): {[r["text"] for r in rs][:4]}'
        assert asks['completions'] == 1 and asks['listening'] >= 2, f'one ask, then only the listening door: {asks}'
        st = await p.thread()
        assert st.get('state') not in SOUNDING, f"this page's own voice was quiet: {st}"
    finally:
        knobs(**VOICE)
    t_free = await p.js('Date.now()')
    await p.until(f"(() => {{ const n = {NOW}; return n && n.mode === 'open' && !n.live && n.chars > 0 && n.from === 'live (petal, as she wrote it)' ? n : null; }})()",
                  20, what='her open line, once her voice says the reading is over')
    came = lines_from(await rows(p), 'live (petal', t_free)
    assert came, 'her open line came after the reading ended'
    return f"held 7 s (1 ask, {asks['listening']} looks at the door, her field untouched) · her open line {round((came[0]['t'] - t_free) / 1000, 1)} s after the reading ended"


SCENARIOS = [
    ('a reply read aloud: its whisper waits for her voice', a_reply_read_aloud),
    ('a linger due mid-way waits for her voice', a_linger_due_mid_way),
    ('her thumb mid-way: its whisper waits for her voice', her_thumb_mid_way),
    ('a line giving way when her voice begins', a_line_gives_way),
    ('her voice elsewhere: the server holds, her field untouched', her_voice_elsewhere),
]

knobs()
rhythm(False)
try:
    knobs(**VOICE)
    run(S, SCENARIOS, fresh_chat=False, storage={'theme': 'petal'})  # her skin, her voice reading as Petal writes
finally:
    knobs()
    model_knobs()
sys.exit(S.done())

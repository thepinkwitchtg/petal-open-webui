"""🧪 page · picks read aloud never replay what she just heard (A55): every order of her 💗, desktop and phone · a
stream that breaks in the left side and picks up under a new id: the record follows it (A54) · 🛰️ A59b · a pick in her
prose read as it's written: the trail stays on each side's words (never laid again under other words, never back) ·
🍒 A-MEND-b · her 💗 drops everything queued for the other side, its cue included: kept while her voice still opens (the
rig told once the stream is in hand), and kept with her word slow to reach the rig (the player ends right where the
other side begins, on her clock: never a breath of its cue)"""

import asyncio
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from check import Suite  # noqa: E402
from page import knobs, rhythm, run  # noqa: E402
from trail_words import judge, redrawn, sample  # noqa: E402

S = Suite('page · picks read aloud')

PAIR = """(() => { const el = document.querySelector('[data-petal-pick]'); if (!el) return null;
  const ids = [...el.querySelectorAll('[data-pick-slot]')].map(s => s.querySelector('[id^=message-]')?.id?.slice(8));
  return ids.length === 2 && ids.every(Boolean) ? ids : null; })()"""
THREAD = "window.petalVoice ? window.petalVoice.thread : {state: 'none', message_id: null, seq: 0}"


async def open_pick(p):
    await p.send("[[pick]] two little stories please")
    a, b = await p.until(PAIR, 40, what="the pick")
    await p.until(f"!!document.querySelector('[data-pick-this=\"{a}\"]') && !!document.querySelector('[data-pick-this=\"{b}\"]')", 40,
                  what="her 💗 on both sides")
    return a, b


async def at(p, mid, part=None, timeout=40):
    cond = f"(t => t.state === 'playing' && t.message_id === '{mid}'" + (f" && t.part === {part}" if part is not None else "") + f")({THREAD})"
    await p.until(cond, timeout, every=0.03, what=f"her voice in …{mid[-6:]} part {part}")
    return await p.js(THREAD)


async def keep(p, mid):
    sel = f'[data-pick-this="{mid}"]'
    await p.p.wait_for_selector(sel, state="attached", timeout=30000)  # drawn once both sides finish typing (A62b)
    if p.device == "phone":  # one side at a time: her swipe to it (the pick's own dot), then her tap
        await p.p.evaluate(f"document.querySelector('{sel}').scrollIntoView({{block: 'nearest', inline: 'nearest'}})")
        await asyncio.sleep(0.15)
        await p.p.tap(sel)
    else:
        await p.p.click(sel)


async def watch(p, secs):
    """what her voice does for a while: every state, reply and part it passes through"""
    seen, t0 = [], time.monotonic()
    while time.monotonic() - t0 < secs:
        t = await p.js(THREAD)
        row = (t["seq"], t["state"], t["message_id"], t.get("part"))
        if not seen or seen[-1] != row:
            seen.append(row)
        await asyncio.sleep(0.05)
    return seen


def short(seen):
    return [(s, st, (m or "")[-6:], pt) for s, st, m, pt in seen]


async def left_heard_keep_left(p):
    a, b = await open_pick(p)
    t = await at(p, b, 0)  # the right side's words: the left was carried to its last word
    await keep(p, a)
    seen = await watch(p, 5)
    plays_a = [s for s in seen if s[2] == a and s[1] in ("loading", "playing")]
    assert not plays_a, f"the left side played again: {short(seen)}"
    assert seen[-1][1] in ("ended", "idle") and seen[-1][0] == t["seq"], f"not stopped, or a new ask: {short(seen)}"
    why = (await p.auto())["why"]
    assert any("kept one heard to its end" in w for w in why), why[-6:]
    return short(seen)[-2:]


async def left_heard_cue_two_keep_left(p):
    a, b = await open_pick(p)
    t = await at(p, b, -1)  # her cue two (it carries the right side's id)
    await keep(p, a)
    seen = await watch(p, 5)
    assert not [s for s in seen if s[2] == a and s[1] in ("loading", "playing")], f"the left played again: {short(seen)}"
    assert seen[-1][1] in ("ended", "idle") and seen[-1][0] == t["seq"], short(seen)
    return short(seen)[-1:]


async def left_heard_keep_right(p):
    a, b = await open_pick(p)
    t = await at(p, b, 1)  # mid-right
    await keep(p, b)
    seen = await watch(p, 12)
    assert all(s[0] == t["seq"] for s in seen), f"a new ask began: {short(seen)}"
    assert not [s for s in seen if s[2] == a], f"the left came back: {short(seen)}"
    assert seen[-1][1] == "ended", f"the right didn't play to its end: {short(seen)}"
    th = await p.js(THREAD)
    assert th.get("why") == "natural", th.get("why")
    return short(seen)[-2:]


async def neither_heard_keep_right(p):
    a, b = await open_pick(p)
    t = await at(p, a, 1)  # mid-left: neither heard to its end
    await keep(p, b)
    seen = await watch(p, 6)
    new = [s for s in seen if s[0] > t["seq"]]
    assert new, f"the right never began: {short(seen)}"
    assert all(s[2] == b for s in new if s[1] == "playing"), f"something else played: {short(new)}"
    first_part = next((s[3] for s in new if s[1] == "playing" and s[3] is not None), None)
    assert first_part == 0, f"the right didn't begin at its start: {short(new)}"
    return short(new)[:3]


async def neither_heard_keep_left(p):
    a, b = await open_pick(p)
    t = await at(p, a, 1)
    await keep(p, a)
    seen = await watch(p, 10)
    assert all(s[0] == t["seq"] for s in seen), f"a new ask began: {short(seen)}"
    assert not [s for s in seen if s[2] == b and s[1] == "playing" and (s[3] or 0) >= 0], f"the right was read: {short(seen)}"
    assert seen[-1][1] == "ended", short(seen)
    return short(seen)[-2:]


async def both_heard_keep_each(p):
    a, b = await open_pick(p)
    await at(p, b, 0)
    await p.until(f"(t => t.state === 'ended')({THREAD})", 40, what="the end of the reading")
    t = await p.js(THREAD)
    await keep(p, a)
    seen = await watch(p, 4)
    assert all(s[0] == t["seq"] and s[1] in ("ended", "idle") for s in seen), f"something replayed: {short(seen)}"
    why = (await p.auto())["why"]
    assert any("after both were read" in w for w in why), why[-5:]
    return short(seen)


async def heal_mid_left_then_keep_left(p):
    """🧵 A54 · the stream breaks in the left side and picks up under a new stream id: the record follows it"""
    knobs(pace={"petal": 30}, rtf={"petal": 0.2}, zero_rate_once="It tells of a lantern", nonce=time.time())
    a, b = await open_pick(p)
    t = await at(p, b, 0, timeout=60)
    knobs(pace={"petal": 30}, rtf={"petal": 0.2})
    steps = await p.js("window.petalVoice.steps")
    healed = any("picking up" in (s.get("cause") or "") for s in steps)
    assert healed, f"no heal happened: {[s.get('cause') for s in steps][-8:]}"
    await keep(p, a)
    seen = await watch(p, 5)
    assert not [s for s in seen if s[2] == a and s[1] in ("loading", "playing")], f"the left played again: {short(seen)}"
    assert seen[-1][1] in ("ended", "idle"), short(seen)
    return f"healed={healed} · {short(seen)[-1:]}"


async def her_prose_read_on_its_words(p):
    """🛰️ A59b · the trail replaying her words: a pick in her prose (bold, italics, an emoji in every sentence), each side
    still being written as it's read · every road under its own sentence on both sides, the lead never back"""
    await p.send("[[pick]] [[pickrich]] [[pace=120]] two little stories in my prose please")
    a, b = await p.until(PAIR, 40, what="the pick")
    await p.until(f"(t => t.state === 'playing' && t.part !== null && t.part >= 0)({THREAD})", 60, what="her voice")
    rows = await sample(p, 90, until=lambda r: r.get("state") in ("ended", "idle"))
    j = judge(rows)
    read = {r["mid"] for r in rows if r.get("band") and r.get("state") == "playing"}
    assert {a, b} <= read, f"both sides weren't read with the trail: {sorted(x[-6:] for x in read)}"
    assert j["finishing"]["writing"] and j["finishing"]["written"], f"no side finished under her voice: {j['finishing']}"
    assert not j["off"], f"{len(j['off'])} looks found the road under other words: {j['off'][:3]}"
    assert not j["back"], f"the lead stepped back inside a sentence: {j['back'][:4]}"
    glide = j["moving"] / max(1, j["moving"] + j["still"])
    assert glide >= 0.9, f"the lead sat still between looks while she spoke ({j['still']} still, {j['moving']} gliding)"
    return f"{j['judged']} looks · {j['sentences']} sentences · glide {glide:.2f} · found again {await redrawn(p)}×"


# ── 🍒 A-MEND-b · everything queued for the other side, its cue included ─────────────────────────────────────────
OPEN = '**/api/v1/audio/petal-stream'
FEED = '**/api/v1/audio/petal-stream/feed/**'
REC = """(() => { window.__rec = []; const loop = () => { const th = window.petalVoice && window.petalVoice.thread;
  if (th) window.__rec.push([th.state, th.message_id, th.clock ? th.clock.t : null]);
  if (window.__rec.length < 30000) requestAnimationFrame(loop); }; requestAnimationFrame(loop); return true; })()"""
EVENTS = """(ticket) => { window.__ev = []; const es = new EventSource('/api/v1/audio/petal-stream/' + encodeURIComponent(ticket) + '/events');
  for (const k of ['saying', 'sentence', 'end', 'stop']) es.addEventListener(k, (e) => {
    try { window.__ev.push([k, JSON.parse(e.data)]); } catch (x) {} if (k === 'end' || k === 'stop') es.close(); });
  return true; }"""


async def keep_left_as_it_opens(p):
    """her 💗 on the left while its stream still opens (the open held back): once it opens, the rig is told nothing
    follows the left · the right is never read, not even its cue"""
    held, cuts = [], []

    async def slow_open(route):
        if route.request.method == 'POST':
            held.append(time.monotonic())
            await asyncio.sleep(3.5)
        await route.continue_()

    def told(req):
        if '/petal-stream/feed/' in req.url and req.method == 'POST':
            try:
                cuts.append(json.loads(req.post_data or '{}'))
            except ValueError:
                pass

    await p.p.route(OPEN, slow_open)
    p.p.on('request', told)
    try:
        a, b = await open_pick(p)  # both sides written: her 💗 on both while her voice still opens
        assert held, 'her voice opened before her 💗 could come: nothing held back'
        await keep(p, a)
        th = await p.js(THREAD)
        assert th['state'] in ('loading', 'idle'), f'her voice was already playing: {th}'
        seen = await watch(p, 12)
    finally:
        await p.p.unroute(OPEN, slow_open)
        p.p.remove_listener('request', told)
    assert any(c.get('cut_after') == a for c in cuts), f'the rig was never told: {cuts}'
    assert not [s for s in seen if s[2] == b and s[1] in ('loading', 'playing')], f'the right was read: {short(seen)}'
    assert [s for s in seen if s[2] == a and s[1] == 'playing'], f'the left never played: {short(seen)}'
    assert seen[-1][1] in ('ended', 'idle'), short(seen)
    why = (await p.auto())['why']
    assert any('told once its stream opens' in w for w in why), why[-6:]
    return short(seen)[-2:]


async def keep_left_word_slow(p):
    """her 💗 on the left mid-way, her word slow to reach the rig (held back 7 s): the rig goes on into the right's cue,
    yet she ends on her clock right where the right begins, never a breath of its cue"""

    async def slow_cut(route):
        await asyncio.sleep(7.0)
        await route.continue_()

    await p.p.route(FEED, slow_cut)
    try:
        await p.js(REC)
        a, b = await open_pick(p)
        await at(p, a, 0)  # the left speaks: neither heard to its end yet
        ticket = (await p.js(THREAD)).get('ticket')
        assert ticket, 'a stream reads the pick'
        await p.p.evaluate(EVENTS, ticket)  # her events door, read beside the page's own
        await keep(p, a)
        await p.until(f"(t => t.state === 'ended' || t.state === 'idle')({THREAD})", 60, what='her voice ends')
        await p.until("window.__ev.some(([k, d]) => k === 'saying' && d.cue && d.message_id === " + json.dumps(b) + ")", 15,
                      what="the right's cue in the stream (the rig went on, her word not there yet)")
    finally:
        await p.p.unroute(FEED, slow_cut)
    ev = await p.js('window.__ev')
    rec = await p.js('window.__rec')
    cue = next(d for k, d in ev if k == 'saying' and d.get('cue') and d.get('message_id') == b)
    heard = [t for st, mid, t in rec if st == 'playing' and t is not None]
    last = max(heard) if heard else None
    assert last is not None and last < cue['start'] + 0.02, f"a breath of the right's cue played: her clock {last} · its cue at {cue['start']}"
    assert not [r for r in rec if r[1] == b and r[0] == 'playing'], 'the right was heard'
    steps = await p.js('window.petalVoice.steps')
    assert any('kept this reply' in (s.get('cause') or '') for s in steps), [s.get('cause') for s in steps][-5:]
    return f"ended at {last:.3f} s · the right's cue at {cue['start']:.3f} s"


SCENARIOS = [
    ("left heard, right playing → keep LEFT: stops, nothing replays", left_heard_keep_left),
    ("left heard, cue two → keep LEFT: stops, nothing replays", left_heard_cue_two_keep_left),
    ("left heard, right mid-way → keep RIGHT: plays on to its end", left_heard_keep_right),
    ("left mid-sentence → keep RIGHT: from its start", neither_heard_keep_right),
    ("left mid-sentence → keep LEFT: plays on, the right never read", neither_heard_keep_left),
    ("both heard → keep LEFT: nothing replays", both_heard_keep_each),
    ("a heal mid-left → keep LEFT once the right plays: nothing replays", heal_mid_left_then_keep_left),
    ("her prose read as it's written: the trail stays on each side's words, never back", her_prose_read_on_its_words),
    ("🍒 keep LEFT while her voice still opens: the right never read, not even its cue", keep_left_as_it_opens),
    ("🍒 keep LEFT, her word slow to reach the rig: she ends where the right begins", keep_left_word_slow),
]

knobs(pace={"petal": 30}, rtf={"petal": 0.2})
rhythm(True)
try:
    run(S, SCENARIOS)
finally:
    rhythm(False)
    knobs()
sys.exit(S.done())

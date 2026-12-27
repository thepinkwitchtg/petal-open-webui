"""🧪 page · A-BLOOM (dec 22) · her small wishes and the mend, desktop and phone, in her skin

  release notes        the release notes wear her skin on 0.14 (the title's gradient, "Okay, Let's Go!" filled, no
                       plain white): the room's handle is the modal's 80vh now
  her thumb again      her same thumb again takes it back: dark on the tap's own frame, the note window closed, the
                       row keeps no verdict (rating null, petal_cleared {was: 1}), "👍🏻 undone" said · a double tap is
                       one tap (it stays lit) · the other thumb flips as before
  ✂️ the mend          a reply whose marks were left open wears the ✂️ on its row: one tap, a copy beside it with only
                       its marks mended, selected, stamped petal_mend {of, v: 2, marks} (the original {copy}) · no ✂️ after
  the tilde wave       a line Petal opens with a lone ~ shows its marks (italic, bold, code); ~~double~~ still strikes
  🚩 what went wrong   her 🚩 asks first (😈 intrusion · ✂️ cut short · both · other): Escape lets it go, a choice files
                       it, the gate is told the kinds and her diary page wears them
  her speaking time    a long whisper stays as long as her voice would take to say it (her voice's pace from its tail
                       door, + 1.5 s), a short one keeps her quiet as before"""

import json
import sys
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from api import Api  # noqa: E402
from check import Suite  # noqa: E402
from page import THREAD, call, knobs, model_knobs, rhythm, run, settings  # noqa: E402

S = Suite('page · bloom')
A = Api()
GATE = f"http://127.0.0.1:{A.state['ports']['voice']}"
NEWEST = """(() => { const b = [...document.querySelectorAll('button[aria-label="Good Response"]')];
    const m = b.length && b[b.length - 1].closest('[id^=message-]'); return m ? m.id.slice(8) : null; })()"""
NOW = '(window.petalHush && window.petalHush.now ? window.petalHush.now() : null)'
LOOP = '(window.petalHush && window.petalHush.loop ? window.petalHush.loop() : null)'
QUIET = 5


async def tap(p, sel: str) -> None:
    await (p.p.tap(sel) if p.device == 'phone' else p.p.click(sel))


async def reply_to(p, text: str, words: str) -> str:
    """a fresh chat, her message, Petal's reply → the reply's id (once its words are on the page)"""
    await p.new_chat()
    await p.send(text)
    await p.until(f"document.body.innerText.includes({json.dumps(words)})", 60, what='the reply')
    return await p.until(NEWEST, 30, what='her thumbs (the reply whole)')


def rows_for(mid: str) -> list:
    return [f for f in (call('GET', '/api/v1/evaluations/feedbacks/all/export') or []) if (f.get('meta') or {}).get('message_id') == mid]


async def until_row(mid: str, test, what: str, timeout: float = 20) -> dict:
    t0 = time.monotonic()
    last = None
    while time.monotonic() - t0 < timeout:
        rows = rows_for(mid)
        last = rows[-1] if rows else None
        if last and test(last.get('data') or {}):
            return last
        time.sleep(0.2)
    raise TimeoutError(f'{what} (last row: {json.dumps((last or {}).get("data"))[:300]})')


# ── release notes in her skin ──────────────────────────────────────────────
ROOM = """(() => { const room = document.querySelector('[class*="max-h-[80vh]"]'); if (!room) return null;
    const h2 = room.querySelector('h2'), b = room.querySelector(':scope > div:last-child > button');
    if (!h2 || !b) return null; const s = getComputedStyle(h2), bs = getComputedStyle(b);
    return {fill: s.webkitTextFillColor, bg: s.backgroundImage, btn: bs.backgroundImage, color: bs.color,
            petal: document.documentElement.classList.contains('petal'), dark: document.documentElement.classList.contains('dark'),
            label: b.innerText.trim()}; })()"""


async def release_notes(p):
    before = (call('GET', '/api/v1/users/user/settings') or {}).get('ui') or {}
    try:
        call('POST', '/api/v1/users/user/settings/update', {'ui': {**before, 'version': '0.0.1'}})
        await p.new_chat()
        got = await p.until(ROOM, 30, what='the release notes')
        assert got['petal'] and got['dark'], f'in her skin, dark: {got}'
        assert 'gradient' in got['bg'] and got['fill'] in ('rgba(0, 0, 0, 0)', 'transparent'), f'the title wears her gradient: {got}'
        assert 'gradient' in got['btn'] and got['color'] != 'rgb(255, 255, 255)', f'"{got["label"]}" is filled, never plain white: {got}'
        await tap(p, '[class*="max-h-[80vh]"] > div:last-child > button')
        await p.until("!document.querySelector('[class*=\"max-h-[80vh]\"]')", 10, what='the release notes closed')
        return f"title {got['bg'][:24]}… · button {got['btn'][:24]}… · its words {got['color']}"
    finally:
        call('POST', '/api/v1/users/user/settings/update', {'ui': before})


# ── her same thumb again ───────────────────────────────────────────────────
async def thumb_again(p):
    rid = await reply_to(p, '[[single]] a story she will rate', 'The garden wakes')
    up = f'#message-{rid} button[aria-label="Good Response"]'
    down = f'#message-{rid} button[aria-label="Bad Response"]'
    pressed = lambda sel: f"document.querySelector('{sel}')?.getAttribute('aria-pressed')"  # noqa: E731
    await tap(p, up)
    await p.until(f"{pressed(up)} === 'true'", 5, what='👍🏻 lit')
    await until_row(rid, lambda d: d.get('rating') == 1, '👍🏻 landed')
    await p.p.wait_for_timeout(600)  # past a double tap
    t0 = time.monotonic()
    await tap(p, up)
    await p.until(f"{pressed(up)} === 'false'", 2, every=0.01, what='👍🏻 dark again at once')
    dark_ms = round((time.monotonic() - t0) * 1000)
    row = await until_row(rid, lambda d: d.get('rating') is None and (d.get('petal_cleared') or {}).get('was') == 1, 'no verdict on the row')
    await p.until(f"!document.getElementById('message-feedback-{rid}')", 5, what='the note window closed')
    await p.until("document.body.innerText.includes('thumbs-up undone')", 10, what='"thumbs-up undone" said')
    rows = rows_for(rid)
    assert len(rows) == 1, f'the very same row: {len(rows)}'
    await p.p.wait_for_timeout(600)
    # a double tap is one tap: two taps 60 ms apart, straight on the button (a pointer test would wait out the page's
    # scroll to her note between them, past any double tap)
    await p.js(f"(() => {{ const b = document.querySelector('{down}'); b.click(); setTimeout(() => b.click(), 60); }})()")
    await p.p.wait_for_timeout(700)
    assert await p.js(pressed(down)) == 'true', 'a double tap stays lit'
    row2 = await until_row(rid, lambda d: d.get('rating') == -1, '👎🏻 landed')
    assert 'petal_cleared' not in (row2.get('data') or {}), f'a verdict again, the stamp gone: {row2.get("data")}'
    await p.p.wait_for_timeout(600)
    await tap(p, up)  # the other thumb flips, as before
    await until_row(rid, lambda d: d.get('rating') == 1, '👍🏻 again (a flip)')
    assert await p.js(pressed(down)) == 'false' and await p.js(pressed(up)) == 'true', 'the flip'
    return f"dark in {dark_ms} ms · row {{rating: null, petal_cleared: {row['data']['petal_cleared']['was']}}} · double tap one tap · flip"


# ── ✂️ the mend ────────────────────────────────────────────────────────────
BROKEN = '**_I keep you close_** and **_hold you through the night\n\nand then *the garden sleeps.'
MENDED = '**_I keep you close_** and **_hold you through the night_**\n\nand then *the garden sleeps.*'


async def the_mend(p):
    settings(petalMend={'auto': False})  # ✂️ A-ECHO · her tap, not the auto-✂️ (page/echo.py walks that one)
    try:
        return await _the_mend(p)
    finally:
        settings(petalMend=None)


async def _the_mend(p):
    rid = await reply_to(p, '[[broken]] mend me', 'the garden sleeps')
    scissors = f'#message-{rid} [data-row-act="mend"]'
    got = await p.until(f"(() => {{ const w = document.querySelector('{scissors}'); return w ? w.dataset.rowIn : null; }})()", 10,
                        what='the ✂️ on her row')
    assert got == 'row', f'on the row by default (one tap): {got}'
    await tap(p, f'{scissors} button')
    copy = await p.until(f"(() => {{ const n = {NEWEST}; return n && n !== {json.dumps(rid)} ? n : null; }})()", 10, what='the copy, selected')
    cid = await p.until("(location.pathname.match(/\\/c\\/([^/]+)/) || [])[1] || null", 30, what='the chat id')
    t0 = time.monotonic()
    while True:
        msgs = ((call('GET', f'/api/v1/chats/{cid}') or {}).get('chat') or {}).get('history', {}).get('messages', {})
        if (msgs.get(copy) or {}).get('petal_mend'):
            break
        if time.monotonic() - t0 > 15:
            raise TimeoutError(f'the copy was never saved: {sorted(msgs)}')
        time.sleep(0.2)
    o, c = msgs[rid], msgs[copy]
    assert c['petal_mend'] == {'of': rid, 'v': 2, 'marks': 3} and o.get('petal_mend') == {'copy': copy, 'v': 2}, (o.get('petal_mend'), c['petal_mend'])  # ✂️ A-MEND-b
    assert o['content'] == BROKEN and c['content'] == MENDED, (o['content'], c['content'])
    assert c['parentId'] == o['parentId'] and copy in msgs[o['parentId']]['childrenIds'], 'beside the original'
    assert not c.get('annotation') and not o.get('annotation'), 'no thumbs land'
    em = await p.until(f"[...document.querySelectorAll('#message-{copy} em')].map((e) => e.textContent).join('|') || null", 10, what='her words, closed')
    assert 'the garden sleeps.' in em, em
    assert not await p.js(f"!!document.querySelector('#message-{copy} [data-row-act=\"mend\"]')"), 'no ✂️ on the mend'
    return f'copy {copy[:8]} · {{of, v: 2, marks: 3}} · original {{copy}} · {em}'


# ── the tilde wave ─────────────────────────────────────────────────────────
async def tilde_wave(p):
    rid = await reply_to(p, '[[tilde]] waves', 'wave')
    sel = f'#message-{rid}'
    got = await p.until(f"""(() => {{ const m = document.querySelector('{sel}'); if (!m) return null;
        const t = (q) => [...m.querySelectorAll(q)].map((e) => e.textContent);
        return {{em: t('em'), strong: t('strong'), code: t('code'), del: t('del'), text: m.innerText}}; }})()""", 10, what='the wave')
    assert 'soft' in got['em'] and 'held' in got['strong'] and '*code*' in got['code'] and 'gone' in got['del'], got
    assert '~a soft wave~' in got['text'] and '~held~' in got['text'], got['text'][:200]
    return f"em {got['em']} · strong {got['strong']} · code {got['code']} · del {got['del']}"


# ── 🚩 what went wrong ─────────────────────────────────────────────────────
def incidents() -> list:
    with urllib.request.urlopen(f'{GATE}/v1/petal/incidents', timeout=15) as r:
        return json.loads(r.read()).get('incidents') or []


async def voice_report(p):
    rid = await reply_to(p, '[[single]] a story she will hear', 'The garden wakes')
    flag = f'#message-{rid} [data-row-act="flag"] button'
    await p.until(f"!!document.querySelector('{flag}')", 60, what='her 🚩 (the reply spoken)')
    await tap(p, flag)
    choices = await p.until("[...document.querySelectorAll('[data-petal-voice-report] [data-kinds]')].map((b) => b.dataset.kinds)", 5,
                            what='the chooser')
    assert choices == ['intrusion', 'cut_short', 'intrusion cut_short', 'other'], choices
    await p.p.keyboard.press('Escape')
    await p.until("!document.querySelector('[data-petal-voice-report]')", 5, what='Escape lets it go')
    known = {i['id'] for i in incidents()}
    await tap(p, flag)
    await p.until("!!document.querySelector('[data-petal-voice-report]')", 5, what='the chooser again')
    await tap(p, '[data-petal-voice-report] [data-kinds="intrusion cut_short"]')
    await p.until("document.body.innerText.includes('intrusion + cut short')", 20, what='her report said back')
    t0 = time.monotonic()
    while True:
        new = [i for i in incidents() if i['id'] not in known and i.get('kind') == 'flag']
        if new and 'cut short' in (new[-1].get('tags') or []):
            break
        if time.monotonic() - t0 > 15:
            raise TimeoutError(f'the gate never kept her report: {new}')
        time.sleep(0.2)
    inc = new[-1]
    assert inc.get('kinds') == ['intrusion', 'cut_short'] and inc.get('tags') == ['intrusion', 'cut short'], inc
    # her voice reads on to its end (a page closed mid-reading would leave the stand-in gate a reading in flight, and
    # the next suite's titles would wait on it)
    await p.until(f"(t => t.state === 'ended')({THREAD})", 120, every=0.2, what='her voice to its end')
    return f"chooser {len(choices)} · the gate keeps {inc['kinds']} (take {inc.get('take')}) · her diary wears {inc['tags']}"


# ── her speaking time (hush) ──────────────────────────────────────────────
LONG = ' '.join(['her words keep blooming slowly in the quiet field'] * 9)
SHORT = 'a short line for you'
PACE = 0.08
REPLY_WHOLE = f"(() => {{ const n = {NOW}; return n && !n.live && n.from === 'reply (petal, as she wrote it)' ? n : null; }})()"
FIELD = """(() => {
    const g = document.querySelector('.petal-hush-glass .ph-words');
    if (g && g.textContent && getComputedStyle(g.closest('.petal-hush-glass')).visibility !== 'hidden') return g.textContent;
    const e = document.querySelector('#chat-input p.is-editor-empty');
    const c = e ? getComputedStyle(e, '::before').content : 'none';
    try { return c && c !== 'none' ? JSON.parse(c) : ''; } catch (_) { return c; }
})()"""


async def quick_quiet(p) -> None:
    """her linger's quiet at hush's shortest, her reading wait short (the pool's answer changed on its way: nothing of
    the rig's hush.json touched) · her voice's pace still the pool's own"""
    async def fix(route):
        r = await route.fetch()
        data = await r.json()
        data.update(linger=True, linger_after=QUIET, linger_max=3, linger_growth=2, reply_read_base=0, reply_read_cps=200,
                    linger_floor_s=0)  # A-HUSH-b · no floor here: her quiet and her speaking time are what this reads
        await route.fulfill(response=r, json=data)
    await p.p.route('**/api/v1/tasks/petal_hush/pool', fix)


async def speaking_time(p):
    knobs(tail={'knobs': {'s_per_char': PACE, 'hangul_pace_x': 3.0, 'min_expected_s': 0.8}, 'counts': {}})
    await quick_quiet(p)
    model_knobs(whisper=SHORT, gauges=True)  # a short open line: a long one's glass would lie over her field (phone)
    await p.new_chat()
    await p.until(f"(() => {{ const n = {NOW}; return n && n.mode === 'open' && !n.live && n.chars > 0 ? n : null; }})()", 40,
                  what='hush settled on the new chat')
    model_knobs(whisper=LONG, gauges=True)
    await p.send('[[single]] a story, then her long whisper')
    await p.until("document.body.innerText.includes('The garden wakes')", 60, what='the reply')
    n = await p.until(REPLY_WHOLE, 60, what='her long whisper, whole')
    lp = (await p.js(LOOP))['linger']
    assert n['chars'] > 300, f'a long whisper in her field: {n}'
    want = max(0.8, n['chars'] * PACE) + 1.5  # the line she reads (the field keeps what fits its rows)
    assert lp['pace']['from'] == 'voice' and lp['pace']['s_per_char'] == PACE, f'her voice’s pace, from its tail door: {lp}'
    assert abs(lp['speak_s'] - want) <= 0.11 and lp['need_s'] == round(want), f'held for her speaking time ({want:.1f} s): {lp}'
    rid = await p.until(NEWEST, 20, what='her thumbs')
    model_knobs(whisper=SHORT, gauges=True)
    await tap(p, f'#message-{rid} button[aria-label="Good Response"]')
    await p.until(f"(() => {{ const t = {FIELD}; const n = {NOW}; return t === {json.dumps(SHORT)} && n && !n.live && n.mode === 'thumb' ? n : null; }})()",
                  30, what='the short whisper, whole')
    short = (await p.js(LOOP))['linger']
    assert short['need_s'] == QUIET and short['speak_s'] < QUIET, f'a short whisper keeps her quiet: {short}'
    return f"{n['chars']} chars held {lp['need_s']} s (her voice {lp['speak_s']} s at {PACE} s/char) · a short one {short['need_s']} s"


SCENARIOS = [
    ('the release notes wear her skin', release_notes),
    ('her same thumb again takes it back', thumb_again),
    ('✂️ mends her marks into a copy beside her', the_mend),
    ('the tilde wave shows its marks', tilde_wave),
]
VOICE = [('🚩 asks what went wrong', voice_report)]
HUSH = [('a whisper stays as long as she’d take to say it', speaking_time)]

knobs()
rhythm(False)
try:
    # her voice stays quiet where it isn't the point (autoplay off): only the 🚩 needs a reply she heard
    run(S, SCENARIOS, fresh_chat=False, storage={'theme': 'petal', 'petal-autoplay': 'off'})
    run(S, VOICE, fresh_chat=False, storage={'theme': 'petal', 'petal-row-places': json.dumps({'flag': 'row'})})
    run(S, HUSH, fresh_chat=False, storage={'theme': 'petal', 'petal-autoplay': 'off'})  # hush lives in her skin
finally:
    knobs()
    model_knobs()
sys.exit(S.done())

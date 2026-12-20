"""🧪 page · porcelain only where skin lives (A-SMALL 3 · hush v0.26, desktop and phone, in her skin)

her phone showed a whisper with 👁️, then a little square of skin, then 🎀 (dec 20): a skin tone after an emoji that can't
wear one. a tone stays only right after an emoji that can wear one (💅🏻 👍🏻 🙏🏽 kept), every other leaves (👁️🏻 → 👁️,
🎀🏻 → 🎀, a lone 🏻 at the start):

  her live whisper     Petal writes it with homeless tones: every frame the field draws, from the first letter to the
                       last, is the start of the mended line, and never a homeless tone (the server mends her stream)
  a line kept before   a whisper queued from before the mend (the page's own memory): drawn mended (the page mends
                       every line it paints, the ones the server never saw)
  her pool line        a line of her pool with homeless tones: drawn mended"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from check import Suite  # noqa: E402
from page import knobs, model_knobs, rhythm, run  # noqa: E402

S = Suite('page · porcelain only where skin lives')
TONES = range(0x1F3FB, 0x1F400)
WEARS = set('💅👍🙏')  # the emojis in these lines that can wear a tone
LIVE = '🏻a gentle look 👁️🏻🎀🏻 with 💅🏻 nails and a 👍🏻 for you'
LIVE_WANT = 'a gentle look 👁️🎀 with 💅🏻 nails and a 👍🏻 for you'
KEPT = '🏻kept from before 🎀🏻 with 🙏🏽'
KEPT_WANT = 'kept from before 🎀 with 🙏🏽'
MINE = '🏻her own line 👁️🏻 and 💅🏻'
MINE_WANT = 'her own line 👁️ and 💅🏻'
NOW = '(window.petalHush && window.petalHush.now ? window.petalHush.now() : null)'
FIELD = """(() => {
    const g = document.querySelector('.petal-hush-glass .ph-words');
    if (g && g.textContent && getComputedStyle(g.closest('.petal-hush-glass')).visibility !== 'hidden') return g.textContent;
    const e = document.querySelector('#chat-input p.is-editor-empty');
    const c = e ? getComputedStyle(e, '::before').content : 'none';
    try { return c && c !== 'none' ? JSON.parse(c) : ''; } catch (_) { return c; }
})()"""
# every frame's drawn whisper, from the page's first frame on (installed before hush.js runs)
SAMPLER = ("(() => { window.__tones = []; const read = () => { try { return " + FIELD + "; } catch (_) { return ''; } };"
           " const tick = () => { const t = read(); const a = window.__tones; if (t && a[a.length - 1] !== t) a.push(t);"
           " if (a.length < 2000) requestAnimationFrame(tick); }; requestAnimationFrame(tick); })();")


def homeless(s: str) -> list:
    return [i for i, c in enumerate(s or '') if ord(c) in TONES and not (i and s[i - 1] in WEARS)]


async def pool_of(p, mine: list) -> None:
    """her pool, as the page receives it: live off for the open line, these lines her own (nothing of the rig's
    hush.json is touched)"""
    async def fix(route):
        r = await route.fetch()
        data = await r.json()
        data.update(live=False, mine=mine, petal=[], reply_lines=[])
        await route.fulfill(response=r, json=data)
    await p.p.route('**/api/v1/tasks/petal_hush/pool', fix)


async def drawn(p, want: str, from_: str, timeout: float = 30) -> dict:
    return await p.until(f"(() => {{ const t = {FIELD}; const n = {NOW}; return t === {json.dumps(want)} && n && !n.live "
                         f"&& n.from === {json.dumps(from_)} ? n : null; }})()", timeout, what=f'{want!r} from {from_}')


async def live_whisper(p):
    model_knobs(whisper=LIVE, whisper_pace_ms=90)  # a word every 90 ms: the frames can be watched
    await p.p.context.add_init_script(SAMPLER)
    await p.new_chat()
    n = await p.until(f"(() => {{ const n = {NOW}; return n && n.mode === 'open' && !n.live && n.chars > 0 ? n : null; }})()", 40,
                      what='her open line, whole')
    field = await p.js(FIELD)
    seen = await p.js('window.__tones || []')
    assert field == LIVE_WANT, f'the whole whisper, mended: {field!r}'
    assert len(seen) >= 3, f'her line drawn in steps: {seen}'
    bad = [s for s in seen if homeless(s)]
    assert not bad, f'a homeless tone was drawn: {bad[:3]}'
    off = [s for s in seen if not LIVE_WANT.startswith(s)]
    assert not off, f'every frame the start of the mended line: {off[:3]}'
    assert n['chars'] == len(LIVE_WANT.encode('utf-16-le')) // 2, n
    return f'{len(seen)} frames drawn, none homeless · whole: {field}'


async def kept_from_before(p):
    await pool_of(p, ['a line of her pool, never shown here'])
    q = json.dumps([{'line': KEPT, 'at': 0}])
    await p.p.context.add_init_script(
        "(() => { try { const q = " + q + "; q[0].at = Date.now(); localStorage.setItem('petal.hush.queue', JSON.stringify(q)); } catch (_) {} })();")
    await p.new_chat()
    await drawn(p, KEPT_WANT, 'queue (petal, written earlier)')
    recent = await p.js("JSON.parse(localStorage.getItem('petal.hush.recent') || '[]')")
    assert recent and recent[0] == KEPT_WANT, f'what she saw is remembered mended (her next ask avoids it): {recent}'
    return f'the queued line drawn mended: {KEPT_WANT}'


async def her_pool_line(p):
    await pool_of(p, [MINE])
    await p.new_chat()
    await drawn(p, MINE_WANT, 'pool')
    return f'her pool line drawn mended: {MINE_WANT}'


SCENARIOS = [
    ('her live whisper: every frame mended, never a homeless tone', live_whisper),
    ('a line kept from before: drawn mended', kept_from_before),
    ('her pool line: drawn mended', her_pool_line),
]

knobs()
rhythm(False)
try:
    run(S, SCENARIOS, fresh_chat=False, storage={'theme': 'petal', 'petal-autoplay': 'off'})  # her skin: hush lives in it
finally:
    model_knobs()
sys.exit(S.done())

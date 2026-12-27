"""🧪 page · A-HUSH-b · her dials are hers (hush v0.31, desktop and phone, in her skin)

lily dec 27: "the artificial 10 max takes my sense of agency away and I dont like it" · every dial the pool sends is
used as it came, the page clamps nothing:

  past ten lingers     linger_max 25 (the page cut it to 10 before): the 11th linger comes, and the page says 25
  her floor            a small line stays at least linger_floor_s before a linger replaces it (its speaking time is a
                       couple of seconds, her quiet shorter): the loop says the floor holds it, and the linger waits
  presence, her device presence_min 0.99 (nearly sure she's here): on her computer the linger waits for her to stir
                       (an empty room), and comes at her first move · on her phone presence_min_phone (0, the pool's
                       default) is the one used: the linger comes on time, the phone closing itself is the guard
  the hush card        Settings → 🌸 Petal → 👄 Hush, from her hush.json (planted in the replica's own lenses, never the
                       fork's): her dials as she set them, what was refused or adjusted with what she wrote and why"""

import json
import shutil
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from api import Api  # noqa: E402
from check import Suite  # noqa: E402
from page import knobs, model_knobs, rhythm, run  # noqa: E402

S = Suite('page · her hush dials')
A = Api()
LENSES = Path(A.state['root']).resolve() / 'lenses'
SHORT = 'still here 💗'  # a small line: her voice says it in about two seconds
NOW = '(window.petalHush && window.petalHush.now ? window.petalHush.now() : null)'
LOOP = '(window.petalHush && window.petalHush.loop ? window.petalHush.loop() : null)'
DIALS = '(window.petalHush && window.petalHush.dials ? window.petalHush.dials() : null)'


async def pool_fix(p, **over) -> None:
    """her pool as the page receives it, changed on its way (nothing of the rig's hush.json is touched)"""
    async def fix(route):
        r = await route.fetch()
        data = await r.json()
        data.update(over)
        await route.fulfill(response=r, json=data)
    await p.p.route('**/api/v1/tasks/petal_hush/pool', fix)


async def open_whole(p) -> float:
    """the new chat's open line, whole → when (the test's clock)"""
    await p.until(f"(() => {{ const n = {NOW}; return n && n.mode === 'open' && !n.live && n.chars > 0 ? n : null; }})()", 40,
                  what='her open line, whole')
    return time.monotonic()


async def linger_n(p, n: int, timeout: float) -> float:
    await p.until(f"(() => {{ const n = {NOW}; return n && !n.live && (n.from || '').startsWith('linger {n} ') ? n : null; }})()", timeout,
                  every=0.05, what=f'linger {n}, whole')
    return time.monotonic()


# ── past ten lingers ──
async def past_ten_lingers(p):
    model_knobs(whisper=SHORT)
    await pool_fix(p, linger=True, linger_max=25, linger_growth=1, linger_after=3, linger_floor_s=0)
    await p.new_chat()
    await open_whole(p)
    d = await p.js(DIALS)
    assert d['used']['linger_max'] == 25 and d['used']['linger_growth'] == 1, f'her dials as the pool sent them: {d["used"]}'
    t0 = time.monotonic()
    await linger_n(p, 11, 120)
    lp = await p.js(LOOP)
    lg = (lp or {}).get('linger') or {}
    assert lg.get('count') == 11, f'the loop goes on past ten: {lp}'
    return f"linger 11 came {round(time.monotonic() - t0, 1)} s after the open line · the loop armed for 12 (max 25)"


# every frame the loop changes, on the page's own clock (installed before hush.js runs): where the field's line came
# from, the linger's count, what it needs and the quiet it has counted · a test's polls can come late on a busy frame,
# the page's own clock never does
FLOOR_SAMPLER = r"""(() => { window.__fw = []; const tick = () => { try {
  const h = window.petalHush; const n = h && h.now ? h.now() : null; const l = h && h.loop ? h.loop() : null; const lg = l && l.linger;
  const row = { t: Date.now(), from: n ? n.from : null, live: !!(n && n.live), count: lg ? lg.count : null,
                need: lg ? lg.need_s : null, floor: lg ? lg.floor_s : null, speak: lg ? lg.speak_s : null, q: lg ? lg.quiet_s : null };
  const a = window.__fw, last = a[a.length - 1];
  if (!last || ['from', 'live', 'count', 'need', 'q'].some((k) => last[k] !== row[k])) a.push(row);
} catch (_) {} if (window.__fw.length < 5000) requestAnimationFrame(tick); }; requestAnimationFrame(tick); })();"""


# ── her floor holds a small line ──
async def her_floor(p):
    model_knobs(whisper=SHORT)
    await pool_fix(p, linger=True, linger_max=1, linger_growth=1, linger_after=2, linger_floor_s=8)
    await p.p.context.add_init_script(FLOOR_SAMPLER)
    await p.new_chat()
    await p.until("(window.__fw || []).some((r) => (r.from || '').startsWith('linger 1 '))", 40,
                  what='linger 1, after her small open line (in the page\'s own frames)')
    rows = await p.js('window.__fw || []')
    # the quiet is armed the moment her line is whole at the server (its last letters may still be typing in): the
    # hold is counted from there, as hush counts it
    arm = next((r for r in rows if r['count'] == 0), None)
    begin = next((r for r in rows if (r['from'] or '').startswith('linger 1 ')), None)
    assert arm and begin, f'the quiet armed, then linger 1: {rows[-4:]}'
    assert arm['need'] == 8 and arm['floor'] == 8 and (arm['speak'] or 0) < 8, f'her floor holds the small line: {arm}'
    held = round((begin['t'] - arm['t']) / 1000, 2)
    # a frame showing the armed quiet can come a little after the arming on a busy frame (her line's ink): half a
    # second of room, far from the 2.3 s her line would have held without her floor
    assert held >= 8 - 0.5 and (begin['q'] or 0) >= 8, f'the linger replaced the small line before her floor: {held} s ({begin})'
    return f"a small line (her voice {arm['speak']} s, her quiet 2 s) held {held} s by her floor of 8 s"


async def floor_default(p):
    """no floor of hers: the pool's own default (30 s) reaches the page and holds the line"""
    model_knobs(whisper=SHORT)
    await pool_fix(p, linger=True, linger_max=1, linger_growth=1, linger_after=2)
    await p.new_chat()
    await open_whole(p)
    lp = await p.js(LOOP)
    lg = (lp or {}).get('linger') or {}
    assert lg.get('floor_s') == 30 and lg.get('need_s') == 30, f'the floor by default: {lp}'
    d = await p.js(DIALS)
    assert (d['server'] or {}).get('linger_floor_s', {}).get('by') == 'default', d['server']
    return 'floor 30 s by default (the pool\'s): the small line\'s quiet armed at 30 s'


# ── presence on the right device ──
async def presence_by_device(p):
    model_knobs(whisper=SHORT)
    await pool_fix(p, linger=True, linger_max=1, linger_growth=1, linger_after=2, linger_floor_s=0, presence_min=0.99)
    await p.new_chat()
    t_whole = await open_whole(p)
    d = await p.js(DIALS)
    if p.device == 'phone':
        assert d['used']['presence_now'] == 0 and d['used']['presence_min_phone'] == 0, f'her phone uses its own floor: {d["used"]}'
        t_linger = await linger_n(p, 1, 30)
        return f"her phone: presence_min_phone 0 used (presence_min 0.99 is her computer's) · the linger on time, {round(t_linger - t_whole, 1)} s"
    assert d['used']['presence_now'] == 0.99, f'her computer uses presence_min: {d["used"]}'
    await p.until(f"(() => {{ const l = {LOOP}; return l && l.linger && l.linger.waiting_you ? l : null; }})()", 30,
                  what='the linger waiting for her to stir (not sure she is here)')
    await p.p.wait_for_timeout(3000)
    n = await p.js(NOW)
    assert not (n.get('from') or '').startswith('linger'), f'no linger into an empty room: {n}'
    t_stir = time.monotonic()
    await p.p.mouse.move(400, 300)
    await p.p.mouse.move(420, 320)
    t_linger = await linger_n(p, 1, 30)
    return f"her computer: waited for her (presence_min 0.99) · her first move brought the linger {round(t_linger - t_stir, 1)} s later"


# ── the hush card ──
HERS = {'linger_max': 25, 'linger_after': 0.5, 'presence_fade': 'soon', 'linger_floor_s': 45, 'linger_maxx': 9}


async def the_card(p):
    await p.new_chat()
    if not await p.p.query_selector('.phh-sheet'):
        await (p.p.tap('[data-petal-heart]') if p.device == 'phone' else p.p.click('[data-petal-heart]'))
    await p.p.wait_for_selector('.phh-sheet', state='visible', timeout=5000)
    await (p.p.tap('.phh-foot') if p.device == 'phone' else p.p.click('.phh-foot'))
    await p.p.wait_for_selector('[data-petal-hush-card-line]', timeout=15000)
    await p.p.evaluate("document.querySelector('[data-petal-hush-card-line]').scrollIntoView({block: 'center'})")
    line = await p.until("(() => { const e = document.querySelector('[data-petal-hush-card-line]'); const t = e ? e.textContent.trim() : '';"
                         " return t.includes('hush.json') ? t : null; })()", 15, what='the card says where her dials come from')
    assert 'refused or adjusted' in line and 'key the rig does not know' in line, f'the card line: {line!r}'
    changed = await p.js("""[...document.querySelectorAll('[data-petal-hush-card-changed] [data-petal-hush-dial]')]
        .map((e) => [e.getAttribute('data-petal-hush-dial'), e.textContent.trim()])""")
    names = [c[0] for c in changed]
    assert sorted(names) == ['linger_after', 'presence_fade'], f'refused or adjusted, by name: {changed}'
    said = dict(changed)
    assert 'you wrote 0.5' in said['linger_after'] and 'again and again' in said['linger_after'], said['linger_after']
    assert 'you wrote “soon”: refused (not a number), the default 60 is used' in said['presence_fade'], said['presence_fade']
    chips = await p.js("""Object.fromEntries([...document.querySelectorAll('[data-petal-hush-card-dials] [data-petal-hush-dial]')]
        .map((e) => [e.getAttribute('data-petal-hush-dial'), [e.getAttribute('data-by'), e.textContent.trim()]]))""")
    assert chips.get('linger_max') == ['yours', 'linger_max 25'], f'her linger_max as she set it: {chips.get("linger_max")}'
    assert chips.get('linger_floor_s') == ['yours', 'linger_floor_s 45'], chips.get('linger_floor_s')
    assert chips.get('presence_min_phone', [None])[0] == 'default', chips.get('presence_min_phone')
    return f"{line} · {len(chips)} dials shown"


SCENARIOS = [
    ('past ten lingers: linger_max 25 honoured', past_ten_lingers),
    ('her floor holds a small line', her_floor),
    ('her floor by default: 30 s', floor_default),
    ('presence on the right device', presence_by_device),
]

knobs()
rhythm(False)
try:
    run(S, SCENARIOS, fresh_chat=False, storage={'theme': 'petal', 'petal-autoplay': 'off'})  # her skin: hush lives in it
    made = not LENSES.exists()
    LENSES.mkdir(parents=True, exist_ok=True)
    had = (LENSES / 'hush.json').read_text(encoding='utf-8') if (LENSES / 'hush.json').exists() else None
    try:
        (LENSES / 'hush.json').write_text(json.dumps(HERS), encoding='utf-8')
        run(S, [('the hush card says which, and why', the_card)], fresh_chat=False, storage={'theme': 'petal', 'petal-autoplay': 'off'})
    finally:
        if had is not None:
            (LENSES / 'hush.json').write_text(had, encoding='utf-8')
        else:
            (LENSES / 'hush.json').unlink(missing_ok=True)
            if made:
                shutil.rmtree(LENSES, ignore_errors=True)
finally:
    model_knobs()
sys.exit(S.done())

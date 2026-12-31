"""🧪 page · A-KEEP (dec 28) · what she chose stays, as she sees it (desktop and phone, in her skin)

  the bar      exactly as it was before A-NOEMOJI: her 💗 heart just before her model's name, her pinned heart filter
               in its own 💗, the pick-arm's 🍒, the ear's 🎧 on the phone · the same 30 px heart
  the heart    its rows went back to their calm pictures (A-KEEP-b, dec 29: "the cherry gone for good"): an outline
               picture on every row, a pin on every pin, no emoji in it but what is hers on the bar · what is on reads
               in true white with its picture in pink · its view of the reply row in the row's own pictures
  the pick     nothing above its two replies (PC and phone): no words, no picture, no dots · its name kept for
               screen readers · her 💗 on "this one" · on the phone the browser's own swipe, one card at a time, and
               her tap picks the card she swiped to
  the sleep    the card wears 😴, never 😪 right after a 😪 · a card keeps the face it was first shown with (a 😪
               in the emoji font, the chat opened again)
  the moons    the ask wears 🌕 flowing · 🌗 ignore · 🌑 off · her tap folds the small moon onto the reply, kept"""

import json
import sys
import time
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
import standins  # noqa: E402
from api import Api  # noqa: E402
from check import Suite  # noqa: E402
from page import B, call, knobs, rhythm, run, settings  # noqa: E402

S = Suite('page · what she chose stays')
A = Api()
HEART = '[data-petal-heart]'
PINS = json.dumps([f'filter:{standins.HEART_ID}', 'pick'])  # her heart filter and the pick-arm, on the bar
WORDS = 'The garden wakes in a slow pink light this morning.'


async def tap(p, sel: str) -> None:
    await (p.p.locator(sel).last.tap() if p.device == 'phone' else p.p.locator(sel).last.click())


def seeded(title: str, replies: list[dict], model: str = 'stub') -> tuple[str, str, list[str]]:
    """a chat as the rig keeps it: her message, then each reply (done) with its own keys · → chat, hers, replies"""
    u = str(uuid.uuid4())
    ids = [str(uuid.uuid4()) for _ in replies]
    now = int(time.time()) - 60
    hist = {u: {'id': u, 'parentId': None, 'childrenIds': ids, 'role': 'user', 'content': 'good night petal', 'timestamp': now}}
    for i, (mid, extra) in enumerate(zip(ids, replies)):
        hist[mid] = {'id': mid, 'parentId': u, 'childrenIds': [], 'role': 'assistant', 'content': f'{WORDS} ({i + 1})',
                     'model': model, 'done': True, 'timestamp': now, **extra}
    res = call('POST', '/api/v1/chats/new', {'chat': {'title': title, 'models': [model],
                                                       'history': {'messages': hist, 'currentId': ids[0]},
                                                       'messages': [hist[u], hist[ids[0]]]}})
    return res['id'], u, ids


def stored(cid: str) -> dict:
    return ((call('GET', f'/api/v1/chats/{cid}') or {}).get('chat') or {}).get('history') or {}


# ── 💬 the bar as it was ─────────────────────────────────────────────────────────────────────────────────────────
BAR = r"""(() => {
  const bar = document.querySelector('[data-petal-bar]');
  const heart = document.querySelector('[data-petal-heart]');
  if (!bar || !heart) return null;
  const glyph = heart.querySelector('.phh-glyph');
  let next = heart.nextElementSibling;
  while (next && !next.innerText.trim()) next = next.nextElementSibling;
  const box = heart.getBoundingClientRect();
  return {
    glyph: glyph?.textContent.trim(), glyphPic: !!glyph?.querySelector('svg'),
    after: next ? next.innerText.trim() : null,
    pinned: [...bar.querySelectorAll('button div[aria-hidden="true"]')].map((d) => d.textContent.trim()).filter(Boolean),
    cherry: bar.querySelector('.ppa-cherry')?.textContent.trim() ?? null,
    ear: bar.querySelector('.pec-glyph')?.textContent.trim() ?? null,
    size: [Math.round(box.width), Math.round(box.height)],
  };
})()"""


async def the_bar(p):
    card = standins.install_heart(A)
    settings(models=[card])
    try:
        await p.new_chat()
        bar = await p.until(f"({BAR}) && ({BAR}).pinned.length ? ({BAR}) : null", 20, what='the bar, her pins on it')
        assert bar['glyph'] == '💗' and not bar['glyphPic'], f'her 💗 heart: {bar}'
        assert bar['after'] and bar['after'].startswith('Stand-in Hearted'), f"her heart just before her model's name: {bar}"
        assert '💗' in bar['pinned'], f'her pinned heart filter in its own 💗: {bar}'
        assert bar['cherry'] == '🍒', f"the pick-arm's cherry: {bar}"
        assert bar['size'] == [30, 30], f'the heart keeps its 30 px square: {bar}'

        await tap(p, HEART)
        await p.p.wait_for_selector('.phh-sheet', state='visible', timeout=5000)
        ico = lambda row: (f"(() => {{ const i = document.querySelector('[data-petal-heart-row=\"{row}\"] .phh-ico');"  # noqa: E731
                           " return i ? [!!i.querySelector('svg'), i.textContent.trim()] : null; })()")
        rows = {r: await p.js(ico(r)) for r in ('pick', 'bare', 'ear', 'fusion', f'filter:{standins.HEART_ID}', 'row')}
        assert all(v == [True, ''] for v in rows.values()), f"the heart's rows in their calm pictures: {rows}"
        nails = await p.js(ico('vibes'))  # A-VIBES-e · the one row that wears its emoji again, by her word
        face = await p.js("getComputedStyle(document.querySelector('[data-petal-heart-row=\"vibes\"] .phh-ico')).fontFamily")
        assert nails == [False, '💅🏻'] and 'emoji' in face.lower(), f'vibes wears its 💅🏻: {nails} in {face}'
        pins = await p.js("[...document.querySelectorAll('.phh-sheet .phh-pin:not(.phh-knob)')].map((b) => [!!b.querySelector('svg'), b.textContent.trim()])")
        assert pins and all(x == [True, ''] for x in pins), f'each pin a pin: {pins}'
        words = await p.js("document.querySelector('.phh-sheet').innerText")
        assert not any(e in words for e in ('🍒', '📌', '🎀', '🤍')), f'no other emoji back in its rows: {words[:300]}'
        on = await p.js("""(() => { const g = document.querySelector('.phh-sheet .phh-go[aria-pressed="true"]'); return g ?
          [getComputedStyle(g.querySelector('.phh-name')).color, getComputedStyle(g.querySelector('.phh-ico')).color] : null; })()""")
        assert on and on[0] == 'rgb(255, 255, 255)' and on[1] != on[0], f'what is on: true white words, a pink picture: {on}'
        foot = await p.js("document.querySelector('.phh-foot')?.textContent.replace(/\\s+/g, ' ').trim()")
        assert foot == 'more in Settings → Petal · a pin keeps two on the bar', foot
        said = f"heart 💗 before her model · its {len(rows)} rows and {len(pins)} pins in calm pictures · foot '{foot}'"

        await tap(p, '[data-petal-heart-row="row"] [data-petal-heart-go]')
        await p.p.wait_for_selector('[data-petal-heart-sheet="row"]', timeout=5000)
        bare = await p.js("[...document.querySelectorAll('[data-petal-row-place] .phh-ico')].filter((e) => !e.querySelector('svg')).length")
        n = await p.js("document.querySelectorAll('[data-petal-row-place] .phh-ico').length")
        assert n >= 5 and not bare, f"the row's view wears the row's own pictures (the row stays calm): {bare} of {n} without"
        return said + f" · the row's view: {n} pictures"
    finally:
        settings(models=['stub'])


async def the_ear(p):
    """the phone's ear chip, pinned (her voice on, earphones in): its 🎧 on the bar, a tap tells it out and in"""
    ear = await p.until("document.querySelector('[data-petal-bar] [data-petal-ear]')", 20, what='the ear on the bar')
    glyph = await p.js("document.querySelector('[data-petal-bar] [data-petal-ear] .pec-glyph')?.textContent.trim()")
    state = await p.js("document.querySelector('[data-petal-bar] [data-petal-ear]').dataset.petalEar")
    assert ear and glyph == '🎧' and state == 'in', (glyph, state)
    await tap(p, '[data-petal-bar] [data-petal-ear]')
    await p.until("document.querySelector('[data-petal-bar] [data-petal-ear]')?.dataset.petalEar === 'out'", 5, what='earphones out')
    await tap(p, '[data-petal-bar] [data-petal-ear]')
    await p.until("document.querySelector('[data-petal-bar] [data-petal-ear]')?.dataset.petalEar === 'in'", 5, what='earphones in')
    return '🎧 on the bar · out and in again'


# ── 🍒 the pick: nothing above its two replies ───────────────────────────────────────────────────────────────────
def pick_chat() -> tuple[str, list[str]]:
    u, a, b = (str(uuid.uuid4()) for _ in range(3))
    now = int(time.time()) - 30
    hist = {u: {'id': u, 'parentId': None, 'childrenIds': [a, b], 'role': 'user', 'content': 'two little stories', 'timestamp': now}}
    for slot, mid in enumerate((a, b)):
        text = f'{WORDS} A small bird follows her from branch to branch, story {slot + 1}.'
        hist[mid] = {'id': mid, 'parentId': u, 'childrenIds': [], 'role': 'assistant', 'content': text, 'model': 'stub',
                     'done': True, 'timestamp': now, 'usage': {'completion_tokens': len(text) // 4},
                     'petal_pick': {'pair': [a, b], 'slot': slot, 'seed': 7 + slot, 'pull': None, 'frame_sha': 'f' * 64,
                                    'baseline': {'strength': 0}}}
    res = call('POST', '/api/v1/chats/new', {'chat': {'title': 'two little stories', 'models': ['stub'],
                                                       'history': {'messages': hist, 'currentId': a}, 'messages': [hist[u], hist[a]]}})
    return res['id'], [a, b]


PICK = r"""(() => {
  const el = document.querySelector('[data-petal-pick]');
  if (!el) return null;
  const cols = el.querySelector('.pp-cols');
  const first = el.firstElementChild;
  const above = cols ? [...el.childNodes].slice(0, [...el.childNodes].indexOf(cols)).filter((n) =>
    n.nodeType === 1 ? n.getBoundingClientRect().height > 0 || n.textContent.trim() : n.textContent.trim()).length : -1;
  const top = cols ? cols.getBoundingClientRect().top - el.getBoundingClientRect().top : null;
  const st = cols ? getComputedStyle(cols) : null;
  return {
    first: first ? first.classList.contains('pp-cols') : null, above, top,
    role: el.getAttribute('role'), name: el.getAttribute('aria-label'),
    heads: el.querySelectorAll('.pp-head, .pp-dots, [role=tablist]').length,
    hearts: [...el.querySelectorAll('[data-pick-this]')].map((b) => b.innerText.replace(/\s+/g, ' ').trim()),
    snap: st ? st.scrollSnapType : null, scroll: st ? st.overflowX : null,
    seen: el.dataset.pickSeen ?? null,
  };
})()"""


async def the_pick(p):
    cid, (a, b) = pick_chat()
    await p.p.goto(f'{B}/c/{cid}', wait_until='domcontentloaded')
    got = await p.until(f"(x => x && x.hearts.length === 2 ? x : null)({PICK})", 30, what='the pick, both ready')
    assert got['first'] is True and got['above'] == 0 and abs(got['top']) < 1, f'nothing above the two replies: {got}'
    assert got['heads'] == 0, f'no head, no label, no dots: {got}'
    want = 'swipe between them · tap the one that feels right' if p.device == 'phone' else 'two replies · tap the one that feels right'
    assert got['role'] == 'group' and got['name'] == want, f'its name, for screen readers: {got}'
    assert got['hearts'] == ['💗 this one', '💗 this one'], f'her 💗 on "this one": {got}'
    for words in ('two replies · tap', 'swipe between them'):
        assert not await p.js(f"document.querySelector('[data-petal-pick]').innerText.includes({json.dumps(words)})"), f'never shown: {words}'
    if p.device == 'phone':  # her swipe: the browser's own scroll, one card at a time · then her tap on the one she sees
        assert got['snap'] == 'x mandatory' and got['scroll'] == 'auto' and got['seen'] == '0', f'one card at a time: {got}'
        await p.js("(() => { const c = document.querySelector('[data-petal-pick] .pp-cols'); c.scrollTo({left: c.scrollWidth}); })()")
        await p.until("document.querySelector('[data-petal-pick]')?.dataset.pickSeen === '1'", 5, what='the second card, swiped to')
        await tap(p, f'[data-pick-this="{b}"]')
        chosen = b
    else:
        await tap(p, f'[data-pick-this="{a}"]')
        chosen = a
    await p.until("!document.querySelector('[data-petal-pick]')", 10, what='the pick closed on her choice')
    t0 = time.monotonic()
    while stored(cid).get('currentId') != chosen:
        assert time.monotonic() - t0 < 10, 'her branch saved'
        time.sleep(0.25)
    return f"nothing above · named '{got['name']}' · 💗 this one ×2" + (' · swiped to 2 · picked it' if p.device == 'phone' else ' · picked the left')


# ── 😴 the sleep card's face ─────────────────────────────────────────────────────────────────────────────────────
def sleep_stamp(gid: str) -> dict:
    t = int(time.time()) - 9000
    return {'guess_id': gid, 'question': 'asleep', 'at': t, 'said': 'asleep', 'p': 0.86, 'window_min': 15, 'shown_at': t + 4}


FACE = r"""(() => { const f = document.querySelector('[data-petal-sleep] [data-sleep-face]'); return f ? [f.textContent.trim(),
  f.dataset.sleepFace, getComputedStyle(f).fontFamily, !!f.querySelector('svg'),
  document.querySelector('[data-petal-sleep]').innerText] : null; })()"""
FACES = "JSON.parse(localStorage.getItem('petal-sleep-faces') || 'null')"


async def the_sleep(p):
    cid, _u, (mid,) = seeded('a night', [{'petal_sleep': sleep_stamp(f'g-keep-{p.device}-{int(time.time())}')}])
    await p.js("localStorage.setItem('petal-sleep-faces', JSON.stringify({last: '😪', by: {}}))")  # the card before: a tease
    await p.p.goto(f'{B}/c/{cid}', wait_until='domcontentloaded')
    face = await p.until(FACE, 30, what='the sleep card')
    assert face[0] == face[1] == '😴' and not face[3], f'😴, never twice 😪 in a row: {face}'
    assert 'emoji' in face[2].lower(), f'in the emoji font: {face[2]}'
    assert 'asleep at' in face[4] and '86 % sure' in face[4], face[4]
    kept = await p.js(FACES)
    assert kept['last'] == '😴' and kept['by'].get(mid) == '😴', f'remembered on her device: {kept}'
    # a card keeps the face it was first shown with: this one, a 😪 (as if drawn so), the chat opened again
    await p.js(f"localStorage.setItem('petal-sleep-faces', JSON.stringify({{last: '😪', by: {{{json.dumps(mid)}: '😪'}}}}))")
    await p.p.goto(f'{B}/c/{cid}', wait_until='domcontentloaded')
    face = await p.until(FACE, 30, what='the sleep card again')
    assert face[0] == '😪' and not face[3], f'its own face kept: {face}'
    assert (await p.js(FACES))['last'] == '😪', 'a card shown again draws nothing'
    return f"😴 after a 😪 · its 😪 kept on a second look · font {face[2][:60]}"


# ── 🌕 the fusion moons ──────────────────────────────────────────────────────────────────────────────────────────
MOONS = r"""[...document.querySelectorAll('[data-petal-fusion="asking"] .pf-choice')].map((b) =>
  [b.dataset.moon, b.querySelector('.pf-glyph')?.textContent.trim(), b.querySelector('.pf-label')?.textContent.trim()])"""
FOLDED = r"""(() => { const m = document.querySelector('[data-petal-fusion="folded"] .pf-moon');
  if (!m || document.querySelector('[data-petal-fusion] .pf-card')) return null; // the ask's card still leaving: once it's gone
  return [m.textContent.trim(), m.dataset.moon, m.offsetWidth, m.offsetHeight, !!m.querySelector('svg'),
  getComputedStyle(m).fontFamily, 1.5 * parseFloat(getComputedStyle(document.documentElement).fontSize)]; })()"""


async def the_moons(p):
    cid, _u, (mid,) = seeded('a fusion', [{'petal_fusion': {'asked_at': int(time.time()) - 30, 'why': 'her bounds', 'turn_index': 4}}])
    await p.p.goto(f'{B}/c/{cid}', wait_until='domcontentloaded')
    moons = await p.until(f"(m => m.length === 3 ? m : null)({MOONS})", 30, what='the ask, its three moons')
    assert moons == [['flowing', '🌕', 'flowing'], ['mixed', '🌗', 'ignore'], ['off', '🌑', 'off']], f'🌕 flowing · 🌗 ignore · 🌑 off: {moons}'
    await tap(p, '[data-petal-fusion="asking"] .pf-choice[data-moon="flowing"]')
    folded = await p.until(FOLDED, 10, what='the small moon, folded')
    assert folded[0] == '🌕' and folded[1] == 'flowing' and not folded[4], f'the small moon on the reply: {folded}'
    # the tiny moon as it was before A-NOEMOJI: 1.5rem round at the page's own size (its own box, the appear aside)
    assert folded[2] >= folded[6] - 0.5 and folded[3] >= folded[6] - 0.5, f'its tap target: {folded}'
    assert 'emoji' in folded[5].lower(), f'in the emoji font: {folded[5]}'
    t0 = time.monotonic()
    while ((stored(cid).get('messages') or {}).get(mid) or {}).get('petal_fusion', {}).get('score') != 'flowing':
        assert time.monotonic() - t0 < 10, 'her moon kept by the rig'
        time.sleep(0.25)
    await p.p.goto(f'{B}/c/{cid}', wait_until='domcontentloaded')
    again = await p.until(FOLDED, 30, what='the small moon, the chat opened again')
    assert again[0] == '🌕', again
    return f'🌕 🌗 🌑 on the ask · 🌕 folded {folded[2]}×{folded[3]} px (1.5rem = {folded[6]:g}) · kept'


SCENARIOS = [
    ('the bar as it was: her 💗 heart before her model, her pins in their emoji · the heart’s rows calm again', the_bar),
    ('the pick: nothing above its two replies, named for screen readers, her 💗 on "this one", the swipe', the_pick),
    ("the sleep card: 😴, never 😪 twice in a row, each card keeping its face", the_sleep),
    ('the fusion moons: 🌕 🌗 🌑 on the ask, the small moon folded onto the reply', the_moons),
]

EAR = [('the bar as it was, on the phone: her ear in its 🎧', the_ear)]

knobs()
rhythm(False)
run(S, SCENARIOS, storage={'theme': 'petal', 'petal-autoplay': 'off', 'petal-heart-pins': PINS})
run(S, EAR, devices=('phone',), storage={'theme': 'petal', 'petal-heart-pins': json.dumps(['ear', 'pick'])})
sys.exit(S.done())

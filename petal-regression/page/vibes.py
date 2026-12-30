"""🧪 page · her look, Petal's own (A-VIBES · lily dec 24), desktop and phone, under her 🌸 skin

  first boot      nothing saved: the first look is the skin's own · her sidebar titles at 13 px in true white · the
                  pairing (A-SKIN): Petal's reply in true white, in Inter (400 · bold 700, her name line too · code
                  still mono), her field and her messages in Petal Josefin, her typing in true white · the whisper in
                  white at 0.7
  every message   her picture at 32, round, on every reply, the older ones too (painted, never clipped)
  aligned         her first letter right above where her typing starts in the field: 1366 · 1100 (her picture in the
                  margin) · 900 · 760 (tucked on her name line) · the phone (tucked) · a chat that scrolls · nothing
                  clipped
  vibes           the heart's vibes: weights stop at the face's real range, the steppers move them and the page
                  follows live, her picture's size, the whisper's strength stops at 0.7 in white, a look added in one
                  tap and worn again in one tap, kept across a reload (her account)
  a look's voice  a look carries a voice: worn, it becomes her voice pick (as Settings → Audio saves it), and her next
                  reply is spoken in it (the stand-in voice hears it)
  missing face    a look whose face isn't in the list wears Inter and says so quietly
  her glass       hush's glass in the look's face at her words' size: its rows from the field's new line, the empty
                  field's rest with it, the whisper's ink and strength
"""

import asyncio
import json
import math
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from check import Skip, Suite  # noqa: E402
from looks import FIRST as SIZES, kept  # noqa: E402
from page import B, STATE, call, knobs, model_knobs, rhythm, run, settings  # noqa: E402

S = Suite('page · her look (vibes)')
HEART = '[data-petal-heart]'
WHITE = 'rgb(255, 255, 255)'
CID = "(location.pathname.match(/\\/c\\/([^/]+)/) || [])[1] || null"
REPLIES = "document.querySelectorAll('[data-petal-say]').length"
DONE = "(n => [...document.querySelectorAll('button[aria-label=\"Good Response\"]')].length >= n)"
LONG = ' '.join(f'line {i} of a long whisper that Petal writes in an important moment, every word of it hers.'
                for i in range(1, 15)) + ' the very last words 🌸'

# computed looks, numbers only
LOOK = r"""(() => {
  const cs = (e, ...ks) => { if (!e) return null; const c = getComputedStyle(e); return Object.fromEntries(ks.map(k => [k, c[k]])); };
  const rows = [...document.querySelectorAll('[data-petal-say]')];
  const last = rows[rows.length - 1];
  const prose = last ? last.querySelector('.markdown-prose') : null;
  const empty = document.querySelector('#chat-input p.is-editor-empty');
  const before = empty ? getComputedStyle(empty, '::before') : null;
  return {
    prose: cs(prose, 'color', 'fontFamily', 'fontWeight'),
    p: cs(prose && prose.querySelector('p'), 'color', 'fontFamily', 'fontWeight'),
    strong: cs(prose && prose.querySelector('strong'), 'color', 'fontWeight', 'fontFamily'),
    em: cs(prose && prose.querySelector('em'), 'fontWeight', 'fontStyle'),
    code: cs(last && last.querySelector('.markdown-prose code'), 'fontFamily'),
    name: cs(last && last.querySelector('[data-petal-name-line] #response-message-model-name'), 'fontFamily', 'fontWeight'),
    field: cs(document.querySelector('#chat-input'), 'fontFamily', 'fontSize', 'lineHeight', 'fontWeight', 'color'),
    fieldP: cs(document.querySelector('#chat-input p'), 'fontSize', 'lineHeight', 'fontWeight'),
    bubble: cs(document.querySelector('.chat-user .markdown-prose p'), 'fontSize', 'lineHeight', 'fontWeight', 'fontFamily'),
    whisper: before ? { color: before.color, opacity: before.opacity } : null,
    title: cs(document.querySelector('#sidebar-chat-item div[dir="auto"]'), 'fontSize', 'color'),
    pic: (() => { const i = last && last.querySelector('.assistant-message-profile-image'); if (!i) return null;
      const b = i.getBoundingClientRect(); return { w: b.width, h: b.height, r: getComputedStyle(i).borderRadius }; })()
  };
})()"""

# where her words start, where her typing starts, her picture, her name, numbers only
GEO = r"""(() => {
  const r = (e) => { if (!e) return null; const b = e.getBoundingClientRect(); return { x: b.left, y: b.top, r: b.right, b: b.bottom, w: b.width, h: b.height }; };
  const glyph = (root) => {
    if (!root) return null;
    const w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, { acceptNode: (n) => (n.textContent.trim() ? 1 : 3) });
    const n = w.nextNode(); if (!n) return null;
    const i = n.textContent.search(/\S/);
    const g = document.createRange(); g.setStart(n, i); g.setEnd(n, i + 1);
    const b = g.getBoundingClientRect(); return { x: b.left, y: b.top, b: b.bottom };
  };
  const rows = [...document.querySelectorAll('[data-petal-say]')];
  const last = rows[rows.length - 1];
  const pic = last.querySelector('.assistant-message-profile-image');
  const pr = r(pic);
  const hit = document.elementFromPoint(pr.x + pr.w / 2, pr.y + pr.h / 2);
  const mc = document.querySelector('#messages-container');
  return {
    pane: document.querySelector('#chat-pane').clientWidth,
    rem: parseFloat(getComputedStyle(document.documentElement).fontSize),
    say: glyph(last.querySelector('.chat-assistant')), name: glyph(last.querySelector('#response-message-model-name')),
    field: glyph(document.querySelector('#chat-input p')), pic: pr, seen: !!hit && (hit === pic || pic.contains(hit)),
    scroller: r(mc), gutter: getComputedStyle(mc).scrollbarGutter, bar: mc.offsetWidth - mc.clientWidth,
    scrolls: mc.scrollHeight > mc.clientHeight + 4, listitem: r(last.closest('.message-listitem'))
  };
})()"""


def face(family: str | None) -> str:
    """the first family of a computed font-family, as she'd name it (the page quotes only names with a space)"""
    return (family or '').split(',')[0].strip().strip('"\'')


def mono(family: str | None) -> bool:
    return 'mono' in (family or '').split(',')[0].lower()


async def tap(p, sel: str) -> None:
    await (p.p.tap(sel) if p.device == 'phone' else p.p.click(sel))


async def fresh(p, **ui) -> None:
    """her settings as given (a look saved or none), then her page anew, as it reads them"""
    settings(**ui)
    await p.new_chat()


async def reply(p, text: str, n: int) -> None:
    await p.send(text)
    await p.until(f'{REPLIES} >= {n}', 60, what=f'her reply {n}')
    await p.until(f'{DONE}({n})', 90, what=f'her reply {n}, written whole')


async def open_vibes(p) -> None:
    if not await p.p.query_selector('.phh-sheet'):
        await tap(p, HEART)
    await p.p.wait_for_selector('.phh-sheet', state='visible', timeout=5000)
    if not await p.p.query_selector('[data-petal-vibes]'):
        await tap(p, '[data-petal-vibes-open]')
    await p.p.wait_for_selector('[data-petal-vibes]', state='visible', timeout=5000)


async def value(p, key: str) -> str:
    return (await p.js(f"document.querySelector('[data-petal-step-value={key}]')?.textContent.trim()")) or ''


async def saved_vibes(p, want, what: str, timeout: float = 10):
    """her account holds what the page shows (the heart saves a breath after her taps)"""
    t0 = time.monotonic()
    got = None
    while time.monotonic() - t0 < timeout:
        got = ((call('GET', '/api/v1/users/user/settings') or {}).get('ui') or {})
        if want(got):
            return got
        await asyncio.sleep(0.25)
    raise AssertionError(f'{what}: her account holds {json.dumps(got.get("petalVibes"))[:300]}')


# ── first boot ──
async def first_boot(p):
    await fresh(p, petalVibes=None)
    await reply(p, '[[rich]] her look', 1)
    await reply(p, '[[tilde]] her code', 2)  # an inline `code` in her reply: still mono
    await p.until("[...document.fonts].some((f) => f.family.replace(/[\"']/g, '') === 'Petal Josefin' && f.status === 'loaded')", 20,
                  what='Petal Josefin, loaded from the fork')
    k = await p.js(LOOK)
    assert k['prose']['color'] == WHITE and k['p']['color'] == WHITE, f"her reply in true white: {k['prose']} {k['p']}"
    assert face(k['p']['fontFamily']) == 'Inter' and k['p']['fontWeight'] == '400', f"Petal's words in Inter at 400: {k['p']}"
    assert mono(k['code']['fontFamily']), f"code keeps its mono: {k['code']}"
    assert face(k['name']['fontFamily']) == 'Inter' and k['name']['fontWeight'] == '400', f"her name line: {k['name']}"
    f, fp, bub = k['field'], k['fieldP'], k['bubble']
    assert face(f['fontFamily']) == 'Petal Josefin' and f['color'] == WHITE, f'her field: {f}'
    assert face(bub['fontFamily']) == 'Petal Josefin', f'her messages in the same face as her typing: {bub}'
    # A-VIBES-b · her field and her messages each their own size, this device's (a computer 18 · 17, a phone 20 · 17)
    want_field, want_her = SIZES[p.device]['field'], SIZES[p.device]['her']
    assert (fp['fontSize'], fp['lineHeight'], fp['fontWeight']) == (f'{want_field}px', f'{want_field * 1.625:g}px', '400'), \
        f'her field at this device\'s size: {fp}'
    assert (bub['fontSize'], bub['lineHeight'], bub['fontWeight']) == (f'{want_her}px', f'{want_her * 1.625:g}px', '400'), \
        f'her messages at this device\'s size: {bub}'
    assert k['whisper'] == {'color': WHITE, 'opacity': '0.7'}, f"the whisper in white at 0.7: {k['whisper']}"
    assert k['pic']['w'] == 32 and k['pic']['h'] == 32 and float(k['pic']['r'].rstrip('px')) >= 16, f"her picture: {k['pic']}"
    if p.device == 'desktop':
        assert k['title'] == {'fontSize': '13px', 'color': WHITE}, f"her sidebar titles: {k['title']}"
    # the first reply holds her bold (rich): strong at the look's bold, her italics still normal weight
    first = await p.js("""(() => { const s = document.querySelector('[data-petal-say] .markdown-prose strong');
        const e = document.querySelector('[data-petal-say] .markdown-prose em');
        return { strong: s && getComputedStyle(s).fontWeight, scolor: s && getComputedStyle(s).color,
                 em: e && getComputedStyle(e).fontWeight }; })()""")
    assert first == {'strong': '700', 'scolor': WHITE, 'em': '400'}, f'strong bold, italics at her normal: {first}'
    return f"Petal Inter {k['p']['fontWeight']}/{first['strong']} · hers Petal Josefin {bub['fontSize']} · field {fp['fontSize']}/{fp['lineHeight']}/{fp['fontWeight']} · whisper {k['whisper']['opacity']}"


# ── her picture on every message ──
async def picture_every_message(p):
    await fresh(p, petalVibes=None)
    for i, w in enumerate(['one', 'two', 'three'], 1):
        await reply(p, f'[[single]] {w}', i)
    # opened again, as she opens an old chat: its older replies are painted inside their own boxes (upstream's
    # content-visibility: auto · a live chat keeps every reply it wrote whole as its newest turn)
    cid = await p.until(CID, 30, what='the chat id')
    await p.p.goto(f'{B}/c/{cid}', wait_until='domcontentloaded')
    await p.until(f'{REPLIES} >= 3', 60, what='her chat again')
    await p.p.wait_for_timeout(600)
    ids = await p.js("[...document.querySelectorAll('[data-petal-say]')].map(e => e.id)")
    virtual = await p.js("document.querySelectorAll('.message-listitem.message-virtualized [data-petal-say]').length")
    seen = []
    for mid in ids:
        await p.js(f"document.getElementById({json.dumps(mid)}).querySelector('.assistant-message-profile-image').scrollIntoView({{block: 'center'}})")
        await p.p.wait_for_timeout(250)
        got = await p.js(f"""(() => {{ const row = document.getElementById({json.dumps(mid)});
            const i = row.querySelector('.assistant-message-profile-image'); const b = i.getBoundingClientRect();
            const hit = document.elementFromPoint(b.left + b.width / 2, b.top + b.height / 2);
            return {{ w: b.width, h: b.height, r: parseFloat(getComputedStyle(i).borderRadius), shown: i.checkVisibility(),
                     painted: !!hit && (hit === i || i.contains(hit)),
                     virtual: !!row.closest('.message-virtualized') }}; }})()""")
        assert got['w'] == 32 and got['h'] == 32 and got['r'] >= 16 and got['shown'], f'her picture on {mid[:8]}: {got}'
        assert got['painted'], f'her picture on {mid[:8]} is clipped (a reply painted inside its own box): {got}'
        seen.append(got['virtual'])
    if p.device == 'desktop':
        assert virtual >= 1 and any(seen), f'an older reply (painted inside its box) was looked at: {virtual} · {seen}'
    return f"{len(ids)} replies · each picture 32 round and seen · {sum(seen)} of them older (contained)"


# ── her first letter above her typing ──
async def aligned_at_widths(p):
    await fresh(p, petalVibes=None)
    await reply(p, '[[single]] where her words start', 1)
    await reply(p, '[[long]] and where mine start', 2)  # long enough that a short window scrolls
    widths = [(1366, 900), (1100, 900), (900, 900), (760, 900), (1366, 520)] if p.device == 'desktop' else [(None, None)]
    out = []
    for w, h in widths:
        if w:
            await p.p.set_viewport_size({'width': w, 'height': h})
            await p.p.wait_for_timeout(500)
        await p.js("(() => { const r = [...document.querySelectorAll('[data-petal-say]')]; "
                   "r[r.length - 1].querySelector('.assistant-message-profile-image').scrollIntoView({block: 'center'}); })()")
        await p.p.click('#chat-input') if p.device == 'desktop' else await p.p.tap('#chat-input')
        await p.p.keyboard.type('L')
        await p.p.wait_for_timeout(150)
        g = await p.js(GEO)
        await p.p.keyboard.press('Backspace')
        margin = g['pane'] >= 63 * g['rem']
        gap = 0.5 * g['rem']
        d = g['say']['x'] - g['field']['x']
        tag = f"{w or 'phone'}{'x' + str(h) if h and h != 900 else ''}"
        assert abs(d) <= 0.6, f"{tag}: her first letter {d:+.2f}px from where her typing starts ({g['say']['x']:.1f} vs {g['field']['x']:.1f})"
        assert g['seen'], f'{tag}: her picture is clipped or covered: {g["pic"]}'
        assert g['pic']['x'] >= g['scroller']['x'] - 0.5, f"{tag}: her picture left of the chat: {g['pic']} · {g['scroller']}"
        if margin:
            assert abs(g['pic']['r'] - (g['say']['x'] - gap)) <= 0.6, f"{tag}: her picture beside her words, in the margin: {g['pic']} · {g['say']}"
            assert g['gutter'] == 'stable both-edges', f'{tag}: her column and her field share one axis: {g["gutter"]}'
            mode = 'margin'
        else:
            assert abs(g['pic']['x'] - g['say']['x']) <= 0.6, f"{tag}: her picture tucked where her words start: {g['pic']} · {g['say']}"
            assert abs(g['name']['x'] - (g['pic']['r'] + gap)) <= 1, f"{tag}: her name after her picture: {g['name']} · {g['pic']}"
            assert g['say']['y'] >= g['pic']['b'] - 1, f"{tag}: her words below her picture: {g['say']} · {g['pic']}"
            assert g['pic']['x'] >= g['listitem']['x'] - 0.5, f'{tag}: tucked inside her message: {g["pic"]}'
            mode = 'tucked'
        if h and h != 900:
            assert g['scrolls'], f'{tag}: the chat was meant to scroll: {g}'
        out.append(f"{tag} {mode} {d:+.1f}")
    return ' · '.join(out)


# ── vibes in the heart ──
async def vibes_steppers_and_looks(p):
    await fresh(p, petalVibes=kept())  # a look every part of hers follows
    await reply(p, '[[single]] a look of hers', 1)
    cid = await p.until(CID, 30, what='the chat id')
    await open_vibes(p)
    assert await p.js("document.querySelector('[data-petal-step-up=bold]').disabled"), 'bold stops at Josefin’s top (700)'
    assert await value(p, 'normal') == '300' and await value(p, 'bold') == '700', 'her look: 300/700'
    for _ in range(4):
        await tap(p, '[data-petal-step-down=normal]')
    assert await value(p, 'normal') == '100', f"normal down to the face's floor: {await value(p, 'normal')}"
    assert await p.js("document.querySelector('[data-petal-step-down=normal]').disabled"), 'normal stops at 100'
    weight = await p.js("getComputedStyle(document.querySelector('[data-petal-say] .markdown-prose p')).fontWeight")
    assert weight == '100', f'the page follows her taps live: {weight}'
    for _ in range(2):
        await tap(p, '[data-petal-step-up=pic]')
    assert await value(p, 'pic') == '36', f"her picture 32 → 36: {await value(p, 'pic')}"
    w = await p.js("document.querySelector('[data-petal-say] .assistant-message-profile-image').getBoundingClientRect().width")
    assert w == 36, f'her picture follows live: {w}'
    # the whisper: white stops at 0.70, a darker ink may go further
    assert await value(p, 'strength') == '0.70' and await p.js("document.querySelector('[data-petal-step-up=strength]').disabled"), \
        'white stops at 0.70'
    await tap(p, '[data-petal-look-ink="#b8a7c9"]')
    assert not await p.js("document.querySelector('[data-petal-step-up=strength]').disabled"), 'a darker ink may come closer'
    await tap(p, '[data-petal-step-up=strength]')
    assert await value(p, 'strength') == '0.75', f"strength: {await value(p, 'strength')}"
    await tap(p, '[data-petal-look-ink="#ffffff"]')
    assert await value(p, 'strength') == '0.70', 'white again: back to 0.70'
    # Inter: its own range (100–900), a look in it starts at 400/700
    await tap(p, '[data-petal-look-font="Inter"]')
    assert (await value(p, 'normal'), await value(p, 'bold')) == ('400', '700'), 'Inter starts at 400/700'
    for _ in range(4):
        await tap(p, '[data-petal-step-up=bold]')
    assert await value(p, 'bold') == '900' and await p.js("document.querySelector('[data-petal-step-up=bold]').disabled"), \
        f"bold up to Inter's top: {await value(p, 'bold')}"
    fam = await p.js("getComputedStyle(document.querySelector('[data-petal-say] .markdown-prose p')).fontFamily")
    assert face(fam) == 'Inter', f'her reply in Inter now: {fam}'
    # a new look in one tap (a copy, worn), Josefin again in it, then the first look again in one tap
    await tap(p, '[data-petal-look-add]')
    assert await p.js("document.querySelector('[data-petal-look=\"look-2\"]')?.getAttribute('aria-checked')") == 'true', 'look 2 worn'
    await tap(p, '[data-petal-look-font="Josefin Sans"]')
    assert (await value(p, 'normal'), await value(p, 'bold'), await value(p, 'pic')) == ('300', '700', '36'), 'look 2: Josefin 300/700, picture kept'
    await tap(p, '[data-petal-look="petal"]')
    assert (await value(p, 'normal'), await value(p, 'bold')) == ('400', '900'), 'the first look worn again in one tap'
    ui = await saved_vibes(p, lambda u: (u.get('petalVibes') or {}).get('on') == 'petal' and len((u.get('petalVibes') or {}).get('looks') or []) == 2,
                           'two looks, the first worn')
    looks = {x['id']: x for x in ui['petalVibes']['looks']}
    assert looks['petal']['font'] == 'Inter' and looks['petal']['bold'] == 900 and looks['look-2']['font'] == 'Josefin Sans', looks
    # her account, not this page: a reload wears the same look
    await p.p.goto(f'{B}/c/{cid}', wait_until='domcontentloaded')
    await p.until(f'{REPLIES} >= 1', 60, what='her chat again')
    got = await p.until("""(() => { const q = document.querySelector('[data-petal-say] .markdown-prose p');
        const i = document.querySelector('[data-petal-say] .assistant-message-profile-image');
        if (!q || !i) return null; const c = getComputedStyle(q);
        const f = c.fontFamily.split(',')[0].trim().replace(/^["']|["']$/g, '');
        return f === 'Inter' ? { f, w: c.fontWeight, pic: i.getBoundingClientRect().width } : null; })()""",
                        20, what='her look worn again after a reload')
    assert got == {'f': 'Inter', 'w': '400', 'pic': 36}, f'her look after a reload: {got}'
    return f"normal stops 100 · bold stops 700/900 · whisper 0.70 in white · 2 looks kept · after a reload {got}"


# ── a look carries a voice ──
async def look_carries_voice(p):
    if p.device == 'phone':
        raise Skip('the voice a look carries is the same pick on every device (desktop holds the test)')
    before = (call('GET', '/api/v1/users/user/settings') or {}).get('ui') or {}
    audio = before.get('audio')
    try:
        await fresh(p, petalVibes=None)
        await reply(p, '[[single]] a voice of hers', 1)
        await open_vibes(p)
        await p.until("document.querySelectorAll('[data-petal-look-voice] option').length >= 4", 20, what='her voices listed')
        await p.p.select_option('[data-petal-look-voice]', 'nova')
        await saved_vibes(p, lambda u: ((u.get('audio') or {}).get('tts') or {}).get('voice') == 'nova', 'the look’s voice as her pick')
        await tap(p, '[data-petal-look-add]')
        await p.p.select_option('[data-petal-look-voice]', 'quick')
        await saved_vibes(p, lambda u: ((u.get('audio') or {}).get('tts') or {}).get('voice') == 'quick', 'look 2’s voice')
        await tap(p, '[data-petal-look="petal"]')
        ui = await saved_vibes(p, lambda u: ((u.get('audio') or {}).get('tts') or {}).get('voice') == 'nova'
                               and (u.get('petalVibes') or {}).get('on') == 'petal', 'the first look worn: its voice again')
        assert {x['id']: x['voice'] for x in ui['petalVibes']['looks']} == {'petal': 'nova', 'look-2': 'quick'}, ui['petalVibes']
        await p.p.keyboard.press('Escape')
        await p.p.keyboard.press('Escape')
        log = Path(STATE['voice_log'])
        start = len(log.read_text().splitlines()) if log.exists() else 0
        await reply(p, '[[single]] and now in her voice', 2)
        mid = (await p.js("(() => { const r = [...document.querySelectorAll('[data-petal-say]')]; return r[r.length - 1].id; })()"))[8:]
        # the takes of this reply (her first reply may still be finishing in whatever voice was picked as it spoke:
        # the voice thread takes a new pick from the next sentence, as it should)
        await p.until(f"(t => t.message_id === {json.dumps(mid)} && t.state === 'ended')(window.petalVoice ? window.petalVoice.thread : {{}})",
                      90, every=0.2, what='her voice reading this reply to its end')
        await asyncio.sleep(0.5)
        rows = [r for r in (json.loads(x) for x in (log.read_text().splitlines()[start:] if log.exists() else []))
                if (r.get('headers') or {}).get('X-Petal-Message') == mid]
        assert rows and all(r.get('voice') == 'nova' for r in rows), f'her reply spoken in the look’s voice: {[r.get("voice") for r in rows]}'
        return f"petal → nova · look 2 → quick · worn again → nova · {len(rows)} takes in nova"
    finally:
        settings(petalVibes=None, audio=audio)


# ── a face that isn't here ──
async def missing_face_wears_inter(p):
    look = {'id': 'j', 'name': 'jost day', 'font': 'Jost', 'normal': 300, 'bold': 700, 'pic': 32,
            'whisper': {'ink': '#ffffff', 'strength': 0.7}, 'voice': None}
    try:
        await fresh(p, petalVibes={'v': 1, 'on': 'j', 'looks': [look]})
        await reply(p, '[[single]] a face that is not here', 1)
        fam = await p.until("""(() => { const q = document.querySelector('[data-petal-say] .markdown-prose p');
            const f = q && getComputedStyle(q).fontFamily; return f && /^"?Inter"?,/.test(f) ? f : null; })()""", 20, what='Inter in its place')
        await open_vibes(p)
        note = await p.until("document.querySelector('[data-petal-look-missing]')?.textContent.trim() || null", 10, what='the quiet note')
        assert 'Jost' in note and 'Inter' in note, note
        return f"{fam.split(',')[0]} · “{note}”"
    finally:
        settings(petalVibes=None)


# ── hush's glass in her look ──
async def glass_in_her_look(p):
    model_knobs(whisper=LONG)
    try:
        await fresh(p, petalVibes=None)
        await p.until("(() => { const g = window.petalHush && window.petalHush.glass ? window.petalHush.glass() : null; "
                      "return g && g.done === true && g.chars > 600 ? g : null; })()", 90, every=0.2, what='her long whisper in the glass')
        g = await p.js("""(() => { const e = document.querySelector('.petal-hush-glass'); const f = document.querySelector('#chat-input');
            const p = f.querySelector('p'); const c = getComputedStyle(e); const fc = getComputedStyle(f);
            const lh = parseFloat(getComputedStyle(p).lineHeight); const host = e.parentElement;
            const field = host.querySelector(':scope > #chat-input');
            return { family: c.fontFamily, size: c.fontSize, line: c.lineHeight, weight: c.fontWeight, color: c.color, opacity: c.opacity,
                     max: parseFloat(c.maxHeight), lh, rows: parseFloat(e.style.getPropertyValue('--p-hush-rows')),
                     minH: parseFloat(getComputedStyle(field).minHeight), fieldH: field.getBoundingClientRect().height,
                     glassH: e.getBoundingClientRect().height, frame: parseFloat(fc.paddingTop) + parseFloat(fc.paddingBottom) +
                       parseFloat(fc.borderTopWidth) + parseFloat(fc.borderBottomWidth) }; })()""")
        size = SIZES[p.device]['field']
        assert face(g['family']) == 'Petal Josefin' and (g['size'], g['line'], g['weight']) == (f'{size}px', f'{size * 1.625:g}px', '400'), \
            f'the glass wears her field\'s face, size, line and weight: {g}'
        assert g['color'] == WHITE and g['opacity'] == '0.7', f'the whisper in white at 0.7: {g}'
        assert g['lh'] == size * 1.625 and abs(g['max'] - math.ceil(g['rows'] * g['lh'])) <= 1, f'its rows from the field\'s new line: {g}'
        assert g['fieldH'] >= g['glassH'] - 0.5 and g['minH'] >= g['glassH'] - 0.5, f'her field holds the glass: {g}'
        # her first letter takes the glass away: the field eases back to a hair under its own row (the rest), not 0.14.3's
        await (p.p.tap('.petal-hush-glass') if p.device == 'phone' else p.p.click('.petal-hush-glass'))
        await p.until("document.activeElement && document.activeElement.closest('#chat-input') ? 1 : null", 5, what='her field, from a tap on the glass')
        await p.p.keyboard.type('x')
        top = g['lh'] + g['frame'] - 0.9  # the rest is a hair under one row: wait past the ease, never mid-way
        rest = await p.until(f"""(() => {{ const f = document.querySelector('[data-petal-hush-host] > #chat-input');
            const m = f && parseFloat(getComputedStyle(f).minHeight); return f && m <= {top} ? {{ m, h: f.getBoundingClientRect().height }} : null; }})()""",
                             10, what='the field at rest again')
        assert rest['m'] <= g['lh'] + g['frame'] and rest['m'] >= g['lh'] + g['frame'] - 2, f'the empty field\'s rest fits the new row: {rest} · {g}'
        assert rest['h'] >= g['lh'] - 0.5, f'one row of hers fits: {rest}'
        await p.p.keyboard.press('Backspace')
        return f"glass {face(g['family'])} {g['size']}/{g['line']} · {g['rows']:.0f} rows ≤ {g['max']:.0f}px · rest {rest['m']:.0f}px"
    finally:
        model_knobs()


SCENARIOS = [
    ('💅🏻 first boot: her titles, true white, her face, her field, the whisper', first_boot),
    ('💅🏻 her picture on every message (the older ones too)', picture_every_message),
    ('💅🏻 her first letter right above her typing, at every width', aligned_at_widths),
    ('💅🏻 vibes: weights stop at the face, a look added and worn again, kept', vibes_steppers_and_looks),
    ('💅🏻 a look carries a voice, and her reply speaks in it', look_carries_voice),
    ('💅🏻 a look whose face is not here wears Inter, quietly', missing_face_wears_inter),
    ('💅🏻 hush’s glass in her look', glass_in_her_look),
]

knobs(pace={'petal': 30, 'nova': 30, 'quick': 30}, rtf={'petal': 0.2, 'nova': 0.2, 'quick': 0.2})
rhythm(False)
try:
    run(S, SCENARIOS, fresh_chat=False, storage={'theme': 'petal'})
finally:
    knobs()
    model_knobs()
    settings(petalVibes=None)
sys.exit(S.done())

"""🧪 page · A-NOEMOJI (dec 27) · a calm interface, as she sees it (desktop and phone, in her skin)

  her chat     a reply and its row, the ⋯ menu, the bar, the heart and its views (her voice, the reply's row): every
               word the page shows (text, its titles and labels, a style's own content) holds no emoji · her and
               Petal's words, her field and hush's whisper are hers and stay out of the count
  the places   the heart's rows wear their outline pictures, its pins the pin, the ⋯ menu its row buttons' own
               pictures · the same tap targets as before (the heart 30 px square, rows 40 px tall, 44 on the phone,
               pins as wide as before) · on the desktop the heart still opens from her keys
  settings     Settings → Petal and Personalization: titles, rows, descriptions in words
  her pages    her diary (its own marks aside, below) and her voice's diary: heads, chips and rows in words

🎀 A-KEEP (dec 28) · what Lily chose stays, out of the count by her choice (the unit scan's keep list names the same
files): the chat bar exactly as it was before A-NOEMOJI (its chips, her 💗 heart before her model's name, the trip
panel, the camera's note), her 💗 on a pick's "this one", the sleep card's face, the fusion moons · the heart keeps
its 30 px square and its reach

🧹 A-KEEP-b (dec 29, in A-SKIN) · the heart's sheet is back in the count: its rows in outline pictures, each pin a pin,
no cherry, its frame the menus' own (their ground, the resting hairline)

💅🏻 A-VIBES-e (dec 31) · one row wears its emoji again by her word: vibes · that one picture is out of the count, every
other place in the sheet still holds an outline

🎀 A-DIARY (dec 31) · her diary's own marks are out of the count: hers, not strays (each one where it was: diary_marks.py) ·
everything else on that page, and her voice's diary whole, is still counted"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
import standins  # noqa: E402
from api import Api  # noqa: E402
from check import Suite  # noqa: E402
from page import B, knobs, rhythm, run, settings  # noqa: E402

S = Suite('page · calm')
A = Api()
HEART = '[data-petal-heart]'

# every word the page shows, read where it lives: text, the labels and titles she meets, a style's own content ·
# her words and Petal's (their messages, her field, hush's whisper, a face's sample line) and upstream's own theme
# names stay out · an emoji is the scan's own rule (Unicode properties, never a hand list)
CALM = r"""(() => {
  const EMO = /(?:(?=[\u2300-\u{10FFFF}])(?=\p{Emoji})\p{Extended_Pictographic}(?!\uFE0E))|\p{Extended_Pictographic}\uFE0F|\p{Emoji_Presentation}|\u20E3/u;
  const WORDS = '#chat-input, #response-content-container, .chat-user, .petal-hush-glass, [data-petal-look-sample], ' +
    '[data-petal-size-sample], script, style, noscript, textarea, pre, code';
  const UPSTREAM = 'option[value="system"], option[value="dark"], option[value="light"]';
  // 🎀 A-KEEP · Lily's choice: the chat bar as it was (its container, the trip panel it opens on the page's body, the
  // camera's note), her 💗 on "this one", the sleep card's face, the fusion moons
  // 🎀 A-DIARY · her marks (petal-marks.ts), and the words that hold one: how a climax was, a trip's own line, her notes
  // 💅🏻 A-VIBES-e · the vibes row's own picture
  const KEEP = '[data-petal-bar], .pmk-panel, .pc-note, [data-pick-this], [data-pick-keep], ' +
    '[data-sleep-face], .pf-glyph, .pf-moon, [data-petal-mark], .pd-item .pd-tag, .pd-item .pd-dim, .pd-item .pd-text, ' +
    '[data-petal-heart-row="vibes"] .phh-ico';
  const ATTRS = ['title', 'aria-label', 'placeholder', 'alt', 'data-placeholder'];
  const at = (el) => {
    const bits = [];
    for (let e = el; e && e !== document.body && bits.length < 4; e = e.parentElement)
      bits.unshift(e.tagName.toLowerCase() + (e.id ? '#' + e.id : '') + [...e.classList].slice(0, 2).map((c) => '.' + c).join(''));
    return bits.join(' > ');
  };
  const out = [];
  const skip = (el) => !el || !!el.closest(WORDS) || !!el.closest(KEEP) || el.matches(UPSTREAM);
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  for (let n = walker.nextNode(); n; n = walker.nextNode())
    if (!skip(n.parentElement) && EMO.test(n.data)) out.push(`${at(n.parentElement)}: ${n.data.trim().slice(0, 100)}`);
  for (const el of document.body.querySelectorAll('*')) {
    if (skip(el)) continue;
    for (const a of ATTRS) {
      const v = el.getAttribute(a);
      if (v && EMO.test(v)) out.push(`${at(el)} @${a}: ${v.slice(0, 100)}`);
    }
    for (const ps of ['::before', '::after']) {
      const c = getComputedStyle(el, ps).content;
      if (c && c !== 'none' && c !== 'normal' && EMO.test(c)) out.push(`${at(el)} ${ps}: ${c.slice(0, 100)}`);
    }
  }
  return out;
})()"""

# the heart on the bar in her 💗 (A-KEEP) · inside, each icon place holds an outline picture (or the quiet sign a list
# keeps), never an emoji (A-KEEP-b), but vibes and its 💅🏻 (A-VIBES-e)
PLACES = r"""(() => {
  const pic = (el) => !!el && (!!el.querySelector('svg, img') || ['·', '↻'].includes(el.textContent.trim()));
  const q = (s) => [...document.querySelectorAll(s)];
  return {
    glyph: document.querySelector('[data-petal-heart] .phh-glyph')?.textContent.trim(),
    glyphPic: !!document.querySelector('[data-petal-heart] .phh-glyph svg'),
    icos: q('.phh-sheet .phh-ico').filter((e) => !pic(e)).map((e) => [e.closest('[data-petal-heart-row]')?.dataset.petalHeartRow ?? '?', e.textContent.trim()]),
    pins: q('.phh-sheet .phh-pin:not(.phh-knob)').filter((b) => !b.querySelector('svg')).length,
    nIcos: q('.phh-sheet .phh-ico').length,
    nPins: q('.phh-sheet .phh-pin:not(.phh-knob)').length,
  };
})()"""

SIZES = r"""(() => {
  const r = (e) => e.getBoundingClientRect();
  const heart = r(document.querySelector('[data-petal-heart]'));
  const rows = [...document.querySelectorAll('.phh-sheet .phh-go')].filter((e) => e.getClientRects().length);
  const pins = [...document.querySelectorAll('.phh-sheet .phh-pin')].filter((e) => e.getClientRects().length);
  return { heart: [Math.round(heart.width), Math.round(heart.height)],
    rowMin: Math.min(...rows.map((e) => r(e).height)), pinMin: Math.min(...pins.map((e) => r(e).width)),
    pinTall: pins.every((p) => Math.abs(r(p).height - r(p.closest('.phh-row')).height) < 1.5) };
})()"""

ROW = """(() => { const rows = [...document.querySelectorAll('[id^=message-] .buttons')].filter((r) =>
  r.querySelector('button[aria-label="Good Response"]')); return rows[rows.length - 1] || null; })()"""


async def tap(p, sel: str) -> None:
    await (p.p.locator(sel).last.tap() if p.device == 'phone' else p.p.locator(sel).last.click())


async def calm(p, where: str) -> int:
    stray = await p.js(CALM)
    assert not stray, f'{where}: emoji still in the page\'s words: {stray[:8]}'
    return await p.js("document.body.querySelectorAll('*').length")


async def open_heart(p):
    if not await p.p.query_selector('.phh-sheet'):
        await tap(p, HEART)
    await p.p.wait_for_selector('.phh-sheet', state='visible', timeout=5000)


async def her_chat(p):
    card = standins.install_heart(A)
    settings(models=[card])
    try:
        await p.new_chat()
        await p.send('[[single]] a calm story for the row')
        await p.until("document.body.innerText.includes('The garden wakes')", 60, what='the reply')
        await p.until(f"!!{ROW}", 60, what='the reply done, its row drawn')
        await p.p.wait_for_timeout(400)
        seen = [await calm(p, 'her chat (the reply, its row; the bar is hers)')]
        glyph = await p.js("document.querySelector('[data-petal-heart] .phh-glyph')?.textContent.trim()")
        assert glyph == '💗', f'her 💗 heart before her model\'s name, as before A-NOEMOJI (Lily\'s choice): {glyph!r}'

        await tap(p, '[id^=message-] .buttons button[data-row-more]')
        await p.p.wait_for_selector('[data-row-more-menu]', timeout=5000)
        bare = await p.js("[...document.querySelectorAll('[data-row-more-item] .prm-ico')].filter((e) => !e.querySelector('svg, img')).map((e) => e.closest('[data-row-more-item]').dataset.rowMoreItem)")
        assert not bare, f"each ⋯ row wears its button's own picture: {bare}"
        tall = await p.js("Math.min(...[...document.querySelectorAll('[data-row-more-item]')].map((e) => e.getBoundingClientRect().height))")
        assert tall >= (44 if p.device == 'phone' else 36) - 0.5, f'⋯ rows keep their reach: {tall}'
        seen.append(await calm(p, 'the ⋯ menu'))
        await p.p.keyboard.press('Escape')
        await p.until("!document.querySelector('[data-row-more-menu]')", 5, what='the ⋯ closed')

        if p.device == 'desktop':  # her keys still open it: the heart is a button, its words its label
            await p.js("document.querySelector('[data-petal-heart]').focus()")
            await p.p.keyboard.press('Enter')
        await open_heart(p)
        await p.until(f"document.querySelector('[data-petal-heart-row=\"filter:{standins.HEART_ID}\"]')", 10, what='her heart filter row')
        pl = await p.js(PLACES)
        assert pl['glyph'] == '💗' and not pl['glyphPic'] and pl['icos'] == [['vibes', '💅🏻']] and not pl['pins'] and pl['nIcos'] >= 8 and pl['nPins'] >= 2, \
            f'her 💗 on the bar, outline pictures in every place inside but vibes, in its 💅🏻: {pl}'
        heart_row = await p.js(f"!!document.querySelector('[data-petal-heart-row=\"filter:{standins.HEART_ID}\"] .phh-ico svg')")
        assert heart_row, 'her heart filter wears the outline heart in the list (its 💗 stays on the bar)'
        sz = await p.js(SIZES)
        assert sz['heart'] == [30, 30], f'the heart keeps its 30 px square: {sz}'
        assert sz['rowMin'] >= (44 if p.device == 'phone' else 40) - 0.5, f'rows keep their reach: {sz}'
        assert sz['pinMin'] >= (44 if p.device == 'phone' else 36) - 0.5 and sz['pinTall'], f'pins keep theirs: {sz}'
        seen.append(await calm(p, 'the heart'))

        for row, view in (('ear', 'voice'), ('row', 'row')):
            await tap(p, f'[data-petal-heart-row="{row}"] [data-petal-heart-go]')
            await p.p.wait_for_selector(f'[data-petal-heart-sheet="{view}"]', timeout=5000)
            if view == 'row':
                bare = await p.js("[...document.querySelectorAll('[data-petal-row-place] .phh-ico')].filter((e) => !e.querySelector('svg')).length")
                assert not bare, f'each action wears its row picture in the heart: {bare} without'
            seen.append(await calm(p, f'the heart · {view}'))
            await tap(p, '.phh-back')
            await p.p.wait_for_selector('[data-petal-heart-sheet="main"]', timeout=5000)
        return f"{len(seen)} views calm (the heart's sheet too), the bar hers ({sum(seen)} elements read) · heart {sz['heart']} · rows ≥ {round(sz['rowMin'])} px · pins ≥ {round(sz['pinMin'])} px"
    finally:
        settings(models=['stub'])


async def her_settings(p):
    await p.new_chat()
    await open_heart(p)
    await tap(p, '.phh-foot')  # more in Settings → Petal
    await p.p.wait_for_selector('#tab-petal', timeout=15000)
    await p.p.wait_for_timeout(500)
    n = [await calm(p, 'Settings → Petal')]
    tab = await p.js("!!document.querySelector('[role=tab][aria-controls=\"tab-petal\"] svg')")
    assert tab, 'the Petal tab wears an outline picture beside its name'
    await tap(p, '[role=tab][aria-controls="tab-personalization"]')
    await p.p.wait_for_selector('#tab-personalization', timeout=10000)
    await p.p.wait_for_timeout(300)
    n.append(await calm(p, 'Settings → Personalization'))
    return f'Petal and Personalization calm ({sum(n)} elements read)'


async def her_pages(p):
    await p.p.goto(B + '/diary', wait_until='domcontentloaded')
    await p.p.wait_for_selector('.pd-title', timeout=30000)
    await p.p.wait_for_timeout(600)
    n = [await calm(p, 'her diary')]
    assert await p.js("document.querySelector('.pd-title [data-petal-mark=\"diary\"]')?.textContent") == '📔', 'her diary wears its own mark'
    await p.p.goto(B + '/petal/voice', wait_until='domcontentloaded')
    await p.p.wait_for_selector('.pvd-title', timeout=30000)
    await p.p.wait_for_timeout(800)
    n.append(await calm(p, "her voice's diary"))
    return f"her diary and her voice's diary calm ({sum(n)} elements read)"


SCENARIOS = [
    ('her chat: the reply, its row and ⋯, the heart and its views calm · the bar as she chose', her_chat),
    ('settings: Petal and Personalization in words', her_settings),
    ("her pages: the diary and her voice's diary", her_pages),
]

knobs()
rhythm(False)
run(S, SCENARIOS, fresh_chat=False, storage={'theme': 'petal', 'petal-autoplay': 'off'})
sys.exit(S.done())

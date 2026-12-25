"""🧪 page · hush's whisper in the glass, desktop and phone (A57 · hush v0.22 · A-VIBES-c · hush v0.30)

  every emoji whole   a whisper with emoji before her italics: no character is ever cut in two (the glass's runs
                      never hold half an emoji, the italic sits on its own word, never a "�")
  a cut stream        her line arriving with every character cut across network chunks: never a "�"
  read whole          a long whisper (past the rows her field grows to) is kept whole by the server and scrolls in the
                      glass: it stays at her line's start while Petal writes (v0.30: never following her newest words
                      down), her own scroll reads the rest and stays where she put it, a tap writes
  a long quote        her display quote, as long: kept whole and scrolled the same way, at its start
  a late door         her quote written before the app installed its door (a busy page): drawn again through the door
                      once it arrives, it keeps the place she scrolled it to, never back to its top (the full run's
                      flake, made to happen)"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from check import Suite  # noqa: E402
from page import knobs, model_knobs, rhythm, run  # noqa: E402

S = Suite('page · hush glass')

# a mark right after four emoji: counted in python's characters, its edge lands inside the third 💗 in UTF-16 units
EMOJI = '💗💗💗💗 *glow* softly 🌸'
SHOWN = '💗💗💗💗 glow softly 🌸'
LONG = ' '.join(f'line {i} of a long whisper that Petal writes in an important moment, every word of it hers.'
                for i in range(1, 15)) + ' the very last words 🌸'
# her quote, as long (a markdown quote: the page draws it as her display quote, through the door or gilded)
QUOTE_LONG = '> ' + ' '.join(f'verse {i} of a long quote she keeps, every word of it hers.' for i in range(1, 13)) + \
    ' the quote ends here 🌸'

GLASS = "(() => { const h = window.petalHush; return h && h.glass ? h.glass() : null; })()"
# every text node of the glass, and whether any holds half a character (a lone surrogate), the italic's words
RUNS = """(() => {
    const g = document.querySelector('.petal-hush-glass .ph-words');
    if (!g) return null;
    const lone = /[\\ud800-\\udbff](?![\\udc00-\\udfff])|(?<![\\ud800-\\udbff])[\\udc00-\\udfff]/;
    const w = document.createTreeWalker(g, NodeFilter.SHOW_TEXT);
    const nodes = [];
    for (let n = w.nextNode(); n; n = w.nextNode()) nodes.push(n.data);
    return {
        text: g.textContent,
        cut: nodes.filter((d) => lone.test(d)).length,
        bad: g.textContent.includes('\\ufffd'),
        italic: [...g.querySelectorAll('.ph-i')].map((e) => e.textContent).join('|'),
        seen: getComputedStyle(g.closest('.petal-hush-glass')).visibility
    };
})()"""


async def every_emoji_whole(p):
    got = await p.until(f"(() => {{ const r = {RUNS}; return r && r.text === {json.dumps(SHOWN)} ? r : null; }})()", 60,
                        every=0.2, what='her whisper in the glass')
    assert got['cut'] == 0, f"{got['cut']} text runs hold half an emoji (the page drew a lone surrogate)"
    assert not got['bad'], 'a "�" in her whisper'
    assert got['italic'] == 'glow', f"her italic sat on {got['italic']!r}, not on 'glow'"
    assert got['seen'] == 'visible', f"the glass she should see is {got['seen']}"
    return f"{got['text']} · italic on {got['italic']!r}"


async def cut_stream_whole(p):
    want = '🌸 a tiny bloom 💗'
    got = await p.until(f"""(() => {{
        const e = document.querySelector('#chat-input p.is-editor-empty');
        const css = e ? getComputedStyle(e, '::before').content : '';
        const g = document.querySelector('.petal-hush-glass .ph-words');
        const t = (g && g.textContent) || css;
        return t.includes({json.dumps(want)}) || t.includes('\\ufffd') ? t : null;
    }})()""", 60, every=0.2, what='her whisper, cut across chunks')
    assert '�' not in got, f'a "�" reached the field: {got!r}'
    return got


async def long_whisper_read_whole(p):
    await p.until(f"(() => {{ const g = {GLASS}; return g && g.done === true && g.chars > 600 ? g : null; }})()", 90,
                  every=0.2, what='her long whisper, whole in the glass')
    r = await p.js(RUNS)
    assert r['text'].endswith('the very last words 🌸'), f"her whisper was cut: …{r['text'][-60:]!r}"
    assert '…' not in r['text'], 'her whisper was let go before its end'
    g = await p.js(GLASS)
    assert g['scrolls'], f'the glass holds a long whisper without scrolling: {g}'
    assert g['top'] == 0 and g['above'] is False and g['below'] is True, f"her line's start in view, the rest below: {g}"
    box = await p.js("""(() => { const e = document.querySelector('.petal-hush-glass'); const f = document.querySelector('#chat-input');
        const r = e.getBoundingClientRect(); return { h: e.clientHeight, full: e.scrollHeight, fh: f.getBoundingClientRect().height,
        pe: getComputedStyle(e).pointerEvents, oy: getComputedStyle(e).overflowY, top: r.top, left: r.left, w: r.width }; })()""")
    assert box['full'] > box['h'] + 10, f'nothing to scroll: {box}'
    assert box['pe'] == 'auto' and box['oy'] == 'auto', f'the glass can be scrolled by her: {box}'
    assert box['fh'] >= box['h'], f'her field holds the glass: {box}'
    # her scroll down to read the rest: the fade says more of her words wait above now, and the glass stays there
    await p.p.mouse.move(box['left'] + box['w'] / 2, box['top'] + box['h'] / 2)
    if p.device == 'phone':
        await p.js("(() => { const e = document.querySelector('.petal-hush-glass'); e.scrollTop = e.scrollHeight; e.dispatchEvent(new Event('scroll')); })()")
    else:
        await p.p.mouse.wheel(0, 4000)
    g2 = await p.until(f"(() => {{ const g = {GLASS}; return g && g.above && !g.below ? g : null; }})()", 10, what='the end of her whisper')
    await p.p.wait_for_timeout(300)
    g3 = await p.js(GLASS)
    assert g3['top'] == g2['top'] and g3['kept'] == g2['top'], f'the glass stays where she put it: {g2} → {g3}'
    # a tap on the glass writes: the field is hers
    await p.p.mouse.click(box['left'] + box['w'] / 2, box['top'] + 6) if p.device != 'phone' else \
        await p.p.tap('.petal-hush-glass')
    focused = await p.until("document.activeElement && document.activeElement.closest('#chat-input') ? 'field' : null", 5,
                            what='her field, after a tap on the glass')
    return f"{g['chars']} chars · scrolls {box['h']}px of {box['full']}px · tap → {focused}"


async def long_quote_read_whole(p):
    g = await p.until(f"(() => {{ const g = {GLASS}; return g && g.done === true && g.quote && g.chars > 500 ? g : null; }})()",
                      90, every=0.2, what='her long quote, whole in the glass')
    text = await p.js("(() => { const e = document.querySelector('.petal-hush-glass'); return e ? e.textContent : ''; })()")
    assert 'the quote ends here' in text, f"her quote was cut: …{text[-60:]!r}"
    assert '…' not in text.replace('…”', '').rstrip('”"'), 'her quote was let go before its end'
    assert g['scrolls'], f'the glass holds a long quote without scrolling: {g}'
    assert g['top'] == 0 and g['above'] is False and g['below'] is True, f"her quote's start in view, the rest below: {g}"
    return f"{g['chars']} chars · {g['quote']} · scrolls from its start"


# the quote door held back until the test opens it: the page installs it as it always does, hush sees none
LATE_DOOR = """(() => {
    let door, open = false;
    Object.defineProperty(window, 'petalQuote', { configurable: true, get() { return open ? door : undefined; },
                                                 set(v) { door = v; } });
    window.__openQuoteDoor = () => { open = true; window.dispatchEvent(new CustomEvent('petal:quote', { detail: { v: 1 } })); };
})();"""


async def late_door_keeps_her_place(p):
    g = await p.until(f"(() => {{ const g = {GLASS}; return g && g.done === true && g.quote && g.chars > 500 ? g : null; }})()",
                      90, every=0.2, what='her long quote, written before the door')
    assert g['quote'] == 'gilded' and g['top'] == 0 and g['below'] is True, f'written live, at its start: {g}'
    # she reads on a little (a few rows down), then the door arrives
    put = await p.js("""(() => { const e = document.querySelector('.petal-hush-glass');
        const lh = parseFloat(getComputedStyle(e).lineHeight) || 24; e.scrollTop = Math.round(lh * 2);
        e.dispatchEvent(new Event('scroll')); return Math.round(e.scrollTop); })()""")
    assert put > 0, f'she read on: {put}'
    await p.until(f"(() => {{ const g = {GLASS}; return g && g.kept !== null && Math.abs(g.kept - {put}) <= 1 ? g : null; }})()", 5,
                  what='her place, kept')
    await p.js('window.__openQuoteDoor()')
    await p.until(f"(() => {{ const g = {GLASS}; return g && g.quote === 'honeyfeed' ? g : null; }})()", 10,
                  what='her quote, drawn again through the door')
    await p.p.wait_for_timeout(400)  # the door's quote laid out (its size settles), the glass placed again
    g2 = await p.js(GLASS)
    # the door's own quote is laid out anew (its height can differ from the gilded copy's): her place, as far as it
    # reaches, never back to its top
    room = await p.js("(e => Math.round(e.scrollHeight - e.clientHeight))(document.querySelector('.petal-hush-glass'))")
    assert g2['above'] is True and g2['top'] > 0 and abs(g2['top'] - min(put, room)) <= 1, \
        f'her place kept when the door came late (never back to its top): {put} (room {room}) → {g2}'
    return f"{g2['chars']} chars · drawn again through the door · where she read ({put}px → {g2['top']}px of {room})"


def _late(fn):
    async def go(p):
        await p.p.add_init_script(LATE_DOOR)
        return await fn(p)
    return go


def _with(whisper, fn, chunk=0):
    async def go(p):
        model_knobs(whisper=whisper, **({'chunk_bytes': chunk} if chunk else {}))
        try:
            await p.new_chat()
            return await fn(p)
        finally:
            model_knobs()
    return go


SCENARIOS = [
    ('every emoji whole before her italics', _with(EMOJI, every_emoji_whole)),
    ('a stream cut mid-character never shows a �', _with('🌸 a tiny bloom 💗', cut_stream_whole, chunk=3)),
    ('a long whisper is kept whole and scrolls', _with(LONG, long_whisper_read_whole)),
    ('a long quote scrolls the same way', _with(QUOTE_LONG, long_quote_read_whole)),
    ('a quote drawn again when its door comes late keeps her place', _late(_with(QUOTE_LONG, late_door_keeps_her_place))),
]

knobs()
rhythm(False)
try:
    run(S, SCENARIOS, fresh_chat=False, storage={'theme': 'petal'})  # her skin, as on her rig (hush's glass lives in it)
finally:
    model_knobs()
sys.exit(S.done())

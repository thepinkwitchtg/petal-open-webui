"""🧪 page · a whisper whose first line is empty-looking (A-HUSH-c), desktop and phone, in her skin

one chat's reply whisper never came (lily dec 30): Petal mirrored that chat's own reply shape, her answer opened on a line
that cleans to nothing, and her field kept what it said before, every time:

  her reply whisper   Petal's reply lands, then her whisper opens on a divider and an empty quote: the next line with
                      words reaches her field, every frame drawn the start of it, nothing of the lines passed over
  her open line       a new chat, a whisper opening on a lone marker, then a quote: the line in her field, drawn as her
                      display quote, its look its own
  no line with words  five empty-looking lines: her field goes back to what it said, and hush's own console says why"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from check import Suite  # noqa: E402
from page import knobs, model_knobs, rhythm, run  # noqa: E402

S = Suite('page · a whisper past an empty first line')
LINE = 'the garden kept a chair for you tonight 🌸'
QUOTED = 'come back when the lanterns are lit'
OPEN = 'a small open line'
MORE = ' '.join(f'and the lantern number {i} swings over the water while she tells you all of it.' for i in range(12))
NOW = '(window.petalHush && window.petalHush.now ? window.petalHush.now() : null)'
FIELD = """(() => {
    const g = document.querySelector('.petal-hush-glass .ph-words');
    if (g && g.textContent && getComputedStyle(g.closest('.petal-hush-glass')).visibility !== 'hidden') return g.textContent;
    const e = document.querySelector('#chat-input p.is-editor-empty');
    const c = e ? getComputedStyle(e, '::before').content : 'none';
    try { return c && c !== 'none' ? JSON.parse(c) : ''; } catch (_) { return c; }
})()"""
# every whisper the field draws while a live line is written, frame by frame (installed before hush.js runs)
SAMPLER = ("(() => { window.__drawn = []; const read = () => { try { return " + FIELD + "; } catch (_) { return ''; } };"
           " const tick = () => { const n = " + NOW + "; const a = window.__drawn; if (n && n.live) { const t = read();"
           " if (t && (!a.length || a[a.length - 1][1] !== t)) a.push([n.mode, t]); }"
           " if (a.length < 3000) requestAnimationFrame(tick); }; requestAnimationFrame(tick); })();")


async def pool_quiet(p) -> None:
    """her pool as the page receives it, the linger asleep and the reading wait short (nothing of the rig's is touched)"""
    async def fix(route):
        r = await route.fetch()
        data = await r.json()
        data.update(linger=False, reply_read_base=0.2, reply_read_cps=400)
        await route.fulfill(response=r, json=data)
    await p.p.route('**/api/v1/tasks/petal_hush/pool', fix)


async def settled(p, mode: str, from_: str, timeout: float = 40) -> dict:
    return await p.until(f"(() => {{ const n = {NOW}; return n && !n.live && n.mode === {json.dumps(mode)} && n.from === {json.dumps(from_)} "
                         f"&& n.chars > 0 ? n : null; }})()", timeout, what=f'a line from {from_}')


async def a_chat(p) -> None:
    """a new chat, her open line whole, so what comes next is watched on its own"""
    await pool_quiet(p)
    model_knobs(whisper=OPEN, whisper_pace_ms=40)
    await p.p.context.add_init_script(SAMPLER)
    await p.new_chat()
    await settled(p, 'open', 'live (petal, as she wrote it)')
    assert await p.js(FIELD) == OPEN, await p.js(FIELD)


async def reply_whisper(p):
    await a_chat(p)
    model_knobs(whisper=f'---\n\n""\n\n{LINE}\n\n{MORE}', whisper_pace_ms=60)
    await p.send('tell me about the garden')  # no marker of the stand-in's: her whisper is then written as the knob says
    await p.until("document.body.innerText.includes('It has two sentences')", 60, what="Petal's reply")
    n = await settled(p, 'reply', 'reply (petal, as she wrote it)')
    field = await p.js(FIELD)
    drawn = [t for mode, t in await p.js('window.__drawn') if mode == 'reply']
    assert field == LINE, f'her whisper is the next line with words: {field!r}'
    assert len(drawn) >= 3 and all(LINE.startswith(t) for t in drawn), f'every frame the start of it: {drawn[:4]}'
    assert n['chars'] == len(LINE.encode('utf-16-le')) // 2, n
    return f'{len(drawn)} steps drawn, each the start of her line · {field}'


async def open_line(p):
    await pool_quiet(p)
    model_knobs(whisper=f'**\n\n> {QUOTED}\n\n{MORE}', whisper_pace_ms=60)
    await p.p.context.add_init_script(SAMPLER)
    await p.new_chat()
    await settled(p, 'open', 'live (petal, as she wrote it)')
    look = await p.until("(() => { const g = window.petalHush.glass(); return g.up && g.quote ? g : null; })()", 10, what='the glass holding her quote')
    field = (await p.js(FIELD)).strip('“”')  # her display quote draws its own quotation marks around her words
    drawn = [t.strip('“”') for mode, t in await p.js('window.__drawn') if mode == 'open']
    assert field == QUOTED, f'her line without its signs: {field!r}'
    assert drawn and all(QUOTED.startswith(t) for t in drawn), drawn[:4]
    assert look['chars'] == len(QUOTED), f'the quote holds her words alone: {look}'
    return f'{field} · her display quote ({look["quote"]})'


async def no_line(p):
    await a_chat(p)
    model_knobs(whisper=f'---\n**\n>\n—\n***\n{LINE}\n{MORE}', whisper_pace_ms=40)
    await p.send('tell me about the garden')
    await p.until("document.body.innerText.includes('It has two sentences')", 60, what="Petal's reply")
    why = await p.until("(() => { const v = window.petalHush.status(); return v.includes('no line with words') ? v : null; })()", 40, every=0.3,
                        what="hush's own word on it")
    drawn = [t for mode, t in await p.js('window.__drawn') if mode == 'reply']
    assert not drawn, f'nothing of those lines was drawn: {drawn[:4]}'
    field = await p.js(FIELD)
    assert field and 'garden' not in field and not set(field) <= set('-*>— '), f'her field says what it said before: {field!r}'
    return f'{field!r} stays · {why}'


SCENARIOS = [
    ('her reply whisper: past a divider and an empty quote', reply_whisper),
    ('her open line: past a lone marker, drawn as her quote', open_line),
    ('no line with words: her field keeps what it said', no_line),
]

knobs()
rhythm(False)
try:
    run(S, SCENARIOS, fresh_chat=False, storage={'theme': 'petal', 'petal-autoplay': 'off'})  # her skin: hush lives in it
finally:
    model_knobs()
sys.exit(S.done())

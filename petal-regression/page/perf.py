"""🧪 page · A-PERF (dec 31, lily: "big performance drop rn in owui · on mobile scrolling lags in ticks") · how her page
moves under her 🌸 theme, on her phone (393 × 851 at 2.75, the CPU slowed 4× by Chrome itself) and the desktop

  scrolling         a long chat of her prose (her picture, bold, italics, emoji), scrolled up and down (the wheel's
                    gesture on both: a synthesized touch never reaches a headless page, and the wheel scrolls on the
                    same compositor path her thumb does)
  a reply streams   Petal writes a long reply in her prose at the bottom of that chat, her voice reading as she writes
  a loop streams    Petal's loop (dec 31: a sentence, then one token × 247), the same way
  scroll + stream   she scrolls up and down that chat while Petal writes a long reply at its end

each scene read from the page's own frames (the gaps between two frames, the long tasks) and Chrome's trace (what each
frame cost on the main thread: script · style · layout · paint · commit · gc, the raster threads' paint, the heaviest
events) · numbers only

  python3 petal-regression/page/perf.py                          the suite: the phone's p95 frame gap under its line
  python3 petal-regression/page/perf.py --measure --label before  two runs a scene, the numbers kept in out/perf/
"""

import asyncio
import json
import sys
import time
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
import perf  # noqa: E402
from check import Suite  # noqa: E402
from page import ARGS, B, DESKTOP, HERE, PHONE, Page, _close, _signed_in, call, init_script, quiet_voice  # noqa: E402

S = Suite('page · perf')
OUT = HERE / 'out' / 'perf'
OUT.mkdir(parents=True, exist_ok=True)
MEASURE = '--measure' in sys.argv
LABEL = sys.argv[sys.argv.index('--label') + 1] if '--label' in sys.argv else 'now'
RUNS = int(sys.argv[sys.argv.index('--runs') + 1]) if '--runs' in sys.argv else (2 if MEASURE else 1)
DEVICES = [d for d in ('phone', 'desktop') if not any(a.startswith('--only-device') for a in sys.argv)
           or f'--only-device={d}' in sys.argv]
# the lines the suite holds (the phone's p95 gap between two frames, ms, CPU at 4×), set from A-PERF's own numbers: before
# (e5683b2) 16.8 · 191.8 · 191.8 · 191.7, after 16.7 · 116.7 · 150.1 · 116.6 (her voice reading the loop now, as it never
# did) · a frame or two of room, and a slide back to what it was fails
LINE = {'scroll': 33.4, 'stream': 150.1, 'loop': 183.4, 'scroll+stream': 150.1}
SCENES = [a.split('=', 1)[1] for a in sys.argv if a.startswith('--scene=')] or ['scroll', 'stream', 'loop', 'scroll+stream']

WORDS = ['amber', 'birch', 'coral', 'dahlia', 'ember', 'fern', 'garnet', 'hazel', 'iris', 'jade', 'kelp', 'lilac', 'maple']


def her_prose(i: int, size: int) -> str:
    """a reply in her prose: paragraphs of three sentences, bold, italics, an emoji in each, now and then a quote or a list"""
    out, n, k = [], 0, i
    while n < size:
        w = WORDS[k % len(WORDS)]
        para = ' '.join(f'{(w if j == 0 else WORDS[(k + j) % len(WORDS)]).capitalize()} opens a **soft pink** line where '
                        f'the *lantern* glows over the quiet river, and the orchard hums 💗 until it settles in its close.'
                        for j in range(3))
        if k % 7 == 3:
            para = '> ' + para
        if k % 11 == 5:
            para = '\n'.join(f'- *{WORDS[(k + j) % len(WORDS)]}* and its little light 🌸' for j in range(4))
        out.append(para)
        n += len(para) + 2
        k += 1
    return '\n\n'.join(out)


def long_chat(pairs: int = 40, size: int = 1800) -> str:
    msgs, hist, parent, now = [], {}, None, int(time.time()) - 3600
    for i in range(pairs):
        u, r = str(uuid.uuid4()), str(uuid.uuid4())
        hist[u] = {'id': u, 'parentId': parent, 'childrenIds': [r], 'role': 'user', 'timestamp': now + i * 60,
                   'content': f'tell me about the {WORDS[i % len(WORDS)]} garden again, softly 🌸'}
        hist[r] = {'id': r, 'parentId': u, 'childrenIds': [], 'role': 'assistant', 'content': her_prose(i, size),
                   'model': 'stub', 'done': True, 'timestamp': now + i * 60 + 20}
        if parent:
            hist[parent]['childrenIds'] = [u]
        msgs += [hist[u], hist[r]]
        parent = r
    res = call('POST', '/api/v1/chats/new', {'chat': {'title': 'a long chat, her prose', 'models': ['stub'],
                                                       'history': {'messages': hist, 'currentId': parent}, 'messages': msgs}})
    return res['id']


SHOWN = "document.querySelectorAll('#messages-container [id^=message-]').length"
DONE = """(() => { const b = [...document.querySelectorAll('button[aria-label="Good Response"]')];
  const m = b.length && b[b.length - 1].closest('[id^=message-]'); return m ? m.id.slice(8) : null; })()"""


async def settle(p, n: int) -> None:
    """the chat drawn (upstream shows its last messages first and more as she reaches the top: drawn up to n), then back
    at its end, still"""
    await p.until(f'{SHOWN} >= 6', 90, what='the chat, drawn')
    for _ in range(14):
        if await p.js(SHOWN) >= n:
            break
        await p.js("document.querySelector('#messages-container').scrollTop = 0")
        await asyncio.sleep(1.2)
    await p.js("(() => { const s = document.querySelector('#messages-container'); s.scrollTop = s.scrollHeight; })()")
    await asyncio.sleep(2.5)


async def scroll(p, cdp) -> None:
    box = await p.js("(() => { const r = document.querySelector('#messages-container').getBoundingClientRect();"
                     " return [r.left + r.width / 2, r.top + r.height / 2]; })()")
    kind = 'mouse'  # a synthesized touch never scrolls a headless page (checked dec 31): the wheel's compositor path
    for dy in (3600, -3600):  # up through the chat (what came before), then back down
        await cdp.send('Input.synthesizeScrollGesture', {'x': box[0], 'y': box[1], 'yDistance': dy, 'speed': 1600,
                                                         'gestureSourceType': kind, 'preventFling': True})


async def type_it(p, text: str) -> None:
    """her words in the field, before a scene begins (her typing is not what a scene measures)"""
    await p.p.click('#chat-input') if p.device == 'desktop' else await p.p.tap('#chat-input')
    await p.p.keyboard.type(text, delay=1)
    await asyncio.sleep(0.8)


async def send_it(p) -> float:
    t0 = time.monotonic()
    if p.device == 'phone':
        await p.p.tap('#send-message-button')
    else:
        await p.p.keyboard.press('Enter')
    return t0


async def whole(p, before: str | None, t0: float) -> float:
    await p.until(f'(() => {{ const d = {DONE}; return d && d !== {json.dumps(before)} ? d : null; }})()', 120,
                  every=0.25, what='the reply, whole')
    return time.monotonic() - t0


async def send_and_wait(p, text: str, before: str | None) -> float:
    await type_it(p, text)
    return await whole(p, before, await send_it(p))


TEXT = {'stream': '[[prose=3000]] [[pace=20]] tell me the garden', 'loop': '[[loop=247]] [[pace=20]] sing it',
        'scroll+stream': '[[prose=5000]] [[pace=20]] tell me the garden, longer'}


async def scene(browser, ctx, device: str, name: str, cid: str) -> dict:
    page = Page(await ctx.new_page(), device)
    await page.p.goto(f'{B}/c/{cid}', wait_until='domcontentloaded')
    await settle(page, 40)
    cdp = await page.p.context.new_cdp_session(page.p)
    if device == 'phone':
        await cdp.send('Emulation.setCPUThrottlingRate', {'rate': 4})
    before = await page.js(DONE)
    if name != 'scroll':
        await type_it(page, TEXT[name])

    async def play():
        await perf.frames(page)
        if name == 'scroll':
            await scroll(page, cdp)
            took = None
        else:
            t0 = await send_it(page)
            if name == 'scroll+stream':
                await asyncio.sleep(1.5)
                await scroll(page, cdp)
            took = await whole(page, before, t0)
        return took, await perf.frames_end(page)

    (took, fr), events = await perf.trace(browser, page.p, play)
    tr = perf.read_trace(events, fr['frames'])
    await cdp.send('Emulation.setCPUThrottlingRate', {'rate': 1})
    await page.p.close()
    return {'scene': name, 'device': device, 'took_s': round(took, 1) if took else None, 'frames': fr, 'trace': tr}


async def device_runs(device: str) -> list[dict]:
    from playwright.async_api import async_playwright

    got = []
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=True, args=ARGS)
        for name in SCENES:
            for r in range(RUNS):
                if S.only and S.only not in f'{device} · {name}':
                    continue
                quiet_voice()
                ctx = await browser.new_context(**(PHONE if device == 'phone' else DESKTOP))
                await _signed_in(ctx)
                await ctx.add_init_script(init_script(device, {'theme': 'petal'}))
                try:
                    res = await scene(browser, ctx, device, name, long_chat())
                    res['run'] = r + 1
                    got.append(res)
                    fr, tr = res['frames'], res['trace']
                    line = (f"  · {device} · {name} #{r + 1}: p50 {fr['p50_ms']} · p95 {fr['p95_ms']} · max {fr['max_ms']} ms"
                            f" · {fr['fps']} fps · long tasks {fr['long_tasks']} ({fr['longest_ms']} ms)"
                            f" · per frame style {tr.get('style_per_frame_ms')} · paint {tr.get('paint_per_frame_ms')}"
                            f" · raster {tr.get('raster_per_frame_ms')} ms")
                    print(line, flush=True)
                except Exception as e:  # noqa: BLE001
                    got.append({'scene': name, 'device': device, 'run': r + 1, 'error': f'{type(e).__name__}: {e}'[:300]})
                    print(f'  ✗ {device} · {name} #{r + 1}: {type(e).__name__}: {str(e)[:200]}', flush=True)
                finally:
                    await _close(ctx)
        await browser.close()
    return got


def main() -> None:
    allr = []
    for d in DEVICES:
        allr += asyncio.run(device_runs(d))
    (OUT / f'{LABEL}.json').write_text(json.dumps(allr, indent=1))
    table = {}
    for r in allr:
        if 'error' in r:
            continue
        k = f"{r['device']} · {r['scene']}"
        table.setdefault(k, []).append(r)
    for k, rs in table.items():
        p95 = perf.median_of([x['frames'] for x in rs], 'p95_ms')
        p50 = perf.median_of([x['frames'] for x in rs], 'p50_ms')
        st = perf.median_of([x['trace'] for x in rs], 'style_per_frame_ms')
        pa = perf.median_of([x['trace'] for x in rs], 'paint_per_frame_ms')
        print(f'  ≡ {k}: p50 {p50} · p95 {p95} ms · style {st} · paint {pa} ms a frame', flush=True)
        if not MEASURE and k.startswith('phone'):
            scene_ = k.split(' · ')[1]
            S.check(f'{k}: p95 frame gap under {LINE[scene_]} ms (CPU at 4×)', lambda p95=p95, s=scene_: (
                None if p95 <= LINE[s] else (_ for _ in ()).throw(AssertionError(f'p95 {p95} ms'))))
    if not MEASURE:
        for r in allr:
            if 'error' in r:
                S.check(f"{r['device']} · {r['scene']}: played", lambda r=r: (_ for _ in ()).throw(AssertionError(r['error'])))
    sys.exit(0 if MEASURE else S.done())


if __name__ == '__main__':
    main()

"""🧪 page · A-DIARY · random evenings with hush (v0.33): no thumb of hers is ever lost, whatever she and Petal do meanwhile

lily dec 31: "user interactions can be dynamic while she speaks" · her whisper waits on her words, her voice, her page and
Petal herself, and two of those can let go in the same instant: the order decided, and a thumb was lost. here hush plays
alone on a stage with a clock of its own (lib/hush_stage.js), hundreds of evenings in a few seconds, each the same again
from its seed (a fault prints the evening, step by step) · no replica here: `python3 petal-regression/page/hush_evenings.py`
runs by itself:

  her last thumb           its whisper is shown whole; or she wrote over it once it had begun, took it back, tapped another,
                           opened another chat, or left it longer than her queue stays fresh · nothing else ends it
  through all of it        never asked for with her words in the field or while her voice reads, no line of hers moving while
                           she listens, never two whispers written at once or one asked for over her thumb's, nothing still
                           on its way once all is at rest
  her dials                the same with no reading wait, and with her queue fresh for seconds only
  to the minute            kept while her words are in the field for as long as her queue stays fresh (15 minutes), let go past
                           it with nothing asked · the time her voice reads never counts
  two at once              a newer reply ends just as her thumb's whisper types itself in: she reads hers whole, then the
                           newer reply's own"""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from check import Suite  # noqa: E402

FORK = Path(__file__).resolve().parents[2]
STAGE = FORK / 'petal-regression' / 'lib' / 'hush_stage.js'
HUSH = FORK / 'static' / 'static' / 'petal' / 'hush.js'
HOME = """<!doctype html><html class="petal" style="--abyss:#05030a"><head><meta charset="utf-8"></head><body>
<div data-petal-screen><div><div id="chat-input" contenteditable="true"><p class="is-editor-empty"></p></div></div></div>
<script src="/stage.js"></script></body></html>"""
ARGS = ['--no-sandbox', '--disable-dev-shm-usage']
DESKTOP = {'viewport': {'width': 1366, 'height': 900}}
PHONE = {'viewport': {'width': 393, 'height': 851}, 'device_scale_factor': 2.75, 'is_mobile': True, 'has_touch': True}
HOW = ('shown', 'written over, seen begun', 'taken back', 'another chat', 'too old', 'no thumb')

S = Suite('page · random evenings with hush')


async def stage(page, dials: dict) -> None:
    """a fresh page with her field, the stage, her dials, then hush itself"""
    async def serve(route):
        name = route.request.url.rsplit('/', 1)[1]
        got = {'stage.js': STAGE, 'hush.js': HUSH}.get(name)
        await route.fulfill(body=got.read_text(encoding='utf-8') if got else HOME,
                            content_type='text/javascript' if got else 'text/html')
    await page.route('http://petal.stage/**', serve)
    await page.goto('http://petal.stage/')
    await page.evaluate('(d) => void Object.assign(window.hushStage.dials, d)', dials)
    await page.add_script_tag(url='http://petal.stage/hush.js')
    await page.evaluate('window.hushStage.pass(200)')


async def evenings(ctx, first: int, count: int, dials: dict) -> str:
    page = await ctx.new_page()
    broken: list[str] = []
    page.on('pageerror', lambda e: broken.append(str(e)[:200]))
    await stage(page, dials)
    ends: dict = {}
    for seed in range(first, first + count):  # one page through them all, as her tab stays open for days
        r = await page.evaluate('(s) => window.hushStage.evening(s)', seed)
        assert not r['faults'], f'evening {seed}: {r["faults"]} · at rest: {r["at_rest"]} · ' + ' | '.join(r['story'][-24:])
        assert r['ends'] in HOW, f'evening {seed}: her thumb ended as {r["ends"]!r}'
        ends[r['ends']] = ends.get(r['ends'], 0) + 1
    assert not broken, broken[:3]
    await page.close()
    assert ends.get('shown', 0) > count // 4, f'her thumbs were shown: {ends}'
    return ' · '.join(f'{n} {k}' for k, n in sorted(ends.items(), key=lambda x: -x[1]))


async def to_the_minute(ctx) -> str:
    page = await ctx.new_page()
    await stage(page, {'linger': False})
    kept = '([m, v]) => window.hushStage.keptFor(m, v)'
    almost = await page.evaluate(kept, [14.5, 0])
    assert almost['came'] and almost['asked'] == 1 and not almost['faults'], f'14 min 30 s: it comes · {almost["story"][-8:]}'
    past = await page.evaluate(kept, [15.5, 0])
    assert not past['came'] and not past['asked'] and not past['on_its_way'], f'15 min 30 s: it lets go, nothing asked · {past["story"][-8:]}'
    heard = await page.evaluate(kept, [41, 40])  # her voice reads for forty of them, and a minute after
    assert heard['came'] and heard['asked'] == 1 and not heard['faults'], f'forty minutes of her voice never count · {heard["story"][-8:]}'
    await page.close()
    return 'came at 14 min 30 s · let go at 15 min 30 s · came after 40 minutes of her voice'


async def two_at_once(ctx) -> str:
    page = await ctx.new_page()
    await stage(page, {'linger': False, 'reply_read_base': 0, 'reply_read_cps': 100000})
    r = await page.evaluate('window.hushStage.meeting()')
    assert r['drawn'] > 0, f'her whisper was typing itself in as the newer reply ended: {r["story"][-8:]}'
    assert r['whole'] == ['thumb', 'reply'] and not r['faults'], f'hers whole, then the newer reply’s own: {r["whole"]} · {r["faults"]} · {r["story"][-8:]}'
    await page.close()
    return f"{r['drawn']} letters of hers drawn as the newer reply ended · hers whole, then the newer reply's own"


async def main() -> None:
    from playwright.async_api import async_playwright

    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=True, args=ARGS)
        for device, look in (('desktop', DESKTOP), ('phone', PHONE)):
            ctx = await browser.new_context(**look)
            for label, fn in (
                ('three hundred evenings, none of her thumbs lost', lambda c: evenings(c, 1, 300, {})),
                ('no reading wait, her queue fresh for seconds', lambda c: evenings(
                    c, 1001, 200, {'reply_read_base': 0, 'reply_read_cps': 5000, 'queue_fresh_minutes': 0.3})),
                ('to the minute: as long as her queue stays fresh', to_the_minute),
                ('two at once: her thumb’s whisper whole, then the newer reply’s', two_at_once),
            ):
                name = f'{device} · {label}'
                if S.only and S.only not in name:
                    continue
                try:
                    said = await fn(ctx)
                except Exception as e:  # noqa: BLE001 · a fault names its evening
                    S.failed += 1
                    S.failures.append({'check': name, 'why': f'{type(e).__name__}: {str(e)[:900]}', 'where': []})
                    S._line(f'  ✗ {name}: {str(e)[:2000]}')
                    continue
                S.passed += 1
                S._line(f'  ✓ {name} · {said}')
            await ctx.close()
        await browser.close()


asyncio.run(main())
sys.exit(S.done())

"""🧪 petal-regression · the page in headless chromium, against the replica (desktop and phone)

  run(suite, scenarios, devices) → each scenario gets a fresh page signed in as the stand-in admin (0.14: a browser
  session, its cookies handed from one page to the next · localStorage holds no token any more), autoplay on (as she
  writes), on the phone the 🎧 chip on; its checks join the suite (one per scenario and device). helpers read her
  voice's own windows (petalAutoplay, petalVoice). a failure keeps a screenshot in out/ and the page's last words.
"""

from __future__ import annotations

import asyncio
import json
import time
import urllib.request
from pathlib import Path

from check import Skip
from env import HERE

STATE = json.loads((HERE / 'out' / 'replica.json').read_text())
B = STATE['base']
OUT = HERE / 'out' / 'page'
OUT.mkdir(parents=True, exist_ok=True)

ARGS = ['--autoplay-policy=no-user-gesture-required', '--no-sandbox', '--disable-dev-shm-usage',
        '--use-fake-ui-for-media-stream', '--mute-audio']
PHONE = {'viewport': {'width': 393, 'height': 851}, 'device_scale_factor': 2.75, 'is_mobile': True, 'has_touch': True,
         'user_agent': 'Mozilla/5.0 (Linux; Android 14; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) '
                       'Chrome/131.0.0.0 Mobile Safari/537.36'}
DESKTOP = {'viewport': {'width': 1366, 'height': 900}}
THREAD = "window.petalVoice ? window.petalVoice.thread : {state: 'none', message_id: null, seq: 0}"


def knobs(**k) -> None:
    """the stand-in voice's knobs (read on every ask)"""
    p = Path(STATE['voice_knobs'])
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(k))


def model_knobs(**k) -> None:
    """the stand-in model's knobs (whisper · chunk_bytes), read at every ask"""
    p = Path(STATE['model_knobs'])
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(k, ensure_ascii=False))


def call(method: str, path: str, body=None):
    req = urllib.request.Request(B + path, method=method, data=json.dumps(body).encode() if body is not None else None,
                                 headers={'Content-Type': 'application/json', 'Authorization': f"Bearer {STATE['token']}"})
    return json.loads(urllib.request.urlopen(req, timeout=30).read() or b'null')


def settings(**ui) -> None:
    """her ui settings, merged (e.g. petalPick)"""
    cur = (call('GET', '/api/v1/users/user/settings') or {}).get('ui') or {}
    cur.update(ui)
    call('POST', '/api/v1/users/user/settings/update', {'ui': cur})


def rhythm(on: bool) -> None:
    """her pick rhythm: every reply a pick (on), or none"""
    settings(petalPick={'on': on, 'rhythm': 'every', 'every': 1})


# 0.14 · a browser is signed in by a browser session: two http-only cookies (its token, and a refresh token that turns
# over on every page load) set by a browser's own sign-in · a bearer token won't open the page any more. a suite signs
# in once, the way her browser does, and hands the cookies on from one fresh page to the next (signing in for every
# page would meet the door's limit, 15 sign-ins in 3 minutes). the page's own refresh is sent as it is; one the server
# throttles (30 a minute for a session) waits for the next minute, one gone stale (a page closed as it turned) signs in
# again first
_JAR: list | None = None
REFRESH = '**/api/v1/auths/sessions/refresh/browser'


async def _sign_in(ctx) -> None:
    r = await ctx.request.post(B + '/api/v1/auths/signin', data={'email': STATE['email'], 'password': STATE['password']},
                               headers={'Origin': B, 'X-WebUI-Client': 'browser'})
    if not r.ok:
        raise RuntimeError(f'the browser sign-in was refused ({r.status}): {(await r.text())[:200]}')


async def _signed_in(ctx) -> None:
    if _JAR:
        await ctx.add_cookies(_JAR)
    else:
        await _sign_in(ctx)

    async def refresh(route):
        headers = {**route.request.headers, 'origin': B}
        resp = None
        for attempt in range(4):
            resp = await route.fetch(headers=headers)
            if resp.status == 429:  # the server counts a session's refreshes by the minute
                await asyncio.sleep(61 - time.time() % 60)
                continue
            if resp.status == 401 and attempt < 3:
                await _sign_in(ctx)
                continue
            break
        await route.fulfill(response=resp)

    await ctx.route(REFRESH, refresh)


async def _close(ctx) -> None:
    await _keep_jar(ctx)
    await ctx.close()


async def _keep_jar(ctx) -> None:
    global _JAR
    try:
        _JAR = await ctx.cookies() or _JAR
    except Exception:  # a context already gone: the next page signs in again if it must
        pass


def quiet_voice() -> None:
    """🤫 A-HUSH-b · each scenario's fresh page starts with her voice quiet: readings a page closed mid-way never said
    `heard` for are let go at the stand-in voice (hush holds every whisper while her voice reads)"""
    try:
        req = urllib.request.Request(f"http://127.0.0.1:{STATE['ports']['voice']}/__readings/clear", method='POST', data=b'')
        urllib.request.urlopen(req, timeout=5).read()
    except Exception:  # noqa: BLE001 · an older stand-in: nothing to let go
        pass


def init_script(device: str, extra: dict | None = None) -> str:
    ls = {'petal-autoplay': 'writing', 'petal-earphones': 'on' if device == 'phone' else 'off',
          'locale': 'en-US'}
    ls.update(extra or {})
    return ('(() => { try { const ls = ' + json.dumps(ls) +
            '; for (const [k, v] of Object.entries(ls)) localStorage.setItem(k, v); } catch (e) {} })();')


class Page:
    def __init__(self, page, device: str):
        self.p = page
        self.device = device
        self.logs: list[str] = []
        page.on('console', lambda m: self.logs.append(f'{m.type}: {m.text}'[:400]))
        page.on('pageerror', lambda e: self.logs.append(f'pageerror: {e}'[:400]))

    async def js(self, expr: str, arg=None):
        return await self.p.evaluate(expr, arg)

    async def until(self, expr: str, timeout: float = 30.0, every: float = 0.05, what: str = ''):
        t0 = time.monotonic()
        last = None
        while time.monotonic() - t0 < timeout:
            try:
                last = await self.p.evaluate(expr)
                if last:
                    return last
            except Exception as e:  # a navigation in between
                last = repr(e)
            await asyncio.sleep(every)
        raise TimeoutError(f'waited {timeout}s for {what or expr} (last: {str(last)[:300]})')

    async def new_chat(self):
        await self.p.goto(B + '/', wait_until='domcontentloaded')
        await self.p.wait_for_selector('#chat-input', timeout=60000)
        await self.until('!!window.petalAutoplay', 30, what='autoplay')

    async def send(self, text: str):
        try:
            await self.p.click('#chat-input', timeout=5000)
        except Exception:  # noqa: BLE001 · a long whisper's glass lies over her field and takes the pointer while it
            # scrolls (A-VIBES-c: her tap there writes, a pointer test can't click through it): her field by focus
            await self.p.evaluate("document.querySelector('#chat-input')?.focus()")
        await self.p.keyboard.type(text, delay=2)
        if self.device == 'phone':  # the phone's Enter is a new line: her thumb on the send arrow
            await self.p.tap('#send-message-button')
        else:
            await self.p.keyboard.press('Enter')
        for _ in range(20):  # a send that didn't leave (a menu over the field ate the key): her click on the arrow
            await asyncio.sleep(0.1)
            left = await self.p.evaluate("(document.querySelector('#chat-input')?.textContent ?? '').trim()")
            if not left:
                return
        btn = await self.p.query_selector('#send-message-button')
        if btn:
            await (btn.tap() if self.device == 'phone' else btn.click())

    async def thread(self):
        return await self.js(THREAD)

    async def auto(self):
        return await self.js('({now: window.petalAutoplay.now, why: window.petalAutoplay.why})')

    async def snap(self, name: str):
        try:
            await self.p.screenshot(path=str(OUT / f'{name}.png'))
        except Exception:
            pass


async def _run(suite, scenarios, device: str, fresh_chat: bool = True, storage: dict | None = None):
    from playwright.async_api import async_playwright

    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=True, args=ARGS)
        for name, fn in scenarios:
            label = f'{device} · {name}'
            if suite.only and suite.only not in label:
                continue
            quiet_voice()
            ctx = await browser.new_context(**(PHONE if device == 'phone' else DESKTOP))
            await _signed_in(ctx)  # 0.14 · a browser session, its cookies handed on
            await ctx.add_init_script(init_script(device, storage))
            page = Page(await ctx.new_page(), device)
            note = {}

            async def go(page=page, fn=fn, note=note):
                if fresh_chat:
                    await page.new_chat()
                note['said'] = await fn(page)

            try:
                await go()
            except Skip as e:  # a scenario that has no meaning on this device: counted apart, never a pass
                suite.skipped += 1
                suite._line(f'  ○ {label}: {e}')
                await _close(ctx)
                continue
            except Exception as e:  # noqa: BLE001 · every failure named, with what her voice was doing
                await _failed(suite, page, label, device, name, e)
                await _close(ctx)
                continue
            try:
                suite.passed += 1
                suite._line(f"  ✓ {label}{' · ' + str(note.get('said'))[:200] if note.get('said') else ''}")
            finally:
                await _close(ctx)
        await browser.close()


async def _failed(suite, page, label, device, name, e):
    suite.failed += 1
    extra = ''
    try:
        a = await page.auto()
        extra = f" · why: {json.dumps(a['why'][-6:])[:500]}"
    except Exception:
        pass
    why = f'{type(e).__name__}: {str(e)[:500]}{extra}'
    suite.failures.append({'check': label, 'why': why, 'where': page.logs[-6:]})
    suite._line(f'  ✗ {label}: {why}')
    await page.snap(f"fail-{device}-{name[:40].replace(' ', '_').replace('/', '_')}")


def run(suite, scenarios, devices=('desktop', 'phone'), fresh_chat: bool = True, storage: dict | None = None) -> None:
    """storage: more of this browser's own keys (e.g. {'theme': 'petal'}: her skin, as on her rig)"""
    for d in devices:
        asyncio.run(_run(suite, scenarios, d, fresh_chat, storage))

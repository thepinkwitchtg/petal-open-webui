"""🧪 page · her first letters (A62b): a new chat sets itself up while its field is already on screen (her kept draft,
her model's defaults). letters she types in that moment stay exactly as she wrote them, to the last one, and they are
what's sent · a draft she left still comes back when she hasn't typed · desktop and phone

the set-up is held on purpose: this browser's draft store (petal-draft, IndexedDB) waits for the test's word, so
her letters land after the set-up took its look at the field and before it finishes, every time (the race her phone met
by chance, the field put back to an older copy of itself and letters gone, is met here on every run)"""

import asyncio
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from check import Suite  # noqa: E402
from page import B, knobs, rhythm, run  # noqa: E402

S = Suite('page · her first letters')
TEXT = '[[single]] her first letters, every one of them stays'
DRAFT = 'a draft she left for later'
STAYED = 'stay as she wrote them'  # the page's own line when the set-up yields to her letters
WORDS = "document.body.innerText.includes('The garden wakes')"
FIELD = "(document.querySelector('#chat-input')?.innerText ?? '').trim()"

# her draft store answers only when the test says so (window.__petalRelease()), and the moment the set-up reads OWUI's
# own draft of a new chat (right after it took its look at the field) is counted in window.__petalSetUp
HOLD = """(() => {
  let release;
  const held = new Promise((r) => (release = r));
  window.__petalRelease = () => release();
  window.__petalSetUp = 0;
  const get = Storage.prototype.getItem;
  Storage.prototype.getItem = function (k) {
    if (k === 'chat-input' && this === window.sessionStorage) window.__petalSetUp++;
    return get.call(this, k);
  };
  const open = IDBFactory.prototype.open;
  IDBFactory.prototype.open = function (name, version) {
    const req = open.call(this, name, version);
    if (name !== 'petal-draft') return req;
    return new Proxy(req, {
      set(t, k, v) {
        if (k === 'onsuccess' && typeof v === 'function') t.onsuccess = (e) => held.then(() => v.call(t, e));
        else t[k] = v;
        return true;
      },
      get(t, k) { const v = Reflect.get(t, k, t); return typeof v === 'function' ? v.bind(t) : v; }
    });
  };
})();"""


async def opened_held(p, seed: str | None = None):
    """a new chat whose set-up waits on its draft store · seed: OWUI's own draft for a new chat, left before"""
    p.logs.clear()
    await p.p.context.add_init_script(HOLD)
    if seed is not None:
        draft = json.dumps({'prompt': seed, 'files': []})
        await p.p.context.add_init_script(
            "(() => { try { if (!sessionStorage.getItem('petal-seeded')) { sessionStorage.setItem('petal-seeded', '1');"
            f" sessionStorage.setItem('chat-input', {json.dumps(draft)}); }} }} catch (e) {{}} }})();")
    await p.p.goto(B + '/', wait_until='domcontentloaded')
    await p.p.wait_for_selector('#chat-input', timeout=60000)
    await p.until('window.__petalSetUp > 0', 30, what="the new chat's set-up to take its look at the field")
    await asyncio.sleep(0.6)  # the page settles while the set-up waits (the computer's field may flash on, then hide)


async def letters_stay(p):
    sent: list[str] = []
    p.p.on('request', lambda r: sent.append(r.post_data or '')
           if r.method == 'POST' and r.url.split('?')[0].endswith('/api/chat/completions') else None)
    await opened_held(p)
    during = await p.p.is_visible('#chat-input')
    if not during:  # this page keeps her field behind the set-up's spinner: nothing to type into until it's done
        await p.js('window.__petalRelease()')
        await p.p.wait_for_selector('#chat-input', state='visible', timeout=15000)
    t0 = time.monotonic()
    await p.p.click('#chat-input')
    await p.p.keyboard.type(TEXT, delay=2)
    typed_s = time.monotonic() - t0
    assert await p.js(FIELD) == TEXT, 'her letters never reached the field'
    if during:
        await p.js('window.__petalRelease()')  # the set-up carries on, her letters already in the field
        t1 = time.monotonic()
        while time.monotonic() - t1 < 15 and not any(STAYED in line for line in p.logs):
            if await p.js(FIELD) != TEXT:
                break
            await asyncio.sleep(0.05)
    await asyncio.sleep(0.4)
    field = await p.js(FIELD)
    assert field == TEXT, f'the set-up wrote over her letters: the field holds {field!r}'
    if during:
        assert any(STAYED in line for line in p.logs), 'the set-up never said it left her letters as she wrote them'
    if p.device == 'phone':  # her thumb on the send arrow
        await p.p.tap('#send-message-button')
    else:
        await p.p.keyboard.press('Enter')
    t1 = time.monotonic()
    while not sent and time.monotonic() - t1 < 30:
        await asyncio.sleep(0.05)
    assert sent, 'nothing was sent'
    body = json.loads(sent[-1])
    last = body.get('user_message') or next((m for m in reversed(body.get('messages') or []) if m.get('role') == 'user'), {})
    c = last.get('content')
    words = c if isinstance(c, str) else ' '.join(x.get('text', '') for x in (c or []) if isinstance(x, dict))
    assert words.strip() == TEXT, f'sent {words.strip()!r}'
    await p.until(WORDS, 60, what='her reply')
    if not during:
        return f'her field waits behind the set-up here · {len(TEXT)} letters typed after it, all kept and sent'
    return f'{len(TEXT)} letters typed in {typed_s:.2f}s while it set up · all {len(TEXT)} kept and sent'


async def draft_comes_back(p):
    await opened_held(p, seed=DRAFT)
    await p.js('window.__petalRelease()')
    await p.until(f'{FIELD} === {json.dumps(DRAFT)}', 15, what='her draft back in the field')
    await asyncio.sleep(0.8)
    field = await p.js(FIELD)
    assert field == DRAFT, f'the field holds {field!r}'
    assert not any(STAYED in line for line in p.logs), 'the set-up yielded to letters she never typed'
    return 'her draft is back, whole'


SCENARIOS = [
    ('letters typed while a new chat sets up stay as she wrote them, and are sent', letters_stay),
    ("a draft she left still comes back when she hasn't typed", draft_comes_back),
]

knobs(pace={'petal': 30}, rtf={'petal': 0.2})
rhythm(False)
try:
    run(S, SCENARIOS)
finally:
    knobs()
sys.exit(S.done())

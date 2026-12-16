"""🧪 page · A61 · the diary's goto never moves her path: a chat with regens on several turns (her picks older than
the newest siblings), a climax on her path is scrolled to with every turn's selection unchanged and nothing saved,
and her next message still lands on her own leaf · a climax on a branch she left is said and asked about first
("Stay here" changes nothing; "Go to it" shows that branch where she last wrote on it), and still nothing is saved
· item 4 (dec 16): that ask waits until her chat is drawn (her leaf at rest, and on the phone its header), and once
it has slid in its yes never moves (in her skin its words type in inside the size they will have), so her tap the
moment it can be pressed lands · desktop and phone, and in her petal skin"""

import sys
import time
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from check import Suite  # noqa: E402
from page import B, call, rhythm, run  # noqa: E402

S = Suite('page · diary goto')
HERS = ('u1', 'a1', 'u2', 'a2', 'u3', 'a3', 'u4', 'a4')
SHOWN = """(() => { const seen = new Set(); return [...document.querySelectorAll('#messages-container [id^=message-]')]
  .map(e => e.id.slice(8)).filter(x => /^[0-9a-f-]{36}$/.test(x) && !seen.has(x) && seen.add(x)); })()"""
ASK = '[data-sonner-toast].petal-elsewhere'


def words(label: str) -> str:
    """a long reply, so the chat is taller than the screen and a goto has somewhere to scroll"""
    return '\n\n'.join(f'{label} · petal line {i}, a slow rose light over the moss' for i in range(16))


def regen_chat(tag: str) -> tuple[str, dict]:
    """her chat: u1 → a1 (hers, older) · a1b (newest, a leaf) | u2 → a2 · a2b | u3 → a3 (hers, older) · a3b (newest,
    a leaf) | u4 → a4, where she is · saved the way the page saves one"""
    ids = {k: str(uuid.uuid4()) for k in (*HERS, 'a1b', 'a2b', 'a3b')}
    base = int(time.time()) - 900
    spec = [('u1', None, 0), ('a1', 'u1', 10), ('a1b', 'u1', 20), ('u2', 'a1', 30), ('a2', 'u2', 40), ('a2b', 'u2', 45),
            ('u3', 'a2', 50), ('a3', 'u3', 60), ('a3b', 'u3', 70), ('u4', 'a3', 80), ('a4', 'u4', 90)]
    hist = {}
    for key, parent, dt in spec:
        mid = ids[key]
        user = key.startswith('u')
        hist[mid] = {'id': mid, 'parentId': ids[parent] if parent else None, 'childrenIds': [],
                     'role': 'user' if user else 'assistant', 'content': f'{key} {tag}' if user else words(f'{key} {tag}'),
                     'timestamp': base + dt, **({'models': ['stub']} if user else {'model': 'stub', 'done': True})}
        if parent:
            hist[ids[parent]]['childrenIds'].append(mid)
    chat = {'title': f'goto · {tag}', 'models': ['stub'], 'history': {'messages': hist, 'currentId': ids['a4']},
            'messages': [hist[ids[k]] for k in HERS]}
    return call('POST', '/api/v1/chats/new', {'chat': chat})['id'], ids


def climax(cid: str, mid: str) -> None:
    call('POST', '/api/v1/petal/markers', {'kind': 'climax', 'via': 'owui', 'chat_id': cid, 'message_id': mid})


def kept(cid: str) -> dict:
    return (call('GET', f'/api/v1/chats/{cid}').get('chat') or {}).get('history') or {}


def listen(p, cid: str) -> list:
    """every write the page sends about this chat (a save of its history is one; where she scrolled to, `/view`,
    is not her selection)"""
    sent: list = []
    p.p.on('request', lambda r: sent.append(f'{r.method} {r.url.split("/api/", 1)[-1]}')
           if r.method != 'GET' and f'/chats/{cid}' in r.url and not r.url.split('?')[0].endswith('/view') else None)
    return sent


async def tap(p, sel: str) -> None:
    await (p.p.tap(sel) if p.device == 'phone' else p.p.click(sel))


async def jump(p, cid: str, mid: str) -> None:
    await p.p.goto(f'{B}/diary', wait_until='domcontentloaded')
    sel = f'[data-petal-jump="{mid}"]'
    await p.p.wait_for_selector(sel, timeout=30000)
    await p.p.evaluate(f"document.querySelector('{sel}').scrollIntoView({{block: 'center'}})")
    await tap(p, sel)
    await p.until(f"location.pathname === '/c/{cid}' && !!document.querySelector('#message-{mid}')", 30,
                  what='the chat, open at the climax')


async def still(p, sel: str, timeout: float = 5.0) -> None:
    """the element in place: the same spot for three looks in a row, a tenth of a second apart"""
    look = f"(() => {{ const r = document.querySelector('{sel}')?.getBoundingClientRect(); " \
           f"return r ? [Math.round(r.left), Math.round(r.top)].join(',') : null; }})()"
    last, same, t0 = None, 0, time.monotonic()
    while time.monotonic() - t0 < timeout:
        now = await p.js(look)
        same = same + 1 if now is not None and now == last else 0
        if same >= 3:
            return
        last = now
        await p.p.wait_for_timeout(100)


# every frame from her tap on: the moment the ask shows (was her chat drawn? on the phone, its header?), then for a
# while after, where it sits and where its yes sits ([ms since it showed, its top, yes left, yes top])
WATCH = """(a) => { window.__ask = null; window.__askAt = []; const t0 = performance.now();
  const header = () => [...document.querySelectorAll('nav')].some((n) => { const r = n.getBoundingClientRect();
    return r.height > 0 && r.top <= 8 && r.bottom > 0; });
  const look = () => { const el = document.querySelector(a.sel);
    if (el) { const r = el.getBoundingClientRect();
      const y = el.querySelector('[data-button]:not([data-cancel])')?.getBoundingClientRect();
      if (!window.__ask) window.__ask = {drawn: !!document.querySelector('#message-' + a.mid), header: header(),
        after_ms: Math.round(performance.now() - t0), t: performance.now()};
      window.__askAt.push([Math.round(performance.now() - window.__ask.t), Math.round(r.top),
        y ? Math.round(y.left) : null, y ? Math.round(y.top) : null]); }
    if (window.__ask ? performance.now() - window.__ask.t < a.ms : performance.now() - t0 < 20000) requestAnimationFrame(look);
  };
  requestAnimationFrame(look); }"""


def slid_in(at: list) -> int:
    """the first frame from which the ask sits where it ends (its slide-in over): -1 if it never came to rest"""
    for i in range(len(at)):
        if all(abs(f[1] - at[-1][1]) <= 1 for f in at[i:]):
            return i
    return -1


def in_view(mid: str) -> str:
    return f"""(() => {{ const r = document.querySelector('#message-{mid}')?.getBoundingClientRect();
      return !!r && r.bottom > 60 && r.top < innerHeight - 60; }})()"""


async def on_her_path(p):
    rhythm(False)
    cid, ids = regen_chat(f'on her path {p.device}')
    climax(cid, ids['a2'])
    sent = listen(p, cid)
    await jump(p, cid, ids['a2'])
    want = [ids[k] for k in HERS]
    await p.until(in_view(ids['a2']), 10, what='the climax scrolled into view')
    await p.p.wait_for_timeout(1200)  # anything that would move her selection has had its chance
    shown = await p.js(SHOWN)
    assert shown == want, f'shown {[next((k for k, v in ids.items() if v == x), x) for x in shown]}'
    assert not await p.js(f"!!document.querySelector('{ASK}')"), 'asked about her own path'
    assert not sent, sent
    assert kept(cid).get('currentId') == ids['a4'], kept(cid).get('currentId')
    # her next message still lands on her own leaf
    await p.send('[[single]] after the goto')
    await p.until("document.body.innerText.includes('The garden wakes')", 60, what='the reply')
    for _ in range(100):
        mine = [m for m in (kept(cid).get('messages') or {}).values() if m.get('role') == 'user'
                and 'after the goto' in str(m.get('content'))]
        if mine:
            break
        await p.p.wait_for_timeout(100)
    assert mine and mine[0].get('parentId') == ids['a4'], [m.get('parentId') for m in mine]
    return f'{len(shown)} on her path, 0 writes, her next message under a4'


async def on_another_branch(p):
    rhythm(False)
    cid, ids = regen_chat(f'another branch {p.device}')
    climax(cid, ids['a1b'])
    sent = listen(p, cid)
    want = [ids[k] for k in HERS]
    await p.p.goto(f'{B}/diary', wait_until='domcontentloaded')  # (a1b isn't shown until she says yes)
    sel = f'[data-petal-jump="{ids["a1b"]}"]'
    await p.p.wait_for_selector(sel, timeout=30000)
    await tap(p, sel)
    await p.p.wait_for_selector(ASK, timeout=15000)
    await p.p.wait_for_timeout(600)
    assert await p.js(SHOWN) == want, 'her path moved before she said yes'
    assert not await p.js(f"!!document.querySelector('#message-{ids['a1b']}')"), 'the other branch showed unasked'
    await still(p, ASK)  # (her thumb meets a still ask)
    await tap(p, f'{ASK} [data-cancel]')
    await p.until(f"!document.querySelector('{ASK}')", 10, what='the ask gone')
    await p.p.wait_for_timeout(400)
    assert await p.js(SHOWN) == want, 'Stay here moved her path'
    # again, and this time her yes
    await p.p.goto(f'{B}/diary', wait_until='domcontentloaded')
    await p.p.wait_for_selector(sel, timeout=30000)
    await tap(p, sel)
    await p.p.wait_for_selector(ASK, timeout=15000)
    # A62b · her yes once the ask has come to rest: on the phone it lands before her chat is drawn, then moves down
    # under the chat's header as it arrives (a tap mid-move met nothing), so her chat under it first, then a still ask
    await p.until(f"!!document.querySelector('#message-{ids['a4']}')", 15, what='her chat drawn under the ask')
    await still(p, ASK)
    await tap(p, f'{ASK} [data-button]:not([data-cancel])')
    await p.until(f"!!document.querySelector('#message-{ids['a1b']}')", 10, what='the other branch, shown')
    await p.until(in_view(ids['a1b']), 10, what='the climax in view')
    shown = await p.js(SHOWN)
    assert shown == [ids['u1'], ids['a1b']], shown
    await p.p.wait_for_timeout(1200)
    assert not sent, sent
    await p.p.goto(f'{B}/diary', wait_until='domcontentloaded')  # leaving the chat saves nothing either
    await p.p.wait_for_timeout(500)
    assert not sent, sent
    assert kept(cid).get('currentId') == ids['a4'], kept(cid).get('currentId')
    return 'asked first · stay kept her path · yes showed a1b · 0 writes'


async def drawn_first(p):
    rhythm(False)
    cid, ids = regen_chat(f'drawn first {p.device}')
    climax(cid, ids['a1b'])
    sent = listen(p, cid)
    want = [ids[k] for k in HERS]
    sel = f'[data-petal-jump="{ids["a1b"]}"]'
    await p.p.goto(f'{B}/diary', wait_until='domcontentloaded')
    await p.p.wait_for_selector(sel, timeout=30000)
    await p.p.evaluate(f"document.querySelector('{sel}').scrollIntoView({{block: 'center'}})")
    await p.js(WATCH, {'sel': ASK, 'mid': ids['a4'], 'ms': 2500})
    await tap(p, sel)
    seen = await p.until('window.__ask', 15, every=0.02, what='the ask')
    assert seen['drawn'] and (seen['header'] or p.device != 'phone'), f'the ask came before her chat was drawn: {seen}'
    assert seen['after_ms'] < 3000, f"the ask kept her waiting {seen['after_ms']} ms"
    await p.until('(window.__askAt.at(-1) ?? [0])[0] >= 2500', 10, what='the ask, watched untouched (its words typing)')
    at = await p.js('window.__askAt')
    k = slid_in(at)
    assert k >= 0 and at[-1][0] - at[k][0] >= 1500, f'the ask never came to rest: {at[:3]} … {at[-3:]}'
    yes = sorted({(f[2], f[3]) for f in at[k:]})
    spread = max(max(x for x, _ in yes) - min(x for x, _ in yes), max(y for _, y in yes) - min(y for _, y in yes))
    moves = [(f[0], f[2], f[3]) for i, f in enumerate(at[k:]) if i == 0 or f[2:] != at[k + i - 1][2:]]
    assert spread <= 1, f'its yes moved after it slid in (under her thumb): {moves}'  # (1 px: the slide's last rounding)
    assert await p.js(SHOWN) == want, 'her path moved before she said yes'
    await tap(p, f'{ASK} [data-cancel]')
    await p.until(f"!document.querySelector('{ASK}')", 10, what='the ask gone')
    # again: her thumb on its yes the moment it can be pressed (no waiting for her chat, nor for its words)
    await p.p.goto(f'{B}/diary', wait_until='domcontentloaded')
    await p.p.wait_for_selector(sel, timeout=30000)
    await p.p.evaluate(f"document.querySelector('{sel}').scrollIntoView({{block: 'center'}})")
    await tap(p, sel)
    await p.p.wait_for_selector(ASK, timeout=15000)
    await tap(p, f'{ASK} [data-button]:not([data-cancel])')
    await p.until(f"!!document.querySelector('#message-{ids['a1b']}')", 10, what='the other branch, shown')
    assert await p.js(SHOWN) == [ids['u1'], ids['a1b']], 'her yes showed the other branch'
    await p.p.wait_for_timeout(600)
    assert not sent, sent
    assert kept(cid).get('currentId') == ids['a4'], kept(cid).get('currentId')
    return (f"asked {seen['after_ms']} ms after her tap, her chat drawn · slid in by {at[k][0]} ms, then its yes "
            f"still for {at[-1][0] - at[k][0]} ms · her tap at once landed")


SCENARIOS = [
    ('a climax on her path: scrolled to, every selection kept, nothing saved', on_her_path),
    ('a climax on a branch she left: said and asked first, nothing saved', on_another_branch),
    ('the ask waits for her chat: drawn first, never moving, her tap at once lands', drawn_first),
]

try:
    run(S, SCENARIOS, fresh_chat=False)
    # her skin, as on her rig: its toaster lets a tap on the toast's body dismiss it, never one on its buttons
    run(S, [('in her petal skin · a climax on a branch she left: asked first, nothing saved', on_another_branch),
            ('in her petal skin · the ask waits for her chat, her tap at once lands', drawn_first)],
        fresh_chat=False, storage={'theme': 'petal'})
finally:
    rhythm(False)
sys.exit(S.done())

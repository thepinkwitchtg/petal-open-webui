"""🧪 page · A61 · the diary's goto never moves her path: a chat with regens on several turns (her picks older than
the newest siblings), a climax on her path is scrolled to with every turn's selection unchanged and nothing saved,
and her next message still lands on her own leaf · a climax on a branch she left is said and asked about first
("Stay here" changes nothing; "Go to it" shows that branch where she last wrote on it), and still nothing is saved
· desktop and phone"""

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


SCENARIOS = [
    ('a climax on her path: scrolled to, every selection kept, nothing saved', on_her_path),
    ('a climax on a branch she left: said and asked first, nothing saved', on_another_branch),
]

try:
    run(S, SCENARIOS, fresh_chat=False)
    # her skin, as on her rig: its toaster lets a tap on the toast's body dismiss it, never one on its buttons
    run(S, [('in her petal skin · a climax on a branch she left: asked first, nothing saved', on_another_branch)],
        fresh_chat=False, storage={'theme': 'petal'})
finally:
    rhythm(False)
sys.exit(S.done())

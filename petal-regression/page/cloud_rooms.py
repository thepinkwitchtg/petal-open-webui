"""🧪 page · A-CLOUD · cloud rooms on the page, desktop and phone (the cloud stand-in connected for this suite alone)

  pickers        a Petal chat's model picker and her @ list offer no cloud model · a room's chat offers both sides ·
                 a cloud model chosen in a room stays chosen when the chat opens again
  the room       its ☁️ beside its name in the sidebar · its chats tell hush they're a room's (no pin, no pulse) ·
                 its page, its tab and its merging: cloud_rooms_face.py (a session of its own: her page renews its
                 session at every load, and a session renews 30 times a minute at most)
  cloud replies  no thumbs, no read aloud, no ✧ mark, no 👁 of what Petal received · Petal's replies keep thumbs
  the pair       once Petal is done, her summons and Petal's reply fold into one 👁 row · one tap opens it (both
                 halves shown, Petal's thumbs there), one more folds it again, the tab remembers · her tick shows the
                 pair to the cloud (both halves, on the rig) and hides it again
  moving in      a Petal chat moved into a room asks once first: no keeps it where it was, yes moves it
"""

import asyncio
import sys
import time
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from check import Skip, Suite  # noqa: E402
from page import B, STATE, call, run  # noqa: E402

S = Suite('page · cloud rooms')
TAG = str(time.time_ns())[-6:]
CFG = call('GET', '/openai/config')
call('POST', '/openai/config/update', {
    'ENABLE_OPENAI_API': True, 'OPENAI_API_BASE_URLS': CFG['OPENAI_API_BASE_URLS'] + [STATE['cloud_url']],
    'OPENAI_API_KEYS': CFG['OPENAI_API_KEYS'] + ['cloud-key'], 'OPENAI_API_CONFIGS': CFG.get('OPENAI_API_CONFIGS') or {}})
call('GET', '/api/models?refresh=true')
ASK = '[aria-label="Move into a cloud room?"]'  # 🧹 A-NOEMOJI · its question in words
ROOM = call('POST', '/api/v1/folders/', {'name': f'cloud room {TAG}', 'data': {'system_prompt': 'You are the room.',
                                                                              'petal_cloud': {'on': True}}})['id']


def new_chat(model: str, folder: str | None, title: str) -> str:
    return call('POST', '/api/v1/chats/new', {'chat': {'title': title, 'models': [model], 'history': {'messages': {}, 'currentId': None},
                                                      'messages': []}, **({'folder_id': folder} if folder else {})})['id']


def turn(model: str, chat_id: str, parent, text: str) -> tuple[str, str]:
    um = {'id': str(uuid.uuid4()), 'parentId': parent, 'childrenIds': [], 'role': 'user', 'content': text,
          'timestamp': int(time.time()), 'models': [model]}
    aid = str(uuid.uuid4())
    call('POST', '/api/chat/completions', {'model': model, 'chat_id': chat_id, 'id': aid, 'parent_id': parent, 'user_message': um,
                                           'messages': [{'role': 'user', 'content': text}], 'stream': False})
    return um['id'], aid


def plant_room() -> dict:
    """a room's chat: a cloud turn, then Petal summoned (her pair)"""
    cid = new_chat('cloud-stub', ROOM, f'in the room {TAG}')
    u1, c1 = turn('cloud-stub', cid, None, 'hello cloud')
    u2, p2 = turn('stub', cid, c1, 'petal, come here')
    call('POST', f'/api/v1/chats/{cid}', {'chat': {'models': ['cloud-stub']}})
    return {'chat': cid, 'u1': u1, 'c1': c1, 'u2': u2, 'p2': p2}


async def open_chat(p, cid: str, wait_for: str) -> None:
    await p.p.goto(f'{B}/c/{cid}', wait_until='domcontentloaded')
    await p.until(f"!!document.querySelector('#message-{wait_for}')", 40, what='the chat')


async def tap(p, target) -> None:
    await (target.tap() if p.device == 'phone' else target.click())


async def offered(p) -> list[str]:
    """the chat's model picker, opened: the models it offers"""
    btn = p.p.locator('#model-selector-model-button').locator('visible=true').first
    await btn.wait_for(timeout=30000)
    await tap(p, btn)
    await p.p.wait_for_selector('#model-selector-list [data-value]', timeout=15000)
    ids = await p.js("[...document.querySelectorAll('#model-selector-list [data-value]')].map((e) => e.dataset.value)")
    await p.p.keyboard.press('Escape')
    return ids


async def pickers_outside(p):
    cid = new_chat('stub', None, f'a petal chat {TAG}')
    u, a = turn('stub', cid, None, 'hello petal')
    await open_chat(p, cid, a)
    ids = await offered(p)
    assert 'stub' in ids and not any(i.startswith('cloud-') for i in ids), ids
    assert await p.js('window.__petalCloudRoom') is False, 'a Petal chat is no room for hush'
    return f'offers {len(ids)}: {", ".join(ids)}'


async def pickers_in_room(p):
    r = plant_room()
    await open_chat(p, r['chat'], r['c1'])
    ids = await offered(p)
    assert 'stub' in ids and 'cloud-stub' in ids, ids
    chosen = await p.js("[...document.querySelectorAll('#model-selector-model-button')].find((b) => b.checkVisibility())?.innerText || ''")
    assert 'cloud' in chosen.lower(), f'the room chat keeps its cloud model: {chosen!r}'
    assert await p.js('window.__petalCloudRoom') is True, 'hush knows it is a room'
    return f'offers {", ".join(ids)} · keeps {chosen.strip()[:30]!r}'


async def the_mark(p):
    if p.device == 'phone':
        opener = p.p.locator('button[aria-label^="Open Sidebar"]').locator('visible=true').first
        await opener.wait_for(timeout=30000)
        await tap(p, opener)
    section = p.p.locator('button', has_text='Folders').locator('visible=true').first
    await section.wait_for(timeout=30000)
    if not await p.js(f"[...document.querySelectorAll('[role=\"listitem\"]')].some((e) => (e.innerText || '').includes('cloud room {TAG}'))"):
        # a fresh browser keeps her folders folded away (on a computer the section's header sits under the sidebar's
        # own drag zone: the tap lands on it all the same)
        if p.device == 'phone':
            await section.tap()
        else:
            await section.evaluate('(b) => b.click()')
    await p.until("[...document.querySelectorAll('[data-petal-cloud-room]')].some((e) => e.closest('[role=\"listitem\"]')"
                  f"?.innerText.includes('cloud room {TAG}'))", 30, what='the room\'s ☁️ in the sidebar')
    return 'the ☁️ beside its name'


async def cloud_reply(p):
    r = plant_room()
    await open_chat(p, r['chat'], r['c1'])
    acts = await p.js(f"[...document.querySelectorAll('#message-{r['c1']} [data-row-act]')].map((e) => e.dataset.rowAct)")
    for gone in ('thumbs', 'read', 'orbit', 'eyes', 'mend'):
        assert gone not in acts, f'a cloud reply shows no {gone}: {acts}'
    assert 'copy' in acts, f'its row is there: {acts}'
    return 'row: ' + ' '.join(a for a in acts if a != 'more')


async def the_pair(p):
    r = plant_room()
    await open_chat(p, r['chat'], r['c1'])
    row = f"[data-petal-cloud-pair='{r['u2']}']"
    await p.until(f"document.querySelector(\"{row}\")?.dataset.petalCloudPairOpen === 'false'", 30, what='the folded pair')
    hidden = await p.js(f"""(() => {{
        const vis = (id) => {{ const e = document.querySelector('#message-' + id); return !!e && e.checkVisibility(); }};
        return {{ her: vis('{r['u2']}'), petal: vis('{r['p2']}'), cloud: vis('{r['c1']}') }};
    }})()""")
    assert hidden == {'her': False, 'petal': False, 'cloud': True}, f'folded behind its 👁: {hidden}'
    await tap(p, p.p.locator(f"{row} button[aria-expanded]"))
    await p.until(f"document.querySelector(\"{row}\")?.dataset.petalCloudPairOpen === 'true' &&"
                  f" document.querySelector('#message-{r['p2']}')?.checkVisibility()", 10, what='the pair open')
    acts = await p.js(f"[...document.querySelectorAll('#message-{r['p2']} [data-row-act]')].map((e) => e.dataset.rowAct)")
    assert 'thumbs' in acts, f"Petal's reply keeps its thumbs: {acts}"
    await p.p.reload(wait_until='domcontentloaded')
    await p.until(f"document.querySelector(\"{row}\")?.dataset.petalCloudPairOpen === 'true'", 30, what='still open after a reload')
    await tap(p, p.p.locator(f"{row} button[aria-expanded]"))
    await p.until(f"document.querySelector(\"{row}\")?.dataset.petalCloudPairOpen === 'false'", 10, what='folded again')
    show = p.p.locator(f"{row} [data-petal-cloud-show]")
    await tap(p, show)
    await p.until(f"document.querySelector(\"{row} [data-petal-cloud-show]\")?.getAttribute('aria-pressed') === 'true'", 10,
                  what='shown to the cloud')
    msgs = call('GET', f"/api/v1/chats/{r['chat']}")['chat']['history']['messages']
    assert msgs[r['u2']]['petal_cloud_pair']['shown'] is True and msgs[r['p2']]['petal_cloud_pair']['shown'] is True, 'both halves'
    await tap(p, show)
    await p.until(f"document.querySelector(\"{row} [data-petal-cloud-show]\")?.getAttribute('aria-pressed') === 'false'", 10,
                  what='hidden again')
    msgs = call('GET', f"/api/v1/chats/{r['chat']}")['chat']['history']['messages']
    assert msgs[r['u2']]['petal_cloud_pair']['shown'] is False, 'hidden on the rig'
    return 'folded · open (thumbs) · kept on reload · folded · shown · hidden'


async def moving_in(p):
    if p.device == 'phone':
        raise Skip("the chat's ⋯ submenus open by hover on a computer (the phone's sidebar menu moves the same way)")
    cid = new_chat('stub', None, f'a petal chat to move {TAG}')
    u, a = turn('stub', cid, None, 'hello from petal')
    await open_chat(p, cid, a)

    async def move(answer: str) -> None:
        await p.p.click('#chat-context-menu-button')
        mv = p.p.locator('.app-dropdown-menu button', has_text='Move').first
        await mv.wait_for(timeout=10000)
        await mv.hover()
        await mv.click()
        room = p.p.locator('button', has_text=f'cloud room {TAG}').locator('visible=true').first
        await room.wait_for(timeout=10000)
        await room.click()
        await p.until(f"!!document.querySelector('{ASK}')", 10, what='her question')
        await p.p.locator(f'{ASK} button', has_text=answer).first.click()
        await p.until(f"!document.querySelector('{ASK}')?.checkVisibility()", 10, what='the question answered')

    await move('Cancel')
    await asyncio.sleep(0.5)
    assert call('GET', f'/api/v1/chats/{cid}').get('folder_id') is None, 'no: it stays where it was'
    await move('Move it')
    for _ in range(40):
        if call('GET', f'/api/v1/chats/{cid}').get('folder_id') == ROOM:
            break
        await asyncio.sleep(0.25)
    assert call('GET', f'/api/v1/chats/{cid}').get('folder_id') == ROOM, 'yes: moved into the room'
    return 'asked · no stayed · yes moved'


try:
    run(S, [('pickers · a Petal chat offers no cloud', pickers_outside), ('pickers · a room offers both', pickers_in_room),
            ("the room's ☁️ in the sidebar", the_mark), ('a cloud reply: no thumbs, voice or marks', cloud_reply),
            ('the pair folds behind its 👁', the_pair), ('moving a Petal chat in asks once', moving_in)])
finally:
    call('POST', '/openai/config/update', CFG)
    call('GET', '/api/models?refresh=true')

sys.exit(S.done())

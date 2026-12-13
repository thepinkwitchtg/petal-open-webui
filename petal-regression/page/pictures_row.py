"""🧪 page · pictures in long chats (A58 · A58b · A59): the 💗 heart's 🖼️ row and her settings' 🖼️ section · the fusion
line says her read (her hands on each picture and message: hands.py)

desktop and phone: in a saved chat holding a picture, the heart's row says how many pictures it holds and whether they
fade · one tap keeps every picture of that chat (the rig keeps the pin), a second lets it go · no row in a new chat
that isn't saved yet · Settings → 🌸 Petal → 🖼️: the fading switch saves her choice (`petalPictures`), the count of
replies follows, no steady-start switch any more, the small line says each picture reaches vLLM with its name · the
fusion check's line names her read"""

import json
import sys
import time
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from check import Suite  # noqa: E402
from page import B, call, run, settings  # noqa: E402
import turns  # noqa: E402

S = Suite('page · pictures in long chats')
HEART = '[data-petal-heart]'
ROW = '[data-petal-heart-row="pictures"]'
KEEP = '[data-petal-pictures-keep]'
LINE = '[data-petal-pictures-line]'


def picture_chat() -> str:
    """a saved chat with one picture of hers and Petal's reply, made the way her page sends a turn"""
    cid = call('POST', '/api/v1/chats/new', {'chat': {'title': 'a picture for the heart', 'models': ['stub'],
                                                      'history': {'messages': {}, 'currentId': None}, 'messages': []}})['id']
    um = {'id': str(uuid.uuid4()), 'parentId': None, 'childrenIds': [], 'role': 'user', 'content': 'look [[single]]',
          'files': [{'type': 'image', 'url': turns.picture(7, 256, 192)}], 'timestamp': int(time.time()), 'models': ['stub']}
    call('POST', '/api/chat/completions', {'model': 'stub', 'chat_id': cid, 'id': str(uuid.uuid4()), 'parent_id': None,
                                           'user_message': um, 'messages': [{'role': 'user', 'content': 'look'}], 'stream': False})
    return cid


async def tap(p, sel):
    if p.device == 'phone':
        await p.p.tap(sel)
    else:
        await p.p.click(sel)


async def open_heart(p):
    if not await p.p.query_selector('.phh-sheet'):
        await tap(p, HEART)
    await p.p.wait_for_selector('.phh-sheet', state='visible', timeout=5000)


async def heart_row_keeps_every_picture(p):
    settings(petalPictures={'v': 2, 'expire': False, 'after': 3})
    cid = picture_chat()
    await p.p.goto(f'{B}/c/{cid}', wait_until='domcontentloaded')
    await p.p.wait_for_selector('#chat-input', timeout=60000)
    await open_heart(p)
    await p.p.wait_for_selector(ROW, timeout=5000)
    line = await p.until(f"(() => {{ const t = document.querySelector('{LINE}')?.textContent ?? ''; return /picture/.test(t) && t }})()",
                         10, what='the row counts her pictures')
    assert line.startswith('1 picture') and 'never fade' in line, line
    assert await p.js(f"document.querySelector('{KEEP}').getAttribute('aria-pressed')") == 'false'
    await tap(p, KEEP)
    await p.until(f"document.querySelector('{KEEP}')?.getAttribute('aria-pressed') === 'true'", 10, what='kept')
    kept = await p.js(f"document.querySelector('{LINE}').textContent")
    assert 'every one stays' in kept, kept
    assert call('GET', f'/api/v1/petal/pictures/chat/{cid}')['keep'] is True
    await tap(p, KEEP)
    await p.until(f"document.querySelector('{KEEP}')?.getAttribute('aria-pressed') === 'false'", 10, what='let go')
    assert call('GET', f'/api/v1/petal/pictures/chat/{cid}')['keep'] is False
    settings(petalPictures={'v': 2, 'expire': True, 'after': 1})
    await p.p.keyboard.press('Escape')
    await p.p.wait_for_selector('.phh-sheet', state='detached', timeout=5000)
    await open_heart(p)
    faded = await p.until(f"(() => {{ const t = document.querySelector('{LINE}')?.textContent ?? ''; return /fade after/.test(t) && t }})()",
                          10, what='the row with fading on')
    assert 'fade after her reply' in faded, faded
    return f'{line} → {kept} → {faded}'


async def no_row_before_a_chat_exists(p):
    await p.new_chat()
    await open_heart(p)
    assert not await p.p.query_selector(ROW), 'a new chat that is not saved has no pictures row'
    return 'no 🖼️ row in a chat not saved yet'


async def settings_section_saves(p):
    settings(petalPictures={'v': 2, 'expire': False, 'after': 3})
    await p.new_chat()
    await open_heart(p)
    await tap(p, '.phh-foot')
    await p.p.wait_for_selector('[data-pictures-line]', timeout=15000)
    assert not await p.p.query_selector('[aria-label="Steady start"]'), 'the steady start is gone'
    told = await p.js("document.querySelector('[data-pictures-line]')?.textContent ?? ''")
    assert 'with its own name' in told and './petal-tower.sh' in told, told
    sw = await p.p.query_selector('[aria-label="Pictures fade after her reply"]')
    assert sw, 'the fading switch'
    await sw.scroll_into_view_if_needed()
    await sw.click()
    await p.until("""(async () => { const r = await fetch('/api/v1/users/user/settings', {headers: {Authorization: 'Bearer ' + localStorage.token}});
        const ui = (await r.json()).ui || {}; return ui.petalPictures && ui.petalPictures.expire === true && ui.petalPictures.v === 2 })()""", 10, what='saved on')
    fusion = await p.js("document.querySelector('[data-fusion-line]')?.textContent ?? ''")
    lr = (call('GET', '/api/v1/petal/fusion/rate') or {}).get('learner') or {}
    n = (lr.get('hits') or 0) + (lr.get('misses') or 0)
    want = f"her read {lr.get('hits')} of {n} right" if n else 'no read proven yet'  # whatever earlier suites taught it
    assert want in fusion, (want, fusion)
    return f'saved · fusion line: {fusion.strip()[:60]}'


SCENARIOS = [
    ("the heart's 🖼️ row keeps every picture of a chat", heart_row_keeps_every_picture),
    ('no 🖼️ row before a chat exists', no_row_before_a_chat_exists),
    ("her settings' 🖼️ section saves her choice · the fusion line names her read", settings_section_saves),
]

try:
    run(S, SCENARIOS, fresh_chat=False)
finally:
    settings(petalPictures=None)  # the replica's own: no setting of hers
sys.exit(S.done())

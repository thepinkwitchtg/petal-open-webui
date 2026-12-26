"""🧪 page · A-CLOUD · a cloud room's face, desktop and phone (the cloud stand-in connected for this suite alone)

  its name       the room's ☁️ beside its name on its own page, and on its tab (a computer's: a phone's drawer keeps
                 the main tab hidden)
  side by side   a Petal chat's side by side offers to merge · a room's offers nothing (no cloud reads Petal's turns,
                 Petal no cloud's words)

(apart from cloud_rooms.py: her page renews its session at every load, and a session renews 30 times a minute at most)
"""

import asyncio
import sys
import time
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from check import Suite  # noqa: E402
from page import B, STATE, call, run  # noqa: E402

S = Suite('page · cloud rooms, its face')
TAG = str(time.time_ns())[-6:]
CFG = call('GET', '/openai/config')
call('POST', '/openai/config/update', {
    'ENABLE_OPENAI_API': True, 'OPENAI_API_BASE_URLS': CFG['OPENAI_API_BASE_URLS'] + [STATE['cloud_url']],
    'OPENAI_API_KEYS': CFG['OPENAI_API_KEYS'] + ['cloud-key'], 'OPENAI_API_CONFIGS': CFG.get('OPENAI_API_CONFIGS') or {}})
call('GET', '/api/models?refresh=true')
ROOM = call('POST', '/api/v1/folders/', {'name': f'a cloud room to look at {TAG}', 'data': {
    'system_prompt': 'You are the room.', 'petal_cloud': {'on': True}}})['id']


def new_chat(model: str, folder: str | None, title: str) -> str:
    return call('POST', '/api/v1/chats/new', {'chat': {'title': title, 'models': [model], 'history': {'messages': {}, 'currentId': None},
                                                      'messages': []}, **({'folder_id': folder} if folder else {})})['id']


def side_by_side(models: list[str], chat_id: str, parent, text: str) -> tuple[str, list[str]]:
    """one message, answered by each model side by side (one ask, as her page sends it)"""
    um = {'id': str(uuid.uuid4()), 'parentId': parent, 'childrenIds': [], 'role': 'user', 'content': text,
          'timestamp': int(time.time()), 'models': models}
    ids = [str(uuid.uuid4()) for _ in models]
    call('POST', '/api/chat/completions', {
        'model': models[0], 'chat_id': chat_id, 'parent_id': parent, 'user_message': um, 'stream': False,
        'message_ids': [{'model_id': m, 'message_id': i, 'modelIdx': n} for n, (m, i) in enumerate(zip(models, ids))],
        'messages': [{'role': 'user', 'content': text}]})
    call('POST', f'/api/v1/chats/{chat_id}', {'chat': {'models': models}})
    return um['id'], ids


async def open_chat(p, cid: str, wait_for: str) -> None:
    await p.p.goto(f'{B}/c/{cid}', wait_until='domcontentloaded')
    await p.until(f"!!document.querySelector('#message-{wait_for}')", 40, what='the chat')


async def the_room_page(p):
    await p.p.goto(f'{B}/folders/{ROOM}', wait_until='domcontentloaded')
    where = []
    if p.device != 'phone':  # a computer: the room's own tab leads its page (its chats open as tabs beside it, and the
        # last one she had open comes back to the front) · a phone's drawer keeps that tab hidden
        await p.until("[...document.querySelectorAll('[data-panel-tab] [data-petal-cloud-room]')].some((e) => e.checkVisibility())",
                      40, what="the ☁️ on the room's tab")
        where.append('its tab')
        await p.p.locator('[data-panel-tab] button[role="tab"]', has=p.p.locator('[data-petal-cloud-room]')).first.click()
    await p.until("[...document.querySelectorAll('h2 + [data-petal-cloud-room]')].some((e) => e.checkVisibility())", 40,
                  what="the ☁️ beside the room's name on its page")
    where.insert(0, 'its page')
    return 'the ☁️ on ' + ' and '.join(where)


async def no_merge(p):
    home = new_chat('stub', None, f'a petal side by side {TAG}')
    _, hids = side_by_side(['stub', 'stub-b'], home, None, 'two of hers')
    await open_chat(p, home, hids[0])
    await p.until("!!document.querySelector('#merge-response-button')", 30, what="a Petal chat's merge button")
    room = new_chat('cloud-stub', ROOM, f'a cloud side by side {TAG}')
    _, rids = side_by_side(['cloud-stub', 'cloud-stub-b'], room, None, 'two clouds')
    await open_chat(p, room, rids[0])
    await p.until(f"!!document.querySelector('#message-{rids[1]}') || document.querySelectorAll('[id^=\"message-\"]').length > 1",
                  20, what='both clouds')
    await asyncio.sleep(1)
    assert not await p.js("!!document.querySelector('#merge-response-button')"), 'a room merges nothing'
    return "a Petal chat's side by side merges · a room's does not"


try:
    run(S, [("the room's ☁️ on its page and its tab", the_room_page), ('a room merges nothing', no_merge)])
finally:
    call('POST', '/openai/config/update', CFG)
    call('GET', '/api/models?refresh=true')

sys.exit(S.done())

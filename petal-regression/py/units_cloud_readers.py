"""🧪 py · A-CLOUD · the readers of her chats (a throwaway database of stand-ins): OWUI's own chat search and chat view
never find a cloud room's chat, nor one that ever held a cloud turn (a chat with no stamp at all stays in) · a chat
attached by reference rides only between Petal's own chats: never a cloud room's into any request, never any chat into a
cloud-bound one · a room's chat and Petal's chats never message each other · the page's own asks at the task doors
step aside for a room's chat (a turn's own background task does not)"""

import asyncio
import json
import sys
import time
import uuid
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from env import isolate  # noqa: E402

ROOT = isolate('units-cloud-readers')
from check import Suite  # noqa: E402

S = Suite('py · units-cloud-readers')

from sqlalchemy import select  # noqa: E402
from sqlalchemy.dialects import postgresql, sqlite  # noqa: E402

from open_webui.models.chats import Chat, ChatForm, Chats  # noqa: E402
from open_webui.models.folders import FolderForm, Folders  # noqa: E402
from open_webui.models.users import Users  # noqa: E402
from open_webui.retrieval import utils as R  # noqa: E402
from open_webui.routers import system_model as SM  # noqa: E402
from open_webui.tools import builtin as B  # noqa: E402
from open_webui.utils import memory as M  # noqa: E402
from open_webui.utils import petal_cloud as C  # noqa: E402

WORD = 'moonwort'  # every stand-in chat says it


def history(*pairs: tuple[str, str]) -> dict:
    msgs, parent = {}, None
    for i, (role, text) in enumerate(pairs):
        mid = f'm{i}-{uuid.uuid4().hex[:6]}'
        msgs[mid] = {'id': mid, 'parentId': parent, 'childrenIds': [], 'role': role, 'content': text,
                     'timestamp': int(time.time())}
        if parent:
            msgs[parent]['childrenIds'].append(mid)
        parent = mid
    return {'messages': msgs, 'currentId': parent}


async def main():
    uid = str(uuid.uuid4())
    user = await Users.insert_new_user(uid, 'Stand-in', f'standin-{uid[:6]}@example.test', role='admin')
    room = await Folders.insert_new_folder(uid, FolderForm(name='a cloud room', data={
        'petal_cloud': {'on': True, 'at': int(time.time()), 'functions': [], 'tools': [], 'skills': []}}))
    off = await Folders.insert_new_folder(uid, FolderForm(name='a room with its tick off', data={'petal_cloud': {'on': False}}))
    plain = await Folders.insert_new_folder(uid, FolderForm(name='a plain folder', data={'system_prompt': 'plain'}))

    async def chat(title: str, folder=None, touched=False, words='') -> str:
        cid = str(uuid.uuid4())
        blob = {'title': title, 'models': ['stub'],
                'history': history(('user', f'{WORD} {words} from {title}'), ('assistant', f'{WORD} {title} answered'))}
        if touched:
            blob.update({'petal_cloud_touched': True, 'petal_cloud': {'room': room.id, 'model': 'cloudy', 'connection': 'x'}})
        await Chats.insert_new_chat(cid, uid, ChatForm(chat=blob, folder_id=folder))
        return cid

    home = await chat('home', words='HOME-WORDS')
    in_plain = await chat('in a plain folder', folder=plain.id)
    in_off = await chat('in a room with its tick off', folder=off.id)
    in_room = await chat('in the room', folder=room.id, words='ROOM-WORDS')
    touched = await chat('moved out, still touched', touched=True, words='TOUCHED-WORDS')
    req = SimpleNamespace(state=SimpleNamespace(metadata=None), app=SimpleNamespace(state=SimpleNamespace()))
    me = user.model_dump()

    # ── the condition itself ──
    cond = C.not_cloud_chat()
    for name, dialect, shape in (('sqlite', sqlite.dialect(), ('JSON_EXTRACT(chat.chat', 'IS NOT 1', 'JSON_EXTRACT(folder.data', 'IS 1')),
                                 ('postgresql', postgresql.dialect(), ('chat.chat ->>', 'IS NOT true', 'folder.data #>>', 'IS true'))):
        compiled = select(Chat.id).where(cond).compile(dialect=dialect)
        sql, params = str(compiled), str(compiled.params)
        S.true(f'condition · renders for {name}: the touched stamp IS NOT true (a chat with no stamp stays in), the room tick IS true',
               all(x in sql for x in shape) and 'petal_cloud_touched' in params and 'petal_cloud' in params and 'on' in params,
               (sql, params))

    # ── OWUI's own chat search and view (the built-in tools a model calls) ──
    found = await B.search_chats(query=WORD, count=20, __request__=req, __user__=me, __chat_id__=None)
    ids = {r.get('id') for r in B.JSONCodec.loads(found)} if found.startswith('[') else found
    S.eq('search · finds Petal\'s chats (no folder, a plain folder, a room with its tick off), never a room\'s or a touched one',
         ids, {home, in_plain, in_off})
    views = {name: B.JSONCodec.loads(await B.view_chat(chat_id=cid, __request__=req, __user__=me))
             for name, cid in (('home', home), ('room', in_room), ('touched', touched))}
    S.eq('view · Petal\'s chat opens · a room\'s and a touched one are not found', (
        any(WORD in (m.get('content') or '') for m in views['home'].get('messages') or []),
        views['room'].get('error'), views['touched'].get('error')),
        (True, 'Chat not found or access denied', 'Chat not found or access denied'))
    folder_only = await Folders.insert_new_folder(uid, FolderForm(name='a room with its own memory', data={
        'memory': 'folder', 'petal_cloud': {'on': True, 'at': int(time.time())}}))
    in_fo = await chat('in a room with its own memory', folder=folder_only.id)
    found_fo = await B.search_chats(query=WORD, count=20, __request__=SimpleNamespace(
        state=SimpleNamespace(metadata={'chat_id': in_fo}), app=req.app), __user__=me, __chat_id__=None)
    S.eq('search · from a room whose memory is its own: still no room\'s chat (nothing at all)', B.JSONCodec.loads(found_fo), [])

    # ── a chat attached by reference ──
    async def attached(cid: str, cloud_send: bool = False) -> str:
        sources = await R.get_sources_from_items(
            request=req, items=[{'type': 'chat', 'id': cid, 'context': 'full'}], queries=[WORD], embedding_function=None,
            k=3, reranking_function=None, k_reranker=0, r=0.0, hybrid_bm25_weight=0.5, hybrid_search=False,
            full_context=True, user=user, petal_cloud_send=cloud_send)
        return ' '.join(d for s in sources or [] for d in (s.get('document') or []) if isinstance(d, str))

    S.eq('attached · Petal\'s chat rides into Petal\'s request · a room\'s and a touched one never do', (
        'HOME-WORDS' in await attached(home), await attached(in_room), await attached(touched)), (True, '', ''))
    S.eq('attached · nothing rides to a cloud by reference, not even Petal\'s own chat', await attached(home, cloud_send=True), '')

    # ── messages between chats ──
    async def sent(to: str, frm: str | None) -> str:
        return await B.send_message(chat_id=to, message='hello there', __request__=req, __user__=me, __chat_id__=frm)

    waiting = B.ChatMessages.get_chat_ids_with_pending_approval
    B.ChatMessages.get_chat_ids_with_pending_approval = lambda ids, *a, **k: _done(list(ids))
    try:
        S.eq('messages · Petal\'s chats to a room\'s or a touched one, and a room\'s to Petal\'s: never (not found) · '
             'Petal\'s to Petal\'s goes on (a stand-in stops it at the next door)', (
                 await sent(in_room, home), await sent(touched, home), await sent(home, in_room), await sent(in_plain, home)),
             ('Error: chat not found.', 'Error: chat not found.', 'Error: chat not found.',
              'Error: that chat is waiting for the user.'))
    finally:
        B.ChatMessages.get_chat_ids_with_pending_approval = waiting

    # ── the page's own asks at the task doors ──
    def door(path: str):
        return SimpleNamespace(url=SimpleNamespace(path=path))

    S.eq('tasks · the page asking for a room\'s chat or a touched one: aside · for Petal\'s: no · a turn\'s own task: no', (
        await SM._petal_cloud_aside(door('/api/v1/system_model/title/completions'), {'chat_id': in_room}),
        await SM._petal_cloud_aside(door('/api/v1/system_model/auto/completions'), {'chat_id': touched}),
        await SM._petal_cloud_aside(door('/api/v1/system_model/title/completions'), {'chat_id': home}),
        await SM._petal_cloud_aside(door('/api/v1/system_model/emoji/completions'), {}),
        await SM._petal_cloud_aside(door('/api/chat/completions'), {'chat_id': in_room})),
        (True, True, False, False, False))
    aside = await SM.generate_emoji(door('/api/v1/system_model/emoji/completions'), {'model': 'nowhere', 'prompt': 'hi',
                                                                                   'chat_id': in_room}, user=user)
    S.eq('tasks · a room\'s emoji: an empty answer, no model asked (not even one that does not exist)',
         json.loads(aside.body), SM._PETAL_CLOUD_NOTHING)


async def _done(value):
    return value


asyncio.run(main())
sys.exit(S.done())

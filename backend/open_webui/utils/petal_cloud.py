"""
☁️ petal cloud — cloud rooms (A-CLOUD, dec 26): a swappable brain that never touches Petal
────────────────────────────────────────────────────────────────────────────────────────────

a cloud room is a folder (a project) she ticked ☁️ (admin only):

    folder.data.petal_cloud = {on: true, at: <epoch s, the server's>, functions: [ids], tools: [ids], skills: [ids]}

`functions`, `tools` and `skills` name what may run for a cloud reply in that room (default none). a tool list may also
name OWUI's composer features as `feature:web_search` · `feature:image_generation` · `feature:code_interpreter`. a
room is its own folder only: a folder inside a room is a room when it carries its own tick.

local or cloud is the connection's, never the name's. a model is local when every connection that serves it is
loopback (127.0.0.0/8, ::1, localhost: vLLM, the wellspring, a local ollama), and cloud otherwise: a remote URL, her
tether, a function (pipe), an agent, a router with any cloud route (or a cloud decision model), a workspace model whose
base is cloud or missing, an ollama tag served from ollama's own cloud (`remote_host` on its tag), a connection her
config marks `"petal_cloud": true`. anything this file can't place is cloud: the safe side.

the doors, in order (each one alone would hold):
  · the chat door (main.py → gate): a request naming a cloud model outside a room is refused before anything is
    written, 403 {code: 'cloud_outside_room'} · temporary chats never hold a cloud turn · inside a room the request
    gets its grant (request.state.petal_cloud: this chat, these models), which nothing a page sends can forge
  · the send (routers/openai.py, routers/ollama.py → check_send): a send to a cloud connection needs this request's
    grant, for this chat and this model, and a payload built for the cloud (metadata.petal_cloud_send, or a task) ·
    the raw provider doors (/openai/chat/completions, /openai/responses, /ollama/api/chat …) hold no grant: refused
  · what leaves (clean_payload, clean_headers): an allowlist of OpenAI's own keys, messages as role + content (+ the
    chat's own tool turns), no user headers, no cookies, no Petal names

the chat that ever held a cloud turn wears `petal_cloud_touched: true` (sticky: moving it out, or the tick going off,
never makes it Petal's again), and every one of its messages wears `petal_cloud {room, model, connection}` (the
cloud's own replies add `turn: true`). Petal summoned in a room or a touched chat: her turn (her message and Petal's
reply) wears `petal_cloud_pair {of|reply, shown: false}`, hidden from every cloud request until Lily shows it.
"""

from __future__ import annotations

import copy
import ipaddress
import logging
import time
from typing import Any, Optional
from urllib.parse import urlsplit

log = logging.getLogger(__name__)

ROOM = 'petal_cloud'  # folder.data key
STAMP = 'petal_cloud'  # message key (top level, PETAL_STAMPS)
PAIR = 'petal_cloud_pair'  # message key: a summoned turn (her message, Petal's reply)
TOUCHED = 'petal_cloud_touched'  # chat key (PETAL_CHAT_STAMPS)
LAST = 'petal_cloud'  # chat key beside TOUCHED: {room, model, connection, at}, the newest cloud turn's
REFUSED = 'cloud_outside_room'
FEATURES = ('web_search', 'image_generation', 'code_interpreter')
ROOM_LISTS = ('functions', 'tools', 'skills')

# what Petal reads before a cloud turn's words, in her own view of a room's history ({name}: the model's name)
LABEL = '[☁️ {name} wrote this turn, not you]'


# ── local or cloud ────────────────────────────────────────────────────────────────────────────────────────────────


def is_loopback_url(url: Any) -> bool:
    """an http(s) URL whose host is loopback: 127.0.0.0/8, ::1 (IPv4-mapped too) or `localhost` · nothing resolved"""
    if not isinstance(url, str) or not url.strip():
        return False
    try:
        parts = urlsplit(url.strip())
        host = parts.hostname
    except ValueError:
        return False
    if parts.scheme not in ('http', 'https') or not host:
        return False
    if host == 'localhost':
        return True
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        return False
    if ip.version == 6 and ip.ipv4_mapped is not None:
        ip = ip.ipv4_mapped
    return ip.is_loopback


def connection_label(url: Any) -> str:
    """scheme://host[:port] — never a path, a key or a name inside the URL"""
    try:
        parts = urlsplit(str(url).strip())
        host = parts.hostname or ''
        if ':' in host:
            host = f'[{host}]'
        port = f':{parts.port}' if parts.port else ''
        return f'{parts.scheme}://{host}{port}' if parts.scheme and host else 'unknown'
    except ValueError:
        return 'unknown'


def _forced(api_config: Any) -> bool:
    """her connection config can only ever make a connection cloud (a loopback proxy to a cloud, say), never local"""
    return isinstance(api_config, dict) and api_config.get('petal_cloud') is True


class Connections:
    """the connections as configured right now (read once per question)"""

    def __init__(self, openai_urls, openai_configs, ollama_urls, ollama_configs, routers):
        self.openai_urls = list(openai_urls or [])
        self.openai_configs = openai_configs if isinstance(openai_configs, dict) else {}
        self.ollama_urls = list(ollama_urls or [])
        self.ollama_configs = ollama_configs if isinstance(ollama_configs, dict) else {}
        self.routers = {r.get('id'): r for r in (routers or []) if isinstance(r, dict) and r.get('id')}

    def openai(self, idx) -> tuple[str, str]:
        try:
            url = self.openai_urls[int(idx)]
        except (TypeError, ValueError, IndexError):
            return 'cloud', 'unknown'
        api_config = self.openai_configs.get(str(idx), self.openai_configs.get(url, {}))
        side = 'local' if is_loopback_url(url) and not _forced(api_config) else 'cloud'
        return side, connection_label(url)

    def ollama(self, idxs) -> tuple[str, str]:
        urls = []
        for idx in idxs or []:
            try:
                url = self.ollama_urls[int(idx)]
            except (TypeError, ValueError, IndexError):
                return 'cloud', 'unknown'
            urls.append((idx, url))
        if not urls:
            return 'cloud', 'unknown'
        for idx, url in urls:
            api_config = self.ollama_configs.get(str(idx), self.ollama_configs.get(url, {}))
            if not is_loopback_url(url) or _forced(api_config):
                return 'cloud', connection_label(url)
        return 'local', connection_label(urls[0][1])


async def connections() -> Connections:
    from open_webui.models.config import Config

    values = await Config.get_many(
        'openai.api_base_urls', 'openai.api_configs', 'ollama.base_urls', 'ollama.api_configs', 'router.models'
    )
    return Connections(
        values.get('openai.api_base_urls'),
        values.get('openai.api_configs'),
        values.get('ollama.base_urls'),
        values.get('ollama.api_configs'),
        values.get('router.models'),
    )


def _base_of(models: dict, base_id: str) -> Optional[dict]:
    base = models.get(base_id)
    if base is None and isinstance(base_id, str) and ':' in base_id:
        base = models.get(base_id.split(':')[0])
    if base is None:  # an ollama base named without its tag
        base = next((m for mid, m in models.items() if isinstance(mid, str) and mid.split(':')[0] == base_id), None)
    return base


def side_of(model: Any, models: dict, conns: Connections, _seen: Optional[set] = None) -> tuple[str, str]:
    """(local | cloud, the connection) of one model · anything unplaceable is cloud"""
    if not isinstance(model, dict):
        return 'cloud', 'unknown'
    mid = str(model.get('id') or '')
    seen = _seen if _seen is not None else set()
    if mid in seen or len(seen) > 8:
        return 'cloud', 'unknown'
    seen = seen | {mid}
    if model.get('agent') or mid.startswith('agent:'):
        return 'cloud', 'agent'
    if model.get('pipe') or model.get('pipeline'):
        return 'cloud', 'function'
    if str(model.get('base_url') or '').startswith('tether://') or model.get('service'):
        return 'cloud', 'tether'
    info = model.get('info') if isinstance(model.get('info'), dict) else {}
    base_id = info.get('base_model_id')
    if base_id:
        base = _base_of(models, base_id)
        return side_of(base, models, conns, seen) if base is not None else ('cloud', 'unknown')
    if model.get('owned_by') == 'router' or model.get('router'):
        meta = info.get('meta') if isinstance(info.get('meta'), dict) else {}
        targets = [r.get('model_id') for r in (meta.get('routes') or []) if isinstance(r, dict) and r.get('model_id')]
        decider = (((conns.routers.get(mid) or {}).get('config') or {}).get('decisions') or {}).get('model_id')
        if isinstance(decider, str) and decider.strip():
            targets.append(decider.strip())
        if not targets:
            return 'cloud', 'router'
        for target in targets:
            if side_of(models.get(target), models, conns, seen)[0] != 'local':
                return 'cloud', 'router'
        return 'local', 'router'
    if model.get('owned_by') == 'ollama':
        raw = model.get('ollama') if isinstance(model.get('ollama'), dict) else {}
        details = raw.get('details') if isinstance(raw.get('details'), dict) else {}
        remote = raw.get('remote_host') or details.get('remote_host')
        if remote or raw.get('remote_model'):  # a tag her local ollama serves from ollama's own cloud
            return 'cloud', connection_label(remote) if remote else 'ollama-cloud'
        return conns.ollama(raw.get('urls') or model.get('urls'))
    if 'urlIdx' in model:
        return conns.openai(model.get('urlIdx'))
    return 'cloud', 'unknown'


async def sides(models: dict) -> dict[str, tuple[str, str]]:
    """{model id: (local | cloud, connection)} for every model given"""
    conns = await connections()
    return {mid: side_of(m, models, conns) for mid, m in (models or {}).items()}


async def side(model_id: Any, models: dict) -> tuple[str, str]:
    conns = await connections()
    return side_of(models.get(model_id) if isinstance(model_id, str) else None, models, conns)


async def is_local(model_id: Any, models: dict) -> bool:
    return (await side(model_id, models))[0] == 'local'


async def annotate(models: list[dict], all_models: Optional[dict] = None) -> list[dict]:
    """/api/models: every model says its side (`petal_side`), from its connection · a page reads it, never decides"""
    lookup = dict(all_models or {})
    for m in models or []:
        if isinstance(m, dict) and m.get('id') and m['id'] not in lookup:
            lookup[m['id']] = m
    conns = await connections()
    for m in models or []:
        if isinstance(m, dict):
            m['petal_side'] = side_of(m, lookup, conns)[0]
    return models


async def local_ids(models: dict) -> list[str]:
    return [mid for mid, (s, _) in (await sides(models)).items() if s == 'local']


# ── the room ──────────────────────────────────────────────────────────────────────────────────────────────────────


def _ids(values: Any) -> list[str]:
    return list(dict.fromkeys(v.strip() for v in (values or []) if isinstance(v, str) and v.strip()))[:200] \
        if isinstance(values, (list, tuple)) else []


def room_of(folder: Any) -> Optional[dict]:
    """the folder's room, when its tick is on (a dict a caller may read, never the stored one)"""
    data = getattr(folder, 'data', None) if not isinstance(folder, dict) else folder.get('data')
    room = (data or {}).get(ROOM) if isinstance(data, dict) else None
    if not isinstance(room, dict) or room.get('on') is not True:
        return None
    return {'on': True, 'at': room.get('at'), **{k: _ids(room.get(k)) for k in ROOM_LISTS}, **_reading(room)}


def _reading(room: dict) -> dict:
    """☁️ A-CLOUD-b · how the room's files reach a cloud: `files: whole` (+ its budget) · chunks says nothing"""
    from open_webui.utils import petal_room_files

    out = {}
    if room.get('files') == 'whole':
        out['files'] = 'whole'
    if room.get('budget') not in (None, ''):
        out['budget'] = petal_room_files.clamp_budget(room.get('budget'))
    return out


def list_shape(folder_data: Any) -> Optional[dict]:
    """what the folder list tells a page: is it a room (its lists stay in the folder's own answer)"""
    room = (folder_data or {}).get(ROOM) if isinstance(folder_data, dict) else None
    if not isinstance(room, dict):
        return None
    return {'on': room.get('on') is True, 'at': room.get('at')}


class TickRefused(Exception):
    pass


def settle_tick(incoming: Any, stored: Any, *, is_admin: bool, now: Optional[int] = None) -> Optional[dict]:
    """the room tick in a folder's create / update: hers alone (admin), `at` the server's
    → the value to store (None: leave the key as it is) · raises TickRefused for anyone else touching it"""
    if incoming is None:
        return None
    if not is_admin:
        raise TickRefused('the ☁️ tick is the admin\'s alone')
    if not isinstance(incoming, dict):
        raise TickRefused('petal_cloud is {on, functions, tools, skills, files, budget}')
    before = stored if isinstance(stored, dict) else {}
    on = incoming.get('on') is True
    at = before.get('at') if before.get('on') is True and on else (int(now or time.time()) if on else None)
    reading = _reading({k: incoming.get(k, before.get(k)) for k in ('files', 'budget')})
    return {'on': on, 'at': at, **{k: _ids(incoming.get(k, before.get(k))) for k in ROOM_LISTS}, **reading}


async def folder_room(folder_id: Any) -> tuple[Any, Optional[dict]]:
    if not isinstance(folder_id, str) or not folder_id:
        return None, None
    from open_webui.models.folders import Folders

    try:
        folder = await Folders.get_folder_by_id(folder_id)
    except Exception:
        return None, None
    return folder, room_of(folder)


def chat_touched(chat_blob: Any) -> bool:
    return isinstance(chat_blob, dict) and chat_blob.get(TOUCHED) is True


async def chat_state(chat_id: Any) -> dict:
    """{touched, folder_id, room, in_room} of a saved chat (unreadable: a stranger's state, nothing touched)"""
    out = {'touched': False, 'folder_id': None, 'room': None, 'in_room': False}
    if not isinstance(chat_id, str) or not chat_id or chat_id.startswith(('local:', 'channel:')):
        return out
    from open_webui.models.chats import Chats

    row = await Chats.get_chat_metadata_by_id(chat_id)
    if row is None:
        return out
    out['touched'] = chat_touched(row.chat)
    out['folder_id'] = row.folder_id
    if row.folder_id:
        _, room = await folder_room(row.folder_id)
        out['room'] = room
        out['in_room'] = room is not None
    return out


async def cloud_context(chat_id: Any) -> bool:
    """a room's chat, or a chat that ever held a cloud turn: Petal's doors keep nothing of it"""
    state = await chat_state(chat_id)
    return state['touched'] or state['in_room']


async def chat_is_cloud(chat: Any) -> bool:
    """a saved chat already read (a ChatModel): a cloud room holds it, or it ever held a cloud turn"""
    if chat is None:
        return False
    if chat_touched(getattr(chat, 'chat', None)):
        return True
    folder_id = getattr(chat, 'folder_id', None)
    return bool(folder_id) and (await folder_room(folder_id))[1] is not None


def not_cloud_chat():
    """SQL for the shared rule (no reader of her chats sees a cloud chat): a chat no cloud room holds, that never
    held a cloud turn · `IS NOT TRUE`, so a chat with no stamp at all stays in"""
    from sqlalchemy import and_, select

    from open_webui.models.chats import Chat
    from open_webui.models.folders import Folder

    in_room = (
        select(Folder.id)
        .where(Folder.id == Chat.folder_id, Folder.data[(ROOM, 'on')].as_boolean().is_(True))
        .exists()
    )
    return and_(Chat.chat[TOUCHED].as_boolean().is_not(True), ~in_room)


async def shelve_feedback(form_data: Any) -> None:
    """OWUI's own feedback door: no row for a cloud's reply · a room's row is shelved (cloud_touched)"""
    meta = form_data.meta if isinstance(getattr(form_data, 'meta', None), dict) else {}
    chat_id, message_id = meta.get('chat_id'), meta.get('message_id')
    if not isinstance(chat_id, str) or not chat_id:
        return
    state = await chat_state(chat_id)
    if not (state['touched'] or state['in_room']):
        return
    if isinstance(message_id, str) and message_id:
        from open_webui.models.chats import Chats

        if cloud_turn(await Chats.get_message_by_id_and_message_id(chat_id, message_id)):
            from fastapi import HTTPException

            raise HTTPException(status_code=409, detail='☁️ a cloud reply keeps no thumbs')
    form_data.meta = {**meta, 'cloud_touched': True}
    if getattr(form_data, 'data', None) is not None:
        setattr(form_data.data, 'cloud_touched', True)


# ── the chat door ─────────────────────────────────────────────────────────────────────────────────────────────────


def refusal(detail: str = 'a cloud model lives only in a cloud room ☁️'):
    from fastapi import HTTPException

    return HTTPException(status_code=403, detail={'code': REFUSED, 'message': detail})


async def gate(request, user, *, models: dict, targets: dict, chat_id: str, folder_id: Any,
               existing_chat: Any, is_temporary: bool) -> Optional[dict]:
    """before anything is written: what kind of turn this is
    → None (a Petal turn in a Petal chat) · {cloud: bool, …} for a room's or a touched chat's turn
    · raises 403 cloud_outside_room for a cloud model anywhere but a room
    `targets`: {the id each reply was asked with: the model that will serve it}"""
    conns = await connections()
    sides_ = {}
    for mid, served in (targets or {}).items():
        if isinstance(mid, str):
            sides_[mid] = side_of(served, models, conns)
    cloud_ids = [mid for mid, (s, _) in sides_.items() if s != 'local']

    if existing_chat is not None:
        touched = chat_touched(existing_chat.chat)
        room_folder_id = existing_chat.folder_id
    else:
        touched = False
        room_folder_id = folder_id if isinstance(folder_id, str) and folder_id else None
    _, room = await folder_room(room_folder_id) if room_folder_id else (None, None)

    if cloud_ids:
        if is_temporary or not chat_id or chat_id.startswith('channel:'):
            raise refusal('a cloud model answers only in a saved chat of a cloud room ☁️')
        if room is None:
            raise refusal()
    elif not touched and room is None:
        return None

    turn = {
        'cloud': bool(cloud_ids),
        'room': room,
        'folder_id': room_folder_id if room is not None else None,
        'touched': touched,
        'last': (existing_chat.chat or {}).get(LAST) if existing_chat is not None and touched else None,
        'sides': {mid: {'side': s, 'connection': c} for mid, (s, c) in sides_.items()},
    }
    if cloud_ids:
        granted = set()
        for mid in cloud_ids:
            served = (targets or {}).get(mid)
            granted |= {mid} | _chain(mid, models)
            if isinstance(served, dict) and served.get('id'):
                granted |= _chain(served['id'], {**models, served['id']: served})
        request.state.petal_cloud = {'chat_id': chat_id, 'room': room, 'folder_id': room_folder_id,
                                     'models': granted}
    return turn


def bind_chat(request, chat_id: str) -> None:
    """a new chat's id, known once the chat door has drawn it: the grant is for that chat"""
    g = grant(request)
    if g is not None and isinstance(chat_id, str) and chat_id:
        g['chat_id'] = chat_id


def _chain(model_id: str, models: dict) -> set:
    """a model's id, its base's (a workspace model is sent as its base) and a router's targets"""
    out, todo = set(), [model_id]
    while todo and len(out) < 32:
        mid = todo.pop()
        if not isinstance(mid, str) or mid in out:
            continue
        out.add(mid)
        m = models.get(mid) or {}
        info = m.get('info') if isinstance(m.get('info'), dict) else {}
        if info.get('base_model_id'):
            todo.append(info['base_model_id'])
            base = _base_of(models, info['base_model_id'])
            if base and base.get('id'):
                todo.append(base['id'])
        if m.get('owned_by') == 'router':
            todo.extend(r.get('model_id') for r in ((info.get('meta') or {}).get('routes') or []) if isinstance(r, dict))
    return out


def stamp_for(turn: dict, model_id: Optional[str] = None) -> dict:
    """the stamp a message of this turn wears: {room, model, connection} · a cloud model's own (the one given, else
    the first cloud model asked) · a Petal turn in a touched chat: the chat's newest cloud turn's"""
    sides_ = turn.get('sides') or {}
    side_ = sides_.get(model_id) or {}
    if side_.get('side') != 'cloud':
        cloud = next(((mid, s) for mid, s in sides_.items() if s.get('side') == 'cloud'), None)
        if cloud:
            model_id, side_ = cloud
        elif isinstance(turn.get('last'), dict):
            last = turn['last']
            return {'room': last.get('room'), 'model': last.get('model'), 'connection': last.get('connection')}
    return {'room': turn.get('folder_id'), 'model': model_id, 'connection': side_.get('connection') or 'unknown'}


def chat_info(turn: dict) -> dict:
    """what a touched chat keeps of its newest cloud turn (beside petal_cloud_touched)"""
    return {**stamp_for(turn), 'at': int(time.time())}


def reply_stamps(turn: Optional[dict], model_id: str, user_message_id: Optional[str]) -> dict:
    """the keys a new reply wears from its first write: a cloud reply its own stamp (turn: true) · Petal's reply in a
    room or a touched chat its pair (hidden from every cloud request until she shows it)"""
    if not turn:
        return {}
    if ((turn.get('sides') or {}).get(model_id) or {}).get('side') == 'cloud':
        return {STAMP: {**stamp_for(turn, model_id), 'turn': True}}
    return {PAIR: {'of': user_message_id, 'shown': False}}


def summons(turn: Optional[dict]) -> bool:
    """every reply of this turn is Petal's: her message summoned her"""
    return bool(turn) and not turn.get('cloud')


def grant(request) -> Optional[dict]:
    g = getattr(getattr(request, 'state', None), 'petal_cloud', None)
    return g if isinstance(g, dict) else None


async def mark_send(request, metadata: dict, model: dict, models: dict) -> bool:
    """process_chat, once the model is settled (a router has routed): is this reply cloud-bound? its metadata then
    says so (petal_cloud_send: the room it may use) · a cloud model without this request's grant is refused"""
    s, conn = await side(model.get('id'), {**models, **({model.get('id'): model} if model.get('id') else {})})
    if s == 'local':
        metadata.pop('petal_cloud_send', None)
        return False
    g = grant(request)
    if not g or g.get('chat_id') != metadata.get('chat_id') or model.get('id') not in g.get('models', set()):
        raise refusal()
    metadata['petal_cloud_send'] = {'room': copy.deepcopy(g.get('room')), 'folder_id': g.get('folder_id'),
                                    'model': model.get('id'), 'connection': conn}
    return True


async def restamp_local(metadata: dict) -> None:
    """a router in a room that routed to Petal: her reply was stamped as the cloud's when the turn began · it becomes
    her pair (hidden from the cloud), stamped as the chat's"""
    from open_webui.models.chats import Chats

    chat_id, message_id = metadata.get('chat_id'), metadata.get('message_id')
    if not (isinstance(chat_id, str) and isinstance(message_id, str)):
        return
    stored = await Chats.get_message_by_id_and_message_id(chat_id, message_id) or {}
    stamp = stored.get(STAMP) if isinstance(stored.get(STAMP), dict) else None
    if not (stamp and stamp.get('turn') is True):
        return
    await Chats.upsert_message_to_chat_by_id_and_message_id(
        chat_id,
        message_id,
        {STAMP: {k: v for k, v in stamp.items() if k != 'turn'},
         PAIR: {'of': metadata.get('user_message_id'), 'shown': False}},
        touch=False,
    )


def sending(metadata: Any) -> Optional[dict]:
    """the room a cloud-bound reply may use (None: not a cloud send)"""
    s = metadata.get('petal_cloud_send') if isinstance(metadata, dict) else None
    return s if isinstance(s, dict) else None


def room_filters(metadata: Any, filter_functions: list) -> list:
    """a cloud reply runs only the functions her room ticked (inlet, stream and outlet alike)"""
    if not sending(metadata):
        return filter_functions
    keep = allowed(metadata, 'functions')
    return [f for f in filter_functions or [] if getattr(f, 'id', None) in keep]


def allowed(metadata: Any, kind: str) -> set:
    room = (sending(metadata) or {}).get('room') or {}
    return set(room.get(kind) or [])


def check_send(request, metadata: Any, model_id: Any, *, cloud: bool) -> Optional[dict]:
    """the last door before a provider: a cloud send needs this request's own grant (this chat, this model) and a
    payload built for the cloud (a cloud reply's, or an OWUI task's) · → the grant, or None for a local send"""
    if not cloud:
        return None
    g = grant(request)
    md = metadata if isinstance(metadata, dict) else {}
    if (
        not g
        or not md.get('chat_id')
        or md.get('chat_id') != g.get('chat_id')
        or model_id not in g.get('models', set())
        or not (sending(md) or md.get('task'))
    ):
        log.info('☁️ a cloud send without its room was refused')
        raise refusal()
    return g


def ollama_cloud(url: Any, api_config: Any, raw: Any) -> bool:
    """an ollama send is cloud-bound when its URL isn't loopback, her config says so, or the tag is one ollama serves
    from its own cloud"""
    if not is_loopback_url(url) or _forced(api_config):
        return True
    if isinstance(raw, dict):
        details = raw.get('details') if isinstance(raw.get('details'), dict) else {}
        if raw.get('remote_host') or details.get('remote_host') or raw.get('remote_model'):
            return True
    return False


def raw_door(url: Any, api_config: Any = None, raw: Any = None, *, ollama: bool = False) -> None:
    """a provider door a page or a tool can call directly (no chat, no room, no grant): never to a cloud"""
    cloud = ollama_cloud(url, api_config, raw) if ollama else (not is_loopback_url(url) or _forced(api_config))
    if cloud:
        raise refusal()


# ── what leaves ───────────────────────────────────────────────────────────────────────────────────────────────────

_OPENAI_KEYS = ('model', 'messages', 'stream', 'stream_options', 'temperature', 'top_p', 'max_tokens',
                'max_completion_tokens', 'stop', 'seed', 'frequency_penalty', 'presence_penalty', 'reasoning_effort',
                'response_format', 'n')
_TOOL_KEYS = ('tools', 'tool_choice', 'parallel_tool_calls')
_OLLAMA_KEYS = ('model', 'messages', 'stream', 'options', 'format', 'keep_alive', 'think')


def _part(part: Any) -> Optional[dict]:
    if not isinstance(part, dict):
        return None
    if part.get('type') == 'text' and isinstance(part.get('text'), str):
        return {'type': 'text', 'text': part['text']}
    if part.get('type') == 'image_url' and isinstance(part.get('image_url'), dict) and part['image_url'].get('url'):
        img = {'url': part['image_url']['url']}
        if part['image_url'].get('detail') in ('auto', 'low', 'high'):
            img['detail'] = part['image_url']['detail']
        return {'type': 'image_url', 'image_url': img}
    return None


def _message(m: Any, ollama: bool = False) -> Optional[dict]:
    if not isinstance(m, dict) or m.get('role') not in ('system', 'user', 'assistant', 'tool'):
        return None
    out = {'role': m['role']}
    content = m.get('content')
    if isinstance(content, list) and not ollama:
        parts = [p for p in (_part(x) for x in content) if p]
        out['content'] = parts
    else:
        out['content'] = content if isinstance(content, str) else ('' if content is None else str(content))
    if ollama and isinstance(m.get('images'), list):
        out['images'] = [i for i in m['images'] if isinstance(i, str)]
    if m['role'] == 'assistant' and isinstance(m.get('tool_calls'), list) and m['tool_calls']:
        out['tool_calls'] = copy.deepcopy(m['tool_calls'])
    if m['role'] == 'tool':
        if isinstance(m.get('tool_call_id'), str):
            out['tool_call_id'] = m['tool_call_id']
        if ollama and isinstance(m.get('tool_name'), str):
            out['tool_name'] = m['tool_name']
    return out


def clean_payload(payload: dict, *, ollama: bool = False, tools: bool = False) -> dict:
    """the request that reaches a cloud: OpenAI's (or ollama's) own keys, every message role + content"""
    keys = _OLLAMA_KEYS if ollama else _OPENAI_KEYS
    out = {k: copy.deepcopy(payload[k]) for k in keys if k in payload and k != 'messages'}
    if tools:
        out.update({k: copy.deepcopy(payload[k]) for k in _TOOL_KEYS if k in payload})
    out['messages'] = [x for x in (_message(m, ollama) for m in payload.get('messages') or []) if x]
    if ollama and isinstance(out.get('options'), dict):
        out['options'] = {k: v for k, v in out['options'].items() if isinstance(v, (int, float, str, list, bool))}
    return out


def clean_headers(headers: dict) -> dict:
    """no user headers, no Petal names, no session: only what the provider needs"""
    out = {}
    for k, v in (headers or {}).items():
        low = str(k).lower()
        if low.startswith(('x-openwebui', 'x-petal')) or low in ('cookie', 'http-referer', 'x-title'):
            continue
        if low == 'user-agent' and 'petal' in str(v).lower():
            continue
        out[k] = v
    return out


# ── the history each side reads ───────────────────────────────────────────────────────────────────────────────────


def hidden(message: Any) -> bool:
    pair = message.get(PAIR) if isinstance(message, dict) else None
    return isinstance(pair, dict) and pair.get('shown') is not True


def cloud_turn(message: Any) -> bool:
    stamp = message.get(STAMP) if isinstance(message, dict) else None
    return isinstance(stamp, dict) and stamp.get('turn') is True and message.get('role') == 'assistant'


def cloud_view(chain: list[dict], answering_id: Optional[str]) -> list[dict]:
    """what a cloud reads of the branch: every summoned pair left out (unless she shows it) · the message it answers
    always stays"""
    return [m for m in chain if not hidden(m) or (answering_id and m.get('id') == answering_id)]


def petal_view(chain: list[dict], names: dict) -> list[dict]:
    """what Petal reads of a room's history: each cloud turn opens with its label (its model's name), as plain words"""
    out = []
    for m in chain:
        if cloud_turn(m):
            name = m.get('modelName') or names.get(m.get('model')) or (m.get(STAMP) or {}).get('model') or 'a cloud model'
            text = m.get('content') if isinstance(m.get('content'), str) else ''
            if not text and isinstance(m.get('output'), list):
                from open_webui.utils.misc import get_output_text

                text = get_output_text(m.get('output')) or ''
            kept = {k: v for k, v in m.items() if k not in ('output', 'content', 'files')}
            out.append({**kept, 'content': f"{LABEL.format(name=name)}\n\n{text}".rstrip()})
        else:
            out.append(m)
    return out


def task_view(messages: list[dict], answering_id: Optional[str] = None) -> list[dict]:
    """an OWUI task of a room's chat reads what the cloud reads"""
    return cloud_view(messages, answering_id)

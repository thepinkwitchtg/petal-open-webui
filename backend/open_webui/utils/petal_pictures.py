"""
petal_pictures 🖼️ — pictures in long chats (A58): what Petal saw, kept in her own words; older pictures fade into them

- **each picture carries its name (A58b).** at the send, every picture part (base64 data) gets `uuid`: the sha256 of
  its bytes. vLLM (≥ 0.10.2) keeps what its vision tower made of a picture between requests, keyed by that id, so a
  picture goes through the tower once, not once per reply (her prompt, its order and its words are untouched: the id
  is the only key added, and only on picture parts) · `PETAL_PICTURE_IDS`: `local` (default: a model on this
  machine or her own network: loopback, private, link-local, tailnet) · `all` · `off` (sent exactly as before)
- **her note of what she saw.** once Petal has answered a message that holds pictures, she keeps a short note of each
  one while it is still in her sight: the very request she answered (her eyes keep it byte for byte, so vLLM finds
  it all again: the same start, the same picture ids), her reply, then the ask (md, her copy wins:
  `Petal-App-Data/petal-open-webui/seen.md`, section `ask`). her model, thinking off, `User-Agent: petal-open-webui/seen` + `X-Petal-Kind: task`.
  the notes are kept on that message as `petal_seen` {notes: [{n, pic, note}], at, by, model, ms, how, shared, words}
  (a top-level key of the message, like the other stamps: never replayed as itself, never in meta, never moves the
  chat in her sidebar). written once, never again: a regenerated reply finds them already there
- **pictures fade, as her choice** (Settings → 🌸 Petal → 🖼️, `petalPictures.expire`, off by default; `after` N, 3):
  once N of Petal's replies follow a picture, what Petal receives holds her note where the picture was (the md's
  `in place` line around it). a picture without its note keeps its place. the chat she keeps is never changed: only
  what Petal receives
- **the pin** (per chat, the 💗 heart's 🖼️ row): every picture of that chat stays (creative focus) · kept in
  `Petal-App-Data/petal-open-webui/pictures/chats.json` (600, chat ids and a time only)
- **temporary chats** never write a note and never fade (contract 0: nothing is kept for them)
- logs and status say numbers only, never a note or a word of a chat
"""

from __future__ import annotations

import asyncio
import base64
import binascii
import hashlib
import ipaddress
import json
import logging
import math
import os
import re
import tempfile
import time
from pathlib import Path
from typing import Any, Optional
from urllib.parse import urlsplit

from open_webui.utils import petal_md
from open_webui.utils.chat_id import is_saved_chat_id

log = logging.getLogger(__name__)

CALLER = 'petal-open-webui/seen'  # utils/headers.py: her worker's name at the wellspring
TASK = 'petal_seen'  # utils/petal_kind.py: X-Petal-Kind task
STAMP = 'petal_seen'  # the key kept on her message
SHIPPED = Path(__file__).with_name('petal_seen.md')
WORDS = petal_md.Words(SHIPPED, 'seen.md', ('ask', 'in place'))
SLOTS = ('user', 'pictures', 'note', 'n')
NOTE_CHARS = 320  # a longer note is cut at a word
EYES_WAIT_S = 8.0  # her eyes write the request a moment after it leaves
PART = '🖼️ seen'  # her eyes: a note standing where a picture was
SETTING = 'petalPictures'  # her user setting (Settings → 🌸 Petal → 🖼️ pictures in long chats)
DEFAULTS = {'expire': False, 'after': 3}
AFTER_RANGE = (1, 50)  # her replies a picture stays for
IDS_ENV = 'PETAL_PICTURE_IDS'  # local (default) · all · off
IDS_MODES = ('local', 'all', 'off')

_INFLIGHT: set = set()
_TASKS: set = set()
_STATS: dict = {'written': 0, 'failed': 0, 'faded': 0, 'turns': 0, 'named': 0, 'last': None}
_NUMBERED = re.compile(r'^\s*(?:\*\*)?\(?(\d{1,2})[.):\]](?:\*\*)?\s*(.*)$')
_THINK = re.compile(r'<think>.*?</think>', re.S | re.I)
_DATA_URL = re.compile(r'^data:[^,]*;base64,', re.I)
_TAILNET = ipaddress.ip_network('100.64.0.0/10')  # shared address space: her tailnet


# ── her setting ─────────────────────────────────────────────────────────────────────────────────────────────────────
def prefs_of(user: Any) -> dict:
    """her `petalPictures` setting over the defaults · anything unreadable keeps its default"""
    try:
        ui = (user.settings.ui if getattr(user, 'settings', None) else None) or {}
    except Exception:
        ui = {}
    raw = ui.get(SETTING) if isinstance(ui, dict) else None
    out = dict(DEFAULTS)
    if isinstance(raw, dict):
        if isinstance(raw.get('expire'), bool):
            out['expire'] = raw['expire']
        n = raw.get('after')
        if isinstance(n, (int, float)) and not isinstance(n, bool) and math.isfinite(n):
            out['after'] = int(min(max(round(n), AFTER_RANGE[0]), AFTER_RANGE[1]))
    return out


# ── her pictures, on a stored message ───────────────────────────────────────────────────────────────────────────────
def _is_image(f: Any) -> bool:
    if not isinstance(f, dict) or not f.get('url'):
        return False
    from open_webui.utils.misc import is_raster_image_content_type

    return f.get('type') == 'image' or is_raster_image_content_type(f.get('content_type'))


def image_files(message: Any) -> list:
    """a stored message's pictures, in the order the middleware sends them"""
    if not isinstance(message, dict) or message.get('role') != 'user':
        return []
    return [f for f in (message.get('files') or []) if _is_image(f)]


def sha12(url: Any) -> str:
    return hashlib.sha256(str(url or '').encode('utf-8', 'surrogatepass')).hexdigest()[:12]


def notes_of(message: Any) -> dict:
    """{picture's sha12: her note} from the message's stamp"""
    st = message.get(STAMP) if isinstance(message, dict) else None
    out = {}
    for n in (st or {}).get('notes') or [] if isinstance(st, dict) else []:
        if isinstance(n, dict) and isinstance(n.get('pic'), str) and isinstance(n.get('note'), str) and n['note'].strip():
            out[n['pic']] = n['note']
    return out


# ── the pin ─────────────────────────────────────────────────────────────────────────────────────────────────────────
def _pins_path() -> Path:
    return petal_md.home() / 'pictures' / 'chats.json'


def _read_pins() -> dict:
    try:
        doc = json.loads(_pins_path().read_text(encoding='utf-8'))
        chats = doc.get('chats') if isinstance(doc, dict) else None
        return chats if isinstance(chats, dict) else {}
    except Exception:
        return {}


def pinned(chat_id: str) -> bool:
    entry = _read_pins().get(str(chat_id or ''))
    return isinstance(entry, dict) and entry.get('keep') is True


def set_pin(chat_id: str, keep: bool) -> None:
    """keep every picture of this chat (True) or let them fade by her setting (False) · 600 in a 700 folder"""
    chats = _read_pins()
    if keep:
        chats[str(chat_id)] = {'keep': True, 'at': int(time.time())}
    else:
        chats.pop(str(chat_id), None)
    p = _pins_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    for d in (p.parent.parent, p.parent):
        try:
            os.chmod(d, 0o700)
        except OSError:
            pass
    fd, tmp = tempfile.mkstemp(prefix='.chats.', suffix='.tmp', dir=p.parent)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as f:
            json.dump({'v': 1, 'chats': chats}, f)
        os.chmod(tmp, 0o600)
        os.replace(tmp, p)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


# ── what she receives ───────────────────────────────────────────────────────────────────────────────────────────────
def _picture_url(part: Any) -> Optional[str]:
    if isinstance(part, dict) and part.get('type') == 'image_url':
        v = part.get('image_url')
        return v.get('url') if isinstance(v, dict) else v if isinstance(v, str) else None
    return None


def in_place(note: str, n: int) -> str:
    """the line that stands where a faded picture was ('' when her copy silenced it)"""
    from open_webui.utils.petal_lounge import render, today_name

    words, _by = WORDS.words()['in place']
    text, _ = render(words, {'user': today_name(), 'note': note, 'n': str(n)}, SLOTS)
    return text


def fade(messages: list, notes_by_id: dict, after: int) -> dict:
    """in place: every picture followed by at least `after` replies, and holding her note, becomes the note's line ·
    {faded, kept, waiting, parts: [(message index, n, line)]} (the latest message of hers never fades)"""
    out = {'faded': 0, 'kept': 0, 'waiting': 0, 'parts': []}
    if not isinstance(messages, list):
        return out
    users = [i for i, m in enumerate(messages) if isinstance(m, dict) and m.get('role') == 'user']
    last = users[-1] if users else None
    for i in users:
        m = messages[i]
        content = m.get('content')
        if not isinstance(content, list) or not any(_picture_url(p) for p in content):
            continue
        replies = sum(1 for x in messages[i + 1:] if isinstance(x, dict) and x.get('role') == 'assistant')
        notes = notes_by_id.get(m.get('id')) or {}
        new, n = [], 0
        for part in content:
            url = _picture_url(part)
            if url is None:
                new.append(part)
                continue
            n += 1
            note = notes.get(sha12(url))
            if i == last or replies < after:
                out['kept'] += 1
                new.append(part)
            elif not note:
                out['waiting'] += 1
                new.append(part)
            else:
                line = in_place(note, n)
                if not line:  # her copy silenced the line: the picture keeps its place
                    out['kept'] += 1
                    new.append(part)
                    continue
                out['faded'] += 1
                out['parts'].append((i, n, line))
                new.append({'type': 'text', 'text': line})
        if new != content:
            messages[i] = {**m, 'content': new}
    return out


async def receive(messages: list, metadata: Optional[dict], user: Any) -> None:
    """middleware, once her pictures are in the request: older pictures fade into her notes, when she chose so and
    this chat isn't pinned · in place, never raises (a picture that can't fade stays)"""
    try:
        prefs = prefs_of(user)
        chat_id = (metadata or {}).get('chat_id')
        if not prefs['expire'] or not is_saved_chat_id(chat_id) or not isinstance(messages, list):
            return
        if not any(isinstance(m, dict) and isinstance(m.get('content'), list) and any(_picture_url(p) for p in m['content'])
                   for m in messages):
            return
        if await asyncio.to_thread(pinned, chat_id):
            metadata['petal_pictures'] = {'pinned': True}
            return
        from open_webui.models.chats import Chats

        mm = await Chats.get_messages_map_by_chat_id(chat_id) or {}
        notes_by_id = {mid: notes_of(m) for mid, m in mm.items() if isinstance(m, dict) and m.get(STAMP)}
        got = fade(messages, notes_by_id, prefs['after'])
        if got['faded']:
            from open_webui.utils import petal_eyes

            for at, n, line in got['parts']:
                petal_eyes.part(metadata, PART, line, message=at, picture=n)  # where it stood: told apart in her eyes
            _STATS['faded'] += got['faded']
        _STATS['turns'] += 1
        metadata['petal_pictures'] = {k: v for k, v in got.items() if k != 'parts'}
        if got['faded'] or got['waiting']:
            log.info('🖼️ petal pictures: %d faded into her notes · %d kept · %d waiting for a note',
                     got['faded'], got['kept'], got['waiting'])
    except Exception as e:
        log.warning('🖼️ petal pictures: every picture kept its place (%s)', type(e).__name__)


# ── each picture's name (A58b) ──────────────────────────────────────────────────────────────────────────────────────
def ids_mode() -> str:
    v = str(os.environ.get(IDS_ENV) or 'local').strip().lower()
    return v if v in IDS_MODES else 'local'


def is_local(url: Any) -> bool:
    """a model on this machine or her own network: loopback · private · link-local · tailnet (100.64/10) · localhost"""
    try:
        host = urlsplit(url).hostname if isinstance(url, str) else None
    except ValueError:
        return False
    if not host:
        return False
    host = host.lower().rstrip('.')
    if host == 'localhost' or host.endswith('.localhost'):
        return True
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        return False
    if ip.version == 6 and ip.ipv4_mapped is not None:
        ip = ip.ipv4_mapped
    return bool(ip.is_loopback or ip.is_private or ip.is_link_local or (ip.version == 4 and ip in _TAILNET))


def picture_id(url: Any) -> Optional[str]:
    """the sha256 (hex) of a data url's picture bytes · None for a link or anything that isn't base64 data"""
    if not isinstance(url, str):
        return None
    m = _DATA_URL.match(url)
    if not m:
        return None
    try:
        raw = base64.b64decode(url[m.end():])
    except (binascii.Error, ValueError):
        return None
    return hashlib.sha256(raw).hexdigest() if raw else None


def stamp_ids(payload: Any, url: Any) -> Any:
    """at the send (routers/openai.py, before a pick serves its frame and her eyes keep the bytes): every picture part
    holding base64 data carries `uuid`, the sha256 of its bytes, so vLLM's tower reads a picture once and finds it
    again by that id on every later request (her replies, her notes, the fusion read) · only `uuid` is added, only on
    picture parts: words, order and everything else stay as they were · copies what it changes · never raises"""
    try:
        mode = ids_mode()
        if mode == 'off' or not isinstance(payload, dict) or (mode == 'local' and not is_local(url)):
            return payload
        msgs = payload.get('messages')
        if not isinstance(msgs, list):
            return payload
        known: dict = {}
        out, named = [], 0
        for m in msgs:
            content = m.get('content') if isinstance(m, dict) else None
            if not isinstance(content, list) or not any(_picture_url(p) is not None for p in content):
                out.append(m)
                continue
            parts = []
            for p in content:
                u = _picture_url(p)
                if u is None:
                    parts.append(p)
                    continue
                if u not in known:
                    known[u] = picture_id(u)
                if known[u] is None:  # a link: vLLM fetches it and names it by its bytes there
                    parts.append(p)
                    continue
                parts.append({**p, 'uuid': known[u]})
                named += 1
            out.append({**m, 'content': parts})
        if not named:
            return payload
        _STATS['named'] += named
        return {**payload, 'messages': out}
    except Exception as e:
        log.warning('🖼️ petal pictures: sent without their names this time (%s)', type(e).__name__)
        return payload


# ── her notes ───────────────────────────────────────────────────────────────────────────────────────────────────────
def after_reply(ctx) -> None:
    """middleware, once a reply is finished: does the message it answered hold pictures without her notes? then she
    writes them now, in the background (never holds the reply) · never for a temporary chat · never raises"""
    try:
        metadata = ctx.get('metadata') or {}
        chat_id, reply_id = metadata.get('chat_id'), metadata.get('message_id')
        user, request = ctx.get('user'), ctx.get('request')
        if user is None or request is None or not is_saved_chat_id(chat_id) or not reply_id:
            return
        if metadata.get('task') or metadata.get('petal_ask'):
            return
        answer = (ctx.get('assistant_message') or {}).get('content')
        if not isinstance(answer, str) or not answer.strip():
            return
        wanted = (ctx.get('form_data') or {}).get('model')
        task = asyncio.create_task(_write(request.app, user, chat_id, reply_id, wanted if isinstance(wanted, str) else None, answer))
        _TASKS.add(task)
        task.add_done_callback(_TASKS.discard)
    except Exception as e:
        log.warning('🖼️ petal pictures: no notes this time (%s)', type(e).__name__)


def parse(raw: Any, n: int) -> tuple[list, bool]:
    """her answer → (one note per picture, shared) · numbered lines map to their pictures; a single picture takes the
    whole answer; otherwise the whole answer is shared by every picture of that message"""
    text = _THINK.sub('', raw if isinstance(raw, str) else '').strip()
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    if not lines or n <= 0:
        return [], False
    numbered = {}
    for l in lines:
        m = _NUMBERED.match(l)
        if m and m.group(2).strip():
            numbered.setdefault(int(m.group(1)), m.group(2).strip())
    if n > 1 and all(k in numbered for k in range(1, n + 1)):
        return [_cut(numbered[k]) for k in range(1, n + 1)], False
    if n == 1:
        one = numbered.get(1) if len(numbered) == 1 and len(lines) == 1 else ' '.join(
            (_NUMBERED.match(l).group(2) if _NUMBERED.match(l) else l) for l in lines)
        return [_cut(one)], False
    whole = _cut(' '.join(lines), NOTE_CHARS * 2)
    return [whole] * n, True


def _cut(text: str, limit: int = NOTE_CHARS) -> str:
    text = re.sub(r'\s+', ' ', text or '').strip()
    if len(text) <= limit:
        return text
    cut = text[:limit].rsplit(' ', 1)[0]
    return (cut or text[:limit]).rstrip(' ,;:·—-') + '…'


async def _eyes_payload(chat_id: str, reply_id: str) -> Optional[dict]:
    from open_webui.utils import petal_eyes

    t0 = time.monotonic()
    while True:
        rounds = await asyncio.to_thread(petal_eyes.get, chat_id, reply_id)
        if rounds and isinstance(rounds[0].get('payload'), dict):
            return rounds[0]['payload']
        if time.monotonic() - t0 > EYES_WAIT_S:
            return None
        await asyncio.sleep(0.5)


async def _fresh(user, message: dict) -> list:
    """when her eyes kept nothing: her message with its pictures, as the middleware sends them (data urls)"""
    from open_webui.utils.files import get_image_base64_from_url

    parts = [{'type': 'text', 'text': message.get('content') or ''}]
    for f in image_files(message):
        url = f['url']
        try:
            data = await get_image_base64_from_url(url, user=user)
        except Exception:
            data = None
        parts.append({'type': 'image_url', 'image_url': {'url': data or url}})
    return [{'role': 'user', 'content': parts}]


async def _write(app, user, chat_id: str, reply_id: str, wanted: Optional[str], answer: str) -> dict:
    import aiohttp

    from open_webui.models.chats import Chats
    from open_webui.utils import petal_thanks as T
    from open_webui.utils.chat import generate_chat_completion
    from open_webui.utils.petal_lounge import render, today_name

    reply = await Chats.get_message_by_id_and_message_id(chat_id, reply_id)
    mid = (reply or {}).get('parentId')
    if not mid or mid in _INFLIGHT:
        return {'state': 'busy' if mid else 'none'}
    _INFLIGHT.add(mid)
    try:
        message = await Chats.get_message_by_id_and_message_id(chat_id, mid)
        files = image_files(message)
        if not files:
            return {'state': 'none'}
        if notes_of(message):
            return {'state': 'kept', 'why': 'her notes are already there'}  # written once, never again
        words, by = WORDS.words()['ask']
        ask, _debug = render(words, {'user': today_name(), 'pictures': str(len(files))}, SLOTS)
        if not ask.strip():
            return {'state': 'silent', 'why': 'her ask is empty'}
        async with aiohttp.ClientSession() as session:
            if await T._live_stop(session):
                return {'state': 'resting'}  # contract 8: the next reply tries again
        payload = await _eyes_payload(chat_id, reply_id)
        how = 'eyes' if payload else 'fresh'
        msgs = list(payload.get('messages') or []) if payload else await _fresh(user, message)
        msgs += [{'role': 'assistant', 'content': answer}, {'role': 'user', 'content': ask}]
        request = T._worker_request(app)
        request.state.petal_caller = CALLER  # utils/headers.py: User-Agent petal-open-webui/seen
        models = await T._models(request, user)
        model_id = (reply or {}).get('model') if (reply or {}).get('model') in models else await T._pick(request, models, wanted, user)
        if not model_id:
            return await _failed(mid, 'no model to ask')
        form = {
            'model': model_id,
            'messages': msgs,
            'stream': False,
            'max_tokens': min(640, 96 + 128 * len(files)),
            'chat_template_kwargs': {'enable_thinking': False},  # ch11: thinking is off, everywhere
            'metadata': {'task': TASK, 'task_body': {}, 'chat_id': None},  # never saved into any chat, no eyes record
        }
        if payload and isinstance(payload.get('vllm_xargs'), dict):
            form['vllm_xargs'] = payload['vllm_xargs']  # the pull she answered with: the same Petal looks back
        t0 = time.monotonic()
        try:
            res = await generate_chat_completion(request, form_data=form, user=user, bypass_system_prompt=True)
        except Exception as e:
            return await _failed(mid, type(e).__name__)
        code, body = T._unwrap(res)
        if code >= 400:
            return await _failed(mid, f'the model answered {code}')
        try:
            raw = (body['choices'][0].get('message') or {}).get('content')
        except (KeyError, IndexError, TypeError, AttributeError):
            raw = None
        notes, shared = parse(raw, len(files))
        if not notes:
            return await _failed(mid, 'no note in her answer')
        fresh = await Chats.get_message_by_id_and_message_id(chat_id, mid)
        if notes_of(fresh):
            return {'state': 'kept', 'why': 'her notes came first from a sibling'}
        stamp = {
            'notes': [{'n': i + 1, 'pic': sha12(f['url']), 'note': notes[i]} for i, f in enumerate(files)],
            'at': int(time.time()),
            'by': reply_id,
            'model': model_id,
            'ms': int((time.monotonic() - t0) * 1000),
            'how': how,
            'shared': shared,
            'words': by,
        }
        await Chats.upsert_message_to_chat_by_id_and_message_id(chat_id, mid, {STAMP: stamp}, touch=False)
        _STATS['written'] += 1
        _STATS['last'] = {'at': stamp['at'], 'pictures': len(files), 'how': how, 'ms': stamp['ms'], 'shared': shared}
        log.info('🖼️ petal pictures: her notes kept (%d pictures · %s · %d ms)', len(files), how, stamp['ms'])
        return {'state': 'written', 'pictures': len(files), 'how': how}
    except Exception as e:
        return await _failed(mid, type(e).__name__)
    finally:
        _INFLIGHT.discard(mid)


async def _failed(mid: str, why: str) -> dict:
    _STATS['failed'] += 1
    _STATS['last'] = {'at': int(time.time()), 'failed': why}
    log.info('🖼️ petal pictures: no notes this time (%s)', why)
    return {'state': 'failed', 'why': why}


# ── her heart's row ─────────────────────────────────────────────────────────────────────────────────────────────────
async def chat_state(chat: Any, user: Any) -> dict:
    """numbers for the 💗 row: {keep, expire, after, pictures, noted, fading, waiting} along the chat's current branch
    (fading: pictures she receives as notes on the next turn)"""
    from open_webui.models.chats import Chats
    from open_webui.utils.misc import get_message_list

    prefs = prefs_of(user)
    keep = await asyncio.to_thread(pinned, chat.id)
    mm = await Chats.get_messages_map_by_chat_id(chat.id) or {}
    path = get_message_list(mm, chat.current_message_id) if getattr(chat, 'current_message_id', None) else []
    pictures = noted = fading = waiting = 0
    for i, m in enumerate(path or []):
        files = image_files(m)
        if not files:
            continue
        notes = notes_of(m)
        replies = sum(1 for x in path[i + 1:] if isinstance(x, dict) and x.get('role') == 'assistant')
        for f in files:
            pictures += 1
            has = sha12(f['url']) in notes
            noted += 1 if has else 0
            if replies >= prefs['after'] and prefs['expire'] and not keep:
                if has:
                    fading += 1
                else:
                    waiting += 1
    return {'keep': keep, 'expire': prefs['expire'], 'after': prefs['after'],
            'pictures': pictures, 'noted': noted, 'fading': fading, 'waiting': waiting}


def status() -> dict:
    """numbers only: notes written and failed since boot, pictures faded and named, the ids' mode, her words' state"""
    return {**{k: v for k, v in _STATS.items()}, 'writing': len(_INFLIGHT), 'ids': ids_mode(), 'words': WORDS.state()}

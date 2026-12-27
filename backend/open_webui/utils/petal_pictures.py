"""
petal_pictures 🖼️ — pictures in long chats (A58) and her hands (A59): what Petal holds, seen and chosen by her

- **each picture carries its name (A58b).** at the send, every picture part (base64 data) gets `uuid`: the sha256 of
  its bytes. vLLM (≥ 0.10.2) keeps what its vision tower made of a picture between requests, keyed by that id, so a
  picture goes through the tower once, not once per reply (her prompt, its order and its words are untouched: the id
  is the only key added, and only on picture parts) · `PETAL_PICTURE_IDS`: `local` (default: a model on this
  machine or her own network: loopback, private, link-local, tailnet) · `all` · `off` (sent exactly as before)
- **her note of what she saw.** once Petal has answered a message that holds pictures, she keeps a short note of each
  one while it is still in her sight: the very request she answered (her eyes keep it byte for byte, so vLLM finds
  it all again: the same start, the same picture ids), her reply, then the ask (md, her copy wins:
  `Petal-App-Data/petal-open-webui/seen.md`, section `ask`). her model, thinking off, `User-Agent: petal-open-webui/seen` + `X-Petal-Kind: task`.
  **a note is never shared (A-PICS-b):** her answer maps to her pictures only when it is one numbered line per
  picture; any other answer about several pictures is set down, and she looks again one picture at a time, each
  picture alone in its own ask (the same request with only that picture left in her sight, md section `alone`). a
  picture with no true note of its own has none. the notes are kept on that message as `petal_seen` {v: 2, notes:
  [{n, pic, note}], missing: [n], alone, asks, at, by, model, ms, how, shared: false, words} (a top-level key of the
  message, like the other stamps: never replayed as itself, never in meta, never moves the chat in her sidebar, never
  dropped by a page's save). written once, never again · an older stamp marked `shared: true` (one answer given to
  every picture of the message, before A-PICS-b) is kept on the message, never deleted, and never used as anyone's
  note: the page shows it as "shared, not used"
- **pictures fade after her reply (A59, the default for casual chats).** a picture rides until Petal has replied to
  the message that carried it; from the next turn on, it fades into what she chose (her setting `becomes`, shown
  where she sets fading): her own note in its place (the md's `in place` line around it, the default, as before), or
  nothing at all · with her note, a picture without its note yet keeps its place. her setting (Settings → 🌸 Petal →
  🖼️, `petalPictures {v: 2, expire, after, becomes}`): fading on, after 1 reply (more turns if she wants), a faded
  picture becomes her note · an A58-era save that never turned fading on reads as today's defaults
- **her hands (A59 · A-PICS-b).** on her message, an eye per picture: forget now (nothing reaches Petal: no note, no
  line in its place) or bring back (whole again, whatever fading says) · the eye on any message sets it aside (absent
  from what Petal receives; never the message she's answering) and brings it back · no confirm, the same tap undoes
  it, nothing is ever deleted: the chat she keeps never changes, only what Petal receives · every change is a dated
  event on the chat, `chat.petal_hands` [{at, msg, pic?, did: forget | bring_back | faded | pin | unpin,
  by: lily | auto}] (append-only, written by the server alone: a page's save never writes or drops it) · every
  picture wears a small mark of what Petal receives right now (whole · her note · nothing), and a tap on it shows the
  note itself (chat_state: the very rules the send runs)
- **what she held, reply by reply.** every reply is stamped at generation, `message.petal_held` {v: 2, at, pictures:
  [{msg, sha12, as: whole | note | none, why[, line]}], aside: [ids], pinned, becomes}, written once and never
  rewritten (a later fade, forget or bring-back changes what future replies receive, never what an older reply was
  made from) · the rules live in utils/petal_held_core.py, the pure core petal-ledger loads by path (parity, the
  input as she received it) · a pick's `frame_sha` carries it
- **the pin** (per chat, the 💗 heart's 🖼️ row): every picture of that chat stays whole (art sessions) · kept in
  `Petal-App-Data/petal-open-webui/pictures/chats.json` (600, chat ids and a time only) · an art chat can start
  pinned (her setting `pin_art`, off by default: a chat whose first reply runs on one of her `art_cards` or in one
  of her `art_modes`)
- **temporary chats** never write a note, never fade, hold nothing (contract 0: nothing is kept for them)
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

from open_webui.utils import petal_held_core as H
from open_webui.utils import petal_md
from open_webui.utils.chat_id import is_saved_chat_id

log = logging.getLogger(__name__)

CALLER = 'petal-open-webui/seen'  # utils/headers.py: her worker's name at the wellspring
TASK = 'petal_seen'  # utils/petal_kind.py: X-Petal-Kind task
STAMP = 'petal_seen'  # the key kept on her message
SHIPPED = Path(__file__).with_name('petal_seen.md')
WORDS = petal_md.Words(SHIPPED, 'seen.md', ('ask', 'in place', 'alone'))
SLOTS = ('user', 'pictures', 'note', 'n')
SEEN_V = 2  # her notes' stamp (A-PICS-b): notes of their own only, never one answer shared by every picture
NOTE_CHARS = 320  # a longer note is cut at a word
EYES_WAIT_S = 8.0  # her eyes write the request a moment after it leaves
PART = '🖼️ seen'  # her eyes: a note standing where a picture was
SETTING = 'petalPictures'  # her user setting (Settings → 🌸 Petal → 🖼️ pictures in long chats)
SETTING_V = 2  # A59's own saves carry it: an older save that never turned fading on reads as today's defaults
DEFAULTS = {'expire': True, 'after': 1, 'becomes': 'note', 'pin_art': False, 'art_cards': [], 'art_modes': []}
AFTER_RANGE = (1, 50)  # her replies a picture stays for
HANDS = 'petal_hands'  # the chat's events (A59)
HELD = 'petal_held'  # each reply's stamp (A59)
IDS_ENV = 'PETAL_PICTURE_IDS'  # local (default) · all · off
IDS_MODES = ('local', 'all', 'off')

_INFLIGHT: set = set()
_TASKS: set = set()
_STATS: dict = {'written': 0, 'failed': 0, 'faded': 0, 'turns': 0, 'named': 0, 'last': None,
                'held': 0, 'whole': 0, 'note': 0, 'none': 0, 'aside': 0, 'hands': 0, 'alone': 0, 'missing': 0}
_NUMBERED = re.compile(r'^\s*(?:\*\*)?\(?(\d{1,2})[.):\]](?:\*\*)?\s*(.*)$')
_THINK = re.compile(r'<think>.*?</think>', re.S | re.I)
_DATA_URL = re.compile(r'^data:[^,]*;base64,', re.I)
_TAILNET = ipaddress.ip_network('100.64.0.0/10')  # shared address space: her tailnet


# ── her setting ─────────────────────────────────────────────────────────────────────────────────────────────────────
def prefs_of(user: Any) -> dict:
    """her `petalPictures` setting over the defaults · anything unreadable keeps its default · a save without `v: 2`
    (A58's) keeps its fading only when she had turned it on (then its count of replies too): A58 shipped it off, so an
    off there was never her own word · `becomes` (A-PICS-b): what a faded picture becomes, her note unless she says
    nothing"""
    try:
        ui = (user.settings.ui if getattr(user, 'settings', None) else None) or {}
    except Exception:
        ui = {}
    raw = ui.get(SETTING) if isinstance(ui, dict) else None
    out = {k: (list(v) if isinstance(v, list) else v) for k, v in DEFAULTS.items()}
    if not isinstance(raw, dict):
        return out
    hers = raw.get('v') == SETTING_V or raw.get('expire') is True
    if hers and isinstance(raw.get('expire'), bool):
        out['expire'] = raw['expire']
    n = raw.get('after')
    if hers and isinstance(n, (int, float)) and not isinstance(n, bool) and math.isfinite(n):
        out['after'] = int(min(max(round(n), AFTER_RANGE[0]), AFTER_RANGE[1]))
    if raw.get('becomes') in H.BECOMES:  # A-PICS-b · what a faded picture becomes: her note (the default) · nothing
        out['becomes'] = raw['becomes']
    if isinstance(raw.get('pin_art'), bool):
        out['pin_art'] = raw['pin_art']
    for key, cap in (('art_cards', 50), ('art_modes', 20)):
        got = raw.get(key)
        if isinstance(got, list):
            out[key] = [str(x).strip()[:200] for x in got if isinstance(x, str) and x.strip()][:cap]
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
    """{picture's sha12: her own note} from the message's stamp · a note shared by every picture of the message (an
    older stamp, `shared: true`) is no one's note: kept on the message, never returned (petal_held_core.notes_of)"""
    return H.notes_of(message.get(STAMP) if isinstance(message, dict) else None)


def seen_of(message: Any, pic: str) -> str:
    """where a picture's note stands: hers (a note of its own) · shared (only an older answer given to every picture:
    not used) · missing (she looked and kept no note of it) · pending (no notes written for this message yet)"""
    st = message.get(STAMP) if isinstance(message, dict) else None
    if not isinstance(st, dict):
        return 'pending'
    if st.get('shared') is True:
        return 'shared'
    return 'hers' if pic in H.notes_of(st) else 'missing'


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


# ── her hands, on the chat (A59) ─────────────────────────────────────────────────────────────────────────────────────
_HAND_LOCKS: dict = {}


def _hand_lock(chat_id: str) -> asyncio.Lock:
    lock = _HAND_LOCKS.get(chat_id)
    if lock is None:
        if len(_HAND_LOCKS) > 512:
            _HAND_LOCKS.clear()
        lock = _HAND_LOCKS[chat_id] = asyncio.Lock()
    return lock


async def hands_events(chat_id: str) -> list:
    """the chat's events, oldest first ([] when none or unreadable)"""
    from open_webui.models.chats import Chats

    try:
        chat = await Chats.get_chat_by_id(chat_id)
        events = ((chat.chat if chat else None) or {}).get(HANDS)
        return [e for e in events if isinstance(e, dict)] if isinstance(events, list) else []
    except Exception:
        return []


async def add_events(chat_id: str, events: list) -> Optional[list]:
    """append events to the chat (never rewrites one) → every event now, or None when the chat can't be written"""
    if not events:
        return None
    from open_webui.models.chats import Chats

    async with _hand_lock(chat_id):
        got = await Chats.append_petal_hands(chat_id, events)
    if got is not None:
        _STATS['hands'] += len(events)
    return got


def _starts_art(messages: list, metadata: dict, prefs: dict) -> bool:
    """her first reply in this chat runs on one of her art cards or in one of her art modes"""
    if sum(1 for m in messages if isinstance(m, dict) and m.get('role') == 'user') != 1:
        return False
    cards = {c.lower() for c in prefs.get('art_cards') or []}
    modes = {m.lower() for m in prefs.get('art_modes') or []}
    model = str((metadata or {}).get('model', {}).get('id') if isinstance((metadata or {}).get('model'), dict) else '')
    mode = (metadata or {}).get('petal_mode')
    names = {str(mode.get(k)).lower() for k in ('id', 'name') if mode.get(k)} if isinstance(mode, dict) else (
        {str(mode).lower()} if isinstance(mode, str) and mode else set())
    return bool((model and model.lower() in cards) or (names & modes))


# ── what she receives ───────────────────────────────────────────────────────────────────────────────────────────────
def picture_form(*, hand: Optional[str], newest: bool, replies_after: int, note: Optional[str], n: int, prefs: dict,
                 pinned: bool) -> tuple[str, str, str]:
    """one picture's form for the next reply, the way the send makes it → (form, why, line) · petal_held_core.form_of
    (her hand, the pin, the newest message, her fading and what a faded picture becomes), then her in-place words: an
    empty line in her copy keeps a fading picture whole (why `silent`), never a gap she didn't choose · the page's
    marks read this very function (chat_state), so what she sees is what Petal receives"""
    form, why = H.form_of(hand=hand, newest=newest, replies_after=replies_after, has_note=bool(note),
                          expire=bool(prefs.get('expire')), after=int(prefs.get('after') or 1), pinned=pinned,
                          becomes=prefs.get('becomes') or 'note')
    line = in_place(note, n) if form == 'note' else ''
    if form == 'note' and not line:
        form, why = 'whole', 'silent'
    return form, why, line


def apply(messages: list, hands: dict, notes_by_id: dict, prefs: dict, pinned: bool, answering: Optional[str]) -> dict:
    """in place, on the request's messages (each carrying its stored id): messages set aside leave (never the one she's
    answering now, never one without an id), each picture takes its form (picture_form) · a picture held as `none`
    leaves nothing at all (no note, no line, no placeholder) · → {pictures: [{msg, sha12, as, why, n[, line]}], aside:
    [ids left out], parts: [(index in the new list, n, line)], counts}"""
    out = {'pictures': [], 'aside': [], 'parts': [], 'counts': {'whole': 0, 'note': 0, 'none': 0, 'waiting': 0}}
    if not isinstance(messages, list):
        return out
    users = [m for m in messages if isinstance(m, dict) and m.get('role') == 'user']
    newest = answering or (users[-1].get('id') if users else None)
    after = [0] * len(messages)  # Petal's replies after each message, along the branch as it was built
    running = 0
    for i in range(len(messages) - 1, -1, -1):
        after[i] = running
        if isinstance(messages[i], dict) and messages[i].get('role') == 'assistant':
            running += 1
    aside_ids = hands.get('aside') or set()
    hand_of = hands.get('pictures') or {}
    result = []
    for i, m in enumerate(messages):
        if not isinstance(m, dict):
            result.append(m)
            continue
        mid = m.get('id')
        if mid and mid in aside_ids and mid != newest and m.get('role') in ('user', 'assistant'):
            out['aside'].append(mid)
            continue
        content = m.get('content')
        if m.get('role') != 'user' or not isinstance(content, list) or not any(_picture_url(x) for x in content):
            result.append(m)
            continue
        mid = str(mid or '')
        notes = notes_by_id.get(mid) or {}
        new, n, lines = [], 0, []
        for part in content:
            url = _picture_url(part)
            if url is None:
                new.append(part)
                continue
            n += 1
            pic = sha12(url)
            note = notes.get(pic)
            form, why, line = picture_form(hand=hand_of.get((mid, pic)), newest=bool(newest) and mid == newest,
                                           replies_after=after[i], note=note, n=n, prefs=prefs, pinned=pinned)
            entry = {'msg': mid, 'sha12': pic, 'as': form, 'why': why, 'n': n}
            if form == 'whole':
                new.append(part)
                out['counts']['waiting' if why == 'waiting' else 'whole'] += 1
            elif form == 'note':
                entry['line'] = H.sha12(line)
                new.append({'type': 'text', 'text': line})
                lines.append((n, line))
                out['counts']['note'] += 1
            else:
                out['counts']['none'] += 1
            out['pictures'].append(entry)
        for k, line in lines:
            out['parts'].append((len(result), k, line))
        result.append({**m, 'content': new} if new != content else m)
    messages[:] = result
    return out


async def receive(messages: list, metadata: Optional[dict], user: Any) -> None:
    """middleware, once her pictures are in the request (saved chats): her hands and her fading shape what Petal
    receives, then the reply is stamped with what she held · in place, never raises (anything that can't be read
    leaves her request as it was built, and says so in the log)"""
    try:
        chat_id = (metadata or {}).get('chat_id')
        if not is_saved_chat_id(chat_id) or not isinstance(messages, list):
            return
        prefs = prefs_of(user)
        now = time.time()
        events = await hands_events(chat_id)
        hands = H.hands_of(events)
        pin = await asyncio.to_thread(pinned, chat_id)
        if not pin and prefs['pin_art'] and hands['pinned'] is None and _starts_art(messages, metadata, prefs):
            await asyncio.to_thread(set_pin, chat_id, True)  # 🎨 an art chat starts pinned (her setting)
            await add_events(chat_id, [H.event('', 'pin', by='auto', at=now)])
            pin = True
        has_pictures = any(isinstance(m, dict) and isinstance(m.get('content'), list)
                           and any(_picture_url(x) for x in m['content']) for m in messages)
        notes_by_id = {}
        if has_pictures:
            from open_webui.models.chats import Chats

            mm = await Chats.get_messages_map_by_chat_id(chat_id) or {}
            notes_by_id = {mid: notes_of(m) for mid, m in mm.items() if isinstance(m, dict) and m.get(STAMP)}
        got = apply(messages, hands, notes_by_id, prefs, pin, (metadata or {}).get('user_message_id'))
        fresh = [e for e in got['pictures'] if e['why'] == 'faded' and (e['msg'], e['sha12']) not in hands['faded']]
        if fresh:  # the first reply that receives a picture as her note: a dated event, once
            await add_events(chat_id, [H.event(e['msg'], 'faded', by='auto', pic=e['sha12'], at=now) for e in fresh])
        if got['parts']:
            from open_webui.utils import petal_eyes

            for at, n, line in got['parts']:
                petal_eyes.part(metadata, PART, line, message=at, picture=n)  # where it stood: told apart in her eyes
        c = got['counts']
        _STATS['turns'] += 1
        _STATS['faded'] += c['note']
        metadata['petal_pictures'] = {'faded': c['note'], 'kept': c['whole'], 'waiting': c['waiting'], 'absent': c['none'],
                                      'aside': len(got['aside']), 'pinned': pin, 'becomes': prefs['becomes']}
        if metadata.get('assistant_message_id') and await _held_already(chat_id, metadata['assistant_message_id']):
            return  # a continued reply keeps the stamp it was first made with
        held = H.stamp(got['pictures'], got['aside'], pin, now, becomes=prefs['becomes'])
        metadata[HELD] = held
        _STATS['held'] += 1
        for k, v in H.counts(held).items():
            _STATS[k] += v
        if c['note'] or c['none'] or got['aside'] or c['waiting']:
            log.info('🖐️ petal hands: %d whole · %d as her note · %d absent · %d waiting for a note · %d set aside',
                     c['whole'], c['note'], c['none'], c['waiting'], len(got['aside']))
    except Exception as e:
        log.warning('🖐️ petal hands: her request went as it was built (%s)', type(e).__name__)


async def _held_already(chat_id: str, message_id: str) -> bool:
    from open_webui.models.chats import Chats

    try:
        m = await Chats.get_message_by_id_and_message_id(chat_id, message_id)
        return isinstance((m or {}).get(HELD), dict)
    except Exception:
        return False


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


def parse(raw: Any, n: int) -> list:
    """her answer → one note per picture, or none at all · a single picture takes the whole answer (numbering let go)
    · several pictures map only when the answer is one numbered line per picture (1 … n, each number once, no other
    number; a line before them is let go) · any other answer gives no note: a note is never shared between pictures
    (A-PICS-b: _write then asks one picture at a time)"""
    text = _THINK.sub('', raw if isinstance(raw, str) else '').strip()
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    if not lines or n <= 0:
        return []
    if n == 1:
        one = _cut(' '.join((_NUMBERED.match(l).group(2) if _NUMBERED.match(l) else l) for l in lines))
        return [one] if one else []
    numbered: dict = {}
    for l in lines:
        m = _NUMBERED.match(l)
        if m and m.group(2).strip():
            k = int(m.group(1))
            if k in numbered:
                return []  # a number said twice: not one line per picture
            numbered[k] = m.group(2).strip()
    if set(numbered) != set(range(1, n + 1)):
        return []
    return [_cut(numbered[k]) for k in range(1, n + 1)]


def _her_message(messages: list) -> Optional[int]:
    """where her message stands in a request she answered: its last message of hers"""
    for i in range(len(messages) - 1, -1, -1):
        if isinstance(messages[i], dict) and messages[i].get('role') == 'user':
            return i
    return None


def _sent_pictures(messages: list) -> int:
    """how many pictures her message held as it was sent"""
    i = _her_message(messages)
    content = messages[i].get('content') if i is not None else None
    return sum(1 for x in content if _picture_url(x) is not None) if isinstance(content, list) else 0


def _alone(messages: list, k: int, total: int) -> Optional[list]:
    """the request she answered with one picture left in her sight: picture `k` of her message (holding `total` as it
    was sent), every other picture part let go, in every message (all the words stay) · None when her message isn't
    there as it was sent · a copy: the request she answered is never changed"""
    out = json.loads(json.dumps(messages))
    i = _her_message(out)
    if i is None or _sent_pictures(out) != total or not 1 <= k <= total:
        return None
    for j, m in enumerate(out):
        content = m.get('content') if isinstance(m, dict) else None
        if not isinstance(content, list):
            continue
        kept, seen = [], 0
        for part in content:
            if _picture_url(part) is None:
                kept.append(part)
                continue
            if j == i:
                seen += 1
                if seen == k:
                    kept.append(part)
        m['content'] = kept
    return out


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


class _Unanswered(Exception):
    """an ask her model didn't answer (a door closed, an error): no notes this time, a later reply tries again"""


async def _write(app, user, chat_id: str, reply_id: str, wanted: Optional[str], answer: str) -> dict:
    """her notes of the pictures she just answered · one ask for them all (numbered); when her answer isn't one numbered
    line per picture, each picture alone, its own ask (md `alone`) · a picture with no true note of its own has none
    (named in `missing`) · nothing kept when an ask fails (a later reply to that message tries again) · written once"""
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
        if isinstance((message or {}).get(STAMP), dict):
            # written once, never again · an older shared stamp too: kept on her message, never used, never replaced
            return {'state': 'kept', 'why': 'her notes are already there'}
        total = len(files)
        doc = WORDS.words()
        facts = {'user': today_name(), 'pictures': str(total)}
        ask, _debug = render(doc['ask'][0], facts, SLOTS)
        by = doc['ask'][1]
        if not ask.strip():
            return {'state': 'silent', 'why': 'her ask is empty'}
        async with aiohttp.ClientSession() as session:
            if await T._live_stop(session):
                return {'state': 'resting'}  # contract 8: the next reply tries again
        payload = await _eyes_payload(chat_id, reply_id)
        base = list(payload.get('messages') or []) if payload else []
        how = 'eyes'
        if not payload or _sent_pictures(base) != total:
            # her eyes kept nothing, or the request she answered didn't hold every picture (one she forgot before the
            # reply): her message as she keeps it, every picture in it
            base, how = await _fresh(user, message), 'fresh'
        request = T._worker_request(app)
        request.state.petal_caller = CALLER  # utils/headers.py: User-Agent petal-open-webui/seen
        models = await T._models(request, user)
        model_id = (reply or {}).get('model') if (reply or {}).get('model') in models else await T._pick(request, models, wanted, user)
        if not model_id:
            return await _failed(mid, 'no model to ask')

        async def asked(msgs: list, pictures: int) -> Any:
            form = {
                'model': model_id,
                'messages': msgs,
                'stream': False,
                'max_tokens': min(640, 96 + 128 * pictures),
                'chat_template_kwargs': {'enable_thinking': False},  # ch11: thinking is off, everywhere
                'metadata': {'task': TASK, 'task_body': {}, 'chat_id': None},  # never saved into any chat, no eyes record
            }
            if payload and isinstance(payload.get('vllm_xargs'), dict):
                form['vllm_xargs'] = payload['vllm_xargs']  # the pull she answered with: the same Petal looks back
            try:
                res = await generate_chat_completion(request, form_data=form, user=user, bypass_system_prompt=True)
            except Exception as e:
                raise _Unanswered(type(e).__name__)
            code, body = T._unwrap(res)
            if code >= 400:
                raise _Unanswered(f'the model answered {code}')
            try:
                return (body['choices'][0].get('message') or {}).get('content')
            except (KeyError, IndexError, TypeError, AttributeError):
                return None

        t0 = time.monotonic()
        tail = [{'role': 'assistant', 'content': answer}]
        try:
            notes: list = parse(await asked(base + tail + [{'role': 'user', 'content': ask}], total), total)
            asks, alone = 1, 0
            if not notes and total > 1:
                # her answer wasn't one numbered line per picture: never shared, each picture alone, its own ask
                notes = [None] * total
                for k in range(1, total + 1):
                    one, _ = render(doc['alone'][0], {**facts, 'n': str(k)}, SLOTS)
                    if not one.strip():
                        break  # her copy silenced it: no note of each alone
                    async with aiohttp.ClientSession() as session:
                        if await T._live_stop(session):
                            return {'state': 'resting'}  # nothing kept: the next reply to it tries again
                    msgs = _alone(base, k, total) or _alone(await _fresh(user, message), k, total)
                    if msgs is None:
                        continue
                    got = parse(await asked(msgs + tail + [{'role': 'user', 'content': one}], 1), 1)
                    notes[k - 1] = got[0] if got else None
                    asks += 1
                    alone += 1
        except _Unanswered as e:
            return await _failed(mid, str(e))
        if not any(notes):
            return await _failed(mid, 'no note in her answer')
        fresh = await Chats.get_message_by_id_and_message_id(chat_id, mid)
        if isinstance((fresh or {}).get(STAMP), dict):
            return {'state': 'kept', 'why': 'her notes came first from a sibling'}
        missing = [i + 1 for i in range(total) if i >= len(notes) or not notes[i]]
        stamp = {
            'v': SEEN_V,
            'notes': [{'n': i + 1, 'pic': sha12(f['url']), 'note': notes[i]} for i, f in enumerate(files)
                      if i < len(notes) and notes[i]],
            'missing': missing,
            'alone': bool(alone),
            'asks': asks,
            'at': int(time.time()),
            'by': reply_id,
            'model': model_id,
            'ms': int((time.monotonic() - t0) * 1000),
            'how': how,
            'shared': False,  # never again (A-PICS-b): a note is a picture's own, or there is none
            'words': by,
        }
        await Chats.upsert_message_to_chat_by_id_and_message_id(chat_id, mid, {STAMP: stamp}, touch=False)
        _STATS['written'] += 1
        _STATS['alone'] += alone
        _STATS['missing'] += len(missing)
        _STATS['last'] = {'at': stamp['at'], 'pictures': total, 'how': how, 'ms': stamp['ms'], 'alone': alone,
                          'missing': len(missing)}
        log.info('🖼️ petal pictures: her notes kept (%d of %d pictures · %d asks, %d alone · %s · %d ms)',
                 total - len(missing), total, asks, alone, how, stamp['ms'])
        return {'state': 'written', 'pictures': total, 'how': how, 'asks': asks, 'alone': alone, 'missing': missing}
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
_TOKENS: dict = {}  # a picture's rough tokens, by its sha12 (read once from its bytes)


async def _picture_tokens(url: str, user: Any) -> int:
    from open_webui.utils import petal_prefix

    key = sha12(url)
    if key in _TOKENS:
        return _TOKENS[key]
    data = url if url.startswith('data:') else None
    if data is None:
        try:
            from open_webui.utils.files import get_image_base64_from_url

            data = await get_image_base64_from_url(url, user=user)
        except Exception:
            data = None
    n, _measured = petal_prefix.picture_tokens(data)
    if len(_TOKENS) > 4096:
        _TOKENS.clear()
    _TOKENS[key] = n
    return n


def _text_of(m: dict) -> str:
    c = m.get('content')
    if isinstance(c, str):
        return c
    from open_webui.utils.misc import get_output_text

    return get_output_text(m.get('output')) or ''


async def chat_state(chat: Any, user: Any) -> dict:
    """what the page shows of her hands, along the chat's current branch, as the next reply would receive it (the very
    rules the send runs: picture_form): {keep, expire, after, becomes, pictures, noted, fading, nothing, waiting,
    unnoted, messages: {id: {aside, pictures: [{pic, n, as, why, note, seen[, shared]}]}}, holds: {messages, pictures,
    notes, aside, tokens}, events} · each picture's `as` is what Petal receives right now (whole · note · none), `note`
    her own note of it, `seen` where that note stands (hers · shared · missing · pending), `shared` an older answer given
    to every picture (kept, never used) · `waiting`: pictures whole until her note is written · `unnoted`: pictures that
    stay whole for want of a note of their own · her notes are hers to read (her own page)"""
    from open_webui.models.chats import Chats
    from open_webui.utils import petal_prefix
    from open_webui.utils.misc import get_message_list

    prefs = prefs_of(user)
    keep = await asyncio.to_thread(pinned, chat.id)
    events = [e for e in ((chat.chat or {}).get(HANDS) or []) if isinstance(e, dict)]
    hands = H.hands_of(events)
    mm = await Chats.get_messages_map_by_chat_id(chat.id) or {}
    path = get_message_list(mm, chat.current_message_id) if getattr(chat, 'current_message_id', None) else []
    path = [m for m in path or [] if isinstance(m, dict)]
    on_path = {m.get('id') for m in path}
    newest = path[-1].get('id') if path and path[-1].get('role') == 'user' else None  # a reply still to come
    messages: dict = {}
    pictures = noted = fading = nothing = waiting = unnoted = 0
    holds = {'messages': 0, 'pictures': 0, 'notes': 0, 'aside': 0, 'tokens': 0}
    tokens = 0.0

    def row(m: dict, n: int, pic: str, notes: dict, form: str, why: str) -> dict:
        out = {'pic': pic, 'n': n, 'as': form, 'why': why, 'note': notes.get(pic), 'seen': seen_of(m, pic)}
        if out['seen'] == 'shared':
            out['shared'] = H.shared_note(m.get(STAMP))
        return out

    for mid in hands['aside']:
        if mid in mm:
            messages.setdefault(mid, {'aside': True, 'pictures': []})
    for i, m in enumerate(path):
        mid = m.get('id')
        aside = mid in hands['aside'] and mid != newest
        if aside:
            holds['aside'] += 1
        else:
            holds['messages'] += 1
            tokens += petal_prefix.MESSAGE_TOKENS + len(_text_of(m)) / petal_prefix.TOKEN_CHARS
        files = image_files(m)
        if not files:
            continue
        notes = notes_of(m)
        replies = sum(1 for x in path[i + 1:] if x.get('role') == 'assistant')
        rows = []
        for n, f in enumerate(files, 1):
            pic = sha12(f['url'])
            note = notes.get(pic)
            form, why, _line = picture_form(hand=hands['pictures'].get((mid, pic)), newest=mid == newest,
                                            replies_after=replies, note=note, n=n, prefs=prefs, pinned=keep)
            r = row(m, n, pic, notes, form, why)
            rows.append(r)
            pictures += 1
            noted += 1 if note else 0
            if aside:
                continue
            fading += 1 if form == 'note' else 0
            nothing += 1 if form == 'none' else 0
            if why == 'waiting':
                if r['seen'] == 'pending':
                    waiting += 1
                else:
                    unnoted += 1
            if form == 'whole':
                holds['pictures'] += 1
                tokens += await _picture_tokens(f['url'], user)
            elif form == 'note':
                holds['notes'] += 1
                tokens += (len(note or '') + 40) / petal_prefix.TOKEN_CHARS
        messages[mid] = {'aside': aside, 'pictures': rows}
    for (mid, pic), did in hands['pictures'].items():  # her hand on a picture off this branch still shows
        if mid in mm and mid not in on_path:
            m = mm[mid]
            files = image_files(m)
            notes = notes_of(m)
            rows = messages.setdefault(mid, {'aside': mid in hands['aside'], 'pictures': []})['pictures']
            for n, f in enumerate(files, 1):
                p = sha12(f['url'])
                if not any(r['pic'] == p for r in rows):
                    form, why, _line = picture_form(hand=hands['pictures'].get((mid, p)), newest=False, replies_after=0,
                                                    note=notes.get(p), n=n, prefs={**prefs, 'expire': False},
                                                    pinned=False)
                    rows.append(row(m, n, p, notes, form, why))
    holds['tokens'] = int(round(tokens))
    return {'keep': keep, 'expire': prefs['expire'], 'after': prefs['after'], 'becomes': prefs['becomes'],
            'pictures': pictures, 'noted': noted, 'fading': fading, 'nothing': nothing, 'waiting': waiting,
            'unnoted': unnoted, 'messages': messages, 'holds': holds, 'events': len(events)}


async def hand(chat: Any, user: Any, msg: str, pic: Optional[str], did: str) -> tuple[Optional[dict], Optional[str]]:
    """her tap: forget or bring back a picture (`pic`) or a whole message → (the new state, None) or (None, why)"""
    from open_webui.models.chats import Chats

    if did not in ('forget', 'bring_back'):
        return None, 'did is forget or bring_back'
    m = await Chats.get_message_by_id_and_message_id(chat.id, msg) if isinstance(msg, str) and msg else None
    if not isinstance(m, dict):
        return None, 'no such message in this chat'
    if pic is not None and pic not in {sha12(f['url']) for f in image_files(m)}:
        return None, 'no such picture on this message'
    got = await add_events(chat.id, [H.event(msg, did, by='lily', pic=pic, at=time.time())])
    if got is None:
        return None, 'the chat could not be written'
    fresh = await Chats.get_chat_by_id(chat.id)
    return await chat_state(fresh or chat, user), None


def status() -> dict:
    """numbers only, since boot: notes written and failed, pictures faded and named, replies stamped (held) and what
    they held (whole · note · none · aside), her hands' events, the ids' mode, her words' state"""
    return {**{k: v for k, v in _STATS.items()}, 'writing': len(_INFLIGHT), 'ids': ids_mode(), 'words': WORDS.state()}

"""
petal_homecoming 💗 — the slider comes home by itself (slice A54).

the arms test the vector on their own, and every pair assumes chat's baseline pull is 0. her 💗 slider (the user
valve of the filter pinned to the heart: its icon carries `#petal-pinned:💗`) is hers to play with, and easy to leave
pulled. so: after a stretch with nothing of her in OWUI (no send, no pick, no typing), the slider goes back to 0.

- **server-side, at the next sign of her.** nothing runs on a clock: the first thing she does after the pause (the
  next turn's inlet, a pick, a thumb, a typing ping from the page) finds the gap and brings the slider home before
  anything reads it, so a closed tab or a sleeping phone still counts as away. a turn's own filters already read 0
- **what goes home.** every active filter pinned to the heart with 💗 (most rigs have one: her heartstrings), each
  one's number user valves named for the pull (`strength`, `pull`, or a name holding either), set to 0 when they
  stand anywhere else (her stored value, or the valve's own default when she never set one): every pair assumes
  chat's baseline pull is 0, so none may stay pulled. nothing else of hers is touched, and a filter with no such
  valve is left alone (said in the status)
- **a quiet one-line note:** "💗 back to 0 after a pause", once per homecoming: on the page right away when her
  typing brought it home, otherwise as a quiet status on the next reply
- **her setting** `petalHomecoming {on, away_min}` (true · 90), Settings → 🌸 Petal → 💗
- **where it lives:** the fork's one home (utils/petal_home.py) `homecoming/seen.json` (700/600): per user, when she
  was last seen and by what (send · pick · thumb · typing), the last few homecomings (when, after how long, which
  filter's valves from which numbers), and a note waiting for the next reply. numbers, ids and valve names only
- **not her:** Petal's stream speaking on her own, a subagent's result, an automation, an internal turn, a task, the
  second side of a pick (one pair, one turn), a Petal worker reaching OWUI with her key (`User-Agent: petal-…`)
"""

from __future__ import annotations

import asyncio
import fcntl
import json
import logging
import os
import tempfile
import time
from pathlib import Path
from typing import Any
from urllib.parse import unquote

from open_webui.utils import petal_home

log = logging.getLogger(__name__)

SETTING = 'petalHomecoming'
DEFAULTS = {'on': True, 'away_min': 90}
AWAY_RANGE = (5, 1440)  # minutes
PIN = '#petal-pinned:'
HEART = '💗'
NOTE = 'your heart slider is back to 0 after a pause'  # 🧹 A-NOEMOJI · in words (HEART stays: her filters' data mark)
ACTION = 'petal_homecoming'
KEPT = 12  # homecomings kept per user
BYS = ('send', 'pick', 'thumb', 'typing')
NAMES = ('strength', 'pull')

_lock = asyncio.Lock()


def now() -> float:
    return time.time()


# ── where it lives ───────────────────────────────────────────────────────────────────────────────────────────────
def home() -> Path:
    return petal_home.home() / 'homecoming'


def seen_path() -> Path:
    return home() / 'seen.json'


def _ready(d: Path) -> Path:
    d.mkdir(parents=True, exist_ok=True)
    try:
        os.chmod(d, 0o700)
    except OSError:
        pass
    return d


def _load() -> dict:
    try:
        raw = json.loads(seen_path().read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return {'v': 1, 'users': {}}
    if not isinstance(raw, dict) or not isinstance(raw.get('users'), dict):
        return {'v': 1, 'users': {}}
    return raw


def _save(doc: dict) -> None:
    p = seen_path()
    _ready(p.parent)
    fd, tmp = tempfile.mkstemp(prefix='.seen.', suffix='.tmp', dir=p.parent)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as f:
            json.dump(doc, f, ensure_ascii=False, separators=(',', ':'))
        os.chmod(tmp, 0o600)
        os.replace(tmp, p)
    except Exception:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def _mutate(fn):
    """read, change and write seen.json under one lock (other workers of the same rig included)"""
    p = seen_path()
    _ready(p.parent)
    with open(p.parent / '.seen.lock', 'a') as lock:
        try:
            os.chmod(lock.name, 0o600)
        except OSError:
            pass
        fcntl.flock(lock, fcntl.LOCK_EX)
        try:
            doc = _load()
            out = fn(doc)
            _save(doc)
            return out
        finally:
            fcntl.flock(lock, fcntl.LOCK_UN)


def record_of(user_id: str) -> dict:
    rec = _load()['users'].get(user_id)
    return rec if isinstance(rec, dict) else {}


# ── her setting ──────────────────────────────────────────────────────────────────────────────────────────────────
def prefs_of(user) -> dict:
    """her `petalHomecoming` setting over the defaults · anything unreadable keeps its default (the page reads the
    same ranges)"""
    try:
        ui = (user.settings.ui if getattr(user, 'settings', None) else None) or {}
    except Exception:
        ui = {}
    raw = ui.get(SETTING) if isinstance(ui, dict) else None
    out = dict(DEFAULTS)
    if isinstance(raw, dict):
        if isinstance(raw.get('on'), bool):
            out['on'] = raw['on']
        m = raw.get('away_min')
        if isinstance(m, (int, float)) and not isinstance(m, bool) and m == m:
            out['away_min'] = int(min(max(round(m), AWAY_RANGE[0]), AWAY_RANGE[1]))
    return out


# ── the 💗 filter and its slider ─────────────────────────────────────────────────────────────────────────────────
def pinned_emoji(icon: Any) -> str:
    """the emoji a filter's icon pins it to the heart with (the page reads the same marker), or ''"""
    if not isinstance(icon, str):
        return ''
    at = icon.find(PIN)
    if at < 0:
        return ''
    try:
        return unquote(icon[at + len(PIN):]).strip()
    except Exception:
        return ''


def slider_names(UserValves) -> list[str]:
    """the user valves that hold the pull: numbers (never a switch) named strength, pull, or holding either; the
    exact names win over the ones that only hold them"""
    fields = getattr(UserValves, 'model_fields', None)
    if not isinstance(fields, dict):
        return []
    out = []
    for name, field in fields.items():
        low = name.lower()
        if not any(n in low for n in NAMES):
            continue
        ann = getattr(field, 'annotation', None)
        kinds = getattr(ann, '__args__', None) or (ann,)
        if any(k is bool for k in kinds) or not any(k in (int, float) for k in kinds):
            continue
        out.append(name)
    exact = [n for n in out if n.lower() in NAMES]
    return exact or out


def _default(UserValves, name: str):
    try:
        d = UserValves.model_fields[name].default
        return d if isinstance(d, (int, float)) and not isinstance(d, bool) else None
    except Exception:
        return None


def _number(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and v == v


async def hearts(request) -> list[dict]:
    """every active filter pinned to the heart with 💗, in the page's order, and its slider valves:
    [{id, name, sliders: [names], UserValves}] (empty when there is none)"""
    from open_webui.models.functions import Functions
    from open_webui.utils.plugin import get_function_module_from_cache

    try:
        filters = await Functions.get_functions_by_type('filter', active_only=True)
    except Exception as e:
        log.debug(f'💗 petal homecoming: the filters could not be read ({e!r})')
        return []
    out = []
    for f in filters or []:
        # the page's own order (utils/models.py): the manifest's icon_url, then the module's icon_url, then its icon
        manifest = getattr(getattr(f, 'meta', None), 'manifest', None)
        icon = manifest.get('icon_url') if isinstance(manifest, dict) else None
        module = None
        if not icon:
            try:
                module, _, _ = await get_function_module_from_cache(request, f.id, function=f)
            except Exception:
                continue
            icon = getattr(module, 'icon_url', None) or getattr(module, 'icon', None)
        if pinned_emoji(icon) != HEART:
            continue
        if module is None:
            try:
                module, _, _ = await get_function_module_from_cache(request, f.id, function=f)
            except Exception:
                out.append({'id': f.id, 'name': f.name, 'sliders': [], 'UserValves': None})
                continue
        UserValves = getattr(module, 'UserValves', None)
        out.append({'id': f.id, 'name': f.name, 'sliders': slider_names(UserValves) if UserValves else [], 'UserValves': UserValves})
    return out


def _quiet_why(hs: list[dict]) -> str | None:
    """why there is nothing to watch: no filter pinned to 💗, or none of them has a slider valve · None otherwise"""
    if not hs:
        return 'no filter pinned to 💗'
    if not any(h['sliders'] for h in hs):
        return 'the 💗 filter has no strength or pull valve'
    return None


async def _stored(user_id: str, fid: str) -> dict:
    from open_webui.models.functions import Functions

    got = await Functions.get_user_valves_by_id_and_user_id(fid, user_id) or {}
    return got if isinstance(got, dict) else {}


async def standing(request, user_id: str, hs: list[dict] | None = None) -> list[dict]:
    """where her sliders stand now: [{filter, name, sliders: {valve: number}}] (her stored value, or the valve's own
    default), one per 💗 filter that has one · numbers only"""
    hs = hs if hs is not None else await hearts(request)
    out = []
    for h in hs:
        if not h['sliders']:
            continue
        stored = await _stored(user_id, h['id'])
        sliders = {}
        for name in h['sliders']:
            cur = stored.get(name)
            sliders[name] = cur if _number(cur) else _default(h['UserValves'], name)
        out.append({'filter': h['id'], 'name': h['name'], 'sliders': sliders})
    return out


async def bring_home(request, user_id: str) -> dict:
    """every 💗 slider to 0 (each slider valve that stands anywhere else, on every filter pinned to the heart) ·
    {moved: {filter: {valve: from}}, why} (why: None when something moved, else why nothing did)"""
    from open_webui.models.functions import Functions

    hs = await hearts(request)
    quiet = _quiet_why(hs)
    if quiet:
        return {'moved': {}, 'why': quiet}
    moved, failed = {}, False
    for h in hs:
        if not h['sliders']:
            continue
        stored = await _stored(user_id, h['id'])
        mine = {}
        for name in h['sliders']:
            cur = stored.get(name)
            if not _number(cur):
                cur = _default(h['UserValves'], name)
            if _number(cur) and cur != 0:
                mine[name] = cur
        if not mine:
            continue
        valves = {**stored, **{name: 0 for name in mine}}
        if await Functions.update_user_valves_by_id_and_user_id(h['id'], user_id, valves) is None:
            failed = True
            continue
        moved[h['id']] = mine
    if moved:
        return {'moved': moved, 'why': None}
    return {'moved': {}, 'why': 'the valves could not be written' if failed else 'already at 0'}


# ── a sign of her ────────────────────────────────────────────────────────────────────────────────────────────────
async def touch(request, user, by: str) -> dict:
    """she's here (a send, a pick, a thumb, typing): after a pause of her `away_min` or more, the 💗 slider goes home
    first · {away_s, home: bool, moved, why} · never raises (nothing of hers is ever lost to this)"""
    try:
        return await _touch(request, user, by)
    except Exception as e:
        log.warning(f'💗 petal homecoming: {e!r}')
        return {'away_s': None, 'home': False, 'moved': {}, 'why': 'error'}


async def _touch(request, user, by: str) -> dict:
    uid = getattr(user, 'id', None)
    if not uid:
        return {'away_s': None, 'home': False, 'moved': {}, 'why': 'no user'}
    by = by if by in BYS else 'send'
    prefs = prefs_of(user)
    async with _lock:
        t = now()
        before = (await asyncio.to_thread(record_of, uid)).get('seen')
        away = (t - float(before)) if _number(before) else None
        went = None
        if prefs['on'] and away is not None and away >= prefs['away_min'] * 60:
            went = await bring_home(request, uid)

        def write(doc):
            rec = doc['users'].setdefault(uid, {})
            if not isinstance(rec, dict):
                rec = doc['users'][uid] = {}
            if t >= float(rec.get('seen') or 0):
                rec['seen'] = round(t, 3)
                rec['by'] = by
            if went and went['moved']:
                rows = rec.get('homes') if isinstance(rec.get('homes'), list) else []
                rows.append({'at': round(t, 3), 'after_s': round(away or 0), 'by': by, 'from': went['moved']})
                rec['homes'] = rows[-KEPT:]
                rec['note'] = round(t, 3)  # said once: on the page, or on the next reply
            return rec

        await asyncio.to_thread(_mutate, write)
    if went and went['moved']:
        moved = ' · '.join(f'{fid}.{k} {v:g} → 0' for fid, valves in went['moved'].items() for k, v in valves.items())
        log.info(f'💗 petal homecoming: back to 0 after {(away or 0) / 3600:.1f} h away ({moved}) · seen by {by}')
    elif went and went.get('why'):
        log.debug(f'💗 petal homecoming: after {(away or 0) / 3600:.1f} h away, nothing moved ({went["why"]})')
    return {
        'away_s': round(away) if away is not None else None,
        'home': bool(went and went['moved']),
        'moved': (went or {}).get('moved', {}),
        'why': (went or {}).get('why'),
    }


def take_note(user_id: str) -> str | None:
    """the homecoming's note, once: whoever says it takes it"""

    def fn(doc):
        rec = doc['users'].get(user_id)
        if not isinstance(rec, dict) or not rec.get('note'):
            return None
        rec['note'] = None
        return NOTE

    try:
        if not record_of(user_id).get('note'):
            return None
        return _mutate(fn)
    except Exception:
        return None


def hers(metadata: dict | None) -> bool:
    """a turn of hers (her send), never Petal speaking on her own, a subagent's answer, an automation, an inside turn,
    a task, the second side of a pick, a Petal app at the ask door, or a Petal worker reaching OWUI with her key"""
    m = metadata if isinstance(metadata, dict) else {}
    if m.get('internal') is True or m.get('subagent') or m.get('automation_id') or m.get('task'):
        return False
    if m.get('petal_stream') or m.get('petal_turn') == 'subagent_result' or m.get('petal_ask'):
        return False  # her Stream, a subagent's answer, a Petal app at the ask door (A56)
    pick = m.get('petal_pick')
    if isinstance(pick, dict) and pick.get('slot') == 1:
        return False  # one pair, one turn: the frame's own
    agent = m.get('user_agent')
    if isinstance(agent, str) and agent.lower().startswith('petal-'):
        return False  # every Petal worker names itself (contract: User-Agent petal-<app>/<role>)
    return True


async def on_turn(request, user, metadata: dict | None, event_emitter=None) -> None:
    """the turn's inlet (middleware, before any filter reads her valves): she's here; a homecoming's note goes out on
    this reply as a quiet status"""
    if not hers(metadata):
        return
    await touch(request, user, 'send')
    note = await asyncio.to_thread(take_note, getattr(user, 'id', ''))
    if note and event_emitter:
        try:
            await event_emitter({'type': 'status', 'data': {'action': ACTION, 'description': note, 'done': True}})
        except Exception as e:
            log.debug(f'💗 petal homecoming: the note could not be said ({e!r})')


async def status(request, user) -> dict:
    """numbers and names only: her setting, when she was last seen and by what, the filters and valves it watches and
    where they stand, the last homecoming"""
    uid = getattr(user, 'id', '')
    rec = await asyncio.to_thread(record_of, uid)
    hs = await hearts(request)
    homes = rec.get('homes') if isinstance(rec.get('homes'), list) else []
    seen = rec.get('seen')
    return {
        **prefs_of(user),
        'seen_ago_s': round(now() - float(seen)) if _number(seen) else None,
        'by': rec.get('by'),
        'watches': await standing(request, uid, hs),
        'why': _quiet_why(hs),
        'last_home': homes[-1] if homes else None,
        'homes': len(homes),
        'note_waiting': bool(rec.get('note')),
    }

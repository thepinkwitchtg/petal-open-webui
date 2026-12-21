"""
petal_sleep 😴 — the sleep check under a reply (slice A61b).

the sleep watcher (a loopback service of her rig, `PETAL_SLEEP_URL`) guesses now and then whether she's asleep. its
latest guess is read from its `/health`: `watcher.guess = {id, question, at, asked_at, said, p, window_min}` (`at`
is the moment the guess is about, `said` asleep or awake, `p` how sure, `window_min` its own window). a missing
answer is unknown, never awake.

- **a check under the next reply.** when the guess says asleep (`said: asleep`, p ≥ 0.5), the next reply that
  finishes in a saved chat of hers carries a small check, its own stamp `petal_sleep`: the guess and how sure, in
  plain words, and two taps: right · wrong. one guess, one check: a later reply never asks about it again. never in a
  pick, never under Petal speaking on her own, never in a temporary chat (there's no reply to keep it on)
- **she was awake.** when she writes (a turn of hers, in any chat) within the window of the guess's own time (her
  setting, else the watcher's `window_min`), the rig tells the watcher: wrong, measured (`auto: true`, `after_min`).
  **her tap always outranks it:** once she has tapped, nothing measured is sent for that guess, and her tap is sent
  whatever was measured before it
- **the rig speaks, never the page.** every label is sent from here (`via: petal-open-webui/sleep-check`, no Origin:
  the watcher refuses any). one that couldn't be sent (away, slow) waits, and goes again at the next sign of her (a
  turn, a check, a tap); one the watcher refused (it no longer knows the guess) is kept as refused, never sent again
- **her setting** `petalSleepCheck {on, window_min}` (true · null = the watcher's own window), Settings → 🌸 Petal,
  and a row in the heart (nothing in the bar) · admin only: the watcher watches the rig's own her
- **where it lives:** the fork's one home, `sleep-check/state.json` (700/600): the guesses seen, per user (ids, times,
  what they said, where their check sits, what was sent), and `sleep-check/labels.jsonl` (every label sent: ids,
  verdicts and numbers). no words of hers, ever
- **loopback only:** env `PETAL_SLEEP_URL` (default http://127.0.0.1:8794; `off` turns it off) ·
  `PETAL_SLEEP_TIMEOUT_S` (1.5)
"""

from __future__ import annotations

import asyncio
import fcntl
import ipaddress
import json
import logging
import math
import os
import tempfile
import time
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from open_webui.utils import petal_home

log = logging.getLogger(__name__)

SETTING = 'petalSleepCheck'
DEFAULTS = {'on': True, 'window_min': None}
WINDOW_RANGE = (1, 1440)  # minutes
WATCHER_WINDOW = 15  # the watcher's own window when its answer names none
URL_ENV = 'PETAL_SLEEP_URL'
TIMEOUT_ENV = 'PETAL_SLEEP_TIMEOUT_S'
DEFAULT_URL = 'http://127.0.0.1:8794'
DEFAULT_TIMEOUT_S = 1.5
VIA = 'petal-open-webui/sleep-check'
STAMP = 'petal_sleep'
P_ASLEEP = 0.5
SHOW_WITHIN_H = 48  # a guess older than this is never asked about (the watcher looks back as far)
KEPT = 64  # guesses kept per user
TRIES = 12  # a label that couldn't be sent goes again at most this many times
VERDICTS = ('right', 'wrong')

_STATE: dict = {'away': None}
_TASKS: set = set()


def now() -> float:
    return time.time()


def _ts(v: Any) -> float | None:
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or v <= 0:
        return None
    return v / 1000.0 if v > 1e12 else float(v)


# ── where the watcher lives ────────────────────────────────────────────────────────────────────────────────────────
def _loopback(host: str | None) -> bool:
    if not host:
        return False
    host = host.lower().rstrip('.')
    if host == 'localhost':
        return True
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        return False
    if ip.version == 6 and ip.ipv4_mapped is not None:
        ip = ip.ipv4_mapped
    return ip.is_loopback


def where() -> tuple[str | None, str | None]:
    """(url, why not): the watcher's base url, or None and why (off · not on this machine · not a url)"""
    raw = os.environ.get(URL_ENV)
    raw = DEFAULT_URL if raw is None else raw.strip()
    if not raw or raw.lower() in ('off', 'none', '0', 'false'):
        return None, f'off ({URL_ENV})'
    try:
        parts = urlsplit(raw)
        host = parts.hostname
    except ValueError:
        return None, f'{URL_ENV} is not a url'
    if parts.scheme not in ('http', 'https') or not host:
        return None, f'{URL_ENV} is not a url'
    if not _loopback(host):
        return None, f'{URL_ENV} is not on this machine'
    return raw.rstrip('/'), None


def timeout_s() -> float:
    try:
        t = float(os.environ.get(TIMEOUT_ENV) or DEFAULT_TIMEOUT_S)
    except ValueError:
        t = DEFAULT_TIMEOUT_S
    return min(30.0, max(0.1, t)) if math.isfinite(t) else DEFAULT_TIMEOUT_S


def _said_away(why: str | None) -> None:
    """away is said once in the log (and once again when it answers)"""
    was = _STATE['away']
    if why and was is None:
        log.info(f'😴 sleep check: the watcher is away ({why}): nothing is guessed, labels wait')
    elif not why and was is not None:
        log.info('😴 sleep check: the watcher answers again')
    _STATE['away'] = why or None


async def _get(path: str) -> tuple[Any, str | None]:
    url, off = where()
    if url is None:
        return None, off
    import aiohttp

    t = timeout_s()
    try:
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=t), trust_env=False) as s:
            async with s.get(url + path, headers={'Accept': 'application/json'}) as r:
                if r.status != 200:
                    return None, f'answered {r.status}'
                try:
                    return await r.json(content_type=None), None
                except ValueError:
                    return None, 'answered no JSON'
    except (asyncio.TimeoutError, TimeoutError):
        return None, f'slow: no answer in {t:g} s'
    except aiohttp.ClientConnectorError:
        return None, 'not listening'
    except (aiohttp.ClientError, OSError) as e:
        return None, type(e).__name__


async def _post(path: str, body: dict) -> tuple[int | None, Any, str | None]:
    """(status, answer, why) · a request from the rig itself: no Origin, ever (the watcher refuses one)"""
    url, off = where()
    if url is None:
        return None, None, off
    import aiohttp

    t = timeout_s()
    try:
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=t), trust_env=False) as s:
            async with s.post(url + path, json=body, headers={'Accept': 'application/json'}) as r:
                try:
                    got = await r.json(content_type=None)
                except ValueError:
                    got = None
                return r.status, got, None if r.status == 200 else f'answered {r.status}'
    except (asyncio.TimeoutError, TimeoutError):
        return None, None, f'slow: no answer in {t:g} s'
    except aiohttp.ClientConnectorError:
        return None, None, 'not listening'
    except (aiohttp.ClientError, OSError) as e:
        return None, None, type(e).__name__


# ── the guess ──────────────────────────────────────────────────────────────────────────────────────────────────────
def guess_of(health: Any) -> dict | None:
    """the watcher's latest guess from its /health answer, read plainly · None when it has none (unknown)"""
    w = health.get('watcher') if isinstance(health, dict) else None
    g = w.get('guess') if isinstance(w, dict) else None
    if not isinstance(g, dict):
        return None
    gid, at = g.get('id'), _ts(g.get('at'))
    if not isinstance(gid, str) or not gid.strip() or len(gid) > 128 or at is None:
        return None
    p = g.get('p')
    p = float(p) if isinstance(p, (int, float)) and not isinstance(p, bool) and math.isfinite(p) and 0 <= p <= 1 else None
    win = g.get('window_min')
    win = float(win) if isinstance(win, (int, float)) and not isinstance(win, bool) and math.isfinite(win) and win > 0 else None
    q = g.get('question')
    return {
        'id': gid.strip(),
        'question': q[:60] if isinstance(q, str) and q else None,
        'at': at,
        'asked_at': _ts(g.get('asked_at')),
        'said': g.get('said') if g.get('said') in ('asleep', 'awake') else None,
        'p': p,
        'window_min': win,
    }


def asleep(g: dict | None) -> bool:
    """the guess says she's asleep: decided (`said: asleep`) and p ≥ 0.5"""
    return bool(g) and g.get('said') == 'asleep' and isinstance(g.get('p'), float) and g['p'] >= P_ASLEEP


async def read_guess() -> tuple[dict | None, str | None]:
    got, why = await _get('/health')
    _said_away(why)
    if why:
        return None, why
    g = guess_of(got)
    return g, None if g else 'no guess yet'


# ── her setting ────────────────────────────────────────────────────────────────────────────────────────────────────
def prefs_of(user) -> dict:
    """her `petalSleepCheck` over the defaults · anything unreadable keeps its default (the page reads the same)"""
    try:
        ui = (user.settings.ui if getattr(user, 'settings', None) else None) or {}
    except Exception:
        ui = {}
    raw = ui.get(SETTING) if isinstance(ui, dict) else None
    out = dict(DEFAULTS)
    if isinstance(raw, dict):
        if isinstance(raw.get('on'), bool):
            out['on'] = raw['on']
        m = raw.get('window_min')
        if isinstance(m, (int, float)) and not isinstance(m, bool) and math.isfinite(m):
            out['window_min'] = int(min(max(round(m), WINDOW_RANGE[0]), WINDOW_RANGE[1]))
    return out


def window_for(prefs: dict, g: dict | None) -> float:
    """minutes: her own window, else the watcher's, else its usual 15"""
    if isinstance(prefs.get('window_min'), (int, float)) and prefs['window_min']:
        return float(prefs['window_min'])
    if g and isinstance(g.get('window_min'), float):
        return g['window_min']
    return float(WATCHER_WINDOW)


def is_admin(user) -> bool:
    return getattr(user, 'role', None) == 'admin'


# ── where it lives ─────────────────────────────────────────────────────────────────────────────────────────────────
def home() -> Path:
    return petal_home.home() / 'sleep-check'


def state_path() -> Path:
    return home() / 'state.json'


def labels_path() -> Path:
    return home() / 'labels.jsonl'


def _ready(d: Path) -> Path:
    d.mkdir(parents=True, exist_ok=True)
    try:
        os.chmod(d, 0o700)
    except OSError:
        pass
    return d


def _load() -> dict:
    try:
        raw = json.loads(state_path().read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return {'v': 1, 'users': {}}
    if not isinstance(raw, dict) or not isinstance(raw.get('users'), dict):
        return {'v': 1, 'users': {}}
    return raw


def _save(doc: dict) -> None:
    p = state_path()
    _ready(p.parent)
    fd, tmp = tempfile.mkstemp(prefix='.state.', suffix='.tmp', dir=p.parent)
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
    """read, change and write state.json under one lock (every worker of the rig included)"""
    p = state_path()
    _ready(p.parent)
    with open(p.parent / '.state.lock', 'a') as lock:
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


def guesses_of(doc: dict, user_id: str) -> dict:
    u = doc['users'].setdefault(user_id, {})
    g = u.get('guesses')
    if not isinstance(g, dict):
        g = u['guesses'] = {}
    return g


def remember(doc: dict, user_id: str, g: dict, t: float) -> dict:
    """the guess kept (first sight wins its seen_at) · the oldest let go past KEPT · → its record"""
    gs = guesses_of(doc, user_id)
    rec = gs.get(g['id'])
    if not isinstance(rec, dict):
        rec = gs[g['id']] = {'seen_at': t}
    for k in ('question', 'at', 'said', 'p', 'window_min'):
        if g.get(k) is not None:
            rec[k] = g[k]
    if len(gs) > KEPT:
        for old in sorted(gs, key=lambda k: (gs[k].get('at') or 0))[: len(gs) - KEPT]:
            if old != g['id']:
                gs.pop(old, None)
    return rec


def _log_label(row: dict) -> None:
    p = labels_path()
    _ready(p.parent)
    fd = os.open(p, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
    with os.fdopen(fd, 'a', encoding='utf-8') as f:
        f.write(json.dumps(row, ensure_ascii=False, separators=(',', ':')) + '\n')


# ── the measured wrong ─────────────────────────────────────────────────────────────────────────────────────────────
def measured(rec: dict | None, g: dict | None, t: float, win: float) -> float | None:
    """minutes after the guess's own time when her turn proves it wrong (asleep said, inside the window, nothing of
    hers on it yet, nothing measured yet) · None otherwise"""
    if not asleep(g) or not isinstance(rec, dict) or rec.get('hers') or rec.get('auto'):
        return None
    after = (t - g['at']) / 60.0
    if after < -1 or after > win:
        return None  # her turn before the guess (a clock's wobble is forgiven) or past its window
    return round(max(0.0, after), 1)


def stamp_of(rec: dict, gid: str) -> dict:
    """what a reply's check carries: the guess as it was read, what was said of it (numbers, never words)"""
    out = {'guess_id': gid}
    for k in ('question', 'at', 'said', 'p', 'window_min'):
        if rec.get(k) is not None:
            out[k] = rec[k]
    shown = rec.get('shown')
    if isinstance(shown, dict):
        out['shown_at'] = shown.get('at')
    for k in ('hers', 'auto'):
        v = rec.get(k)
        if isinstance(v, dict):
            out[k] = {kk: v[kk] for kk in ('verdict', 'at', 'after_min', 'sent', 'refused') if kk in v}
    return out


def _sendable(part: dict | None) -> bool:
    return isinstance(part, dict) and not part.get('sent') and not part.get('refused') and (part.get('tries') or 0) < TRIES


async def _send(user_id: str, gid: str, which: str) -> dict | None:
    """send one label of a guess (`hers` or `auto`) from its record, keep what the watcher said · → the record"""
    snap = await asyncio.to_thread(lambda: _load())
    rec = guesses_of(snap, user_id).get(gid)
    part = rec.get(which) if isinstance(rec, dict) else None
    if not _sendable(part):
        return rec
    if which == 'auto' and rec.get('hers'):
        return rec  # her tap outranks: nothing measured is sent once she said
    body = {'guess_id': gid, 'verdict': part['verdict'], 'auto': which == 'auto', 'via': VIA}
    if rec.get('question'):
        body['question'] = rec['question']
    if which == 'auto' and isinstance(part.get('after_min'), (int, float)):
        body['after_min'] = part['after_min']
    status, got, why = await _post('/sleep/label', body)
    if status is None or (status >= 500):
        _said_away(why)
    elif status == 200:
        _said_away(None)

    def keep(doc):
        r = guesses_of(doc, user_id).get(gid)
        p = r.get(which) if isinstance(r, dict) else None
        if not isinstance(p, dict) or p.get('verdict') != part['verdict'] or p.get('at') != part.get('at'):
            return r  # her tap changed meanwhile: this send's word is old news
        p['tries'] = (p.get('tries') or 0) + 1
        if status == 200 and isinstance(got, dict) and got.get('ok'):
            p['sent'] = True
            p.pop('why', None)
            if got.get('again'):
                p['again'] = True
        elif status in (400, 403, 404, 409, 422):
            p['refused'] = (str((got or {}).get('error') or (got or {}).get('detail') or why or status))[:120]
        else:
            p['why'] = why or (f'answered {status}' if status else 'no answer')
        return r

    rec = await asyncio.to_thread(_mutate, keep)
    part = (rec or {}).get(which) or {}
    await asyncio.to_thread(_log_label, {'at': int(now()), 'guess_id': gid, 'verdict': body['verdict'],
                                         'auto': body['auto'], 'after_min': body.get('after_min'),
                                         'sent': bool(part.get('sent')), 'again': bool(part.get('again')),
                                         'refused': bool(part.get('refused')), 'status': status})
    log.info(f"😴 sleep check: {'measured' if which == 'auto' else 'her'} {body['verdict']}"
             f"{' · ' + str(body.get('after_min')) + ' min after' if which == 'auto' else ''} · "
             f"{'sent' if part.get('sent') else 'refused' if part.get('refused') else 'waits'}")
    return rec


async def flush(user_id: str) -> int:
    """labels that couldn't be sent go again (hers first) · → how many were tried"""
    doc = await asyncio.to_thread(_load)
    gs = guesses_of(doc, user_id)
    tried = 0
    for gid, rec in sorted(gs.items(), key=lambda kv: kv[1].get('at') or 0):
        for which in ('hers', 'auto'):
            if _sendable(rec.get(which)) and not (which == 'auto' and rec.get('hers')):
                await _sync_stamp(await _send(user_id, gid, which), gid)  # its reply learns it went
                tried += 1
    return tried


async def _sync_stamp(rec: dict | None, gid: str) -> None:
    """the reply whose check shows this guess learns what was said of it (the rig's copy wins over a page's)"""
    shown = (rec or {}).get('shown')
    if not isinstance(shown, dict) or not shown.get('chat_id') or not shown.get('message_id'):
        return
    from open_webui.models.chats import Chats

    try:
        await Chats.upsert_message_to_chat_by_id_and_message_id(
            shown['chat_id'], shown['message_id'], {STAMP: stamp_of(rec, gid)}, touch=False
        )
    except Exception as e:
        log.debug(f'😴 sleep check: its reply could not learn it ({type(e).__name__})')


# ── a turn of hers ─────────────────────────────────────────────────────────────────────────────────────────────────
def turn(user, metadata: dict | None) -> None:
    """the turn's inlet: she's here. in the background (her turn never waits on the watcher): a guess that said
    asleep within its window learns she was awake"""
    from open_webui.utils import petal_homecoming

    if not is_admin(user) or not petal_homecoming.hers(metadata):
        return
    prefs = prefs_of(user)
    if not prefs['on']:
        return
    t = now()
    task = asyncio.get_running_loop().create_task(on_turn(user.id, prefs, t))
    _TASKS.add(task)
    task.add_done_callback(_TASKS.discard)


async def on_turn(user_id: str, prefs: dict, t: float) -> dict:
    """→ {guess, measured?} (numbers only) · never raises"""
    try:
        g, why = await read_guess()
        out: dict = {'guess': bool(g), 'why': why}
        if g:
            win = window_for(prefs, g)

            def note(doc):
                rec = remember(doc, user_id, g, t)
                after = measured(rec, g, t, win)
                if after is not None:
                    rec['auto'] = {'verdict': 'wrong', 'after_min': after, 'at': int(t)}
                return after

            after = await asyncio.to_thread(_mutate, note)
            if after is not None:
                out['measured'] = after
                rec = await _send(user_id, g['id'], 'auto')
                await _sync_stamp(rec, g['id'])
        await flush(user_id)
        return out
    except Exception as e:
        log.warning(f'😴 sleep check: her turn was not read ({type(e).__name__})')
        return {'guess': False, 'why': type(e).__name__}


# ── a finished reply: the check ────────────────────────────────────────────────────────────────────────────────────
def _pickable(rec: dict, t: float) -> bool:
    at = rec.get('at')
    return (rec.get('said') == 'asleep' and isinstance(rec.get('p'), (int, float)) and rec['p'] >= P_ASLEEP
            and not rec.get('shown') and isinstance(at, (int, float)) and at <= t + 60
            and t - at <= SHOW_WITHIN_H * 3600)


async def ask(user, chat_id: str, message_id: str, reply: dict | None, chat_meta: dict | None = None) -> dict:
    """a reply of hers just finished: does it carry a check? → {show, why[, stamp]}"""
    if not is_admin(user):
        return {'show': False, 'why': 'admin only'}
    prefs = prefs_of(user)
    if not prefs['on']:
        return {'show': False, 'why': 'off'}
    if isinstance(chat_meta, dict) and chat_meta.get('internal') is True:
        return {'show': False, 'why': 'an internal chat'}
    if not isinstance(reply, dict) or reply.get('role') != 'assistant':
        return {'show': False, 'why': 'not a reply'}
    if isinstance(reply.get('petal_pick'), dict):
        return {'show': False, 'why': 'never in a pick'}
    if isinstance(reply.get('petal_stream'), dict):
        return {'show': False, 'why': 'Petal spoke on her own'}
    if isinstance(reply.get(STAMP), dict):
        return {'show': True, 'why': 'already here', 'stamp': reply[STAMP]}
    t = now()
    g, why = await read_guess()

    def choose(doc):
        if g:
            remember(doc, user.id, g, t)
        gs = guesses_of(doc, user.id)
        ready = [gid for gid, rec in gs.items() if _pickable(rec, t)]
        if not ready:
            return None
        gid = max(ready, key=lambda k: gs[k].get('at') or 0)  # the newest asleep guess not yet asked about
        gs[gid]['shown'] = {'chat_id': chat_id, 'message_id': message_id, 'at': int(t)}
        return gid, dict(gs[gid])

    picked = await asyncio.to_thread(_mutate, choose)
    if not picked:
        await flush(user.id)
        return {'show': False, 'why': why or 'no asleep guess waits'}
    gid, rec = picked
    stamp = stamp_of(rec, gid)
    from open_webui.models.chats import Chats

    saved = await Chats.upsert_message_to_chat_by_id_and_message_id(chat_id, message_id, {STAMP: stamp}, touch=False)
    if not saved:
        await asyncio.to_thread(_mutate, lambda doc: guesses_of(doc, user.id).get(gid, {}).pop('shown', None))
        return {'show': False, 'why': 'the check could not be kept'}
    await flush(user.id)
    log.info(f"😴 sleep check: asked under a reply (asleep, p {rec.get('p')})")
    return {'show': True, 'why': 'asleep', 'stamp': stamp}


# ── her tap ────────────────────────────────────────────────────────────────────────────────────────────────────────
async def label(user, chat_id: str, message_id: str, reply: dict | None, verdict: str) -> dict:
    """her tap on a reply's check: right or wrong, sent from here (auto: false) · → {ok, stamp, sent, why?}"""
    if verdict not in VERDICTS:
        return {'ok': False, 'why': 'right or wrong'}
    stamp = reply.get(STAMP) if isinstance(reply, dict) else None
    if not isinstance(stamp, dict) or not isinstance(stamp.get('guess_id'), str):
        return {'ok': False, 'why': 'no check on this reply'}
    gid = stamp['guess_id']
    t = int(now())

    def tap(doc):
        gs = guesses_of(doc, user.id)
        rec = gs.get(gid)
        if not isinstance(rec, dict):
            rec = gs[gid] = {k: stamp[k] for k in ('question', 'at', 'said', 'p', 'window_min') if k in stamp}
            rec['seen_at'] = t
        if not isinstance(rec.get('shown'), dict):
            rec['shown'] = {'chat_id': chat_id, 'message_id': message_id, 'at': stamp.get('shown_at') or t}
        rec['hers'] = {'verdict': verdict, 'at': t}
        return rec

    await asyncio.to_thread(_mutate, tap)
    rec = await _send(user.id, gid, 'hers')
    await _sync_stamp(rec, gid)
    await flush(user.id)
    hers = (rec or {}).get('hers') or {}
    out = {'ok': True, 'stamp': stamp_of(rec or {}, gid), 'sent': bool(hers.get('sent'))}
    if hers.get('refused'):
        out['why'] = 'the watcher no longer knows this guess'
    elif not hers.get('sent'):
        out['why'] = 'the watcher is away: it waits and goes at the next sign of you'
    return out


# ── numbers for her settings ───────────────────────────────────────────────────────────────────────────────────────
async def status(user) -> dict:
    prefs = prefs_of(user)
    g, why = await read_guess() if prefs['on'] else (None, 'off')
    doc = await asyncio.to_thread(_load)
    gs = guesses_of(doc, user.id) if user else {}
    counts = {'guesses': len(gs), 'asked': 0, 'right': 0, 'wrong': 0, 'measured': 0, 'waiting': 0, 'refused': 0}
    for rec in gs.values():
        counts['asked'] += bool(rec.get('shown'))
        h, a = rec.get('hers'), rec.get('auto')
        if isinstance(h, dict):
            counts[h.get('verdict')] = counts.get(h.get('verdict'), 0) + 1
        if isinstance(a, dict):
            counts['measured'] += 1
        for part in (h, a):
            if isinstance(part, dict) and not part.get('sent'):
                counts['refused' if part.get('refused') else 'waiting'] += 1
    return {
        'on': prefs['on'],
        'window_min': prefs['window_min'],
        'watcher': {
            'answers': why is None or why == 'no guess yet',
            'why': None if why in (None, 'no guess yet') else why,
            'window_min': (g or {}).get('window_min'),
            'guess': {'said': g['said'], 'p': g['p'], 'at': g['at']} if g else None,
        },
        'counts': counts,
    }

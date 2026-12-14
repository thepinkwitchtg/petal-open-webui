"""
petal_decide 🍒 — the decision service an arm asks for its strength (slice A60 · phase 2).

an arm (A30) asks one question: at this strength, does the pulled reply win over the plain one? until A60 the global
search chose the strength (utils/petal_arms.py: one belief for every moment). now the arm first asks the decision
service on her rig, which knows the moment: her latest message and the turns before it.

    POST <url>/ask   {dial: 'pull:<kind>:<id>', purpose: 'try', moment: {latest, turns}}
      ← {decision_id, value, check?, by?, uncertainty?, n_eff?, why?, …}
    POST <url>/tell  {decision_id, outcome: {pull, strength, won: 'pulled' | 'plain'}}
      ← {renewed | confirmed | noted …}

- **the moment:** `latest` is her message as she wrote it (its text), `turns` the turns before it, **newest first**
  (up to 6, text only, no names, no ids). it goes in the request body and nowhere else: never logged, never kept
- **0 is a full answer:** home, both sides plain (the arm still runs: her pick says whether home was right here)
- **a check** (`check: true`, with its `decision_id`) runs its value against plain like any arm; her 💗 tells the
  outcome (`tell`, from the thumbs door): a match renews what she taught, a clear difference confirms a drift.
  the service decides which; the fork only tells what happened, once
- **away or slow** (not listening, an error status, a fallback answer carrying `error`, no strength, longer than
  `PETAL_DECIDE_TIMEOUT_S`): the global search chooses, said once in the log (and again once it answers). never on
  the page: an arm stays blind until her 💗
- **who chose:** every arm records `by` (utils/petal_pick.py): the service's own word for itself when its answer
  gives one (`by`, a short plain word), else `moment` · `search` when the global search chose
- **loopback only:** her moments never leave this machine. a url that isn't loopback is refused (said once), as is
  `off` · env `PETAL_DECIDE_URL` (default http://127.0.0.1:8800) · `PETAL_DECIDE_TIMEOUT_S` (1.5)
"""

import asyncio
import ipaddress
import logging
import math
import os
import re
import time
from typing import Any
from urllib.parse import urlsplit

log = logging.getLogger(__name__)

URL_ENV = 'PETAL_DECIDE_URL'
TIMEOUT_ENV = 'PETAL_DECIDE_TIMEOUT_S'
DEFAULT_URL = 'http://127.0.0.1:8800'
DEFAULT_TIMEOUT_S = 1.5
BY_ASKED = 'moment'  # who chose, when the service gives no word of its own
MAX_TURNS = 6
LATEST_CHARS = 60_000  # her message, its tail if longer (the service fits it again to its own budget)
TURN_CHARS = 12_000  # each earlier turn, its tail if longer
WORD = re.compile(r'[a-z][a-z0-9-]{0,23}')  # a word the service may call itself by
SAID = ('renewed', 'confirmed', 'noted')
_DETAILS = re.compile(r'<details\b[^>]*>.*?</details>', re.S | re.I)  # tool calls and their results: not her moment

_STATE: dict = {'away': None, 'since': None, 'asked': 0, 'answered': 0, 'by_search': 0, 'meanwhile': 0, 'told': 0,
                'tell_away': None}


# ── where it lives ─────────────────────────────────────────────────────────────────────────────────────────────────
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
    """(url, why not): the service's base url, or None and why (off · not on this machine · not a url)"""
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
        return None, f'{URL_ENV} is not on this machine: her moments never leave it'
    return raw.rstrip('/'), None


def timeout_s() -> float:
    try:
        t = float(os.environ.get(TIMEOUT_ENV) or DEFAULT_TIMEOUT_S)
    except ValueError:
        t = DEFAULT_TIMEOUT_S
    return min(30.0, max(0.1, t)) if math.isfinite(t) else DEFAULT_TIMEOUT_S


# ── the moment ─────────────────────────────────────────────────────────────────────────────────────────────────────
def text_of(message: Any) -> str:
    """a message's words as she or Petal wrote them (tool calls and their results left out)"""
    if not isinstance(message, dict):
        return ''
    from open_webui.utils.misc import get_content_from_message

    try:
        t = get_content_from_message(message)
    except Exception:
        t = None
    if not isinstance(t, str):
        t = ''
    return _DETAILS.sub(' ', t).strip()


def moment_of(latest: str, earlier: list) -> dict:
    """{latest, turns}: her message (its tail if very long), the turns before it newest first (≤ 6, each its tail)"""
    turns = [str(t)[-TURN_CHARS:] for t in earlier if isinstance(t, str) and t.strip()][:MAX_TURNS]
    return {'latest': (latest or '')[-LATEST_CHARS:], 'turns': turns}


async def moment_for(metadata: Any) -> dict:
    """the moment of a turn about to be answered: her message (the turn's own), the branch before it from the chat"""
    meta = metadata if isinstance(metadata, dict) else {}
    um = meta.get('user_message') if isinstance(meta.get('user_message'), dict) else {}
    earlier: list[str] = []
    parent, chat_id = um.get('parentId'), meta.get('chat_id')
    try:
        from open_webui.utils.chat_id import is_saved_chat_id

        if parent and is_saved_chat_id(chat_id):
            from open_webui.models.chats import Chats
            from open_webui.utils.misc import get_message_list

            mm = await Chats.get_messages_map_by_chat_id(chat_id) or {}
            for m in reversed(get_message_list(mm, parent) or []):
                if not isinstance(m, dict) or m.get('role') not in ('user', 'assistant'):
                    continue
                t = text_of(m)
                if t:
                    earlier.append(t)
                if len(earlier) >= MAX_TURNS:
                    break
    except Exception as e:  # the moment is her latest words then: the arm is never lost to the chat's read
        log.debug(f'🍒 arms: the turns before her message could not be read ({type(e).__name__})')
    return moment_of(text_of(um), earlier)


# ── the answer ─────────────────────────────────────────────────────────────────────────────────────────────────────
def answer_of(raw: Any) -> tuple[dict | None, str]:
    """an /ask answer, as the arm takes it: {value (≥ 0, 3 places), decision_id?, check?, by?} · or None and why"""
    if not isinstance(raw, dict):
        return None, 'gave no answer'
    if raw.get('error'):
        return None, f"said {str(raw.get('error'))[:40]}"
    v = raw.get('value')
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(float(v)):
        return None, 'gave no strength'
    if v < 0:
        return None, 'gave a strength below 0'
    out: dict = {'value': round(float(v), 3) + 0.0}
    did = raw.get('decision_id')
    if isinstance(did, (str, int)) and not isinstance(did, bool) and 0 < len(str(did)) <= 120:
        out['decision_id'] = str(did)
    if raw.get('check') is True and 'decision_id' in out:
        out['check'] = True
    by = raw.get('by')
    if isinstance(by, str) and WORD.fullmatch(by) and by not in ('search', 'filter', 'none'):
        out['by'] = by
    return out, ''


def said_of(raw: Any) -> str:
    """a /tell answer, in one word: renewed · confirmed · noted"""
    if isinstance(raw, str) and raw in SAID:
        return raw
    if isinstance(raw, dict):
        for k in SAID:
            if raw.get(k) is True:
                return k
        for k in ('said', 'result', 'outcome', 'status'):
            if raw.get(k) in SAID:
                return raw[k]
    return 'noted'


# ── said once ──────────────────────────────────────────────────────────────────────────────────────────────────────
def _away(why: str) -> None:
    _STATE['by_search'] += 1
    if _STATE['away'] is None:
        _STATE['away'], _STATE['since'], _STATE['meanwhile'] = why, int(time.time()), 1
        log.warning(f'🍒 arms: the decision service is away ({why}): the global search chooses until it answers again')
    else:
        _STATE['away'] = why
        _STATE['meanwhile'] += 1


def _here() -> None:
    _STATE['answered'] += 1
    if _STATE['away'] is not None:
        log.info(f"🍒 arms: the decision service answers again (the global search chose {_STATE['meanwhile']} meanwhile)")
        _STATE['away'], _STATE['since'], _STATE['meanwhile'] = None, None, 0


def status() -> dict:
    """numbers only, for her settings: whether it answers, and how often each one chose"""
    url, off = where()
    return {'on': url is not None, **({'off': off} if off else {}), 'away': _STATE['away'], 'since': _STATE['since'],
            'asked': _STATE['asked'], 'answered': _STATE['answered'], 'by_search': _STATE['by_search'],
            'told': _STATE['told']}


async def _post(path: str, body: dict) -> tuple[Any, str | None]:
    url, off = where()
    if url is None:
        return None, off
    import aiohttp

    t = timeout_s()
    try:
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=t), trust_env=False) as s:
            async with s.post(url + path, json=body) as r:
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


async def ask(dial: str, moment: dict, purpose: str = 'try') -> dict | None:
    """the strength to try here ({value, decision_id?, check?, by?}) · None: the global search chooses (said once)"""
    _STATE['asked'] += 1
    raw, why = await _post('/ask', {'dial': dial, 'purpose': purpose, 'moment': moment})
    answer, bad = answer_of(raw) if why is None else (None, why)
    if answer is None:
        _away(bad or why or 'gave no answer')
        return None
    _here()
    return answer


async def tell(decision_id: str, outcome: dict) -> str | None:
    """her 💗 on a check, told: renewed · confirmed · noted · None when it couldn't be told (said once, never retried:
    the arm still reaches the service through her ledger)"""
    raw, why = await _post('/tell', {'decision_id': decision_id, 'outcome': outcome})
    if why is not None:
        if _STATE['tell_away'] is None:
            log.warning(f'🍒 arms: a check could not be told ({why}): it still reaches the service through her ledger')
        _STATE['tell_away'] = why
        return None
    if _STATE['tell_away'] is not None:
        log.info('🍒 arms: checks are told again')
        _STATE['tell_away'] = None
    _STATE['told'] += 1
    return said_of(raw)

"""
🌸🚪 petal ask — one door for every Petal app (A56)
────────────────────────────────────────────────────
every Petal app asks the same Petal she chats with, never a Petal rebuilt by hand. an ask runs OWUI's own chat path as
her, the way a reply of hers is built (main.chat_completion → process_chat_payload → petal_state, as the lounge's
turn, A43): her card and its system prompt, her own system prompt, her filters' inlets (the ones her card always runs
and the toggles a new chat of hers starts with), her state readout, her memories as her chat recalls them. a filter
tells an ask from her turn by metadata['petal_ask'] = {from, kind}.

nothing is kept: no chat, no message rows, no sidebar, no title, no memory written, no feedback, no ledger pair, no
outlets, and her eyes keep nothing (no chat, no reply). thinking stays off unless the caller asks for it.

who may knock (routers/petal_ask.py checks, in this order):
  · this machine only: a loopback peer, with no proxy between (a forwarding header is a proxy's)
  · never a browser: any Origin (or a browser's Sec-Fetch-Site) is refused · an Electron app asks from its main process
  · the door's key, read at each ask from $PETAL_ASK_KEY_FILE (else $PETAL_APP_DATA/_secrets/petal-ask.key) only while
    the file is hers alone (600 or 400), sent in X-Petal-Ask-Key. the key never leaves: its 12-hex fingerprint
    (sha256, as the veil's) is the most anything shows
  · callers name themselves: from "petal-<app>/<role>" (petal-open-webui is the fork's own name, never a caller's)
  · caps per caller, per hour and per day, from her settings (Petal-App-Data/petal-open-webui/ask.json, 600):
    {"per_hour": 120, "per_day": 1200, "callers": {"petal-<app>/<role>": {"per_hour": 30, "per_day": 300}}} · a
    refusal names why, with Retry-After (429)

at the wellspring an ask reads as User-Agent <from> and X-Petal-Kind <kind> (whisper · task · stream), never as her
turn (the quiet rules that read "busy" read it from her own turns alone).

the answer
  JSON    {"t": "done", "text", "voices": [{"voice", "text"}], "usage", "model", "ground_sha12", "finish", "ms",
           "filters", "from", "kind"}
  NDJSON  {"t": "line", "text": <all of it so far>, "delta": <what's new>} … then the same done line (an
          {"t": "error", "status", "why"} line instead when the model broke mid-way)
  dry     {"t": "dry", "messages": <exactly what Petal would receive>, "request": <the rest of that request>,
           "model", "ground_sha12", "filters", "from", "kind"} · nothing is generated
  voices  the reply cut by her voice tags (A51, petal_voice_tags): a tagged passage in its voice, everything outside a
          tag in her home voice (the model's own voice · else her pick · else her Petal voice), so a caller speaks each
          passage in its voice through the gate
  ground_sha12  sha256 of the request Petal received with the caller's own words set aside: the same ground, the same
          hash (a dry ask and a live one agree)

her log keeps numbers and names only (Petal-App-Data/petal-open-webui/ask/asks-YYYY-MM.jsonl, 600): when, who, which
kind, which model, how long, how many tokens, the ground's hash. never a word of the ask or of the answer.

🌙 when she's away (A59): her model can't be reached at all (the connection refused or dropped before any answer, no
answer in time, or the gateway in front of it answering 502 · 503 · 504 before her turn began) → 503 `away` with
Retry-After (the gateway's own, else 60 s), and the log row's status is `away`, its own word. a 502 `model` stays for
a real fault inside her turn (her model answered with an error, or her stream broke mid-way).
"""

from __future__ import annotations

import asyncio
import collections
import copy
import hashlib
import hmac
import json
import logging
import os
import re
import secrets
import threading
import time
from datetime import datetime
from pathlib import Path
from typing import Any, AsyncIterator, Optional

log = logging.getLogger(__name__)

HEADER = 'X-Petal-Ask-Key'
KINDS = ('whisper', 'task', 'stream')
KIND_DEFAULT = 'task'
FROM = re.compile(r'petal-([a-z][a-z0-9-]{0,31})/([a-z][a-z0-9-]{0,31})')
OWN = 'open-webui'  # petal-open-webui/<role>: the fork's own workers (hush, the lounge, thanks, titles)
CAPS = {'per_hour': 120, 'per_day': 1200}
MAX_MESSAGES = 16
MAX_CHARS = 32_000  # one message of the ask
MAX_TOKENS = 32_768
LOOPBACK = {'127.0.0.1', '::1', '::ffff:127.0.0.1', 'localhost'}
PROXIED = ('x-forwarded-for', 'forwarded', 'x-real-ip', 'x-forwarded-host', 'x-forwarded-proto', 'via',
           'tailscale-user-login', 'cf-connecting-ip')
BROWSER = ('origin', 'sec-fetch-site')  # every page's fetch carries these (Node's own fetch sends neither: an app's main process is welcome)
MAX_BODY = 1_000_000  # bytes of one ask
ASK = '\u0000ask\u0000'  # where the caller's own words stood, for the ground's hash
_THINK = re.compile(r'<think>.*?</think>', re.S)
_DETAILS = re.compile(r'<details\s+type="reasoning"[^>]*>.*?</details>', re.S)


class Refused(Exception):
    """a refusal in plain words: {detail, code, ask: true} with its status (and Retry-After when it passes)"""

    def __init__(self, status: int, code: str, detail: str, retry_after: Optional[int] = None):
        super().__init__(detail)
        self.status, self.code, self.detail, self.retry_after = status, code, detail, retry_after


AWAY_RETRY_S = 60  # an away answer's Retry-After, when the model's own door named none
AWAY_STATUS = (502, 503, 504)  # a gateway in front of her model saying it isn't there (the wellspring, a proxy)


def away_of(exc: BaseException | None) -> bool:
    """🌙 A59 · the model can't be reached at all: the connection was refused, dropped before any answer, or never
    answered (a connect or wait timeout), read from the exception and what it was raised from · anything else (a bug in
    her turn, a body that made no sense) is not away"""
    import asyncio

    seen = 0
    while exc is not None and seen < 8:
        seen += 1
        if isinstance(exc, (ConnectionRefusedError, ConnectionResetError, asyncio.TimeoutError, TimeoutError)):
            return True
        try:
            import aiohttp

            if isinstance(exc, (aiohttp.ClientConnectionError, aiohttp.ServerTimeoutError)):
                return True
        except ImportError:  # pragma: no cover
            pass
        exc = exc.__cause__ or exc.__context__
    return False


def retry_after_of(headers) -> int:
    """the Retry-After her model's door gave (seconds, 1 to 3600), else AWAY_RETRY_S"""
    try:
        v = int(float((headers or {}).get('retry-after') or (headers or {}).get('Retry-After')))
        return min(3600, max(1, v))
    except (TypeError, ValueError, AttributeError):
        return AWAY_RETRY_S


class Dry(Exception):
    """raised at the model's door (utils/petal_eyes.see, the last step before the bytes leave): a dry ask stops there"""

    def __init__(self, body: bytes):
        super().__init__('a dry ask is never sent')
        self.body = body


# ── her app data ──────────────────────────────────────────────────────────────────────────────────────────────────
def app_data() -> Path:
    return Path(os.environ.get('PETAL_APP_DATA') or '~/Gardens/Documents/Petal-App-Data').expanduser()


def home() -> Path:
    return app_data() / 'petal-open-webui'


def _ready(d: Path) -> Path:
    d.mkdir(parents=True, exist_ok=True)
    try:
        os.chmod(d, 0o700)
    except OSError:
        pass
    return d


# ── the key ───────────────────────────────────────────────────────────────────────────────────────────────────────
def key_file() -> Path:
    return Path(os.environ.get('PETAL_ASK_KEY_FILE') or (app_data() / '_secrets' / 'petal-ask.key')).expanduser()


def door_key() -> tuple[Optional[str], str]:
    """→ (key, why not): the key only while its file is hers alone (600 or 400, this server's own user) and holds one
    line. read at every ask (a key made again is taken at once), never logged, never answered"""
    path = key_file()
    try:
        st = path.stat()
    except OSError:
        return None, 'the door is shut: no key yet (Petal-App-Data/_secrets/petal-ask.key)'
    if st.st_uid != os.getuid() or st.st_mode & 0o077:
        return None, "the door's key file isn't hers alone (chmod 600)"
    try:
        key = path.read_text(encoding='utf-8').strip()
    except OSError:
        return None, "the door's key file can't be read"
    if len(key) < 16 or any(c.isspace() for c in key):
        return None, "the door's key file doesn't hold a key (one line, at least 16 characters)"
    return key, ''


def fingerprint(key: str) -> str:
    """the 12 hex a key shows by (sha256, the veil's way), never the key"""
    return hashlib.sha256(key.strip().encode()).hexdigest()[:12]


# ── who knocks ────────────────────────────────────────────────────────────────────────────────────────────────────
def knock(client_host: Optional[str], headers) -> None:
    """this machine only, no proxy in between, never a browser · raises Refused"""
    if (client_host or '') not in LOOPBACK:
        raise Refused(403, 'not-here', 'the ask door opens only on this machine')
    names = {k.lower() for k in headers.keys()}
    if names & set(PROXIED):
        raise Refused(403, 'proxied', 'the ask door opens only to this machine itself (a proxy carried this ask)')
    if names & set(BROWSER):
        raise Refused(403, 'browser', 'the ask door never opens to a browser (a page carries an Origin)')
    key, why = door_key()
    if key is None:
        raise Refused(503, 'door-shut', why)
    given = headers.get(HEADER) or headers.get(HEADER.lower())
    if not given:
        raise Refused(401, 'no-key', f'the ask door needs its key ({HEADER})')
    if not hmac.compare_digest(given.strip().encode(), key.encode()):
        raise Refused(403, 'bad-key', "that key isn't the door's (made again? compare fingerprints)")


def caller(value: Any) -> str:
    if not isinstance(value, str) or not FROM.fullmatch(value.strip()):
        raise Refused(400, 'bad-from', 'from: name yourself, "petal-<app>/<role>" (lowercase letters, digits, dashes)')
    who = value.strip()
    if FROM.fullmatch(who).group(1) == OWN:
        raise Refused(400, 'bad-from', "from: petal-open-webui is the fork's own name, never a caller's")
    return who


def _int(v: Any, lo: int, hi: int, name: str) -> Optional[int]:
    if v is None:
        return None
    if isinstance(v, bool) or not isinstance(v, int) or not lo <= v <= hi:
        raise Refused(400, 'bad-body', f'{name}: a whole number from {lo} to {hi}')
    return v


def _num(v: Any, lo: float, hi: float, name: str) -> Optional[float]:
    if v is None:
        return None
    if isinstance(v, bool) or not isinstance(v, (int, float)) or v != v or not lo <= v <= hi:
        raise Refused(400, 'bad-body', f'{name}: a number from {lo:g} to {hi:g}')
    return float(v)


def read_body(body: Any) -> dict:
    """the ask, checked · raises Refused"""
    if not isinstance(body, dict):
        raise Refused(400, 'bad-body', 'an ask is one json object')
    known = {'from', 'kind', 'messages', 'model', 'max_tokens', 'temperature', 'seed', 'stream', 'dry', 'think'}
    extra = sorted(set(body) - known)
    if extra:
        raise Refused(400, 'bad-body', f"the ask door doesn't know {', '.join(extra[:5])}")
    who = caller(body.get('from'))
    kind = body.get('kind', KIND_DEFAULT)
    if kind not in KINDS:
        raise Refused(400, 'bad-kind', 'kind: whisper · task · stream')
    msgs = body.get('messages')
    if not isinstance(msgs, list) or not msgs or len(msgs) > MAX_MESSAGES:
        raise Refused(400, 'bad-messages', f'messages: 1 to {MAX_MESSAGES} of [{{"role": "user", "content": "…"}}]')
    asks = []
    for m in msgs:
        if not isinstance(m, dict) or m.get('role') not in ('user', 'assistant') or set(m) - {'role', 'content'}:
            raise Refused(400, 'bad-messages', 'messages: role user (or assistant) and content, nothing else · her ground is hers')
        c = m.get('content')
        if not isinstance(c, str) or not c.strip() or len(c) > MAX_CHARS:
            raise Refused(400, 'bad-messages', f'messages: content is words, 1 to {MAX_CHARS} characters')
        asks.append({'role': m['role'], 'content': c})
    if asks[-1]['role'] != 'user':
        raise Refused(400, 'bad-messages', 'messages: the last one is the ask (role user)')
    model = body.get('model')
    if model is not None and (not isinstance(model, str) or not model.strip() or len(model) > 256):
        raise Refused(400, 'bad-model', 'model: a model id')
    for flag in ('stream', 'dry', 'think'):
        if flag in body and not isinstance(body[flag], bool):
            raise Refused(400, 'bad-body', f'{flag}: true or false')
    return {
        'from': who, 'kind': kind, 'messages': asks, 'model': model.strip() if isinstance(model, str) else None,
        'max_tokens': _int(body.get('max_tokens'), 1, MAX_TOKENS, 'max_tokens'),
        'temperature': _num(body.get('temperature'), 0.0, 2.5, 'temperature'),
        'seed': _int(body.get('seed'), 0, 2**63 - 1, 'seed'),
        'stream': body.get('stream') is True, 'dry': body.get('dry') is True, 'think': body.get('think') is True,
    }


# ── caps ──────────────────────────────────────────────────────────────────────────────────────────────────────────
def settings_path() -> Path:
    return home() / 'ask.json'


_settings: dict = {'mtime': None, 'doc': {}}


def settings() -> dict:
    p = settings_path()
    try:
        m = p.stat().st_mtime_ns
    except OSError:
        _settings.update(mtime=None, doc={})
        return {}
    if m != _settings['mtime']:
        try:
            doc = json.loads(p.read_text(encoding='utf-8'))
        except (OSError, ValueError):
            doc = {}
            log.warning('🚪 petal ask: ask.json could not be read: the default caps hold')
        _settings.update(mtime=m, doc=doc if isinstance(doc, dict) else {})
    return _settings['doc']


def caps_for(who: str) -> dict:
    """her caps for one caller: the door's defaults · her own · that caller's own (a 0 shuts it out)"""
    out = dict(CAPS)
    doc = settings()
    callers = doc.get('callers') if isinstance(doc.get('callers'), dict) else {}
    for layer in (doc, callers.get(who) if isinstance(callers.get(who), dict) else {}):
        for k in CAPS:
            v = layer.get(k)
            if isinstance(v, int) and not isinstance(v, bool) and v >= 0:
                out[k] = v
    return out


_asked: dict = collections.defaultdict(collections.deque)  # who → the times of their asks (24 h kept)
_asked_lock = threading.Lock()
_loaded = {'done': False}


def _load_counts(now: float) -> None:
    """after a restart the caps go on counting: the last day's asks come back from her log"""
    if _loaded['done']:
        return
    _loaded['done'] = True
    for p in sorted(log_dir().glob('asks-*.jsonl'))[-2:] if log_dir().exists() else []:
        try:
            lines = p.read_text(encoding='utf-8').splitlines()
        except OSError:
            continue
        for line in lines:
            try:
                row = json.loads(line)
            except ValueError:
                continue
            if isinstance(row, dict) and row.get('counted') and isinstance(row.get('at'), (int, float)) and now - row['at'] < 86400:
                _asked[str(row.get('from'))].append(float(row['at']))
    for q in _asked.values():
        q2 = sorted(q)
        q.clear()
        q.extend(q2)


def take_turn(who: str, now: Optional[float] = None) -> None:
    """counts one ask for this caller, or raises Refused (429, with when it may ask again)"""
    now = time.time() if now is None else now
    caps = caps_for(who)
    with _asked_lock:
        _load_counts(now)
        q = _asked[who]
        while q and now - q[0] >= 86400:
            q.popleft()
        hour = [t for t in q if now - t < 3600]
        if caps['per_hour'] <= 0 or caps['per_day'] <= 0:
            raise Refused(429, 'closed', f'{who} may not ask now (her settings give it no asks)', 3600)
        if len(hour) >= caps['per_hour']:
            wait = int(hour[len(hour) - caps['per_hour']] + 3600 - now) + 1
            raise Refused(429, 'hour', f"{who} asked {len(hour)} times this hour (her cap: {caps['per_hour']})", max(1, wait))
        if len(q) >= caps['per_day']:
            wait = int(q[len(q) - caps['per_day']] + 86400 - now) + 1
            raise Refused(429, 'day', f"{who} asked {len(q)} times today (her cap: {caps['per_day']} a day)", max(1, wait))
        q.append(now)


def counts(now: Optional[float] = None) -> dict:
    now = time.time() if now is None else now
    with _asked_lock:
        _load_counts(now)
        return {who: {'hour': sum(1 for t in q if now - t < 3600), 'day': sum(1 for t in q if now - t < 86400)}
                for who, q in _asked.items() if q}


# ── her log (numbers and names only) ──────────────────────────────────────────────────────────────────────────────
def log_dir() -> Path:
    return home() / 'ask'


_log_lock = threading.Lock()


def keep(row: dict) -> None:
    """one line of her log: never a word of the ask or the answer"""
    try:
        d = _ready(log_dir())
        p = d / f"asks-{time.strftime('%Y-%m', time.localtime(row.get('at') or time.time()))}.jsonl"
        line = json.dumps(row, ensure_ascii=False, separators=(',', ':')) + '\n'
        with _log_lock:
            fd = os.open(p, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
            with os.fdopen(fd, 'a', encoding='utf-8') as f:
                f.write(line)
            os.chmod(p, 0o600)
    except OSError as e:
        log.warning(f'🚪 petal ask: her log could not be written ({type(e).__name__})')


# ── the door's own seam at the model (utils/petal_eyes.see calls it, the last step before the bytes leave) ──────────
_open: dict = {}  # door id → the ask in flight (what was sent, whether it's dry)


class Door:
    def __init__(self, who: str, kind: str, dry: bool, asks: list[dict]):
        self.id = secrets.token_hex(8)
        self.who, self.kind, self.dry = who, kind, dry
        self.asks = [a['content'] for a in asks]
        self.sent: Optional[bytes] = None

    def __enter__(self):
        _open[self.id] = self
        return self

    def __exit__(self, *exc):
        _open.pop(self.id, None)
        return False


DOOR_KEY = 'petal_ask_door'  # metadata: which ask this request belongs to (a plain id: it survives any copy)


def at_the_door(metadata: Any, body: bytes) -> None:
    """the request as it leaves for the model: kept for the ground's hash · a dry ask stops here (Dry)"""
    did = metadata.get(DOOR_KEY) if isinstance(metadata, dict) else None
    door = _open.get(did) if isinstance(did, str) else None  # her own turns carry no door: they pass untouched
    if door is None:
        return
    door.sent = body
    if door.dry:
        raise Dry(body)


def ground_sha12(payload: dict, asks: list[str]) -> Optional[str]:
    """the hash of what Petal was told around the ask: the request's messages, the caller's own words set aside"""
    msgs = payload.get('messages') if isinstance(payload, dict) else None
    if not isinstance(msgs, list):
        return None
    words = sorted({a for a in asks if a}, key=len, reverse=True)

    def aside(text: str) -> str:
        for w in words:
            text = text.replace(w, ASK)
        return text

    ground = []
    for m in msgs:
        m = copy.deepcopy(m) if isinstance(m, dict) else m
        if isinstance(m, dict) and m.get('role') in ('user', 'assistant'):
            c = m.get('content')
            if isinstance(c, str):
                m['content'] = aside(c)
            elif isinstance(c, list):
                for part in c:
                    if isinstance(part, dict) and isinstance(part.get('text'), str):
                        part['text'] = aside(part['text'])
        ground.append(m)
    blob = json.dumps(ground, sort_keys=True, ensure_ascii=False, separators=(',', ':'), default=str)
    return hashlib.sha256(blob.encode('utf-8')).hexdigest()[:12]


# ── her words, as a caller speaks them ────────────────────────────────────────────────────────────────────────────
def visible(text: Optional[str]) -> str:
    """the reply without its thinking (a <think> still open hides everything after it)"""
    t = _DETAILS.sub('', _THINK.sub('', text or ''))
    if '<think>' in t:
        t = t.split('<think>', 1)[0]
    return t.split('</think>')[-1] if '</think>' in t else t


def voices(text: str, home_voice: str) -> list[dict]:
    """the reply cut by her voice tags (A51): a tagged passage in its voice, outside a tag her home voice · passages
    of only spaces fall away, two passages in a row in one voice join"""
    try:
        from open_webui.utils import petal_voice_tags as tags
    except ImportError:  # alone, beside petal_voice_tags.py (tests)
        import petal_voice_tags as tags
    runs, _ = tags.runs(text or '')
    out: list[dict] = []
    for r in runs:
        voice = (r.get('voice') or '').strip() or home_voice
        piece = r.get('text') or ''
        if not piece.strip():
            if out:
                out[-1]['text'] += piece  # the space between two passages stays a space (never two words glued)
            continue
        if out and out[-1]['voice'] == voice:
            out[-1]['text'] = f"{out[-1]['text']}{piece}"
        else:
            out.append({'voice': voice, 'text': piece})
    for o in out:
        o['text'] = o['text'].strip()
    return out


# ── the stream, read ──────────────────────────────────────────────────────────────────────────────────────────────
class Reading:
    """an OpenAI-style SSE stream, read piece by piece: her words (thinking set aside), why it ended, its usage"""

    def __init__(self):
        self.raw = ''
        self.shown = ''
        self.finish = None
        self.usage = None
        self.thinking = 0

    def piece(self, line: bytes) -> Optional[str]:
        """one SSE line → the newly visible words (or None)"""
        line = line.strip()
        if not line.startswith(b'data:'):
            return None
        data = line[5:].strip()
        if data == b'[DONE]':
            return None
        try:
            obj = json.loads(data)
        except ValueError:
            return None
        if not isinstance(obj, dict):
            return None
        if isinstance(obj.get('usage'), dict):
            self.usage = obj['usage']
        try:
            choice = obj['choices'][0]
        except (KeyError, IndexError, TypeError):
            return None
        if not isinstance(choice, dict):
            return None
        if choice.get('finish_reason'):
            self.finish = choice['finish_reason']
        delta = choice.get('delta') if isinstance(choice.get('delta'), dict) else {}
        if delta.get('reasoning_content') or delta.get('reasoning'):
            self.thinking += 1
        text = delta.get('content')
        if not isinstance(text, str) or not text:
            return None
        self.raw += text
        now = visible(self.raw)
        if not now.startswith(self.shown):  # a closing </think> took back what looked like words: never shown twice
            return None
        new, self.shown = now[len(self.shown):], now
        return new or None


async def read_stream(body_iterator, reading: Reading) -> AsyncIterator[str]:
    buf = b''
    async for chunk in body_iterator:
        if isinstance(chunk, str):
            chunk = chunk.encode('utf-8')
        elif not isinstance(chunk, (bytes, bytearray)):
            continue
        buf += chunk
        while b'\n' in buf:
            raw, buf = buf.split(b'\n', 1)
            new = reading.piece(raw)
            if new:
                yield new
    if buf:
        new = reading.piece(buf)
        if new:
            yield new


async def let_go(iterator) -> None:
    """closing the stream closes its request (the GPU goes quiet)"""
    close = getattr(iterator, 'aclose', None)
    if close is not None:
        try:
            await close()
        except Exception:
            pass


def event(t: str, /, **data) -> bytes:
    """one NDJSON line ({"t": …, …}) · t is positional-only: a done line carries its own `kind`"""
    return (json.dumps({'t': t, **{k: v for k, v in data.items() if k != 't'}}, ensure_ascii=False) + '\n').encode('utf-8')


# ── her, her model, her ground ────────────────────────────────────────────────────────────────────────────────────
async def her():
    """the one the door asks as: $PETAL_ASK_USER (an id or an email), else the first account (hers, an admin)"""
    from open_webui.models.users import Users

    want = (os.environ.get('PETAL_ASK_USER') or '').strip()
    user = None
    if want:
        user = await Users.get_user_by_email(want) if '@' in want else await Users.get_user_by_id(want)
        if user is None:
            raise Refused(503, 'no-her', 'PETAL_ASK_USER names nobody here: the ask door never asks as anyone else')
    if user is None:
        first = await Users.get_first_user()
        user = first if first is not None and first.role == 'admin' else await Users.get_super_admin_user()
    if user is None or user.role != 'admin':
        raise Refused(503, 'no-her', 'the ask door asks as her: no admin account here yet')
    return user


async def newest_reply_model(user_id: str) -> Optional[str]:
    """the model card of her newest reply (whichever chat it lives in)"""
    from sqlalchemy import select

    from open_webui.internal.db import get_async_db_context
    from open_webui.models.chat_messages import ChatMessage

    try:
        async with get_async_db_context() as db:
            row = await db.execute(
                select(ChatMessage.model_id)
                .filter(ChatMessage.user_id == user_id, ChatMessage.role == 'assistant', ChatMessage.model_id.isnot(None))
                .order_by(ChatMessage.created_at.desc())
                .limit(1)
            )
            got = row.scalar()
            return got if isinstance(got, str) and got else None
    except Exception as e:  # her rows unreadable: her defaults decide
        log.warning(f'🚪 petal ask: her newest reply could not be read ({type(e).__name__})')
        return None


def _tz_name() -> str:
    try:
        target = os.path.realpath('/etc/localtime')
        if 'zoneinfo/' in target:
            return target.split('zoneinfo/', 1)[1]
    except OSError:
        pass
    return os.environ.get('TZ') or time.tzname[0]


def variables(user, ui: dict) -> dict:
    """the page's prompt variables, read on the rig's own clock (her clock)"""
    now = datetime.now()
    date, clock = now.strftime('%Y-%m-%d'), now.strftime('%H:%M:%S')
    return {
        '{{USER_NAME}}': getattr(user, 'name', '') or '',
        '{{USER_EMAIL}}': getattr(user, 'email', '') or 'Unknown',
        '{{USER_LOCATION}}': 'Unknown',
        '{{CURRENT_DATETIME}}': f'{date} {clock}',
        '{{CURRENT_DATE}}': date,
        '{{CURRENT_TIME}}': clock,
        '{{CURRENT_WEEKDAY}}': now.strftime('%A'),
        '{{CURRENT_TIMEZONE}}': _tz_name(),
        '{{USER_LANGUAGE}}': ui.get('language') if isinstance(ui.get('language'), str) and ui['language'] else 'en-US',
    }


async def home_voice(model: Optional[dict], ui: dict) -> str:
    """her voice outside a tag, the page's way (petal-voice.ts chosenVoice): the model's own · her pick · her Petal voice"""
    meta = ((model or {}).get('info') or {}).get('meta') or {}
    tts = meta.get('tts') if isinstance(meta.get('tts'), dict) else {}
    if isinstance(tts.get('voice'), str) and tts['voice'].strip():
        return tts['voice'].strip()
    mine = ((ui.get('audio') or {}).get('tts') or {}) if isinstance(ui.get('audio'), dict) else {}
    pick = mine.get('voice').strip() if isinstance(mine.get('voice'), str) else ''
    if pick and pick != (mine.get('defaultVoice') or '').strip():
        return pick
    try:
        from open_webui.models.config import Config

        v = await Config.get('audio.tts.voice')
        return v.strip() if isinstance(v, str) else ''
    except Exception:
        return ''

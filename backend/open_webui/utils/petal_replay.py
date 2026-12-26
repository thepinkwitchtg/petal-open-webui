"""
petal_replay 🔁 — every reply can be replayed (A62)

a reply's first request is the one that can be sent again, the same bytes on the same seed:

- **a seed, always.** a reply asked without a seed gets one drawn here (31 bits, at random) right before it leaves,
  so vLLM samples it from a seed that is known. a seed the request already carries (her params, a pick's side) is
  never replaced
- **the stamp.** `petal_replay {seed, model, params, wore, request_sha, drawn}` on the reply, written once and kept by
  the rig over a page's save (models/chats.py PETAL_STAMPS): the seed · the served name the request asked for · the
  sampling params as sent · what it wore (A60's pull) · the request's sha256 (the hash her eyes and the wellspring
  keep for the same bytes) · whether the seed was drawn here
- **the request, kept private.** the exact bytes sent (the rendered system prompt with its dynamic parts, the messages
  as sent, tools and steer as sent) in `Petal-App-Data/petal-open-webui/replay/<request_sha>.json` (700/600): never in
  the chat db, never leaving the rig. beside it `<request_sha>.runs.jsonl`: what vLLM wrote the first time (raw, before
  OWUI shaped it) and every replay since
- **replay on…** (admin): each served name she picks (the base, a worn adapter) is sent the same bytes, only `model`
  changed for another name, one at a time and alone: it waits until vLLM is quiet (nothing running or waiting), the
  launcher isn't tucking her in and no reply of OWUI's is being written, for a quiet stretch. nothing is ever added to
  the chat or its path. a replay on the same model says whether it matched exactly, or how far it went before parting
- **keep** (Settings → 🌸 Petal, `petalReplay.keep_days`): empty keeps everything (her gold); a number lets requests
  older than that many days go, with what came back from them
- temp chats, tasks, the ask door: never kept, never stamped (contract 0)

a replay names itself at the wellspring (`User-Agent: petal-open-webui/replay`, `X-Petal-Kind: test`,
`X-Petal-Try: replay`): a test, never her turn, never training data. quiet is read from vLLM's numbers beside the
connection (`/metrics`, or `$PETAL_REPLAY_METRICS_URL`, loopback only), the wellspring's in-flight list
(`/__wellspring/inflight`), the launcher's gentle stop and OWUI's own running replies. knobs: `PETAL_REPLAY` (on|off) ·
`PETAL_REPLAY_QUIET_S` (3) · `PETAL_REPLAY_POLL_S` (1) · `PETAL_REPLAY_PATIENCE_S` (6 h).
"""

from __future__ import annotations

import asyncio
import copy
import difflib
import fcntl
import hashlib
import json
import logging
import math
import os
import re
import secrets
import tempfile
import threading
import time
import uuid
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Optional

from open_webui.utils import petal_home
from open_webui.utils import petal_persona  # 🪪 A-ECHO
from open_webui.utils.chat_id import is_saved_chat_id

log = logging.getLogger(__name__)

SLOT = 'petal_replay'  # the reply's stamp (and, empty, the sign that a request is a reply's first one)
DRAWN = 'petal_replay_drawn'  # she asked for no seed: drawn here (ensure_seed) or by her pick's second side (dress)
SETTING = 'petalReplay'  # her setting: {keep_days: number | null}
SEED_BITS = 31
KEEP_RANGE = (1, 36500)  # days she may type
MAX_SERVED = 8  # names one press may ask for
KEPT_JOBS = 200  # replays the panel can still see in memory (the runs file keeps them all)
QUIET_S = float(os.getenv('PETAL_REPLAY_QUIET_S') or 3)  # vLLM stays quiet this long before a replay goes
POLL_S = float(os.getenv('PETAL_REPLAY_POLL_S') or 1)
PATIENCE_S = float(os.getenv('PETAL_REPLAY_PATIENCE_S') or 6 * 3600)  # then a waiting replay says it gave up
PRUNE_EVERY_S = 3600
CALLER = 'petal-open-webui/replay'
HEAD_BYTES = 4096  # a record's head (everything but the body) fits in this
_SHA = re.compile(r'^[0-9a-f]{64}$')
_DETAILS = re.compile(r'<details\b[^>]*>.*?</details>', re.S | re.I)  # her reasoning folds, never counted as words
_UID = re.compile(r'"user_id": "([^"\\]{1,128})"')
NOT_PARAMS = frozenset(
    {
        'model', 'messages', 'stream', 'stream_options', 'seed', 'tools', 'tool_choice', 'parallel_tool_calls',
        'functions', 'function_call', 'vllm_xargs', 'user', 'metadata', 'prompt', 'input',
    }
)


def on() -> bool:
    return (os.getenv('PETAL_REPLAY') or 'on').strip().lower() not in ('off', '0', 'false', 'no')


def home() -> Path:
    return petal_home.home() / 'replay'


def valid_sha(sha: Any) -> bool:
    return isinstance(sha, str) and bool(_SHA.match(sha))


def _is_int(v: Any) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


# ── her setting ────────────────────────────────────────────────────────────────────────────────────────────────────
def keep_days_of(user) -> Optional[int]:
    """her `petalReplay.keep_days`: a whole number of days, or None (keep everything: her gold)"""
    try:
        ui = (user.settings.ui if getattr(user, 'settings', None) else None) or {}
    except Exception:
        ui = {}
    raw = ui.get(SETTING) if isinstance(ui, dict) else None
    d = raw.get('keep_days') if isinstance(raw, dict) else None
    if isinstance(d, (int, float)) and not isinstance(d, bool) and math.isfinite(d) and d >= KEEP_RANGE[0]:
        return int(min(round(d), KEEP_RANGE[1]))
    return None


# ── at the send (routers/openai.py) ────────────────────────────────────────────────────────────────────────────────
def is_first(metadata: Any) -> bool:
    """a saved chat's reply, on its first request (its stamp still empty)"""
    slot = metadata.get(SLOT) if isinstance(metadata, dict) else None
    return isinstance(slot, dict) and not slot and is_saved_chat_id(metadata.get('chat_id'))


def ensure_seed(metadata: Any, payload: Any) -> None:
    """a reply sent without a seed gets one drawn here (her own seed, a pick side's, is never replaced)"""
    try:
        if not on() or not is_first(metadata) or not isinstance(payload, dict):
            return
        if payload.get('seed') is not None:
            return
        payload['seed'] = secrets.randbelow(2**SEED_BITS)
        metadata[DRAWN] = True
    except Exception as e:  # a seed never costs her the reply
        log.warning(f'🔁 petal replay: no seed drawn ({e!r})')


def params_of(payload: dict) -> dict:
    """the sampling params as sent: every top-level key that isn't the conversation, the seed or the plumbing"""
    return {k: copy.deepcopy(v) for k, v in payload.items() if k not in NOT_PARAMS} if isinstance(payload, dict) else {}


def path_of(request_url: str, url: str) -> str:
    u = (url or '').rstrip('/')
    return request_url[len(u):] if u and request_url.startswith(u) else '/chat/completions'


def keep(metadata: Any, payload: Any, body: bytes, *, url_idx: Any, url: str, request_url: str, user=None,
         direct: bool = True) -> Optional[str]:
    """the reply's stamp, filled in place once (the dict is shared with the saves), and its request kept on the rig ·
    → the request's sha256 when this request is the one kept, else None · never raises"""
    try:
        if not on() or not direct or not is_first(metadata) or not isinstance(payload, dict) or not isinstance(body, bytes):
            return None
        if not _is_int(url_idx):
            return None
        sha = hashlib.sha256(body).hexdigest()
        wore = metadata.get('petal_wore')
        stamp = {
            'seed': payload.get('seed'),
            'model': payload.get('model'),
            'params': params_of(payload),
            'wore': copy.deepcopy(wore) if isinstance(wore, dict) and wore else None,
            'request_sha': sha,
            'drawn': bool(metadata.get(DRAWN)),
        }
        metadata[SLOT].update(stamp)
        record = {
            'v': 1,
            'request_sha': sha,
            'at': round(time.time(), 3),
            'user_id': getattr(user, 'id', None),
            'chat_id': str(metadata.get('chat_id')),
            'message_id': metadata.get('message_id'),
            'url_idx': url_idx,
            'path': path_of(request_url, url),
            'model': stamp['model'],
            'stream': bool(payload.get('stream')),
            'seed': stamp['seed'],
            'drawn': stamp['drawn'],
            'params': stamp['params'],
            'wore': stamp['wore'],
            'body': body.decode('utf-8'),  # the exact bytes, as text: encoded again they are what was sent
        }
        _spawn_thread(_write_record, record, keep_days_of(user))
        return sha
    except Exception as e:
        log.warning(f'🔁 petal replay: the request went unkept ({e!r})')
        return None


def stamp_message(message: dict, metadata: Any) -> dict:
    """a stream message (routers/petal_lounge.py) wears its stamp like any reply"""
    slot = metadata.get(SLOT) if isinstance(metadata, dict) else None
    if isinstance(slot, dict) and slot:
        message[SLOT] = dict(slot)
    return message


# ── on disk ────────────────────────────────────────────────────────────────────────────────────────────────────────
_pending: set = set()
_write_lock = threading.Lock()
_pruned_at: dict = {}  # user_id → when her keep last ran


def _spawn_thread(fn, *args) -> None:
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        fn(*args)
        return
    task = loop.create_task(asyncio.to_thread(fn, *args))
    _pending.add(task)
    task.add_done_callback(_pending.discard)


def _home_dir() -> Path:
    d = home()
    d.mkdir(parents=True, exist_ok=True)
    os.chmod(d, 0o700)
    return d


def record_path(sha: str) -> Path:
    return home() / f'{sha}.json'


def runs_path(sha: str) -> Path:
    return home() / f'{sha}.runs.jsonl'


def _write_record(record: dict, keep_days: Optional[int]) -> None:
    """written once: a request already kept (the same bytes) stays as it is"""
    try:
        d = _home_dir()
        p = d / f'{record["request_sha"]}.json'
        if not p.exists():
            fd, tmp = tempfile.mkstemp(dir=d, prefix='.replay-', suffix='.tmp')
            try:
                with os.fdopen(fd, 'w', encoding='utf-8') as f:
                    json.dump(record, f, ensure_ascii=False)  # its head first, the body last (HEAD_BYTES reads the head)
                os.chmod(tmp, 0o600)
                os.replace(tmp, p)
            except BaseException:
                try:
                    os.unlink(tmp)
                except OSError:
                    pass
                raise
        if keep_days is not None and record.get('user_id'):
            uid = record['user_id']
            if time.time() - _pruned_at.get(uid, 0) >= PRUNE_EVERY_S:
                _pruned_at[uid] = time.time()
                prune(uid, keep_days)
    except Exception as e:
        log.warning(f'🔁 petal replay: not kept ({type(e).__name__})')


def append_run(sha: str, row: dict) -> None:
    try:
        d = _home_dir()
        with _write_lock:
            fd = os.open(d / f'{sha}.runs.jsonl', os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
            with os.fdopen(fd, 'a', encoding='utf-8') as f:
                f.write(json.dumps(row, ensure_ascii=False) + '\n')
    except Exception as e:
        log.warning(f'🔁 petal replay: a run went unwritten ({type(e).__name__})')


def load(sha: str) -> Optional[dict]:
    if not valid_sha(sha):
        return None
    try:
        rec = json.loads(record_path(sha).read_text(encoding='utf-8'))
        return rec if isinstance(rec, dict) and rec.get('request_sha') == sha else None
    except (OSError, ValueError):
        return None


def runs(sha: str) -> list:
    out = []
    try:
        with runs_path(sha).open('r', encoding='utf-8') as f:
            for line in f:
                try:
                    row = json.loads(line)
                except ValueError:
                    continue
                if isinstance(row, dict):
                    out.append(row)
    except OSError:
        pass
    return out


def head_of(p: Path) -> dict:
    """a record's head without its body: user_id and at, read from its first bytes"""
    try:
        with p.open('rb') as f:
            raw = f.read(HEAD_BYTES).decode('utf-8', 'replace')
        m = _UID.search(raw)
        at = re.search(r'"at": ([0-9.]+)', raw)
        return {'user_id': m.group(1) if m else None, 'at': float(at.group(1)) if at else None}
    except OSError:
        return {}


def _records() -> list:
    try:
        return [p for p in home().glob('*.json') if valid_sha(p.name[:-5])]
    except OSError:
        return []


def prune(user_id: str, keep_days: Optional[int], dry: bool = False) -> dict:
    """her keep: requests older than keep_days (and what came back from them) let go · → {let_go, bytes}"""
    out = {'let_go': 0, 'bytes': 0}
    if keep_days is None or not user_id:
        return out
    cutoff = time.time() - keep_days * 86400
    for p in _records():
        try:
            st = p.stat()
        except OSError:
            continue
        head = head_of(p)
        at = head.get('at') if isinstance(head.get('at'), (int, float)) else st.st_mtime
        if at >= cutoff or head.get('user_id') != user_id:
            continue
        r = p.with_name(p.name[:-5] + '.runs.jsonl')
        size = st.st_size + (r.stat().st_size if r.exists() else 0)
        out['let_go'] += 1
        out['bytes'] += size
        if not dry:
            for q in (p, r):
                try:
                    q.unlink()
                except FileNotFoundError:
                    pass
    if out['let_go'] and not dry:
        log.info(f'🔁 petal replay: her keep ({keep_days} days) let {out["let_go"]} requests go')
    return out


def kept_numbers(user_id: Optional[str] = None) -> dict:
    n, size, oldest = 0, 0, None
    for p in _records():
        try:
            st = p.stat()
        except OSError:
            continue
        head = head_of(p)
        if user_id and head.get('user_id') not in (None, user_id):
            continue
        n += 1
        size += st.st_size
        r = p.with_name(p.name[:-5] + '.runs.jsonl')
        if r.exists():
            size += r.stat().st_size
        at = head.get('at') if isinstance(head.get('at'), (int, float)) else st.st_mtime
        oldest = at if oldest is None else min(oldest, at)
    return {'kept': n, 'bytes': size, 'oldest_at': oldest}


# ── what vLLM wrote (the first time, and every replay) ────────────────────────────────────────────────────────────
class Heard:
    """what a completion said, read from its SSE lines or its JSON, raw: before OWUI shaped anything"""

    def __init__(self) -> None:
        self.buf = bytearray()
        self.content: list = []
        self.reasoning: list = []
        self.finish: Optional[str] = None
        self.tools: set = set()
        self.usage: Optional[dict] = None
        self.ended = False

    def feed(self, chunk: Any) -> None:
        if isinstance(chunk, str):
            chunk = chunk.encode('utf-8')
        if not isinstance(chunk, (bytes, bytearray)):
            return
        self.buf += chunk
        if b'\n' not in chunk:
            return
        *lines, rest = bytes(self.buf).split(b'\n')
        self.buf = bytearray(rest)
        for line in lines:
            self._line(line)

    def close(self) -> None:
        if self.buf:
            self._line(bytes(self.buf))
            self.buf = bytearray()

    def _line(self, line: bytes) -> None:
        line = line.strip()
        if not line.startswith(b'data:'):
            return
        data = line[5:].strip()
        if data == b'[DONE]':
            self.ended = True
            return
        try:
            obj = json.loads(data)
        except ValueError:
            return
        self.chunk(obj)

    def chunk(self, obj: Any) -> None:
        if not isinstance(obj, dict):
            return
        if isinstance(obj.get('usage'), dict):
            self.usage = obj['usage']
        for ch in obj.get('choices') or []:
            if not isinstance(ch, dict) or ch.get('index', 0) != 0:
                continue
            d = ch.get('delta') if isinstance(ch.get('delta'), dict) else {}
            if isinstance(d.get('content'), str):
                self.content.append(d['content'])
            r = d.get('reasoning_content') if d.get('reasoning_content') is not None else d.get('reasoning')
            if isinstance(r, str):
                self.reasoning.append(r)
            for t in d.get('tool_calls') or []:
                if isinstance(t, dict):
                    self.tools.add(t.get('index', len(self.tools)))
            if ch.get('finish_reason'):
                self.finish = ch['finish_reason']

    def whole(self, obj: Any) -> None:
        """a non-streamed answer"""
        if not isinstance(obj, dict):
            return
        if isinstance(obj.get('usage'), dict):
            self.usage = obj['usage']
        for ch in obj.get('choices') or []:
            if not isinstance(ch, dict) or ch.get('index', 0) != 0:
                continue
            m = ch.get('message') if isinstance(ch.get('message'), dict) else {}
            if isinstance(m.get('content'), str):
                self.content.append(m['content'])
            r = m.get('reasoning_content') if m.get('reasoning_content') is not None else m.get('reasoning')
            if isinstance(r, str):
                self.reasoning.append(r)
            self.tools.update(range(len(m.get('tool_calls') or [])))
            self.finish = ch.get('finish_reason') or self.finish
        self.ended = True

    @property
    def text(self) -> str:
        return ''.join(self.content)

    def row(self, **extra) -> dict:
        text, reasoning = self.text, ''.join(self.reasoning)
        return {
            **extra,
            'content': text,
            **({'reasoning': reasoning} if reasoning else {}),
            'finish': self.finish,
            **({'tool_calls': len(self.tools)} if self.tools else {}),
            **({'usage': self.usage} if isinstance(self.usage, dict) else {}),
            'cut': not (self.ended or self.finish),
            'chars': len(text),
        }


async def tee(gen, sha: str, message_id: Any):
    """the original's stream, passed through untouched, heard on the way: what came back is kept beside its request"""
    heard = Heard()
    try:
        async for chunk in gen:
            try:
                heard.feed(chunk)
            except Exception:
                pass
            yield chunk
    finally:
        try:  # the inner stream's own cleanup (its connection let go) runs now, never at garbage collection
            await gen.aclose()
        except Exception:
            pass
        try:
            heard.close()
            _spawn_thread(append_run, sha, heard.row(kind='original', at=round(time.time(), 3), message_id=message_id))
        except Exception:
            pass


def original_whole(sha: Optional[str], message_id: Any, response: Any) -> None:
    """a non-streamed original: what came back, kept beside its request"""
    if not sha:
        return
    try:
        heard = Heard()
        heard.whole(response)
        _spawn_thread(append_run, sha, heard.row(kind='original', at=round(time.time(), 3), message_id=message_id))
    except Exception:
        pass


# ── the same, or how far ──────────────────────────────────────────────────────────────────────────────────────────
def verdict(original: str, again: str) -> dict:
    """a replay on the same model against what came back the first time"""
    a, b = original or '', again or ''
    if a == b:
        return {'same': True, 'words': len(a.split())}
    wa, wb = a.split(), b.split()
    n = 0
    while n < min(len(wa), len(wb)) and wa[n] == wb[n]:
        n += 1
    alike = difflib.SequenceMatcher(None, wa, wb, autojunk=False).ratio() if (wa or wb) else 1.0
    out = {'same': False, 'same_words': n, 'words': [len(wa), len(wb)], 'alike': round(alike, 3)}
    if wa == wb:
        out['spacing_only'] = True
    return out


# ── another served name: the same bytes, its own `model` ────────────────────────────────────────────────────────────
def _codec():
    from open_webui.utils.json_codec import JSONCodec

    return JSONCodec


KEEP = object()  # reshape: leave this key as it was sent


def reshape(body: bytes, *, model: Optional[str] = None, seed: Optional[int] = None, temperature: Any = KEEP) -> bytes:
    """the kept bytes with only what she changed (its model · its seed · its temperature) · the codec reads and writes
    them back identically first, or it's refused · a key it already had keeps its place"""
    codec = _codec()
    obj = codec.loads(body.decode('utf-8'))
    if not isinstance(obj, dict) or codec.dumps(obj).encode('utf-8') != body:
        raise ValueError('the kept request does not read back identically, so it is never changed')
    if model is not None:
        obj['model'] = model
    if seed is not None:
        obj['seed'] = seed
    if temperature is not KEEP:
        obj['temperature'] = temperature
    return codec.dumps(obj).encode('utf-8')


def swap_model(body: bytes, model: str) -> bytes:
    """the kept bytes with only `model` changed"""
    return reshape(body, model=model)


# ── the served names a request can be sent to ──────────────────────────────────────────────────────────────────────
async def served(app, rec: dict) -> dict:
    """the names served where the original went (its connection): the base, the adapters it wears, and the rest"""
    out: list = []
    seen: set = set()
    why = None
    prefix = None
    try:
        import aiohttp
        from open_webui.routers.openai import get_openai_connection
        from open_webui.utils.session_pool import get_session

        url, key, api_config = await get_openai_connection(rec['url_idx'])
        prefix = (api_config or {}).get('prefix_id')
        headers, _ = await _headers(url, key, api_config)
        session = await get_session()
        async with session.get(f'{url.rstrip("/")}/models', headers=headers,
                               timeout=aiohttp.ClientTimeout(total=4)) as r:
            data = await r.json(content_type=None) if r.status < 400 else None
        rows = data.get('data') if isinstance(data, dict) else None
        for m in rows if isinstance(rows, list) else []:
            if isinstance(m, dict) and isinstance(m.get('id'), str) and m['id'] not in seen:
                seen.add(m['id'])
                out.append({'name': m['id'], 'parent': m.get('parent') if isinstance(m.get('parent'), str) else None})
    except Exception as e:
        why = f'the connection did not list its models ({type(e).__name__})'
    if not out:  # what OWUI last heard from that connection (its own names carry the connection's prefix)
        from open_webui.utils.model_ids import strip_provider_model_prefix

        for mid, m in (getattr(app.state, 'OPENAI_MODELS', None) or {}).items():
            if not isinstance(m, dict) or m.get('urlIdx') != rec.get('url_idx'):
                continue
            raw = m.get('openai') if isinstance(m.get('openai'), dict) else {}
            name = strip_provider_model_prefix(str(raw.get('id') or mid), prefix)
            if name not in seen:
                seen.add(name)
                out.append({'name': name, 'parent': raw.get('parent') if isinstance(raw.get('parent'), str) else None})
    here = rec.get('model')
    if isinstance(here, str) and here not in seen:
        out.append({'name': here, 'parent': None, 'unlisted': True})
    for m in out:
        m['adapter'] = bool(m.get('parent'))
        m['here'] = m['name'] == here
    out.sort(key=lambda m: (not m['here'], m['adapter'], m['name']))
    return {'model': here, 'served': out, **({'why': why} if why and not seen else {})}


async def _headers(url: str, key: Any, api_config: dict) -> tuple:
    """the connection's own headers (its key, its custom headers), named as the replay that it is"""
    from open_webui.utils.headers import get_headers_and_cookies

    auth = (api_config or {}).get('auth_type')
    if auth not in (None, 'bearer', 'none'):
        raise PermissionError(f"this connection signs in as '{auth}', which a replay can't carry")
    fake = SimpleNamespace(state=SimpleNamespace(petal_caller=CALLER, token=None, auth_type=None), cookies={},
                           headers={}, client=None)
    headers, cookies = await get_headers_and_cookies(fake, url, key, api_config or {}, None, user=None)
    headers.update({'X-Petal-Kind': 'test', 'X-Petal-Try': 'replay'})
    return headers, cookies


# ── the replays: a press is a run of bodies × seeds, the gate closed around it, each replay alone ─────────────────────
TEMPS = ('hers', 0)  # her temperature as she sent it, or 0 (each seed then a repeat)
MAX_SEEDS = 5
GATE_BY = 'a62c'
GATES = ('closed', 'open')  # what she asks for a run: the gate closed around it (fair), or left open (her day runs on)
GATE_BASE_S = float(os.getenv('PETAL_REPLAY_GATE_BASE_S') or 120)  # the gate's limit: a base…
GATE_PER_S = float(os.getenv('PETAL_REPLAY_GATE_PER_S') or 240)  # …and this much more per replay in the run
GATE_CAP_S = float(os.getenv('PETAL_REPLAY_GATE_CAP_S') or 3600)  # never asked longer (the wellspring has its own cap)
GATE_POLL_S = float(os.getenv('PETAL_REPLAY_GATE_POLL_S') or 2)
ENDED = ('done', 'error', 'stopped')


def gate_max_s(replays: int) -> int:
    """the limit asked of the gate for a run of n replays (it reopens on its own past it, so a lost run never keeps her
    day waiting)"""
    return int(min(GATE_CAP_S, GATE_BASE_S + GATE_PER_S * max(1, replays)))


def seeds_for(rec: dict, n: int) -> list:
    """n seeds, the same for every body of a run: the reply's own first (its replay on its own model is the exact one),
    then drawn here (31 bits, all different)"""
    n = max(1, min(int(n or 1), MAX_SEEDS))
    first = rec.get('seed') if _is_int(rec.get('seed')) else secrets.randbelow(2**SEED_BITS)
    out = [first]
    while len(out) < n:
        s = secrets.randbelow(2**SEED_BITS)
        if s not in out:
            out.append(s)
    return out


class Job:
    """one replay: a body (a served name) at a seed and a temperature"""

    def __init__(self, sha: str, name: str, user_id: Any, message_id: Any, seed: Any = None,
                 temperature: Any = 'hers', run_id: Optional[str] = None, exact: bool = True) -> None:
        self.id = uuid.uuid4().hex[:12]
        self.sha, self.served, self.user_id, self.message_id = sha, name, user_id, message_id
        self.seed, self.temperature, self.run_id = seed, temperature, run_id
        self.exact = exact  # the reply's own bytes, sent again (its model, its seed, her temperature)
        self.at = round(time.time(), 3)
        self.state = 'queued'
        self.why: Optional[str] = None
        self.started: Optional[float] = None
        self.first_at: Optional[float] = None  # its first words: from then on vLLM's numbers judge whether it was alone
        self.ended: Optional[float] = None
        self.heard = Heard()
        self.alone: Optional[bool] = None
        self.verdict: Optional[dict] = None
        self.against: Optional[str] = None
        self.gate: Optional[str] = None  # closed · open · none · reopened (how the gate stood around it)
        self.bytes_sha: Optional[str] = None
        self.task: Optional[asyncio.Task] = None
        self.stop = False
        self.known = False  # vLLM's numbers were readable while it ran

    def view(self) -> dict:
        h = self.heard
        return {
            'id': self.id, 'served': self.served, 'state': self.state, 'at': self.at, 'started_at': self.started,
            'ended_at': self.ended, 'ms': round((self.ended - self.started) * 1000) if self.started and self.ended else None,
            'content': h.text, **({'reasoning': ''.join(h.reasoning)} if h.reasoning else {}), 'finish': h.finish,
            **({'tool_calls': len(h.tools)} if h.tools else {}), 'alone': self.alone, 'verdict': self.verdict,
            'against': self.against, **({'why': self.why} if self.why else {}),
            'seed': self.seed, 'temperature': self.temperature, 'run': self.run_id, 'exact': self.exact,
            'gate': self.gate, 'cut': not (h.ended or h.finish) if self.state == 'done' else None,
            **({'bytes_sha': self.bytes_sha} if self.bytes_sha else {}),
        }


class Run:
    """one press: her bodies × her seeds at one temperature, one replay at a time · the wellspring's quiet gate closed
    first and opened after (unless she asked it left open), its story told as it happened"""

    def __init__(self, sha: str, served: list, seeds: list, temperature: Any, gate: str, user_id: Any,
                 message_id: Any, rec_model: Any = None, rec_seed: Any = None) -> None:
        self.id = uuid.uuid4().hex[:12]
        self.sha, self.served, self.seeds, self.temperature = sha, list(served), list(seeds), temperature
        self.user_id, self.message_id = user_id, message_id
        self.at = round(time.time(), 3)
        self.state = 'queued'
        self.ended: Optional[float] = None
        self.gate: dict = {'wanted': gate}
        self.task: Optional[asyncio.Task] = None
        self.jobs: list = []
        for seed in self.seeds:  # seed by seed, every body at each: the bodies see the same moments of her day
            for name in self.served:
                exact = name == rec_model and seed == rec_seed and temperature == 'hers'
                self.jobs.append(Job(sha, name, user_id, message_id, seed, temperature, self.id, exact))

    def view(self) -> dict:
        return {'id': self.id, 'at': self.at, 'served': self.served, 'seeds': self.seeds,
                'temperature': self.temperature, 'gate': dict(self.gate), 'state': self.state,
                'ended_at': self.ended, 'jobs': [j.id for j in self.jobs]}


_jobs: dict = {}  # id → Job (the newest KEPT_JOBS)
_runs: dict = {}  # id → Run (alive ones, and the newest ended)
_queue: list = []  # run ids waiting their turn
_wake: Optional[asyncio.Event] = None
_worker: Optional[asyncio.Task] = None
_counts = {'replays': 0, 'matched': 0, 'differed': 0, 'errors': 0, 'stopped': 0}  # since boot, numbers only


def _remember(job: Job) -> None:
    _jobs[job.id] = job
    while len(_jobs) > KEPT_JOBS:
        oldest = next(iter(_jobs))
        if _jobs[oldest].state in ('queued', 'waiting', 'running'):
            break
        _jobs.pop(oldest)


def _remember_run(run: Run) -> None:
    _runs[run.id] = run
    while len(_runs) > KEPT_JOBS:
        oldest = next(iter(_runs))
        if _runs[oldest].state in ('queued', 'running'):
            break
        _runs.pop(oldest)


def jobs_of(sha: str) -> list:
    return [j for j in _jobs.values() if j.sha == sha]


def runs_of(sha: str) -> list:
    return [r for r in _runs.values() if r.sha == sha]


def queue_numbers() -> dict:
    states = [j.state for j in _jobs.values()]
    return {'queued': states.count('queued'), 'waiting': states.count('waiting'), 'running': states.count('running')}


def ask(app, sha: str, names: list, user_id: Any, message_id: Any = None, *, seeds: int = 1, temperature: Any = 'hers',
        gate: str = 'closed') -> Run:
    """a run of her bodies × seeds, queued · → the Run (its jobs in the order they'll go)"""
    global _wake, _worker
    rec = load(sha) or {}
    run = Run(sha, names, seeds_for(rec, seeds), temperature if temperature in TEMPS else 'hers',
              gate if gate in GATES else 'closed', user_id, message_id, rec.get('model'), rec.get('seed'))
    for job in run.jobs:
        _remember(job)
    _remember_run(run)
    _queue.append(run.id)
    if _wake is None:
        _wake = asyncio.Event()
    if _worker is None or _worker.done():
        _worker = asyncio.get_running_loop().create_task(_work(app))
    _wake.set()
    return run


def stop(sha: str) -> int:
    n = 0
    for job in jobs_of(sha):
        if job.state in ('queued', 'waiting', 'running'):
            job.stop = True
            n += 1
            if job.task is not None and not job.task.done():
                job.task.cancel()
    if _wake is not None:
        _wake.set()
    return n


async def _work(app) -> None:
    """the one worker: a run at a time, its replays one by one"""
    while True:
        if not _queue:
            _wake.clear()
            try:
                await asyncio.wait_for(_wake.wait(), timeout=600)
            except asyncio.TimeoutError:
                if not _queue:
                    return  # sleeps until the next press starts it again
            continue
        run = _runs.get(_queue.pop(0))
        if run is None:
            continue
        run.task = asyncio.get_running_loop().create_task(_one_run(app, run))
        try:
            await run.task
        except asyncio.CancelledError:
            for job in run.jobs:
                if job.state not in ENDED:
                    _end(job, 'stopped', 'stopped by her')
        except Exception as e:  # one run's trouble never stops the next
            for job in run.jobs:
                if job.state not in ENDED:
                    _end(job, 'error', f'it broke ({type(e).__name__})')


def _end(job: Job, state: str, why: Optional[str] = None) -> None:
    job.state, job.ended = state, round(time.time(), 3)
    if why:
        job.why = why
    _counts['stopped' if state == 'stopped' else 'errors' if state == 'error' else 'replays'] += 1
    if state == 'done' and job.verdict is not None:
        _counts['matched' if job.verdict.get('same') else 'differed'] += 1
        if job.exact:
            append_match({'at': job.ended, 'gate': job.gate or 'none', 'same': bool(job.verdict.get('same')),
                          'alone': job.alone, 'user_id': job.user_id})
    append_run(job.sha, {'kind': 'run', 'id': job.id, 'user_id': job.user_id, 'message_id': job.message_id,
                         **{k: v for k, v in job.view().items() if k != 'id'}})


async def _vllm_numbers(session, url: Optional[str]) -> Optional[tuple]:
    """(running, waiting) at Petal's vLLM, None when there's no /metrics to read"""
    if not url:
        return None
    import aiohttp

    try:
        async with session.get(url, timeout=aiohttp.ClientTimeout(total=2)) as r:
            if r.status >= 400:
                return None
            text = await r.text()
    except Exception:
        return None
    run = wait = None
    for row in text.splitlines():
        for name in ('vllm:num_requests_running', 'vllm:num_requests_waiting'):
            if row.startswith(name):
                try:
                    v = float(row.rsplit(' ', 1)[1])
                except (IndexError, ValueError):
                    continue
                if name.endswith('running'):
                    run = (run or 0) + v
                else:
                    wait = (wait or 0) + v
    return None if run is None and wait is None else (run or 0.0, wait or 0.0)


async def _inflight(session, url: Optional[str]) -> Optional[int]:
    """generations in flight through the wellspring (W-INFLIGHT), None when it doesn't say"""
    if not url:
        return None
    import aiohttp

    try:
        async with session.get(url, timeout=aiohttp.ClientTimeout(total=2)) as r:
            if r.status >= 400:
                return None
            data = await r.json(content_type=None)
        rows = data.get('inflight') if isinstance(data, dict) else None
        return len(rows) if isinstance(rows, list) else None
    except Exception:
        return None


def metrics_url(root: str) -> str:
    """vLLM's own numbers: beside the connection (through the wellspring when it passes them on), or straight at vLLM
    when $PETAL_REPLAY_METRICS_URL names it (loopback only)"""
    own = (os.getenv('PETAL_REPLAY_METRICS_URL') or '').strip()
    if own:
        from urllib.parse import urlparse

        if (urlparse(own).hostname or '') in ('127.0.0.1', 'localhost', '::1'):
            return own
    return f'{root}/metrics'


def _root(url: str) -> str:
    b = (url or '').rstrip('/')
    return b[: -len('/v1')] if b.endswith('/v1') else b


# ── the wellspring's quiet gate (W-GATE) ────────────────────────────────────────────────────────────────────────────
def gate_reads(doc: Any) -> tuple:
    """(closed, by, max_s) from what the gate says · closed None when it doesn't say"""
    if not isinstance(doc, dict):
        return None, None, None
    g = doc.get('gate') if isinstance(doc.get('gate'), dict) else doc
    closed = g.get('closed')
    if not isinstance(closed, bool):
        closed = g.get('on') if isinstance(g.get('on'), bool) else None
    if closed is None and g.get('state') in ('closed', 'open'):
        closed = g['state'] == 'closed'
    by = g.get('by') if isinstance(g.get('by'), str) else None
    m = g.get('max_s')
    return closed, by, (m if isinstance(m, (int, float)) and not isinstance(m, bool) else None)


async def _gate(session, url: str, body: Optional[dict] = None) -> Optional[dict]:
    """GET (body None) or POST the gate · → what it says, None when there's no gate door there"""
    import aiohttp

    try:
        kw = {'timeout': aiohttp.ClientTimeout(total=4), 'headers': {'User-Agent': CALLER, 'Accept': 'application/json'}}
        if body is None:
            ctx = session.get(url, **kw)
        else:
            ctx = session.post(url, json=body, **kw)
        async with ctx as r:
            if r.status >= 400:
                return None
            data = await r.json(content_type=None)
        return data if isinstance(data, dict) else None
    except Exception:
        return None


async def _close_gate(session, url: str, run: Run) -> bool:
    """→ True when this run closed the gate (and so opens it after) · its story in run.gate"""
    now = lambda: round(time.time(), 3)  # noqa: E731
    seen = await _gate(session, url)
    closed, by, _ = gate_reads(seen)
    if seen is None or closed is None:
        run.gate.update(state='none', why='no quiet gate at the wellspring here: each replay waited for quiet instead')
        return False
    if closed and by and by != GATE_BY:
        run.gate.update(state='held', by=by, closed_at=now())  # someone else's close: it stays theirs, never opened here
        return False
    asked = gate_max_s(len(run.jobs))
    said = await _gate(session, url, {'closed': True, 'by': GATE_BY, 'max_s': asked})
    closed, by, granted = gate_reads(said)
    if not closed:
        run.gate.update(state='none', why='the gate would not close: each replay waited for quiet instead')
        return False
    run.gate.update(state='closed', by=GATE_BY, closed_at=now(), max_s=granted or asked)
    log.info(f'🔁 petal replay: the quiet gate closed for a run of {len(run.jobs)} (it opens itself within {granted or asked} s)')
    return True


async def _open_gate(session, url: str, run: Run) -> None:
    closed, by, _ = gate_reads(await _gate(session, url))
    if closed and by == GATE_BY:
        said = await _gate(session, url, {'closed': False})
        closed, _, _ = gate_reads(said)
        if closed is False:
            run.gate['opened_at'] = round(time.time(), 3)
            log.info('🔁 petal replay: the quiet gate opened again')
            return
        run.gate['why'] = 'the gate did not open when asked: it opens itself at its limit'
    else:  # already open (it opened itself, or someone opened it), or closed again by someone else
        _reopened(run, by if closed else None)


def _reopened(run: Run, by: Any = None) -> None:
    """the gate opened before this run was done with it: when, after how long, and why when it can be told (its limit
    reached, or opened by someone) · the replays it no longer held say so on their own cards"""
    if 'reopened_at' not in run.gate:
        run.gate['reopened_at'] = round(time.time(), 3)
        if run.gate.get('closed_at'):
            run.gate['after_s'] = round(run.gate['reopened_at'] - run.gate['closed_at'], 1)
            m = run.gate.get('max_s')
            limit = isinstance(m, (int, float)) and run.gate['after_s'] >= m - max(1.0, GATE_POLL_S)
            run.gate['reopened_why'] = 'limit' if limit else 'opened'
        if by:
            run.gate['reopened_by'] = by
        log.info('🔁 petal replay: the quiet gate opened before the run was done with it')


def _gate_holds(run: Run) -> bool:
    return run.gate.get('state') in ('closed', 'held') and 'reopened_at' not in run.gate


async def _gate_still(session, url: str, run: Run) -> bool:
    """the gate still closed around this run (ours, or the other closer's) · notes a reopening"""
    if not _gate_holds(run):
        return False
    closed, by, _ = gate_reads(await _gate(session, url))
    if closed and (by == run.gate.get('by') or not by):
        return True
    _reopened(run, by if closed else None)
    return False


async def _busy(app, session, urls: dict, job: Optional['Job'] = None) -> Optional[str]:
    """why vLLM isn't quiet right now, or None"""
    from open_webui.utils import petal_thanks

    try:
        if await petal_thanks._live_stop(session):
            return 'the launcher is tucking Petal in'
    except Exception:
        pass
    try:
        if await petal_thanks._owui_busy(app):
            return 'a reply is being written'
    except Exception:
        pass
    n = await _vllm_numbers(session, urls['metrics'])
    if n is not None and job is not None:
        job.known = True  # vLLM's own numbers can be read: whether it ran alone can be told
    if n is not None and (n[0] > 0 or n[1] > 0):
        return 'vLLM is busy'
    f = await _inflight(session, urls['inflight'])
    if f:
        return 'a request is still on its way'
    return None


async def _wait_quiet(app, job: Job, session, urls: dict) -> bool:
    t0, quiet_since = time.monotonic(), None
    while not job.stop:
        why = await _busy(app, session, urls, job)
        now = time.monotonic()
        if why is None:
            quiet_since = quiet_since or now
            if now - quiet_since >= QUIET_S:
                job.why = None
                return True
            job.why = 'quiet, a moment more'
        else:
            quiet_since = None
            job.why = why
        if now - t0 > PATIENCE_S:
            return False
        await asyncio.sleep(POLL_S)
    return False


async def _wait_drained(job: Job, session, urls: dict) -> bool:
    """held by the gate: the launcher's gentle stop waited out, then the work begun before the close drained (vLLM's own
    numbers at zero, a moment long), so from its send on whatever vLLM counts beside it is something the gate didn't
    hold · never her turns or OWUI's own replies: those wait at the gate behind it"""
    from open_webui.utils import petal_thanks

    t0, quiet_since = time.monotonic(), None
    while not job.stop:
        try:
            tucked = await petal_thanks._live_stop(session)
        except Exception:
            tucked = False
        now = time.monotonic()
        if tucked:
            quiet_since, job.why = None, 'the launcher is tucking Petal in'
        else:
            n = await _vllm_numbers(session, urls['metrics'])
            if n is not None:
                job.known = True
            if n is not None and (n[0] > 0 or n[1] > 0):
                quiet_since, job.why = None, 'the gate is closed: the work begun before it is finishing'
            else:
                quiet_since = quiet_since or now
                if n is None or now - quiet_since >= QUIET_S:  # no numbers to wait on: the gate orders it alone
                    job.why = None
                    return True
                job.why = 'quiet, a moment more'
        if now - t0 > PATIENCE_S:
            return False
        await asyncio.sleep(POLL_S)
    return False


async def _watch_alone(app, job: Job, session, urls: dict, held: bool) -> None:
    """while the replay runs: anything else at vLLM (beyond itself) means it wasn't alone · held by the gate, only vLLM's
    numbers tell (OWUI's own replies wait at the gate, and what began before the close drained before it went)"""
    from open_webui.utils import petal_thanks

    while True:
        await _judge_alone(job, session, urls)
        if not held:
            try:
                if await petal_thanks._owui_busy(app):
                    job.alone = False
            except Exception:
                pass
        await asyncio.sleep(min(POLL_S / 2, 0.5))


async def _judge_alone(job: Job, session, urls: dict) -> None:
    """one reading of vLLM's numbers while the replay runs: anything beyond itself, running or waiting, and it wasn't
    alone"""
    n = await _vllm_numbers(session, urls['metrics'])
    if n is not None:
        job.known = True
        if n[0] > 1 or n[1] > 0:
            job.alone = False


async def _watch_gate(session, url: str, run: Run, job: Job) -> None:
    """while a held replay runs: the gate opening on its own (its limit) is said, never hidden"""
    while True:
        await asyncio.sleep(GATE_POLL_S)
        if not await _gate_still(session, url, run):
            job.gate = 'reopened'
            return


class _Lock:
    """one run at a time across OWUI's processes"""

    def __enter__(self):
        d = _home_dir()
        self.f = open(d / '.worker.lock', 'a')
        os.chmod(d / '.worker.lock', 0o600)
        fcntl.flock(self.f, fcntl.LOCK_EX)
        return self

    def __exit__(self, *a):
        try:
            fcntl.flock(self.f, fcntl.LOCK_UN)
        finally:
            self.f.close()


async def _one_run(app, run: Run) -> None:
    from open_webui.routers.openai import get_openai_connection
    from open_webui.utils.session_pool import get_session

    rec = load(run.sha)
    if rec is None:
        for job in run.jobs:
            _end(job, 'error', 'its request is no longer kept')
        return
    try:
        url, key, api_config = await get_openai_connection(rec['url_idx'])
        from open_webui.utils import petal_cloud  # ☁️ A-CLOUD · a replay never reaches a cloud

        if not petal_cloud.is_loopback_url(url) or (api_config or {}).get('petal_cloud') is True:
            raise PermissionError('☁️ a replay never reaches a cloud')
        headers, cookies = await _headers(url, key, api_config)
    except Exception as e:
        why = str(e) if isinstance(e, PermissionError) else f'its connection is gone ({type(e).__name__})'
        for job in run.jobs:
            _end(job, 'error', why)
        return
    root = _root(url)
    urls = {'metrics': metrics_url(root), 'inflight': f'{root}/__wellspring/inflight', 'gate': f'{root}/__wellspring/gate'}
    session = await get_session()
    lock = await asyncio.to_thread(_Lock().__enter__)
    ours = False
    try:
        run.state = 'running'
        if run.gate['wanted'] == 'closed':
            ours = await _close_gate(session, urls['gate'], run)
        else:
            run.gate['state'] = 'open'
        for job in run.jobs:
            if job.stop:
                _end(job, 'stopped', 'stopped before it began')
                continue
            job.task = asyncio.get_running_loop().create_task(_one(app, run, job, rec, url, headers, cookies, session, urls))
            try:
                await job.task
            except asyncio.CancelledError:
                me = asyncio.current_task()
                if me is not None and me.cancelling():
                    raise  # the run itself is going (OWUI shutting down): its finally still opens the gate
                if job.state not in ENDED:
                    _end(job, 'stopped', 'stopped by her')
            except Exception as e:  # one replay's trouble never stops the next
                if job.state not in ENDED:
                    _end(job, 'error', f'it broke ({type(e).__name__})')
    finally:
        if ours:
            await _open_gate(session, urls['gate'], run)
        await asyncio.to_thread(lock.__exit__)
        run.state, run.ended = 'done', round(time.time(), 3)
        append_run(run.sha, {'kind': 'set', 'user_id': run.user_id, 'message_id': run.message_id, **run.view()})


async def _one(app, run: Run, job: Job, rec: dict, url: str, headers: dict, cookies: Any, session, urls: dict) -> None:
    import aiohttp
    from open_webui.env import AIOHTTP_CLIENT_SESSION_SSL
    from open_webui.utils.session_pool import get_client_timeout

    body = str(rec.get('body') or '').encode('utf-8')
    if hashlib.sha256(body).hexdigest() != job.sha:
        return _end(job, 'error', 'its kept request changed on disk, so it was never sent')
    try:
        body = reshape(body, model=job.served if job.served != rec.get('model') else None,
                       seed=job.seed if _is_int(job.seed) and job.seed != rec.get('seed') else None,
                       temperature=0 if job.temperature == 0 else KEEP)
    except Exception as e:
        return _end(job, 'error', str(e) if isinstance(e, ValueError) else f'the request could not be reshaped ({type(e).__name__})')
    job.bytes_sha = hashlib.sha256(body).hexdigest()
    job.state = 'waiting'
    held = await _gate_still(session, urls['gate'], run)
    if held:
        job.gate = 'closed'
        if not await _wait_drained(job, session, urls):
            return _end(job, 'stopped' if job.stop else 'error', 'stopped by her' if job.stop else 'vLLM never grew quiet')
    else:
        job.gate = 'reopened' if run.gate.get('state') in ('closed', 'held') else run.gate.get('state') or 'none'
        if not await _wait_quiet(app, job, session, urls):
            return _end(job, 'stopped' if job.stop else 'error', 'stopped by her' if job.stop else 'vLLM never grew quiet')
    stream = bool(rec.get('stream'))
    watchers, outcome = [], ('done', None)
    try:
        job.state, job.started = 'running', round(time.time(), 3)
        job.why = None
        if not held:
            job.alone = True if job.known else None  # quiet just before it went; the watcher says if anything joined it
        watchers.append(asyncio.get_running_loop().create_task(_watch_alone(app, job, session, urls, held)))
        if held:
            watchers.append(asyncio.get_running_loop().create_task(_watch_gate(session, urls['gate'], run, job)))
        async with session.request('POST', f'{url.rstrip("/")}{rec.get("path") or "/chat/completions"}', data=body,
                                   headers=headers, cookies=cookies, ssl=AIOHTTP_CLIENT_SESSION_SSL,
                                   timeout=get_client_timeout(stream=stream)) as r:
            if r.status >= 400:
                said = ' '.join((await r.text())[:300].split())
                outcome = ('error', f'the model answered {r.status}' + (f': {said}' if said else ''))
            elif 'text/event-stream' in r.headers.get('Content-Type', ''):
                async for data, _ in r.content.iter_chunks():
                    if job.first_at is None:
                        job.first_at = round(time.time(), 3)
                        job.why = None
                        if held:  # a first reading right at its first words (a short reply still gets judged)
                            watchers.append(asyncio.get_running_loop().create_task(_judge_alone(job, session, urls)))
                    job.heard.feed(data)
                job.heard.close()
            else:
                job.first_at = job.first_at or round(time.time(), 3)
                job.heard.whole(await r.json(content_type=None))
        if held:  # the gate's promise, checked by vLLM's own numbers when they can be read (never taken on faith)
            if job.alone is None and job.known:
                job.alone = True
        if outcome[0] == 'done' and job.exact:
            first = original_for(job.sha, job.message_id) or await saved_for(rec, job.message_id)
            if first is not None:
                job.verdict, job.against = verdict(first['content'], job.heard.text), first['against']
                if first.get('cut'):
                    job.verdict['original_cut'] = True
    except asyncio.CancelledError:
        outcome = ('stopped', 'stopped by her')
        raise
    except (aiohttp.ClientError, asyncio.TimeoutError, OSError) as e:
        outcome = ('error', f'Petal was away ({type(e).__name__})')
    except Exception as e:  # anything else: said, never taken for a finished replay
        outcome = ('error', f'it broke ({type(e).__name__})')
    finally:
        for w in watchers:
            w.cancel()
        _end(job, *outcome)


# ── the match tally: the reply's own bytes again, the gate closed or open ──────────────────────────────────────────
def matches_path() -> Path:
    return home() / 'matches.jsonl'


def append_match(row: dict) -> None:
    try:
        d = _home_dir()
        with _write_lock:
            fd = os.open(d / 'matches.jsonl', os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
            with os.fdopen(fd, 'a', encoding='utf-8') as f:
                f.write(json.dumps(row, ensure_ascii=False) + '\n')
    except Exception as e:
        log.warning(f'🔁 petal replay: a match went untallied ({type(e).__name__})')


def match_rates(user_id: Any = None) -> dict:
    """the reply's own bytes sent again on its own model: how often they matched, the gate closed vs open · numbers
    only · `closed` = held around it the whole time · `open` = her day ran beside it (she left it open, or no gate
    here) · `reopened` = the gate opened on its own while it ran"""
    out = {k: {'same': 0, 'of': 0} for k in ('closed', 'open', 'reopened')}
    try:
        with matches_path().open('r', encoding='utf-8') as f:
            for line in f:
                try:
                    row = json.loads(line)
                except ValueError:
                    continue
                if not isinstance(row, dict) or (user_id and row.get('user_id') not in (None, user_id)):
                    continue
                g = row.get('gate')
                k = 'closed' if g == 'closed' else 'reopened' if g == 'reopened' else 'open'
                out[k]['of'] += 1
                out[k]['same'] += 1 if row.get('same') else 0
    except OSError:
        pass
    return out


def original_for(sha: str, message_id: Any = None) -> Optional[dict]:
    """what came back the first time: the raw stream heard at the send (`raw`), for this reply when two shared bytes"""
    rows = [r for r in runs(sha) if r.get('kind') == 'original']
    if message_id:
        mine = [r for r in rows if r.get('message_id') == message_id]
        rows = mine or rows
    if not rows:
        return None
    row = rows[0]
    return {'content': str(row.get('content') or ''), 'against': 'raw', 'cut': bool(row.get('cut')),
            'finish': row.get('finish'), 'chars': row.get('chars')}


async def saved_for(rec: dict, message_id: Any = None) -> Optional[dict]:
    """when nothing was heard the first time: the reply as the chat saved it (`saved`), read only"""
    try:
        from open_webui.models.chats import Chats

        chat_id, mid = rec.get('chat_id'), message_id or rec.get('message_id')
        if not (chat_id and mid):
            return None
        m = await Chats.get_message_by_id_and_message_id(chat_id, mid) or {}
        text = m.get('content')
        if not isinstance(text, str):
            from open_webui.utils.misc import get_output_text

            text = get_output_text(m.get('output') or []) if m.get('output') else None
        return {'content': text, 'against': 'saved', 'cut': False} if isinstance(text, str) else None
    except Exception:
        return None


def _tally(rows: list, model: Any) -> dict:
    """this request's own bytes sent again on its own model: matched, the gate closed vs open (A62's replays, before
    the gate, waited for quiet: open)"""
    out = {k: {'same': 0, 'of': 0} for k in ('closed', 'open', 'reopened')}
    for r in rows:
        v = r.get('verdict')
        exact = r.get('exact') if 'exact' in r else r.get('served') == model
        if r.get('state') != 'done' or not exact or not isinstance(v, dict):
            continue
        g = r.get('gate')
        k = 'closed' if g == 'closed' else 'reopened' if g == 'reopened' else 'open'
        out[k]['of'] += 1
        out[k]['same'] += 1 if v.get('same') else 0
    return out


def view(sha: str, message_id: Any = None) -> Optional[dict]:
    """a kept request for her panel: its seed, model, params and what it wore, what came back, every replay, every run
    (its bodies, seeds, temperature and how the gate stood), what she brought into the chat"""
    rec = load(sha)
    if rec is None:
        return None
    first = original_for(sha, message_id)
    rows = runs(sha)
    done = [r for r in rows if r.get('kind') == 'run']
    brought = {r['id']: r for r in rows if r.get('kind') == 'brought' and r.get('id')}
    live = {j.id: j.view() for j in jobs_of(sha)}
    out_rows = {r['id']: {k: v for k, v in r.items() if k not in ('kind', 'user_id', 'message_id')} for r in done if r.get('id')}
    out_rows.update(live)  # a job still alive speaks for itself
    for rid, r in out_rows.items():
        b = brought.get(rid)
        r['brought'] = {'message_id': b.get('message_id'), 'at': b.get('at')} if b else None
    sets = {r['id']: {k: v for k, v in r.items() if k not in ('kind', 'user_id', 'message_id')}
            for r in rows if r.get('kind') == 'set' and r.get('id')}
    sets.update({r.id: r.view() for r in runs_of(sha)})
    ordered = sorted(out_rows.values(), key=lambda r: r.get('at') or 0)
    return {
        'request_sha': sha,
        'at': rec.get('at'),
        'model': rec.get('model'),
        'seed': rec.get('seed'),
        'drawn': rec.get('drawn'),
        'params': rec.get('params') or {},
        'wore': rec.get('wore'),
        'stream': rec.get('stream'),
        'chat_id': rec.get('chat_id'),
        'message_id': rec.get('message_id'),
        'original': first,
        'runs': ordered,
        'sets': sorted(sets.values(), key=lambda r: r.get('at') or 0),
        'match': _tally(ordered, rec.get('model')),
    }


# ── the compare: each body's length, how much of her previous reply it repeats, how templated it reads ─────────────
# words as her training audit reads them (its template score), so a replay's template score sits on that audit's scale
# (her most templated conversation there: 0.24 on average)
_WORD = re.compile(r"[\w'’]+", re.U)
_THINK = re.compile(r'<think>.*?</think>', re.S | re.I)
NEAR_COPY = 0.5  # the audit's near copy: a reply that repeats half of the one before


def words_of(text: Any) -> list:
    """a reply's words, lowercased, her reasoning folds left out"""
    if not isinstance(text, str):
        return []
    return _WORD.findall(_THINK.sub(' ', _DETAILS.sub(' ', text)).lower())


def _grams(ws: list, n: int) -> set:
    return {tuple(ws[i:i + n]) for i in range(len(ws) - n + 1)}


def overlap(text: Any, prev: Any) -> Optional[float]:
    """the share of a reply's words (each counted once) her previous reply already used · None with no previous reply"""
    if not isinstance(prev, str) or not prev.strip():
        return None
    mine = set(words_of(text))
    if not mine:
        return 0.0
    return round(len(mine & set(words_of(prev))) / len(mine), 3)


def template_score(text: Any, prev: Any) -> Optional[float]:
    """her training audit's template score for one reply: the share of its 4-word phrases already said in her
    previous reply (0 for a reply too short to hold one) · None with no previous reply"""
    if not isinstance(prev, str) or not prev.strip():
        return None
    mine = _grams(words_of(text), 4)
    if not mine:
        return 0.0
    return round(len(mine & _grams(words_of(prev), 4)) / len(mine), 3)


def metrics(text: Any, prev: Any) -> dict:
    t = template_score(text, prev)
    return {'words': len(words_of(text)), 'chars': len(text) if isinstance(text, str) else 0,
            'overlap_prev': overlap(text, prev), 'template': t, 'near_copy': t is not None and t >= NEAR_COPY}


async def previous_reply(chat_id: Any, message_id: Any) -> Optional[str]:
    """her previous reply on this reply's branch (the reply before the message of hers it answered) · None at the first"""
    try:
        from open_webui.models.chats import Chats

        if not (chat_id and message_id):
            return None
        m = await Chats.get_message_by_id_and_message_id(chat_id, message_id) or {}
        u = await Chats.get_message_by_id_and_message_id(chat_id, m.get('parentId')) if m.get('parentId') else None
        p = await Chats.get_message_by_id_and_message_id(chat_id, (u or {}).get('parentId')) if (u or {}).get('parentId') else None
        if not p or p.get('role') != 'assistant':
            return None
        text = p.get('content')
        return text if isinstance(text, str) else None
    except Exception:
        return None


async def compared(sha: str, message_id: Any = None) -> Optional[dict]:
    """view() with each text's numbers beside it (the original's, every finished replay's)"""
    got = await asyncio.to_thread(view, sha, message_id)
    if got is None:
        return None
    prev = await previous_reply(got.get('chat_id'), message_id or got.get('message_id'))
    if got.get('original'):
        got['original']['metrics'] = metrics(got['original'].get('content'), prev)
    for r in got['runs']:
        if r.get('state') == 'done':
            r['metrics'] = metrics(r.get('content'), prev)
    got['previous'] = prev is not None
    return got


# ── bring a replay in: a sibling regen of the reply, never replacing it ─────────────────────────────────────────
BROUGHT = 'petal_brought'  # the stamp on a brought message: {from: "replay", model, seed, of} (the ledger reads it there)


def _run_row(sha: str, run_id: str) -> Optional[dict]:
    live = next((j for j in jobs_of(sha) if j.id == run_id), None)
    if live is not None:
        return {'id': live.id, **live.view()}
    for r in reversed(runs(sha)):
        if r.get('kind') == 'run' and r.get('id') == run_id:
            return r
    return None


def _brought_of(sha: str, run_id: str) -> Optional[dict]:
    for r in reversed(runs(sha)):
        if r.get('kind') == 'brought' and r.get('id') == run_id:
            return r
    return None


def owui_model_for(app, served: str, rec: dict, original: dict) -> str:
    """the model id her chat knows for a served name: the reply's own when it's the same name, else the model OWUI lists
    for it on that connection, else the served name itself"""
    if served == rec.get('model') and isinstance(original.get('model'), str):
        return original['model']
    try:
        from open_webui.utils.model_ids import strip_provider_model_prefix

        for mid, m in (getattr(app.state, 'OPENAI_MODELS', None) or {}).items():
            if not isinstance(m, dict) or m.get('urlIdx') != rec.get('url_idx'):
                continue
            raw = m.get('openai') if isinstance(m.get('openai'), dict) else {}
            if strip_provider_model_prefix(str(raw.get('id') or mid), None) == served or mid == served:
                return mid
    except Exception:
        pass
    return served


async def _reload(chat_id: str, message_id: str, user) -> None:
    try:
        from open_webui.socket.main import sio

        await sio.emit('events', {'chat_id': chat_id, 'message_id': message_id, 'data': {'type': 'chat:reload'}},
                       room=f'user:{user.id}')
    except Exception as e:  # her page sees it on its next open
        log.warning(f'🔁 petal replay: the reload did not go out ({type(e).__name__})')


async def bring(app, user, sha: str, run_id: str, message_id: Any = None) -> tuple:
    """a finished replay joins her chat as a sibling regen of the reply it replayed: under the same message of hers,
    never replacing it, stamped `petal_brought {from: "replay", model, seed, of}` · her path stays where she is (only
    her tap moves it) · → (status, body)"""
    from open_webui.models.chat_messages import ChatMessages
    from open_webui.models.chats import Chats
    from open_webui.utils import petal_route_tag

    rec = load(sha)
    if rec is None or rec.get('user_id') not in (None, getattr(user, 'id', None)):
        return 404, {'detail': '🔁 this reply\'s request is no longer kept'}
    row = await asyncio.to_thread(_run_row, sha, run_id)
    if row is None:
        return 404, {'detail': '🔁 no such replay of this reply'}
    if row.get('state') != 'done':
        return 409, {'detail': '🔁 it is still on its way' if row.get('state') in ('queued', 'waiting', 'running')
                     else '🔁 it ended without a reply to bring'}
    content = row.get('content') if isinstance(row.get('content'), str) else ''
    if not content.strip():
        return 409, {'detail': '🔁 it came back empty'}
    if row.get('cut') or ('cut' not in row and not row.get('finish')):
        return 409, {'detail': '🔁 it was cut short: bring a whole one'}
    chat_id = rec.get('chat_id')
    of = message_id or row.get('message_id') or rec.get('message_id')
    if not is_saved_chat_id(chat_id) or not isinstance(of, str):
        return 409, {'detail': '🔁 only a saved chat takes a reply in'}
    was = await asyncio.to_thread(_brought_of, sha, run_id)
    if was and await Chats.get_message_by_id_and_message_id(chat_id, was.get('message_id')):
        return 200, {'message_id': was['message_id'], 'of': was.get('of'), 'already': True}
    served = str(row.get('served') or rec.get('model') or '')
    seed = row.get('seed') if _is_int(row.get('seed')) else rec.get('seed')
    stamp = {'from': 'replay', 'model': served, 'seed': seed, 'of': of}
    new_id = str(uuid.uuid4())
    routes, _ = petal_route_tag.read_map()
    async with Chats._chat_transaction(chat_id) as (session, chat):
        if chat is None or chat.user_id != user.id:
            return 404, {'detail': '🔁 not her chat'}
        got = await ChatMessages.get_messages_map_by_message_ids(chat_id, [of], db=session)
        original = got.get(of)
        if not isinstance(original, dict) or original.get('role') != 'assistant' or not original.get('parentId'):
            return 409, {'detail': '🔁 the reply it replayed is no longer in the chat'}
        parent_id = original['parentId']
        parent = (await ChatMessages.get_messages_map_by_message_ids(chat_id, [parent_id], db=session)).get(parent_id)
        if not isinstance(parent, dict):
            return 409, {'detail': '🔁 the message it answered is no longer in the chat'}
        model_id = owui_model_for(app, served, rec, original)
        route, _ = petal_route_tag.route_of([served, model_id], routes)
        message = {
            'id': new_id, 'parentId': parent_id, 'childrenIds': [], 'role': 'assistant', 'content': content,
            'model': model_id, 'modelName': original.get('modelName') if model_id == original.get('model') else served,
            'modelIdx': original.get('modelIdx', 0), 'timestamp': int(time.time()), 'done': True,
            **({'usage': row['usage']} if isinstance(row.get('usage'), dict) else {}),
            **({'meta': {'route': route}} if route else {}),
            BROUGHT: stamp,
            # 🪪 A-ECHO · whose voice it is: the card it was served as (a reply brought in keeps the card's persona)
            **petal_persona.stamp((getattr(app.state, 'MODELS', None) or {}).get(model_id)),
        }
        history = {'messages': {of: original, parent_id: parent}, 'currentId': chat.current_message_id}
        Chats.upsert_message_to_history(history, new_id, message)
        for mid in (new_id, parent_id):
            m = history['messages'][mid]
            await ChatMessages.upsert_message(mid, chat_id, m.get('user_id') or user.id, m, db=session)
        # her path stays where she is (current_message_id untouched) and the chat keeps its place in her sidebar
    await asyncio.to_thread(append_run, sha, {'kind': 'brought', 'id': run_id, 'message_id': new_id, 'of': of,
                                              'at': round(time.time(), 3), 'user_id': user.id})
    log.info('🔁 petal replay: a replay brought into her chat beside the reply it replayed')
    await _reload(chat_id, new_id, user)
    return 200, {'message_id': new_id, 'of': of, BROUGHT: stamp}


def status(user=None, keep_days: Any = '') -> dict:
    uid = getattr(user, 'id', None)
    hers = keep_days_of(user)
    if keep_days == '':
        asked = hers
    else:
        asked = keep_days if isinstance(keep_days, int) and keep_days >= KEEP_RANGE[0] else None
    return {
        **kept_numbers(uid),
        'keep_days': hers,
        **({'would_let_go': prune(uid, asked, dry=True)} if asked is not None else {}),
        'queue': queue_numbers(),
        'since_boot': dict(_counts),
        'match': match_rates(uid),
        'on': on(),
    }

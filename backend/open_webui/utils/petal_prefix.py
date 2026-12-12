"""
petal_prefix 🧭 — where her prompt first changed since the turn before, and how much vLLM could keep (A58 · A58b)

vLLM's prefix cache keeps what a request shares with the one before it, block by block from its first token, and
computes only the rest: everything after the first change (her pictures' tokens included: the model reads them again).
what the vision tower made of a picture is another cache: vLLM keeps it between requests by the picture's id (A58b:
the sha256 of its bytes, carried as `uuid`), so the tower itself reads each picture once. this reads two requests as
Petal received them and says where the second one first differs, what part of her prompt that spot belongs to (her
eyes' parts, by source), how many of the earlier pictures sit after it, whether her pictures carried their ids, and
roughly how much of the request vLLM could have kept.

- **the estimate:** text counts ~3.5 characters a token, a message ~4 tokens of template around it, a picture its
  tokens after the vision tower (one token per 32 × 32 pixels once resized into [MIN_PIXELS, MAX_PIXELS]: the Qwen-VL
  family's 16-pixel patches merged by two), reuse floored to whole blocks of 16. vLLM's own number, when it gives it
  (`usage.prompt_tokens_details.cached_tokens`, with `--enable-prompt-tokens-details`), always wins over it
- **where:** `system` (her system message: everything after it is computed again) · `history` (an earlier message) ·
  `last` (her previous message: the change sits `after its pictures` or before them) · `reply` (Petal's previous
  reply, as her template replays it: expected) · `new` (her new message: all that came before was kept)
- numbers and source names only; her words appear only when asked for (`words`), for her eyes
"""

from __future__ import annotations

import base64
import hashlib
import math
import struct
from typing import Any, Optional

TOKEN_CHARS = 3.5
MESSAGE_TOKENS = 4
BLOCK = 16
PIXELS_PER_TOKEN = 32 * 32
MIN_PIXELS = 4 * 32 * 32
MAX_PIXELS = 16384 * 32 * 32
UNKNOWN_PICTURE_TOKENS = 1024  # a picture whose size can't be read (a link, not data): said as estimated
SNIPPET = 48


# ── pictures ────────────────────────────────────────────────────────────────────────────────────────────────────────
def _dims(data: bytes) -> Optional[tuple[int, int]]:
    """(width, height) of a PNG, JPEG, GIF or WebP from its first bytes · None when it can't be read"""
    try:
        if data[:8] == b'\x89PNG\r\n\x1a\n' and data[12:16] == b'IHDR':
            return struct.unpack('>II', data[16:24])
        if data[:6] in (b'GIF87a', b'GIF89a'):
            return struct.unpack('<HH', data[6:10])
        if data[:4] == b'RIFF' and data[8:12] == b'WEBP':
            kind = data[12:16]
            if kind == b'VP8X':
                return 1 + int.from_bytes(data[24:27], 'little'), 1 + int.from_bytes(data[27:30], 'little')
            if kind == b'VP8 ':
                w, h = struct.unpack('<HH', data[26:30])
                return w & 0x3FFF, h & 0x3FFF
            if kind == b'VP8L':
                b = data[21:25]
                return 1 + (((b[1] & 0x3F) << 8) | b[0]), 1 + (((b[3] & 0xF) << 10) | (b[2] << 2) | ((b[1] & 0xC0) >> 6))
        if data[:2] == b'\xff\xd8':
            i = 2
            while i + 9 < len(data):
                if data[i] != 0xFF:
                    i += 1
                    continue
                marker = data[i + 1]
                if marker in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
                    h, w = struct.unpack('>HH', data[i + 5:i + 9])
                    return w, h
                i += 2 + struct.unpack('>H', data[i + 2:i + 4])[0]
    except Exception:
        return None
    return None


def picture_url(part: Any) -> Optional[str]:
    if not isinstance(part, dict):
        return None
    if part.get('type') == 'image_url':
        v = part.get('image_url')
        return v.get('url') if isinstance(v, dict) else v if isinstance(v, str) else None
    if part.get('type') in ('input_image', 'image'):
        v = part.get('image_url') or part.get('url')
        return v if isinstance(v, str) else None
    return None


def picture_tokens(url: Optional[str]) -> tuple[int, bool]:
    """(its tokens after the vision tower, measured) · measured False: the size couldn't be read (estimated)"""
    if isinstance(url, str) and url.startswith('data:') and ',' in url:
        try:
            head = base64.b64decode(url.split(',', 1)[1][:4096] + '===', validate=False)
            dims = _dims(head)
        except Exception:
            dims = None
        if dims and dims[0] > 0 and dims[1] > 0:
            w, h = dims
            px = w * h
            scale = 1.0
            if px > MAX_PIXELS:
                scale = math.sqrt(MAX_PIXELS / px)
            elif px < MIN_PIXELS:
                scale = math.sqrt(MIN_PIXELS / px)
            tw = max(1, round(w * scale / 32))
            th = max(1, round(h * scale / 32))
            return tw * th, True
    return UNKNOWN_PICTURE_TOKENS, False


def _sha12(s: str) -> str:
    return hashlib.sha256(s.encode('utf-8', 'surrogatepass')).hexdigest()[:12]


# ── a request, as pieces ────────────────────────────────────────────────────────────────────────────────────────────
def pieces_of(message: Any) -> list[tuple[str, str]]:
    """a message's content as [(kind, value)]: ('text', words) · ('picture', sha12 of its url)"""
    if not isinstance(message, dict):
        return []
    content = message.get('content')
    if isinstance(content, str):
        return [('text', content)]
    out = []
    if isinstance(content, list):
        for part in content:
            url = picture_url(part)
            if url is not None:
                out.append(('picture', _sha12(url)))
            elif isinstance(part, dict) and isinstance(part.get('text'), str):
                out.append(('text', part['text']))
    return out


def picture_ids(messages: Any) -> list[Optional[str]]:
    """every picture part's id (`uuid`) in order · None for a picture sent without one"""
    out: list[Optional[str]] = []
    for m in messages if isinstance(messages, list) else []:
        content = m.get('content') if isinstance(m, dict) else None
        for part in content if isinstance(content, list) else []:
            if picture_url(part) is not None:
                v = part.get('uuid')
                out.append(v if isinstance(v, str) and v else None)
    return out


def _tokens(kind: str, value: str, urls: dict) -> int:
    if kind == 'picture':
        return urls.get(value, (UNKNOWN_PICTURE_TOKENS, False))[0]
    return math.ceil(len(value) / TOKEN_CHARS)


def _urls(messages: list) -> dict:
    out = {}
    for m in messages or []:
        content = m.get('content') if isinstance(m, dict) else None
        for part in content if isinstance(content, list) else []:
            url = picture_url(part)
            if url is not None:
                out.setdefault(_sha12(url), picture_tokens(url))
    return out


def size_of(messages: list) -> dict:
    """{tokens, pictures, picture_tokens, measured} · the whole request, estimated"""
    urls = _urls(messages)
    total = pics = pic_tokens = 0
    for m in messages or []:
        total += MESSAGE_TOKENS
        for kind, value in pieces_of(m):
            t = _tokens(kind, value, urls)
            total += t
            if kind == 'picture':
                pics += 1
                pic_tokens += t
    return {'tokens': total, 'pictures': pics, 'picture_tokens': pic_tokens,
            'measured': all(v[1] for v in urls.values())}


def _common(a: str, b: str) -> int:
    n = min(len(a), len(b))
    i = 0
    step = 4096
    while i < n and a[i:i + step] == b[i:i + step]:
        i += step
    i = min(i, n)  # every whole chunk before i matched
    while i < n and a[i] == b[i]:
        i += 1
    return i


def _last_user(messages: list) -> Optional[int]:
    for i in range(len(messages) - 1, -1, -1):
        if isinstance(messages[i], dict) and messages[i].get('role') == 'user':
            return i
    return None


def first_change(prev: list, cur: list) -> dict:
    """where `cur` first differs from `prev`, and what that costs · {same, message, role, part, offset, where,
    after_pictures, tokens_before, tokens, reusable, reuse, pictures, pictures_kept, pictures_again, measured}"""
    prev = prev if isinstance(prev, list) else []
    cur = cur if isinstance(cur, list) else []
    urls = _urls(cur)
    size = size_of(cur)
    before = 0
    at = None
    for i, m in enumerate(cur):
        p = prev[i] if i < len(prev) else None
        if not isinstance(p, dict) or p.get('role') != (m.get('role') if isinstance(m, dict) else None):
            at = {'message': i, 'part': 0, 'offset': 0}
            break
        before += MESSAGE_TOKENS
        a, b = pieces_of(p), pieces_of(m)
        for j, (kind, value) in enumerate(b):
            if j >= len(a) or a[j][0] != kind:
                at = {'message': i, 'part': j, 'offset': 0}
                break
            if kind == 'picture':
                if a[j][1] != value:
                    at = {'message': i, 'part': j, 'offset': 0}
                    break
                before += _tokens(kind, value, urls)
                continue
            k = _common(a[j][1], value)
            if k < len(value) or k < len(a[j][1]):
                before += math.floor(k / TOKEN_CHARS)
                at = {'message': i, 'part': j, 'offset': k}
                break
            before += _tokens(kind, value, urls)
        if at:
            break
        if len(a) > len(b):  # the earlier request held more in this message: the change sits at its end
            at = {'message': i, 'part': len(b), 'offset': 0}
            break
    if at is None and len(cur) == len(prev):
        return {'same': True, 'tokens': size['tokens'], 'reusable': size['tokens'], 'reuse': 1.0, 'tokens_before': size['tokens'],
                'pictures': size['pictures'], 'pictures_kept': size['pictures'], 'pictures_again': 0,
                'measured': size['measured']}
    if at is None:  # cur only adds messages after everything prev held
        at = {'message': len(prev), 'part': 0, 'offset': 0}
    i = at['message']
    m = cur[i] if i < len(cur) else {}
    role = m.get('role') if isinstance(m, dict) else None
    last_prev = _last_user(prev)
    if i == 0 and role == 'system':
        where = 'system'
    elif last_prev is not None and i == last_prev:
        where = 'last'
    elif role == 'assistant' and (last_prev is None or i > last_prev):
        where = 'reply'
    elif i >= len(prev) or (last_prev is not None and i > last_prev and role == 'user'):
        where = 'new'
    else:
        where = 'history'
    # the pictures the earlier request already held, and which of them sit after the change
    old = {v for msg in prev for kind, v in pieces_of(msg) if kind == 'picture'}
    kept = again = 0
    for mi, msg in enumerate(cur):
        for pj, (kind, v) in enumerate(pieces_of(msg)):
            if kind != 'picture' or v not in old:
                continue
            if (mi, pj) < (i, at['part']):
                kept += 1
            else:
                again += 1
    pieces = pieces_of(m) if isinstance(m, dict) else []
    after_pictures = any(k == 'picture' for k, _ in pieces[:at['part']])
    reusable = (before // BLOCK) * BLOCK
    return {
        'same': False,
        'message': i,
        'role': role,
        'part': at['part'],
        'offset': at['offset'],
        'where': where,
        'after_pictures': after_pictures,
        'tokens_before': before,
        'tokens': size['tokens'],
        'reusable': reusable,
        'reuse': round(reusable / size['tokens'], 4) if size['tokens'] else 0.0,
        'pictures': size['pictures'],
        'pictures_kept': kept,
        'pictures_again': again,
        'measured': size['measured'],
    }


def source_at(messages: list, change: dict, parts: list) -> Optional[str]:
    """which of her eyes' parts the changed spot belongs to (by source) · 'card' for the system prompt's own words
    · None when nothing reported covers it"""
    if not isinstance(change, dict) or change.get('same'):
        return None
    i, j, k = change.get('message'), change.get('part'), change.get('offset') or 0
    m = messages[i] if isinstance(i, int) and 0 <= i < len(messages) else None
    pieces = pieces_of(m)
    if not pieces or not isinstance(j, int) or j >= len(pieces) or pieces[j][0] != 'text':
        return None
    text = pieces[j][1]
    best = None
    for p in parts or []:
        if not isinstance(p, dict):
            continue
        t = p.get('text')
        if not isinstance(t, str) or not t.strip():
            continue
        start = text.find(t)
        while start >= 0:
            if start <= k < start + max(len(t), 1) or (k == start + len(t) and k == len(text)):
                if best is None or len(t) < best[1]:
                    best = (str(p.get('source') or '?'), len(t))
                break
            start = text.find(t, start + 1)
    if best:
        return best[0]
    return 'card' if change.get('where') == 'system' else None


def snippet(messages: list, change: dict, prev: Optional[list] = None) -> dict:
    """a few characters on each side of the change, for her eyes only (never in a report)"""
    i, j, k = change.get('message'), change.get('part'), change.get('offset') or 0
    out = {}
    for name, msgs in (('now', messages), ('before', prev or [])):
        m = msgs[i] if isinstance(i, int) and 0 <= i < len(msgs) else None
        pieces = pieces_of(m)
        if pieces and isinstance(j, int) and j < len(pieces) and pieces[j][0] == 'text':
            t = pieces[j][1]
            out[name] = t[max(0, k - SNIPPET // 2):k + SNIPPET]
    return out


def cached_of(usage: Any) -> Optional[int]:
    """vLLM's own count of the prompt tokens it reused (`--enable-prompt-tokens-details`) · None when it didn't say"""
    if not isinstance(usage, dict):
        return None
    details = usage.get('prompt_tokens_details')
    if isinstance(details, dict) and isinstance(details.get('cached_tokens'), int):
        return details['cached_tokens']
    return None


def prompt_of(usage: Any) -> Optional[int]:
    if not isinstance(usage, dict):
        return None
    for key in ('prompt_tokens', 'input_tokens'):
        if isinstance(usage.get(key), int):
            return usage[key]
    return None


def _same_picture_ids(prev: list, cur: list) -> tuple[int, int]:
    """(pictures found in both requests, those whose id changed between them) · a picture is the same when its url is"""
    def by_url(messages):
        out = {}
        for m in messages if isinstance(messages, list) else []:
            content = m.get('content') if isinstance(m, dict) else None
            for part in content if isinstance(content, list) else []:
                url = picture_url(part)
                if url is not None:
                    v = part.get('uuid')
                    out[_sha12(url)] = v if isinstance(v, str) and v else None
        return out

    a, b = by_url(prev), by_url(cur)
    both = [k for k in b if k in a]
    return len(both), sum(1 for k in both if a[k] != b[k])


# ── a chat, turn by turn (her eyes' records) ───────────────────────────────────────────────────────────────────────
def eyes_rounds(chat_id: str, limit: int = 200) -> list[dict]:
    """the first round of every reply her eyes kept for a chat, oldest first · [] when none"""
    import gzip
    import json

    from open_webui.utils import petal_eyes as eyes

    d = eyes.home() / str(chat_id or '')
    if not eyes._ID.match(str(chat_id or '')) or not d.is_dir():
        return []
    out = []
    for p in d.iterdir():
        if not p.name.endswith('.json.gz') or eyes._ROUND.search(p.name) or p.name.startswith('.'):
            continue
        try:
            rec = json.loads(gzip.decompress(p.read_bytes()))
        except Exception:
            continue  # a round still being written (or broken): skipped
        if isinstance(rec, dict) and isinstance(rec.get('payload'), dict):
            out.append(rec)
    out.sort(key=lambda r: (float(r.get('at') or 0), str(r.get('message_id') or '')))
    return out[-limit:]


def verdict(rows: list, summary: dict) -> str:
    """one plain sentence, numbers only"""
    turns = summary.get('turns') or 0
    if turns < 2:
        return 'one turn or none kept here: nothing to compare yet'
    wh = summary.get('where') or {}
    hit = summary.get('vllm_hit')
    late = (wh.get('new', 0) + wh.get('reply', 0) + wh.get('same', 0)) + summary.get('last_after_pictures', 0)
    said = []
    if wh.get('system'):
        src = ', '.join(f'{k} {v}' for k, v in sorted((summary.get('sources') or {}).items(), key=lambda kv: -kv[1])) or 'her card'
        said.append(f"her prompt changed inside the system message on {wh['system']} of {turns - 1} turns ({src}): "
                    "the model read everything after it again, her pictures' tokens included")
    elif late >= turns - 1:
        said.append('only her new words and the last reply were new on every turn')
    pics, named = summary.get('pictures') or 0, summary.get('named') or 0
    if pics:
        said.append(f'{named} of {pics} picture parts carried their id' + (
            ': the tower read each picture once' if named == pics and summary.get('ids_stable', True)
            else ': a picture without its id is named by vLLM from its bytes'))
    if hit is not None:
        said.append(f"vLLM says it reused {round(hit * 100)} % of the prompt on average ({summary.get('vllm_turns')} turns)")
        if hit < 0.2 and not wh.get('system') and late >= turns - 1:
            said.append("only the newest words changed but vLLM kept almost nothing: its prefix cache isn't carrying this model")
    else:
        said.append('vLLM gave no cached-token count (start it with --enable-prompt-tokens-details to see its own)')
    return ' · '.join(said)


async def report(chat_id: str, *, words: bool = False, limit: int = 60) -> dict:
    """turn by turn: where her prompt first changed, its part, the pictures read again, the estimate and vLLM's own
    reuse (her replies' usage) · {chat, rows, summary, verdict}"""
    import asyncio

    from open_webui.models.chats import Chats

    rounds = await asyncio.to_thread(eyes_rounds, chat_id, limit + 1)
    usage = {}
    try:
        mm = await Chats.get_messages_map_by_chat_id(chat_id) or {}
        usage = {mid: m.get('usage') for mid, m in mm.items() if isinstance(m, dict) and m.get('role') == 'assistant'}
    except Exception:
        usage = {}
    rows, prev = [], None
    unstable = 0
    where: dict = {}
    sources: dict = {}
    last_after = 0
    hits = []
    for rec in rounds:
        msgs = rec['payload'].get('messages') or []
        size = size_of(msgs)
        u = usage.get(rec.get('message_id'))
        cached, prompt = cached_of(u), prompt_of(u)
        ids = picture_ids(msgs)
        row = {'reply': str(rec.get('message_id') or '')[:8], 'at': rec.get('at'), 'tokens': size['tokens'],
               'pictures': size['pictures'], 'picture_tokens': size['picture_tokens'], 'measured': size['measured'],
               'named': sum(1 for v in ids if v), 'vllm_prompt': prompt, 'vllm_cached': cached,
               'vllm_hit': round(cached / prompt, 4) if cached is not None and prompt else None}
        if prev is not None:
            before = {v for v in picture_ids(prev['payload'].get('messages') or []) if v}
            row['ids_again'] = sum(1 for v in ids if v and v in before)  # the same pictures, found again by their ids
            pairs = _same_picture_ids(prev['payload'].get('messages') or [], msgs)
            unstable += pairs[1]
        if row['vllm_hit'] is not None and prev is not None:
            hits.append(row['vllm_hit'])
        if prev is not None:
            ch = first_change(prev['payload'].get('messages') or [], msgs)
            src = source_at(msgs, ch, rec.get('parts') or [])
            w = 'same' if ch.get('same') else ch['where']
            where[w] = where.get(w, 0) + 1
            if w == 'system':
                sources[src or 'her card'] = sources.get(src or 'her card', 0) + 1
            if w == 'last' and ch.get('after_pictures'):
                last_after += 1
            row['change'] = {k: ch.get(k) for k in ('where', 'message', 'role', 'part', 'after_pictures', 'tokens_before',
                                                    'reusable', 'reuse', 'pictures_kept', 'pictures_again')}
            row['change']['source'] = src
            if words and not ch.get('same'):
                row['change']['words'] = snippet(msgs, ch, prev['payload'].get('messages') or [])
        rows.append(row)
        prev = rec
    rows = rows[-limit:]
    est = [r['change']['reuse'] for r in rows if r.get('change') and r['change'].get('reuse') is not None]
    summary = {
        'turns': len(rows),
        'where': where,
        'sources': sources,
        'last_after_pictures': last_after,
        'pictures_again': sum((r.get('change') or {}).get('pictures_again') or 0 for r in rows),
        'pictures': sum(r.get('pictures') or 0 for r in rows),
        'named': sum(r.get('named') or 0 for r in rows),
        'ids_stable': unstable == 0,
        'est_reuse': round(sum(est) / len(est), 4) if est else None,
        'vllm_hit': round(sum(hits) / len(hits), 4) if hits else None,
        'vllm_turns': len(hits),
    }
    return {'chat': str(chat_id)[:8], 'rows': rows, 'summary': summary, 'verdict': verdict(rows, summary)}

"""
petal_path_review 🌿 — her review of moved paths (slice A61c)

A61's finder (utils/petal_paths.py) says which chats look moved. some were slips of an old goto (the path jumped to
the newest regen and she never wrote there); others are her own creative regens, where she kept her favourite. this
decides nothing for her: it shows each candidate as a card and does only what she taps.

- **candidates:** `looks_moved` and `newest_taken_below == 0` (and never `newest_below_mark`): a path below a mark
  that took the newest regens at every turn is hers to keep, never touched. a chat already sitting on its newest leaf
  has nothing to put back and shows no card
- **the card:** the chat's title, the message where its path sits now (a short preview and its time) beside the
  newest branch's (its newest leaf), and whether the two are sibling regens of the same message of hers
- **put back:** the chat's current path → its newest leaf (only the chat's current message moves: no message is ever
  edited or deleted, the sidebar order stays). each one is a line in `path-restores.jsonl` `{chat_id, from_id, to_id,
  at}`; **undo** puts the old one back (refused when her path moved since: her later choice stands)
- **keep, my pick:** the path stays; the card stops showing (for these two). when the two are siblings of one message
  of hers, the ledger hears her choice: `POST <ledger>/pairs/review {pair_sha12, verdict: pick, ids, reviewer: lily,
  from: path-review, at}` (chosen = the reply she kept, rejected = the newer sibling), with its admin key, from here
  only. a pick that couldn't be told (the ledger away, no key yet) waits and goes again at her next look; one the
  ledger refused (it knows no such pair) is kept as refused. non-siblings: kept, no pair
- **skip:** nothing (the card stays in the list)
- **pair_sha12:** the first 12 hex of sha256 over `json.dumps({"chosen", "rejected"}, sort_keys, ensure_ascii=False,
  separators=(",", ":"))`, each side the ledger's own `[{role: assistant, content}]`. the ledger's own row for these
  ids is read first when its pairs file is here (`meta.pair_sha12`), so the name is always the ledger's
- **where it lives:** the fork's one home: `path-restores.jsonl` and `path-review.json` (her keeps and what the
  ledger said), 700/600, ids and numbers only · env `PETAL_LEDGER_URL` (http://127.0.0.1:8781, loopback only) ·
  `PETAL_LEDGER_ADMIN_KEY` or `_secrets/petal-ledger-admin.key` (600/400, never logged) · `PETAL_LEDGER_PAIRS`
- **read back (item 3, dec 16):** the ledger keeps its own record of her word: `soft-hints/reviews.jsonl` (every
  review it took) and `soft-hints/replayed.json` (its one replay of the picks it had refused), in its folder
  (`PETAL_LEDGER_OUT`, else `Petal-App-Data/petal-ledger`). each look reads them, read only (ids, names, verdicts and
  times: no words), and every kept pick takes the ledger's latest word: `held` (it holds her pick: a pair by her
  hand, one it held already, or a pair it found and she confirmed) · `withdrawn` (a later no) · a pick refused again
  at the replay says so. the word the fork had before stays in `was`, and the body sent is never changed (the
  ledger names its replays by it). a pick the ledger already holds is never sent again: not by her look's re-send,
  not by a keep of the same two
"""

from __future__ import annotations

import asyncio
import fcntl
import hashlib
import ipaddress
import json
import logging
import os
import re
import stat
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from open_webui.utils import petal_home, petal_paths

log = logging.getLogger(__name__)

URL_ENV = 'PETAL_LEDGER_URL'
DEFAULT_URL = 'http://127.0.0.1:8781'
KEY_ENV = 'PETAL_LEDGER_ADMIN_KEY'
PAIRS_ENV = 'PETAL_LEDGER_PAIRS'
OUT_ENV = 'PETAL_LEDGER_OUT'  # the ledger's own folder, by the ledger's own name for it
PICKS = 60  # her latest kept picks shown with their state
TIMEOUT_S = 3.0
FROM = 'path-review'
PREVIEW = 280  # characters of a message shown on a card
RECENT = 12  # put-backs offered for undo
_DETAILS = re.compile(r'<details\b[^>]*>.*?</details>', re.S | re.I)


# ── the card ───────────────────────────────────────────────────────────────────────────────────────────────────────
def candidate(row: dict | None) -> bool:
    """her rule: looks moved, nothing taken below a mark, never a path below a mark that took the newest regens"""
    return bool(row) and bool(row.get('looks_moved')) and not row.get('newest_taken_below') \
        and not row.get('newest_below_mark') and not row.get('gone')


def newest_leaf(messages: dict) -> str | None:
    """the chat's newest leaf (the latest message with no reply below it) · None in an empty chat"""
    kids = {m.get('parentId') for m in messages.values() if isinstance(m, dict) and m.get('parentId')}
    leaves = [k for k, m in messages.items() if isinstance(m, dict) and k not in kids]
    return max(leaves, key=lambda k: (petal_paths._ts(messages[k]), k)) if leaves else None


def leaf_of(messages: dict, current: str | None) -> str | None:
    """where the path sits: its current message, walked down its newest child if it isn't a leaf (as the rig reads)"""
    seen = set()
    cur = current if isinstance(messages.get(current), dict) else None
    while cur and cur not in seen:
        seen.add(cur)
        kids = [k for k in (messages[cur].get('childrenIds') or []) if isinstance(messages.get(k), dict)]
        if not kids:
            return cur
        cur = kids[-1]
    return cur


def preview(m: Any) -> str:
    c = m.get('content') if isinstance(m, dict) else None
    if not isinstance(c, str):
        c = ''
    c = re.sub(r'\s+', ' ', _DETAILS.sub(' ', c)).strip()
    return c if len(c) <= PREVIEW else c[: PREVIEW - 1].rstrip() + '…'


def side(messages: dict, mid: str) -> dict:
    m = messages.get(mid) or {}
    return {'id': mid, 'role': m.get('role'), 'preview': preview(m), 'at': int(petal_paths._ts(m)) or None}


def siblings(messages: dict, a: str, b: str) -> bool:
    """two replies answering the same message of hers (sibling regens)"""
    ma, mb = messages.get(a) or {}, messages.get(b) or {}
    parent = messages.get(ma.get('parentId')) if ma.get('parentId') else None
    return bool(parent) and ma.get('parentId') == mb.get('parentId') and parent.get('role') == 'user' \
        and ma.get('role') == 'assistant' and mb.get('role') == 'assistant' and a != b


def card(chat_id: str, title: str | None, history: dict, row: dict) -> dict | None:
    """the card of one candidate chat · None when it has nothing to put back (already at its newest leaf)"""
    messages = (history or {}).get('messages') or {}
    now = leaf_of(messages, (history or {}).get('currentId'))
    newest = newest_leaf(messages)
    if not now or not newest or now == newest:
        return None
    return {'chat_id': chat_id, 'title': title or '', 'now': side(messages, now), 'newest': side(messages, newest),
            'siblings': siblings(messages, now, newest), 'parent_id': (messages.get(now) or {}).get('parentId'),
            'why': [k for k in ('latest_words_elsewhere', 'left_pick_sides', 'thumbed_down_on_path') if row.get(k)]}


# ── where it lives ─────────────────────────────────────────────────────────────────────────────────────────────────
def restores_path() -> Path:
    return petal_home.home() / 'path-restores.jsonl'


def review_path() -> Path:
    return petal_home.home() / 'path-review.json'


def _ready() -> Path:
    d = petal_home.home()
    d.mkdir(parents=True, exist_ok=True)
    try:
        os.chmod(d, 0o700)
    except OSError:
        pass
    return d


def _append(row: dict) -> None:
    _ready()
    fd = os.open(restores_path(), os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
    with os.fdopen(fd, 'a', encoding='utf-8') as f:
        f.write(json.dumps(row, ensure_ascii=False, separators=(',', ':')) + '\n')


def restores() -> list:
    try:
        lines = restores_path().read_text(encoding='utf-8').splitlines()
    except OSError:
        return []
    out = []
    for x in lines:
        try:
            r = json.loads(x)
        except ValueError:
            continue
        if isinstance(r, dict) and r.get('chat_id'):
            out.append(r)
    return out


def standing_restores() -> list:
    """put-backs not undone, newest first (the latest line per chat decides)"""
    last: dict = {}
    for r in restores():
        last[r['chat_id']] = r
    return sorted((r for r in last.values() if not r.get('undo')), key=lambda r: r.get('at') or 0, reverse=True)


def _load_review() -> dict:
    try:
        raw = json.loads(review_path().read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return {'v': 1, 'kept': {}}
    if not isinstance(raw, dict) or not isinstance(raw.get('kept'), dict):
        return {'v': 1, 'kept': {}}
    return raw


def _mutate_review(fn):
    d = _ready()
    with open(d / '.path-review.lock', 'a') as lock:
        try:
            os.chmod(lock.name, 0o600)
        except OSError:
            pass
        fcntl.flock(lock, fcntl.LOCK_EX)
        try:
            doc = _load_review()
            out = fn(doc)
            fd, tmp = tempfile.mkstemp(prefix='.path-review.', suffix='.tmp', dir=d)
            try:
                with os.fdopen(fd, 'w', encoding='utf-8') as f:
                    json.dump(doc, f, ensure_ascii=False, separators=(',', ':'))
                os.chmod(tmp, 0o600)
                os.replace(tmp, review_path())
            except Exception:
                try:
                    os.unlink(tmp)
                except OSError:
                    pass
                raise
            return out
        finally:
            fcntl.flock(lock, fcntl.LOCK_UN)


def kept_for(doc: dict, c: dict) -> dict | None:
    """her keep of this card (the same two messages) · None when she hasn't kept these two"""
    k = doc.get('kept', {}).get(c['chat_id'])
    if isinstance(k, dict) and k.get('now') == c['now']['id'] and k.get('newest') == c['newest']['id']:
        return k
    return None


# ── the current path moves (one column, under the chat's own lock) ─────────────────────────────────────────────────
async def set_current(chat_id: str, to_id: str, expect: str | None) -> tuple[bool, str]:
    """the chat's current message → to_id, only while it still is `expect` (her path never jumps under her) · no
    message is touched, the chat's time is not"""
    from open_webui.models.chat_messages import ChatMessage
    from open_webui.models.chats import Chats

    async with Chats._chat_transaction(chat_id) as (session, chat):
        if chat is None:
            return False, 'the chat is gone'
        row = await session.get(ChatMessage, f'{chat_id}-{to_id}')
        if row is None:
            return False, 'no such message in this chat'
        if expect is not None and chat.current_message_id != expect:
            msgs = None
            # a current message that isn't a leaf reads as its newest descendant (the rig repairs it on read)
            if chat.current_message_id:
                from open_webui.models.chat_messages import ChatMessages

                msgs = await ChatMessages.get_messages_map_by_chat_id(chat_id, db=session) or {}
            if not msgs or leaf_of(msgs, chat.current_message_id) != expect:
                return False, 'her path moved since'
        chat.current_message_id = to_id
    return True, ''


# ── the ledger ─────────────────────────────────────────────────────────────────────────────────────────────────────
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


def ledger_url() -> tuple[str | None, str | None]:
    raw = os.environ.get(URL_ENV)
    raw = DEFAULT_URL if raw is None else raw.strip()
    if not raw or raw.lower() in ('off', 'none', '0', 'false'):
        return None, 'off'
    try:
        parts = urlsplit(raw)
    except ValueError:
        return None, 'not a url'
    if parts.scheme not in ('http', 'https') or not _loopback(parts.hostname):
        return None, 'not on this machine'
    return raw.rstrip('/'), None


def ledger_key() -> str | None:
    """the ledger's admin key: the env first, then her secrets file (only while it's hers alone: 600/400)"""
    k = (os.environ.get(KEY_ENV) or '').strip()
    if k:
        return k
    p = petal_home.app_data() / '_secrets' / 'petal-ledger-admin.key'
    try:
        st = p.stat()
        if stat.S_IMODE(st.st_mode) not in (0o600, 0o400):
            return None
        return p.read_text(encoding='utf-8').strip() or None
    except OSError:
        return None


def pair_sha12(chosen: Any, rejected: Any) -> str:
    blob = json.dumps({'chosen': chosen, 'rejected': rejected}, sort_keys=True, ensure_ascii=False, separators=(',', ':'))
    return hashlib.sha256(blob.encode('utf-8')).hexdigest()[:12]


def pairs_file() -> Path:
    raw = (os.environ.get(PAIRS_ENV) or '').strip()
    return Path(raw).expanduser() if raw else petal_home.app_data() / 'petal-ledger' / 'pairs.jsonl'


def ledger_sha(chat_id: str, chosen_id: str, rejected_id: str) -> str | None:
    """the ledger's own name for this pair, from its pairs file when it's here (read only, its words never kept)"""
    p = pairs_file()
    try:
        f = open(p, encoding='utf-8')
    except OSError:
        return None
    with f:
        for line in f:
            if chosen_id not in line or rejected_id not in line:
                continue
            try:
                row = json.loads(line)
            except ValueError:
                continue
            m = row.get('meta') if isinstance(row, dict) else None
            if not isinstance(m, dict) or m.get('chat_id') != chat_id or m.get('chosen_id') != chosen_id \
                    or m.get('rejected_id') != rejected_id:
                continue
            sha = m.get('pair_sha12')
            if isinstance(sha, str) and re.fullmatch(r'[0-9a-f]{12}', sha):
                return sha
            return pair_sha12(row.get('chosen'), row.get('rejected'))
    return None


def pair_of(chat_id: str, messages: dict, kept: str, newer: str) -> dict:
    """her pick as the ledger reads it: chosen = the reply she kept, rejected = the newer sibling"""
    content = lambda mid: (messages.get(mid) or {}).get('content') if isinstance((messages.get(mid) or {}).get('content'), str) else ''  # noqa: E731
    sha = ledger_sha(chat_id, kept, newer) or pair_sha12([{'role': 'assistant', 'content': content(kept)}],
                                                         [{'role': 'assistant', 'content': content(newer)}])
    ids = {'chat_id': chat_id, 'chosen_message_id': kept, 'rejected_message_id': newer}
    parent = (messages.get(kept) or {}).get('parentId')
    if parent:
        ids['parent_message_id'] = parent
    return {'pair_sha12': sha, 'verdict': 'pick', 'ids': ids, 'reviewer': 'lily', 'from': FROM,
            'at': datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')}


async def tell_ledger(body: dict) -> dict:
    """→ {state: sent | refused | waiting, why?} · from here only (no Origin), with its admin key"""
    url, off = ledger_url()
    if url is None:
        return {'state': 'waiting', 'why': f'the ledger is {off}'}
    key = ledger_key()
    if not key:
        return {'state': 'waiting', 'why': 'no ledger key here yet'}
    import aiohttp

    try:
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=TIMEOUT_S), trust_env=False) as s:
            async with s.post(url + '/pairs/review', json=body, headers={'Authorization': f'Bearer {key}',
                                                                          'Accept': 'application/json'}) as r:
                try:
                    got = await r.json(content_type=None)
                except ValueError:
                    got = None
                if r.status == 200 and isinstance(got, dict) and got.get('ok'):
                    return {'state': 'sent', 'superseded': bool(got.get('superseded')), **_answer(got)}
                # the ledger says why in `why` (older doors: `error` or `detail`)
                word = (got.get('why') or got.get('error') or got.get('detail')) if isinstance(got, dict) else None
                if r.status in (400, 409, 422):
                    return {'state': 'refused', 'why': str(word or r.status)[:160]}
                if r.status in (401, 403):
                    return {'state': 'waiting', 'why': 'the ledger refused the key'}
                return {'state': 'waiting', 'why': f'the ledger answered {r.status}'}
    except (asyncio.TimeoutError, TimeoutError):
        return {'state': 'waiting', 'why': 'the ledger is slow'}
    except Exception as e:
        return {'state': 'waiting', 'why': f'the ledger is away ({type(e).__name__})'}


def _answer(got: dict) -> dict:
    """what the ledger's yes said, kept beside the pick: its own name for the pair, by her hand, or held already"""
    ans: dict = {}
    sha = got.get('pair_sha12')
    if isinstance(sha, str) and re.fullmatch(r'[0-9a-f]{12}', sha):
        ans['pair_sha12'] = sha
    if got.get('hand') is True:
        ans['hand'] = True
    if isinstance(got.get('already'), str) and got['already']:
        ans['already'] = got['already'][:40]
    return {'answer': ans} if ans else {}


# ── the ledger's own record of her word, read back (item 3) ────────────────────────────────────────────────────────
_ID3 = ('chat_id', 'chosen_message_id', 'rejected_message_id')


def ledger_out() -> Path:
    raw = (os.environ.get(OUT_ENV) or '').strip()
    return Path(raw).expanduser() if raw else petal_home.app_data() / 'petal-ledger'


def ledger_reviews_path() -> Path:
    return ledger_out() / 'soft-hints' / 'reviews.jsonl'


def ledger_replayed_path() -> Path:
    return ledger_out() / 'soft-hints' / 'replayed.json'


def replay_key(body: Any) -> str:
    """the ledger's name for one body it replayed: sha256 over its JSON (keys sorted, no spaces, unicode kept), 16 hex"""
    blob = json.dumps(body, sort_keys=True, ensure_ascii=False, separators=(',', ':'))
    return hashlib.sha256(blob.encode('utf-8')).hexdigest()[:16]


def _id3(ids: Any) -> tuple | None:
    if not isinstance(ids, dict):
        return None
    t = tuple(ids.get(k) for k in _ID3)
    return t if all(isinstance(x, str) and x for x in t) else None


def _iso(v: Any) -> str | None:
    return v[:40] if isinstance(v, str) and v else None


def ledger_record() -> dict:
    """the ledger's record of her word on pairs, read only, kept to ids, names, verdicts and times (no words) ·
    → {readable, reviews: [{pair_sha12, verdict, id3, hand, already, from, at}…] in the ledger's own order,
       replayed: {key: {ok, pair_sha12?, why?, at?}} | None}"""
    rows: list = []
    readable = False
    try:
        with open(ledger_reviews_path(), encoding='utf-8') as f:
            readable = True
            for line in f:
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                sha = r.get('pair_sha12') if isinstance(r, dict) else None
                if not isinstance(sha, str) or not re.fullmatch(r'[0-9a-f]{12}', sha) or r.get('verdict') not in ('pick', 'no'):
                    continue
                already = r.get('already')
                rows.append({'pair_sha12': sha, 'verdict': r['verdict'], 'id3': _id3(r.get('ids')),
                             'hand': r.get('hand') is True, 'already': already[:40] if isinstance(already, str) and already else None,
                             'from': str(r.get('from') or '')[:60], 'at': _iso(r.get('received_at'))})
    except OSError:
        pass
    replayed = None
    try:
        d = json.loads(ledger_replayed_path().read_text(encoding='utf-8'))
        done = d.get('done') if isinstance(d, dict) else None
        if isinstance(done, dict):
            replayed = {k: v for k, v in done.items() if isinstance(k, str) and isinstance(v, dict)}
            readable = True
    except (OSError, ValueError):
        pass
    return {'readable': readable, 'reviews': rows, 'replayed': replayed}


def truth_of(body: Any, rec: dict) -> dict | None:
    """the ledger's latest word on this pick, from its own record · None when it holds nothing of it ·
    → {verdict: pick | no, pair_sha12, how: hand | already | confirmed | replayed, already?, from?, at?}
      or {replay: refused, why?, at?} (refused again when the ledger replayed it, its once)"""
    if not isinstance(body, dict):
        return None
    rows = rec.get('reviews') or []
    id3 = _id3(body.get('ids'))
    mine = [r for r in rows if id3 and r['id3'] == id3]
    names = {r['pair_sha12'] for r in mine}  # the ledger's own names for this pick
    rep = (rec.get('replayed') or {}).get(replay_key(body))
    taken = isinstance(rep, dict) and rep.get('ok') is True and isinstance(rep.get('pair_sha12'), str)
    if taken:
        names.add(rep['pair_sha12'])
    latest = None
    for r in rows:  # her latest word on the pair decides (a later no takes it back, as the ledger reads it)
        if r['pair_sha12'] in names:
            latest = r
    if latest is not None:
        first = mine[0] if mine else latest  # how the ledger first took it
        out = {'verdict': latest['verdict'], 'pair_sha12': latest['pair_sha12'],
               'how': 'hand' if first['hand'] else 'already' if first['already'] else 'confirmed'}
        if first['already']:
            out['already'] = first['already']
        if latest['verdict'] == 'no' and latest['from']:
            out['from'] = latest['from']
        if latest['at']:
            out['at'] = latest['at']
        return out
    if taken:
        return {'verdict': 'pick', 'pair_sha12': rep['pair_sha12'], 'how': 'replayed', **(
            {'at': _iso(rep.get('at'))} if _iso(rep.get('at')) else {})}
    if isinstance(rep, dict) and rep.get('ok') is False:
        why = str(rep.get('why') or '')[:160]
        return {'replay': 'refused', **({'why': why} if why else {}), **({'at': _iso(rep.get('at'))} if _iso(rep.get('at')) else {})}
    return None


def settle(pair: Any, truth: dict | None) -> bool:
    """her kept pick takes the ledger's word (never the other way round) · its body is never touched · → changed"""
    if not truth or not isinstance(pair, dict):
        return False
    before = json.dumps({k: pair.get(k) for k in ('state', 'why', 'was', 'ledger')}, sort_keys=True)
    if truth.get('verdict') in ('pick', 'no'):
        if pair.get('state') in ('sent', 'refused', 'waiting') and 'was' not in pair:
            pair['was'] = {k: pair[k] for k in ('state', 'why') if pair.get(k)}
        pair['state'] = 'held' if truth['verdict'] == 'pick' else 'withdrawn'
        pair.pop('why', None)
        pair['ledger'] = {k: truth[k] for k in ('pair_sha12', 'how', 'already', 'from', 'at') if truth.get(k)}
    elif truth.get('replay') == 'refused' and pair.get('state') == 'refused':
        pair['ledger'] = {'replay': 'refused', **{k: truth[k] for k in ('why', 'at') if truth.get(k)}}
    return json.dumps({k: pair.get(k) for k in ('state', 'why', 'was', 'ledger')}, sort_keys=True) != before


def read_back(doc: dict, rec: dict) -> int:
    """every kept pick in her review file takes the ledger's word · → how many changed"""
    n = 0
    for k in (doc.get('kept') or {}).values():
        p = k.get('pair') if isinstance(k, dict) else None
        if isinstance(p, dict) and isinstance(p.get('body'), dict):
            n += settle(p, truth_of(p['body'], rec))
    return n


def _read_back_now(rec: dict) -> int:
    """read back into her review file, written only when something changed"""
    if not rec.get('readable') or not read_back(json.loads(json.dumps(_load_review())), rec):
        return 0
    return _mutate_review(lambda doc: read_back(doc, rec))


_FLUSHING: set = set()  # a flush on its way (two looks at once never send one pick twice)


async def flush_pairs() -> int:
    """picks the ledger couldn't hear go again, never one it already holds · → how many were tried"""
    if _FLUSHING:
        return 0
    _FLUSHING.add(1)
    try:
        return await _flush_pairs()
    finally:
        _FLUSHING.clear()


async def _flush_pairs() -> int:
    rec = await asyncio.to_thread(ledger_record)
    await asyncio.to_thread(_read_back_now, rec)  # a pick it holds is no longer waiting: never sent again
    doc = await asyncio.to_thread(_load_review)
    waiting = [(cid, k) for cid, k in doc.get('kept', {}).items()
               if isinstance(k, dict) and isinstance(k.get('pair'), dict) and k['pair'].get('state') == 'waiting'
               and (k['pair'].get('tries') or 0) < 24]
    for cid, k in waiting:
        got = await tell_ledger(k['pair']['body'])

        def keep(doc, cid=cid, k=k, got=got):
            cur = doc.get('kept', {}).get(cid)
            if isinstance(cur, dict) and isinstance(cur.get('pair'), dict) and cur['pair'].get('body') == k['pair']['body']:
                cur['pair'].update({**got, 'tries': (cur['pair'].get('tries') or 0) + 1})
                if got['state'] == 'sent':
                    cur['pair'].pop('why', None)

        await asyncio.to_thread(_mutate_review, keep)
    return len(waiting)


# ── the doors' work ────────────────────────────────────────────────────────────────────────────────────────────────
async def _marks() -> dict:
    from open_webui.utils import petal_markers_core as core

    def read():
        g = core.Garden()
        g.ensure()
        view, _ = core.settle(g, int(time.time()))
        return petal_paths.marks_by_chat(core.events_in(view, 0, int(time.time()) + 86400))

    try:
        return await asyncio.to_thread(read)
    except Exception as e:
        log.debug(f'🌿 path review: the marks were not read ({type(e).__name__})')
        return {}


async def _full(user, chat_id: str):
    from open_webui.models.chats import Chats

    chat = await Chats.get_chat_by_id(chat_id)
    if chat is None or chat.user_id != user.id:
        return None, None
    return chat, (chat.chat or {}).get('history') or {}


async def _titles(user_id: str, chat_ids: list) -> dict:
    """{chat_id: title} of her chats among these (a chat gone is simply missing)"""
    if not chat_ids:
        return {}
    from sqlalchemy import select

    from open_webui.internal.db import get_async_db_context
    from open_webui.models.chats import Chat

    out: dict = {}
    async with get_async_db_context(None) as session:
        for start in range(0, len(chat_ids), 500):
            got = await session.execute(select(Chat.id, Chat.title).filter(Chat.user_id == user_id,
                                                                            Chat.id.in_(chat_ids[start:start + 500])))
            for cid, title in got.all():
                out[cid] = title or ''
    return out


def picks_of(doc: dict) -> list:
    """her kept picks that went to the ledger, newest first: their state as the ledger last said it"""
    out = []
    for i, (cid, k) in enumerate((doc.get('kept') or {}).items()):
        p = k.get('pair') if isinstance(k, dict) else None
        if not isinstance(p, dict) or not isinstance(p.get('body'), dict):
            continue
        name = (p.get('ledger') or {}).get('pair_sha12') or (p.get('answer') or {}).get('pair_sha12') or p['body'].get('pair_sha12')
        out.append((k.get('at') or 0, i, {
            'chat_id': cid, 'at': k.get('at'), 'state': p.get('state') or 'waiting', 'pair_sha12': name,
            **{f: p[f] for f in ('why', 'ledger', 'answer') if p.get(f)},
            **({'was': p['was'].get('state')} if isinstance(p.get('was'), dict) and p['was'].get('state') else {})}))
    out.sort(key=lambda x: (x[0], x[1]), reverse=True)  # kept in the same second: the later keep first (her file's order)
    return [x[2] for x in out]


async def review(user) -> dict:
    """every card she can review now, her recent put-backs (for undo), her picks as the ledger holds them, numbers ·
    reads the ledger's own record back first · re-sends picks that wait (never one it already holds)"""
    marks = await _marks()
    every = await petal_paths.every_chat(user.id)
    rec = await asyncio.to_thread(ledger_record)
    await asyncio.to_thread(_read_back_now, rec)
    doc = await asyncio.to_thread(_load_review)
    cards, counts = [], {'chats_read': len(every), 'looks_moved': 0, 'candidates': 0, 'at_newest': 0, 'kept': 0,
                         'held_by_a_mark': 0}
    for chat_id, light in every.items():
        row = petal_paths.look(chat_id, light, marks.get(chat_id, []))
        if not row.get('looks_moved'):
            continue
        counts['looks_moved'] += 1
        if not candidate(row):
            counts['held_by_a_mark'] += 1
            continue
        chat, history = await _full(user, chat_id)
        if chat is None:
            continue
        c = card(chat_id, chat.title, history, row)
        if c is None:
            counts['at_newest'] += 1
            continue
        if kept_for(doc, c):
            counts['kept'] += 1
            continue
        counts['candidates'] += 1
        cards.append(c)
    cards.sort(key=lambda c: (c['now'].get('at') or 0), reverse=True)
    recent = []
    for r in standing_restores()[:RECENT]:
        chat, _ = await _full(user, r['chat_id'])
        if chat is not None:
            recent.append({'chat_id': r['chat_id'], 'title': chat.title or '', 'from_id': r.get('from_id'),
                           'to_id': r.get('to_id'), 'at': r.get('at')})
    picks = picks_of(doc)
    tally = {k: 0 for k in ('held', 'sent', 'waiting', 'refused', 'withdrawn')}
    for p in picks:
        tally[p['state']] = tally.get(p['state'], 0) + 1
    shown = picks[:PICKS]
    titles = await _titles(user.id, [p['chat_id'] for p in shown])
    for p in shown:
        p['title'] = titles.get(p['chat_id'])  # None: the chat is gone (her pick still shows)
    task = asyncio.get_running_loop().create_task(flush_pairs())
    _TASKS.add(task)
    task.add_done_callback(_TASKS.discard)
    return {'cards': cards, 'recent': recent, 'totals': counts, 'picks': shown,
            'picks_totals': {**tally, 'all': len(picks)}, 'ledger': {'record': bool(rec.get('readable'))}}


_TASKS: set = set()


async def restore(user, chat_ids: list, dry_run: bool = True) -> dict:
    """put back: each chat's current path → its newest leaf (dry: what it would do) · → {results, dry_run}"""
    marks = await _marks()
    out = []
    for chat_id in [c for c in dict.fromkeys(chat_ids or []) if isinstance(c, str)][:200]:
        chat, history = await _full(user, chat_id)
        if chat is None:
            out.append({'chat_id': chat_id, 'ok': False, 'why': 'not her chat'})
            continue
        row = petal_paths.look(chat_id, history, marks.get(chat_id, []))
        if not candidate(row):
            why = 'its path looks as she left it' if not row.get('looks_moved') else 'a mark holds this path: hers to keep'
            out.append({'chat_id': chat_id, 'ok': False, 'why': why})
            continue
        c = card(chat_id, chat.title, history, row)
        if c is None:
            out.append({'chat_id': chat_id, 'ok': False, 'why': 'already at its newest leaf'})
            continue
        res = {'chat_id': chat_id, 'title': c['title'], 'from': c['now'], 'to': c['newest'], 'siblings': c['siblings']}
        if dry_run:
            out.append({**res, 'ok': True, 'dry_run': True})
            continue
        ok, why = await set_current(chat_id, c['newest']['id'], expect=c['now']['id'])
        if ok:
            row = {'chat_id': chat_id, 'from_id': c['now']['id'], 'to_id': c['newest']['id'], 'at': int(time.time())}
            await asyncio.to_thread(_append, row)
            log.info('🌿 path review: a path put back on its newest leaf')
        out.append({**res, 'ok': ok, **({'why': why} if why else {})})
    return {'results': out, 'dry_run': dry_run}


async def undo(user, chat_id: str) -> dict:
    """the last put-back of this chat, reversed (only while her path still sits where it was put)"""
    last = next((r for r in reversed(restores()) if r.get('chat_id') == chat_id), None)
    if not last or last.get('undo'):
        return {'ok': False, 'why': 'nothing put back here to undo', 'code': 404}
    chat, _ = await _full(user, chat_id)
    if chat is None:
        return {'ok': False, 'why': 'not her chat', 'code': 404}
    ok, why = await set_current(chat_id, last['from_id'], expect=last['to_id'])
    if not ok:
        return {'ok': False, 'why': why, 'code': 409}
    await asyncio.to_thread(_append, {'chat_id': chat_id, 'from_id': last['to_id'], 'to_id': last['from_id'],
                                      'at': int(time.time()), 'undo': True})
    log.info('🌿 path review: a put-back undone')
    return {'ok': True, 'chat_id': chat_id, 'current': last['from_id']}


async def keep(user, chat_id: str) -> dict:
    """keep, my pick: the path stays, the card stops showing · siblings: the ledger hears her pick"""
    marks = await _marks()
    chat, history = await _full(user, chat_id)
    if chat is None:
        return {'ok': False, 'why': 'not her chat', 'code': 404}
    row = petal_paths.look(chat_id, history, marks.get(chat_id, []))
    c = card(chat_id, chat.title, history, row) if candidate(row) else None
    if c is None:
        return {'ok': False, 'why': 'not a card to review', 'code': 409}
    messages = history.get('messages') or {}
    pair = None
    from open_webui.utils import petal_cloud  # ☁️ A-CLOUD · a room's chat never reaches the ledger from here

    if c['siblings'] and not await petal_cloud.cloud_context(chat_id):
        body = await asyncio.to_thread(pair_of, chat_id, messages, c['now']['id'], c['newest']['id'])
        rec = await asyncio.to_thread(ledger_record)
        truth = truth_of(body, rec) if rec.get('readable') else None
        if truth and truth.get('verdict') == 'pick':  # the ledger holds this pick already: never sent again
            pair = {'body': body, 'state': 'held', 'tries': 0,
                    'ledger': {k: truth[k] for k in ('pair_sha12', 'how', 'already', 'at') if truth.get(k)}}
        else:
            pair = {'body': body, **(await tell_ledger(body)), 'tries': 1}
    t = int(time.time())

    def note(doc):
        doc.setdefault('kept', {})[chat_id] = {'now': c['now']['id'], 'newest': c['newest']['id'], 'at': t,
                                               **({'pair': pair} if pair else {})}

    await asyncio.to_thread(_mutate_review, note)
    log.info(f"🌿 path review: her pick kept{' · the ledger ' + pair['state'] if pair else ''}")
    name = lambda p: (p.get('ledger') or {}).get('pair_sha12') or (p.get('answer') or {}).get('pair_sha12') or p['body']['pair_sha12']  # noqa: E731
    return {'ok': True, 'chat_id': chat_id, 'pair': ({k: pair[k] for k in ('state', 'why', 'ledger', 'answer') if k in pair}
                                                     | {'pair_sha12': name(pair)}) if pair else None}

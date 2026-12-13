"""
petal_fusion 🌕 — the fusion check: how is a stretch of conversation going? (slice A34)

now and then, under a finished reply, a small card asks her *how is the fusion so far?* with three moons:
🌕 flowing · 🌗 ignore (the neutral pass, kept as `mixed`, never a signal: this moon is the dismissal) · 🌑 off.
one tap folds the card into a tiny moon on that reply, and she can change it later. it scores a **stretch** of
conversation, not one reply: what thumbs and picks can't see (a chat that slowly bloomed, or slowly drifted).

- **when it asks (A58: it learns from results, never from a count).** when an ask appears, Petal reads the stretch
  herself (her read: the very turn she answered, her reply, then the md's question · `petal_fusion_read.md`, her copy
  wins: `Petal-App-Data/petal-open-webui/fusion-read.md`), kept beside the ask as `read {score, p, at, ms, how}` and
  never shown before her moon. her moon makes it a **hit** (the same moon) or a **miss**. the spacing lives between
  her two bounds: 1 in `start` (5) while Petal hasn't proven she reads her, up to 1 in `floor` (25) as her hits
  accumulate: N = start + (floor − start) × trust, trust = Σ w·hit ÷ (Σ w + PRIOR). a hit asks less, a miss asks
  sooner; the count of turns or moons alone moves nothing. each result weighs max(W_FLOOR, ½^(age ÷ HALF_DAYS)):
  old results fade, never to zero (her golden rule). only 🌕 and 🌑 are answers: a 🌗 teaches nothing; an ask whose
  read failed teaches nothing. her numbers (and an off switch) live in Settings → 🌸 Petal and ride with each ask;
  the hit rate shows there and in her console (`petalFusion.hits()`)
- **the rails** (held for any decider, an outside one's included): saved chats only (contract 0) · never in an internal
  chat, nor under an internal or subagent turn · never under a pick's reply (so never inside an open pick) · at most
  once per stretch (a reply regenerated beside an asked one is the same stretch) · never before the stretch holds
  MIN_REPLIES (3) replies
- **a stretch:** her turns in one chat, along the reply's branch, with no quiet gap of PAUSE_S (1 h) between two of
  her messages; at most STRETCH_MAX (24) replies long, a longer sitting goes on as a new stretch
- **one decider:** `fusion_should_ask(context) → (bool, why)`, registered in `petal_pick.FUSION_ASK` beside
  `petal_pick.OFFERS` and asked through `petal_pick.ask_fusion`. the decision service's `offer:fusion` takes its place in
  v2: the page and the routes never change
- **an ask is stamped on its reply** as `petal_fusion`, a top-level key of the message (never in `meta`, so never
  replayed to the model): `{asked_at, why, stretch_from, stretch_replies, turn_index, mode, pull, arm, substrate}`.
  her moon adds `{score, feedback_id, answered_at, changes}`
- **her moon is a feedback row**, landed through the thumbs route (`POST /api/v1/petal/thumbs` with `fusion`):
  `type: petal_fusion`, `data: {score, chat_id, message_id, turn_index, stretch_from, stretch_replies, mode, pull,
  arm, substrate, asked_why, asked_at, answered_at, history, model_id}`, `meta: {chat_id, message_id, turn_index}`,
  no snapshot (references, never copied words). a change replaces the score and appends the one it replaced to
  `history` as `{score, at}`; the same moon tapped again changes nothing
- **provenance:** `mode` is the mode chip's pick stamped on the reply · `pull` the steer the reply was served with
  (its pick record's, else the first round 👁 kept), null when unsteered · `arm` its arm record when it had one ·
  `substrate` the adapter it was served on: the reply's `petal_substrate` once the substrate stamp lands, else
  `"none"`
- **Petal never sees it:** the stamp is not a replayed key (middleware's MESSAGE_REPLAY_KEYS), petal_state reads
  `rating` rows only, 👁 shows only what was sent, and a moon never takes a thank-you or a tag step. her read is a
  request of its own (`User-Agent: petal-open-webui/fusion`, `X-Petal-Kind: task`, thinking off), never in a chat
- **the row keeps both** (A58): `data.read` (her read, as kept on the stamp) and `data.hit` (true · false · null when
  her moon is 🌗 or no read came back), recomputed when her moon changes
"""

import asyncio
import json
import logging
import random
import re
import time
from pathlib import Path
from typing import Any, Optional

from open_webui.utils import petal_md  # 📝 A58 · her read's words: her md wins
from open_webui.utils.chat_id import is_saved_chat_id

log = logging.getLogger(__name__)

TYPE = 'petal_fusion'
SCORES = ('flowing', 'mixed', 'off')
SIGNAL = ('flowing', 'off')  # 🌗 mixed is the neutral pass: kept, never a signal
MOONS = {'flowing': '🌕', 'mixed': '🌗', 'off': '🌑'}
START, FLOOR = 5, 25  # her bounds: 1 in START while Petal hasn't proven she reads her, up to 1 in FLOOR
PRIOR = 2.0  # two unproven reads every learning starts from: trust is earned, never assumed
W_FLOOR = 0.2  # an old result never weighs less than this (a gradient with a floor)
HALF_DAYS = 30.0  # a result's weight halves every HALF_DAYS, down to W_FLOOR
READ_TASK = 'petal_fusion_read'  # utils/petal_kind.py: X-Petal-Kind task
READ_CALLER = 'petal-open-webui/fusion'  # utils/headers.py: her worker's name at the wellspring
READ_SLOTS = ('user', 'replies')
MIN_REPLIES = 3  # replies a stretch holds before it can be asked about
STRETCH_MAX = 24  # a stretch is at most this many replies; a longer sitting goes on as a new stretch
PAUSE_S = 3600  # a quiet gap this long between two of her messages begins a new stretch


# ── her rate ────────────────────────────────────────────────────────────────────────────────────────────────


def rules(raw: Any) -> dict:
    """her settings as the page sends them (Settings → 🌸 Petal), kept inside their ranges · {on, start, floor}"""
    out = {'on': True, 'start': START, 'floor': FLOOR}
    if isinstance(raw, dict):
        if raw.get('on') is False:
            out['on'] = False
        for key, lo, hi in (('start', 1, 100), ('floor', 1, 500)):
            v = raw.get(key)
            if isinstance(v, int) and not isinstance(v, bool) and lo <= v <= hi:
                out[key] = v
    out['floor'] = max(out['floor'], out['start'])  # the floor never asks more often than the start
    return out


def weight(age_s: float) -> float:
    """a result's weight by its age: ½ every HALF_DAYS, never below W_FLOOR"""
    days = max(0.0, float(age_s or 0)) / 86400.0
    return max(W_FLOOR, 0.5 ** (days / HALF_DAYS))


def hit_of(read: Any, score: Any) -> Optional[bool]:
    """her moon against Petal's read · None when her moon is a pass (🌗) or no read came back"""
    got = read.get('score') if isinstance(read, dict) else None
    if score not in SIGNAL or got not in SCORES:
        return None
    return got == score


def learned(results: list, now: Optional[float] = None) -> dict:
    """what the results taught: {hits, misses, hit_rate, weighted, trust} · results: [{hit, at}] (hit True/False)"""
    now = time.time() if now is None else now
    hits = misses = 0
    w_hit = w_all = 0.0
    for r in results or []:
        if not isinstance(r, dict) or not isinstance(r.get('hit'), bool):
            continue
        w = weight(now - float(r.get('at') or now))
        w_all += w
        if r['hit']:
            hits += 1
            w_hit += w
        else:
            misses += 1
    return {
        'hits': hits,
        'misses': misses,
        'hit_rate': round(hits / (hits + misses), 4) if hits + misses else None,
        'weighted': round(w_hit / w_all, 4) if w_all else None,
        'trust': round(w_hit / (w_all + PRIOR), 4),
    }


def spacing(trust: float, start: int = START, floor: int = FLOOR) -> float:
    """1 in N, N between her two bounds: start while Petal hasn't proven she reads her, floor as she proves it"""
    s = max(1, int(start or START))
    f = max(s, int(floor or FLOOR))
    t = min(1.0, max(0.0, float(trust or 0.0)))
    return s + (f - s) * t


def rate(learner: Optional[dict] = None, start: int = START, floor: int = FLOOR) -> float:
    """the chance a finished reply asks, from what her moons taught (A58: never from a count)"""
    return 1.0 / spacing((learner or {}).get('trust') or 0.0, start, floor)


def every(p: float) -> int:
    """a chance as she reads it: 1 in N"""
    return max(1, round(1.0 / p)) if p > 0 else 0


# ── the stretch ─────────────────────────────────────────────────────────────────────────────────────────────


def _seconds(ts: Any) -> Optional[float]:
    if isinstance(ts, bool) or not isinstance(ts, (int, float)) or ts <= 0:
        return None
    return ts / 1000.0 if ts > 1e12 else float(ts)  # a millisecond stamp read as seconds


def path_to(messages: dict, message_id: str) -> list:
    """the reply's branch, root first: [(id, message)] (the map's own keys, a cycle never loops)"""
    out, seen, cur = [], set(), message_id
    while cur and cur not in seen and isinstance(messages.get(cur), dict):
        seen.add(cur)
        out.append((cur, messages[cur]))
        cur = messages[cur].get('parentId')
    return out[::-1]


def stretch_of(messages: dict, message_id: str) -> Optional[dict]:
    """the stretch the reply sits in · {from: her first message's id, replies, turns, turn_index, ids}
    turn_index counts her messages along the branch up to this reply (1 = the first exchange)"""
    path = path_to(messages or {}, message_id)
    if not path or path[-1][0] != message_id:
        return None
    begin, start, replies, turns, turn_index, last = None, 0, 0, 0, 0, None
    for i, (mid, m) in enumerate(path):
        role = m.get('role')
        if role == 'user':
            t = _seconds(m.get('timestamp'))
            turn_index += 1
            paused = last is not None and t is not None and t - last >= PAUSE_S
            if begin is None or paused or replies >= STRETCH_MAX:
                begin, start, replies, turns = mid, i, 0, 0
            turns += 1
            if t is not None:
                last = t
        elif role == 'assistant' and begin is not None:
            replies += 1
    if begin is None:
        return None
    return {
        'from': begin,
        'replies': replies,
        'turns': turns,
        'turn_index': turn_index,
        'ids': [mid for mid, _ in path[start:]],
    }


def asked_in_stretch(messages: dict, stretch: Optional[dict], message_id: str) -> bool:
    """was the stretch already asked about? along its branch, or under a reply regenerated beside one of its replies
    (a regeneration is the same stretch: it never earns a second ask)"""
    for mid in (stretch or {}).get('ids') or []:
        m = messages.get(mid) if isinstance(messages.get(mid), dict) else {}
        if mid != message_id and isinstance(m.get('petal_fusion'), dict):
            return True
        if m.get('role') == 'user':
            for child in m.get('childrenIds') or []:
                if child != message_id and isinstance((messages.get(child) or {}).get('petal_fusion'), dict):
                    return True
    return False


# ── the rails and the v1 decider ────────────────────────────────────────────────────────────────────────────


def rails(context: dict) -> Optional[str]:
    """why this reply can't be asked about, whoever decides · None: it may be"""
    if not context.get('saved'):
        return 'temporary chats never ask'
    if context.get('internal'):
        return 'internal chats and turns never ask'
    reply = context.get('reply') if isinstance(context.get('reply'), dict) else None
    if not reply or reply.get('role') != 'assistant':
        return 'only a reply is asked about'
    if reply.get('done') is not True or reply.get('error'):
        return 'only a finished reply'
    if isinstance(reply.get('petal_pick'), dict):
        return 'never inside a pick'
    if isinstance(reply.get('petal_fusion'), dict):
        return 'already asked here'
    stretch = context.get('stretch')
    if not isinstance(stretch, dict):
        return 'no stretch to ask about'
    if context.get('asked_in_stretch'):
        return 'already asked in this stretch'
    if int(stretch.get('replies') or 0) < MIN_REPLIES:
        return f"the stretch is still young ({stretch.get('replies') or 0} of {MIN_REPLIES} replies)"
    return None


def fusion_should_ask(context: dict) -> tuple[bool, str]:
    """🌕 v1 · should this finished reply ask how the fusion is going? her rate, aggressive at first and calming as
    her moons accumulate, inside the rails. (context: built by context_for; `rng` may be handed in)"""
    r = context.get('rules') if isinstance(context.get('rules'), dict) else rules(None)
    if not r.get('on', True):
        return False, 'the fusion check is off'
    why = rails(context)
    if why:
        return False, why
    learner = context.get('learner') if isinstance(context.get('learner'), dict) else learned([])
    p = rate(learner, r.get('start', START), r.get('floor', FLOOR))
    rng = context.get('rng') or random
    if rng.random() < p:
        h, m = learner.get('hits') or 0, learner.get('misses') or 0
        return True, f'1 in {every(p)} · her read {h} of {h + m}' if h + m else f'1 in {every(p)} · no read proven yet'
    return False, f'not this time (1 in {every(p)})'


# ── context, stamp, row ─────────────────────────────────────────────────────────────────────────────────────


def _internal_turn(message: Any) -> bool:
    meta = message.get('meta') if isinstance(message, dict) else None
    return isinstance(meta, dict) and meta.get('internal') is True


def _internal_chat(meta: Any) -> bool:
    """a sub-agent's, a timer's or a note's chat (meta.internal): upstream's own test, kept here since 0.13.5 took its
    helper away"""
    return isinstance(meta, dict) and meta.get('internal') is True


async def moons(user_id: str, db: Any = None) -> dict:
    """her moons so far (the newest row per reply) · {counts: {flowing, mixed, off}, results: [{hit, at}], reads}"""
    from sqlalchemy import select

    from open_webui.internal.db import get_async_db_context
    from open_webui.models.feedbacks import Feedback

    counts = {s: 0 for s in SCORES}
    results, reads = [], 0
    try:
        async with get_async_db_context(db) as session:
            result = await session.execute(
                select(Feedback.data, Feedback.meta, Feedback.created_at)
                .filter(Feedback.user_id == user_id, Feedback.type == TYPE)
                .order_by(Feedback.created_at.desc())
            )
            seen = set()
            for data, meta, created in result.all():
                mid = (meta or {}).get('message_id')
                if mid in seen:
                    continue
                seen.add(mid)
                data = data or {}
                score = data.get('score')
                if score in counts:
                    counts[score] += 1
                if isinstance(data.get('read'), dict) and data['read'].get('score') in SCORES:
                    reads += 1
                hit = hit_of(data.get('read'), score)
                if hit is not None:
                    results.append({'hit': hit, 'at': data.get('answered_at') or created})
    except Exception as e:  # her rate never costs her the turn: nothing counted reads as nothing learned yet
        log.warning(f'🌕 petal fusion: her moons could not be counted ({e!r})')
    return {'counts': counts, 'results': results, 'reads': reads}


async def answers(user_id: str, db: Any = None) -> dict:
    """her moons so far, counted by score (the newest row per reply): {flowing, mixed, off}"""
    return (await moons(user_id, db=db))['counts']


async def context_for(user: Any, chat: Any, message_id: str, raw_rules: Any = None, *, rng: Any = None, db: Any = None) -> dict:
    """everything the rails and a decider read, from the chat as the rig keeps it"""
    messages = (((getattr(chat, 'chat', None) or {}).get('history') or {}).get('messages')) or {}
    reply = messages.get(message_id) if isinstance(messages.get(message_id), dict) else None
    parent = messages.get(reply.get('parentId')) if reply and reply.get('parentId') else None
    stretch = stretch_of(messages, message_id) if reply else None
    asked = bool(stretch) and asked_in_stretch(messages, stretch, message_id)
    got = await moons(user.id, db=db)
    counts = got['counts']
    return {
        'user_id': user.id,
        'chat_id': chat.id,
        'message_id': message_id,
        'saved': is_saved_chat_id(chat.id),
        'internal': _internal_chat(getattr(chat, 'meta', None)) or _internal_turn(parent),
        'reply': reply,
        'stretch': stretch,
        'asked_in_stretch': asked,
        'answers': counts['flowing'] + counts['off'],
        'counts': counts,
        'learner': learned(got['results']),
        'rules': rules(raw_rules),
        'rng': rng,
        'now': time.time(),
    }


def served_pull(chat_id: str, message_id: str) -> Any:
    """the steer the reply's first request carried, as 👁 kept it (a JSON string on the wire, an object here) ·
    None: unsteered, or nothing kept"""
    try:
        from open_webui.utils import petal_eyes

        rounds = petal_eyes.get(chat_id, message_id)
        payload = (rounds[0] or {}).get('payload') if rounds else None
        xargs = payload.get('vllm_xargs') if isinstance(payload, dict) else None
        steer = xargs.get('petal_steer') if isinstance(xargs, dict) else None
        if isinstance(steer, str):
            try:
                steer = json.loads(steer)
            except Exception:
                pass
        return steer
    except Exception:
        return None


def provenance(chat_id: str, message_id: str, reply: dict) -> dict:
    """{mode, pull, arm, substrate} of the reply the ask sits under"""
    pick = reply.get('petal_pick') if isinstance(reply.get('petal_pick'), dict) else None
    arm = pick.get('arm') if pick and isinstance(pick.get('arm'), dict) else None
    pull = pick.get('pull') if pick else served_pull(chat_id, message_id)
    mode = reply.get('petal_mode') if isinstance(reply.get('petal_mode'), str) and reply.get('petal_mode') else None
    substrate = reply.get('petal_substrate')
    return {
        'mode': mode,
        'pull': pull,
        'arm': arm,
        'substrate': substrate if isinstance(substrate, str) and substrate else 'none',
    }


def stamp_for(context: dict, why: str) -> dict:
    """what the reply keeps of the ask (provenance read once, when it's asked)"""
    stretch = context['stretch']
    return {
        'asked_at': int(context.get('now') or time.time()),
        'why': str(why or '')[:200],
        'stretch_from': stretch.get('from'),
        'stretch_replies': stretch.get('replies'),
        'turn_index': stretch.get('turn_index'),
        **provenance(context['chat_id'], context['message_id'], context['reply']),
    }


def row_data(stamp: dict, score: str, chat_id: str, message_id: str, prior: Optional[dict], model_id: Any = None) -> dict:
    """the row her moon writes · a change keeps the moon it replaced in `history` ({score, at})"""
    now = int(time.time())
    history = [h for h in (prior or {}).get('history') or [] if isinstance(h, dict)]
    before = (prior or {}).get('score')
    if before in SCORES and before != score:
        history.append({'score': before, 'at': (prior or {}).get('answered_at')})
    same = before == score
    return {
        'score': score,
        'chat_id': chat_id,
        'message_id': message_id,
        'turn_index': stamp.get('turn_index'),
        'stretch_from': stamp.get('stretch_from'),
        'stretch_replies': stamp.get('stretch_replies'),
        'mode': stamp.get('mode'),
        'pull': stamp.get('pull'),
        'arm': stamp.get('arm'),
        'substrate': stamp.get('substrate') or 'none',
        'asked_why': stamp.get('why'),
        'asked_at': stamp.get('asked_at'),
        'answered_at': (prior or {}).get('answered_at') if same and prior else now,
        'history': history,
        'model_id': model_id if isinstance(model_id, str) else None,
        'read': stamp.get('read') if isinstance(stamp.get('read'), dict) else None,  # A58 · Petal's read, as kept
        'hit': hit_of(stamp.get('read'), score),  # A58 · her moon against it (None: a pass, or no read)
    }


async def row_for(user_id: str, message_id: str, db: Any = None) -> Any:
    """the reply's fusion row (the newest, should two ever exist), or None"""
    from sqlalchemy import select

    from open_webui.internal.db import get_async_db_context
    from open_webui.models.feedbacks import Feedback, Feedbacks

    async with get_async_db_context(db) as session:
        result = await session.execute(
            select(Feedback.id)
            .filter(
                Feedback.user_id == user_id,
                Feedback.type == TYPE,
                Feedback.meta['message_id'].as_string() == message_id,
            )
            .order_by(Feedback.created_at.desc())
            .limit(1)
        )
        found = result.scalars().first()
    return await Feedbacks.get_feedback_by_id(id=found, db=db) if found else None


# ── Petal's read (A58) ──────────────────────────────────────────────────────────────────────────────────────────────
_WORD = re.compile(r'\b(flowing|mixed|off)\b', re.I)
_THINK = re.compile(r'<think>.*?</think>', re.S | re.I)
_MOON_PREFIX = {'flowing': 'flow', 'mixed': 'mix', 'off': 'off'}


READ_WORDS = petal_md.Words(Path(__file__).with_name('petal_fusion_read.md'), 'fusion-read.md', ('read',))


def parse_read(raw: Any, logprobs: Any = None) -> Optional[dict]:
    """her answer → {score, p} · the first moon word she wrote; p: the three moons' chances from the first token's
    top logprobs when vLLM gave them (None otherwise) · None when no moon word came back"""
    text = _THINK.sub('', raw if isinstance(raw, str) else '')
    m = _WORD.search(text)
    if not m:
        return None
    p = None
    try:
        first = (logprobs or {}).get('content')[0]
        mass = {k: 0.0 for k in SCORES}
        import math

        for alt in first.get('top_logprobs') or []:
            tok = str(alt.get('token') or '').strip().lower()
            if not tok:
                continue
            for score, prefix in _MOON_PREFIX.items():
                if prefix.startswith(tok) or tok.startswith(prefix):
                    mass[score] += math.exp(float(alt.get('logprob')))
                    break
        total = sum(mass.values())
        if total > 0:
            p = {k: round(v / total, 4) for k, v in mass.items()}
    except Exception:
        p = None
    return {'score': m.group(1).lower(), 'p': p}


async def read(app, user, chat_id: str, message_id: str, replies: Any = None) -> dict:
    """Petal reads the stretch the ask sits under: the very turn she answered (her eyes keep it, so vLLM reads none of
    it again), her reply, then the md's question · {score, p, at, ms, how, model} · {failed: why, at} · never raises"""
    import aiohttp

    from open_webui.models.chats import Chats
    from open_webui.utils import petal_eyes
    from open_webui.utils import petal_thanks as T
    from open_webui.utils.chat import generate_chat_completion
    from open_webui.utils.petal_lounge import render, today_name

    at = int(time.time())
    try:
        words, by = READ_WORDS.words()['read']
        ask, _ = render(words, {'user': today_name(), 'replies': str(replies or '')}, READ_SLOTS)
        if not ask.strip():
            return {'failed': 'her read is silent', 'at': at}
        async with aiohttp.ClientSession() as session:
            if await T._live_stop(session):
                return {'failed': 'resting', 'at': at}  # contract 8: this ask goes unread
        reply = await Chats.get_message_by_id_and_message_id(chat_id, message_id)
        answer = (reply or {}).get('content')
        if not isinstance(answer, str) or not answer.strip():
            return {'failed': 'no reply to read', 'at': at}
        rounds = await asyncio.to_thread(petal_eyes.get, chat_id, message_id)
        payload = rounds[0].get('payload') if rounds and isinstance(rounds[0].get('payload'), dict) else None
        if payload:
            msgs, how = list(payload.get('messages') or []), 'eyes'
        else:  # her eyes kept nothing: the stretch's words as its turns
            mm = await Chats.get_messages_map_by_chat_id(chat_id) or {}
            st = stretch_of(mm, message_id) or {}
            msgs = [{'role': mm[i]['role'], 'content': mm[i].get('content') or ''} for i in st.get('ids') or []
                    if isinstance(mm.get(i), dict) and mm[i].get('role') in ('user', 'assistant') and i != message_id]
            how = 'fresh'
        msgs += [{'role': 'assistant', 'content': answer}, {'role': 'user', 'content': ask}]
        request = T._worker_request(app)
        request.state.petal_caller = READ_CALLER  # utils/headers.py: User-Agent petal-open-webui/fusion
        models = await T._models(request, user)
        model_id = reply.get('model') if reply.get('model') in models else await T._pick(request, models, None, user)
        if not model_id:
            return {'failed': 'no model to ask', 'at': at}
        form = {
            'model': model_id,
            'messages': msgs,
            'stream': False,
            'max_tokens': 6,
            'temperature': 0,
            'logprobs': True,
            'top_logprobs': 5,
            'chat_template_kwargs': {'enable_thinking': False},  # ch11: thinking is off, everywhere
            'metadata': {'task': READ_TASK, 'task_body': {}, 'chat_id': None},  # never saved into any chat
        }
        if payload and isinstance(payload.get('vllm_xargs'), dict):
            form['vllm_xargs'] = payload['vllm_xargs']  # the pull she answered with: the same Petal reads
        t0 = time.monotonic()
        res = await generate_chat_completion(request, form_data=form, user=user, bypass_system_prompt=True)
        code, body = T._unwrap(res)
        if code >= 400:
            return {'failed': f'the model answered {code}', 'at': at}
        choice = (body.get('choices') or [{}])[0]
        got = parse_read((choice.get('message') or {}).get('content'), choice.get('logprobs'))
        if not got:
            return {'failed': 'no moon in her read', 'at': at}
        return {**got, 'at': at, 'ms': int((time.monotonic() - t0) * 1000), 'how': how, 'model': model_id, 'words': by}
    except Exception as e:
        return {'failed': type(e).__name__, 'at': at}

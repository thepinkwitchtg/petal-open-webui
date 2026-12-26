"""
petal_fusion_audit 🌕 — how the moons have grown (slice A61 · numbers only, before anything changes)

lily, dec 13: how often the moon showed, how often she answered, how often a flowing stretch stayed flowing, and
what would make full-moon stretches grow faster without nagging. this counts; it changes nothing.

it reads her saved chats as the rig keeps them (never internal ones; temporary ones are never kept), along the path
she kept in each chat (the branch she's on), and her moons as stamped on their replies (`petal_fusion`, A34), beside
her moon rows (feedback type `petal_fusion`). a stretch is cut exactly as the moon cuts it (utils/petal_fusion.py:
a quiet hour between two of her messages begins a new one, at most 24 replies).

every number says what it counts. no words of hers or Petal's ever enter it, and no ids: counts, medians, dates.

    GET /api/v1/petal/fusion/audit?days=N      (admin · N = 0: since her first moon)
"""

import statistics
import time
from datetime import datetime, timedelta, timezone
from typing import Any, Optional

from open_webui.utils import petal_fusion as F


def _ts(v: Any) -> Optional[float]:
    if isinstance(v, bool) or not isinstance(v, (int, float)) or v <= 0:
        return None
    return v / 1000.0 if v > 1e12 else float(v)


def _median(xs: list) -> Optional[float]:
    xs = [x for x in xs if isinstance(x, (int, float)) and not isinstance(x, bool)]
    return round(statistics.median(xs), 2) if xs else None


def _share(n: int, of: int) -> Optional[float]:
    return round(n / of, 4) if of else None


def _local(t: float) -> datetime:
    return datetime.fromtimestamp(t, tz=timezone.utc).astimezone()


def _day(t: float) -> str:
    return _local(t).strftime('%Y-%m-%d')


def _week_of(t: float) -> str:
    d = _local(t)
    return (d - timedelta(days=d.weekday())).strftime('%Y-%m-%d')


def day_start(t: float) -> float:
    """the start of t's day, her local time (the whole sitting of her first moon counts)"""
    return _local(t).replace(hour=0, minute=0, second=0, microsecond=0).timestamp()


def _moon(m: Any) -> Optional[dict]:
    st = m.get('petal_fusion') if isinstance(m, dict) else None
    return st if isinstance(st, dict) and _ts(st.get('asked_at')) else None


# ── her chats, light ────────────────────────────────────────────────────────────────────────────────────────────
def light(role: Any, parent_id: Any, created_at: Any, done: Any, error: Any, meta: Any, data: Any) -> dict:
    """a message row as the audit needs it: shape and stamps, never its words (data's keys win, as in to_message)"""
    data = data if isinstance(data, dict) else {}
    m = {'role': role, 'parentId': parent_id, 'timestamp': created_at, 'done': done is not False, 'error': bool(error),
         'internal': isinstance(meta, dict) and meta.get('internal') is True}
    for key in ('role', 'parentId', 'timestamp'):
        if key in data:
            m[key] = data[key]
    if 'done' in data:
        m['done'] = data['done'] is not False
    for key in ('petal_fusion', 'petal_pick', 'petal_stream'):
        if isinstance(data.get(key), dict):
            m[key] = data[key] if key == 'petal_fusion' else True
    return m


async def load(user_id: str, db: Any = None) -> tuple[list, list]:
    """her chats ([{internal, current, messages}]) and her moon rows ([{chat_id, message_id, score, asked_at,
    answered_at, changes}], the newest per reply), read without a word of any message"""
    from sqlalchemy import select

    from open_webui.internal.db import get_async_db_context
    from open_webui.models.chat_messages import ChatMessage
    from open_webui.models.chats import Chat
    from open_webui.models.feedbacks import Feedback

    async with get_async_db_context(db) as session:
        got = await session.execute(
            select(Chat.id, Chat.meta, Chat.current_message_id, Chat.chat).filter(Chat.user_id == user_id)
        )
        # ☁️ A-CLOUD · a chat that ever held a cloud turn is never read here (the shared rule: no reader sees one)
        chats = {cid: {'id': cid, 'internal': F._internal_chat(meta), 'current': cur, 'messages': {}}
                 for cid, meta, cur, blob in got.all()
                 if not (isinstance(blob, dict) and blob.get('petal_cloud_touched') is True)}
        ids = list(chats)
        for start in range(0, len(ids), 500):
            got = await session.execute(
                select(ChatMessage.id, ChatMessage.chat_id, ChatMessage.role, ChatMessage.parent_id,
                       ChatMessage.created_at, ChatMessage.done, ChatMessage.error, ChatMessage.meta, ChatMessage.data)
                .where(ChatMessage.chat_id.in_(ids[start:start + 500]))
            )
            for rid, cid, role, parent, created, done, error, meta, data in got.all():
                chats[cid]['messages'][str(rid).removeprefix(f'{cid}-')] = light(role, parent, created, done, error,
                                                                                meta, data)
        got = await session.execute(
            select(Feedback.data, Feedback.meta, Feedback.created_at)
            .filter(Feedback.user_id == user_id, Feedback.type == F.TYPE)
            .order_by(Feedback.created_at.desc())
        )
        rows, seen = [], set()
        for data, meta, created in got.all():
            mid = (meta or {}).get('message_id')
            if mid in seen:
                continue
            seen.add(mid)
            data = data or {}
            if data.get('cloud_touched') is True:  # ☁️ A-CLOUD · a room's moon stays on its shelf
                continue
            rows.append({'chat_id': (meta or {}).get('chat_id') or data.get('chat_id'), 'message_id': mid,
                         'score': data.get('score'), 'asked_at': data.get('asked_at'),
                         'answered_at': data.get('answered_at') or created,
                         'changes': len(data.get('history') or [])})
    return list(chats.values()), rows


# ── the paths she kept, cut into stretches ──────────────────────────────────────────────────────────────────
def kept_path(messages: dict, current: Optional[str]) -> list:
    """the path she kept, root first: [(id, message)]"""
    return F.path_to(messages or {}, current) if current else []


def stretches(path: list) -> list:
    """the path cut as the moon cuts it: [{at: her first message's time, hers: [her message ids], replies: [ids]}]"""
    out: list = []
    cur, last = None, None
    for mid, m in path:
        if m.get('role') == 'user':
            t = _ts(m.get('timestamp'))
            paused = last is not None and t is not None and t - last >= F.PAUSE_S
            if cur is None or paused or len(cur['replies']) >= F.STRETCH_MAX:
                cur = {'at': t, 'hers': [], 'replies': []}
                out.append(cur)
            cur['hers'].append(mid)
            if t is not None:
                last = t
        elif m.get('role') == 'assistant' and cur is not None:
            cur['replies'].append(mid)
    return out


def children(messages: dict) -> dict:
    """{id: [child ids]} from the parent links (the light rows carry no childrenIds)"""
    out: dict = {}
    for mid, m in messages.items():
        if isinstance(m, dict) and m.get('parentId'):
            out.setdefault(m['parentId'], []).append(mid)
    return out


# ── the report ──────────────────────────────────────────────────────────────────────────────────────────────
def audit(chats: list, rows: Optional[list] = None, *, now: Optional[float] = None, days: int = 0,
          rules: Any = None, learner: Optional[dict] = None) -> dict:
    """chats: [{internal, current, messages}] · rows: her moon rows → the report, numbers only"""
    now = time.time() if now is None else now
    r = F.rules(rules)
    chats = [c for c in chats or [] if not c.get('internal')]
    moons_all = [(c, mid, st) for c in chats for mid, m in (c.get('messages') or {}).items() if (st := _moon(m))]
    first = min((_ts(st['asked_at']) for _, _, st in moons_all), default=None)
    since = now - days * 86400 if days and days > 0 else (day_start(first) if first is not None else now)
    inside = lambda t: t is not None and since <= t <= now  # noqa: E731

    count = {'replies': 0, 'picks': 0, 'streams': 0, 'young': 0, 'asked': 0, 'could': 0}
    st_all, st_ripe, st_asked, ripe_unasked, every_len = 0, 0, 0, [], []
    shown = on_path = answered = changed = 0
    scores = {s: 0 for s in F.SCORES}
    minutes: list = []
    at_ask: dict = {s: [] for s in F.SCORES}
    in_the_end: dict = {s: [] for s in F.SCORES}
    after: dict = {s: {'moons': 0, 'in_stretch': [], 'in_chat': [], 'next': {k: 0 for k in (*F.SCORES, 'none yet')},
                       'hours': []} for s in F.SCORES}
    timeline: list = []  # every answered moon in the window: (asked at, score)
    weeks: dict = {}
    days_seen: set = set()

    for c in chats:
        messages = c.get('messages') or {}
        path = kept_path(messages, c.get('current'))
        on = {mid for mid, _ in path}
        cut = stretches(path)
        where = {rid: (i, s) for s in cut for i, rid in enumerate(s['replies'])}
        replies_on_path = sum(1 for _, m in path if m.get('role') == 'assistant')
        reply_no = {}  # a reply's place among the path's replies (1 = the first)
        for mid, m in path:
            if m.get('role') == 'assistant':
                reply_no[mid] = len(reply_no) + 1

        kids = children(messages)
        for s in cut:
            reps = [rid for rid in s['replies'] if isinstance(messages.get(rid), dict)]
            if not any(inside(t) for t in [s['at'], *(_ts(messages[rid].get('timestamp')) for rid in reps)]):
                continue
            st_all += 1
            every_len.append(len(reps))
            # asked: a moon on one of its replies, or on a regen beside one (the moon's own rule: a regen never earns
            # the stretch a second ask)
            asked_here = any(_moon(messages[rid]) for rid in reps) or any(
                _moon(messages.get(ch)) for u in s['hers'] for ch in kids.get(u, []))
            if len(reps) >= F.MIN_REPLIES:
                st_ripe += 1
                st_asked += asked_here
                if not asked_here:
                    ripe_unasked.append(len(reps))
            seen_ask = False
            for i, rid in enumerate(reps):
                m = messages[rid]
                if inside(_ts(m.get('timestamp'))) and m.get('done') and not m.get('error') and not m.get('internal'):
                    count['replies'] += 1
                    count['streams'] += bool(m.get('petal_stream'))
                    if m.get('petal_pick'):
                        count['picks'] += 1
                    elif seen_ask:
                        count['asked'] += 1
                    elif i + 1 < F.MIN_REPLIES:
                        count['young'] += 1
                    else:
                        count['could'] += 1
                seen_ask = seen_ask or any(_moon(messages.get(ch)) for ch in kids.get(m.get('parentId'), []))

        mine = sorted(((mid, st) for cc, mid, st in moons_all if cc is c), key=lambda x: _ts(x[1]['asked_at']))
        for k, (mid, st) in enumerate(mine):
            t = _ts(st['asked_at'])
            if not inside(t):
                continue
            shown += 1
            on_path += mid in on
            days_seen.add(_day(t))
            w = weeks.setdefault(_week_of(t), {'week of': _week_of(t), 'shown': 0, 'answered': 0,
                                               'flowing': 0, 'ignore': 0, 'off': 0})
            w['shown'] += 1
            score = st.get('score')
            if score not in F.SCORES:
                continue
            answered += 1
            scores[score] += 1
            timeline.append((t, score))
            w['answered'] += 1
            w['ignore' if score == 'mixed' else score] += 1
            changed += int(st.get('changes') or 0) > 0
            at = _ts(st.get('answered_at'))
            if at is not None and at >= t:
                minutes.append(round((at - t) / 60.0, 2))
            if isinstance(st.get('stretch_replies'), int):
                at_ask[score].append(st['stretch_replies'])
            a = after[score]
            a['moons'] += 1
            if mid in where:
                i, s = where[mid]
                in_the_end[score].append(len(s['replies']))
                a['in_stretch'].append(len(s['replies']) - i - 1)
                a['in_chat'].append(replies_on_path - reply_no[mid])
            later = [s2 for _, s2 in mine[k + 1:] if s2.get('score') in F.SCORES]
            if later:
                a['next'][later[0]['score']] += 1
                a['hours'].append(round((_ts(later[0]['asked_at']) - t) / 3600.0, 2))
            else:
                a['next']['none yet'] += 1

    timeline.sort()
    pairs = {s: {k: 0 for k in F.SCORES} for s in F.SCORES}
    for (_, a), (_, b) in zip(timeline, timeline[1:]):
        pairs[a][b] += 1

    def follow(s: str) -> dict:
        a = after[s]
        told = sum(a['next'][k] for k in F.SCORES)
        anywhere = sum(pairs[s].values())
        return {
            'moons': a['moons'],
            'replies after it in its stretch (median)': _median(a['in_stretch']),
            'replies after it on the path you kept (median)': _median(a['in_chat']),
            'its stretch in the end (replies, median)': _median(in_the_end[s]),
            'the next moon in the same chat': {('ignore' if k == 'mixed' else k): v for k, v in a['next'].items()},
            f'the next moon in the same chat was {s} again': _share(a['next'][s], told),
            'hours to the next moon in the same chat (median)': _median(a['hours']),
            'the next moon anywhere': {('ignore' if k == 'mixed' else k): v for k, v in pairs[s].items()},
            f'the next moon anywhere was {s} again': _share(pairs[s][s], anywhere),
        }

    span = max(1.0, (now - since) / 86400.0)
    learner = learner or F.learned([])
    p = F.rate(learner, r['start'], r['floor'])
    here = {mid for c in chats for mid, m in (c.get('messages') or {}).items() if _moon(m)}
    rows = [x for x in rows or [] if inside(_ts(x.get('answered_at')) or _ts(x.get('asked_at')))]
    return {
        'what': 'the fusion check (three moons): how often it showed, how often you answered, what followed',
        'since': _day(since),
        'until': _day(now),
        'days': round(span, 1),
        'your numbers now': {'on': r['on'], '1 in N at first': r['start'], 'calming to 1 in N': r['floor'],
                             '1 in N today': F.every(p)},
        "Petal's own read": {'hits': learner.get('hits', 0), 'misses': learner.get('misses', 0),
                             'hit rate': learner.get('hit_rate'),
                             'trust (0 = asks at your first number, 1 = at your calmest)': learner.get('trust')},
        'replies along the paths you kept': {
            'finished replies': count['replies'],
            'in a pick (never asked)': count['picks'],
            'spoken first by her': count['streams'],
            'in a stretch still young (under 3 replies)': count['young'],
            'in a stretch already asked': count['asked'],
            'could have been asked': count['could'],
        },
        'moons shown': {
            'total': shown,
            'on the path you kept': on_path,
            'on a branch you left': shown - on_path,
            'per day': round(shown / span, 2),
            'days with at least one': len(days_seen),
            'per 100 replies that could have been asked': round(100 * shown / count['could'], 2) if count['could'] else None,
        },
        'your answers': {
            'answered': answered,
            'never answered': shown - answered,
            'answered share': _share(answered, shown),
            'flowing': scores['flowing'],
            'ignore (a pass)': scores['mixed'],
            'off': scores['off'],
            'flowing share of answers': _share(scores['flowing'], answered),
            'changed later': changed,
            'minutes to answer (median)': _median(minutes),
            'answered within 10 minutes': sum(1 for x in minutes if x <= 10),
        },
        'moon rows': {
            'rows': len(rows),
            'on a reply still here': sum(1 for x in rows if x.get('message_id') in here),
            'on a reply since deleted': sum(1 for x in rows if x.get('message_id') not in here),
        },
        'stretches along the paths you kept': {
            'stretches': st_all,
            'replies per stretch (median)': _median(every_len),
            'longest (replies)': max(every_len) if every_len else None,
            'with 3 replies or more (could be asked)': st_ripe,
            'asked': st_asked,
            'never asked': st_ripe - st_asked,
            'never-asked ones (replies, median)': _median(ripe_unasked),
        },
        'replies so far when the moon asked (median)': {('ignore' if s == 'mixed' else s): _median(at_ask[s])
                                                         for s in F.SCORES},
        'after a flowing moon': follow('flowing'),
        'after an off moon': follow('off'),
        'after a pass': follow('mixed'),
        'by week (week of, Monday)': [weeks[k] for k in sorted(weeks)],
    }

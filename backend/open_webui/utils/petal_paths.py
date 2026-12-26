"""
petal_paths 🌸 — did a goto ever move her chosen path? (slice A61)

until A61, opening a chat at one message (the diary's jumps to a climax or an orbit, `/c/<chat>#<message>`, and a
search result's `?message=`) set the chat's current message to the deepest reply below it, taking the **newest
sibling at every turn**: the regens and pick sides she had chosen below that message were swapped on the page, and
the next save from that page (a send, an edit, a delete) wrote the swapped path. A61's goto never moves anything.

this reads every chat a diary mark points into, as the page would open it, and says (numbers, ids and short words
only, never her text) whether its path looks moved:

- `left_pick_sides`: messages on the path that are a pick's side she didn't keep (her 💗 went to the sibling)
- `thumbed_down_on_path`: replies on the path she thumbed down while a sibling holds her thumb up
- `latest_words_elsewhere`: her latest message in the chat lives off the path (she last wrote on another branch)
- `newest_below_mark`: below a mark on the path, every turn with siblings takes the newest one (what a goto took) ·
  `turns_with_siblings_below` · `newest_taken_below`
- `looks_moved`: a left pick side, a thumbed-down reply, or her latest words elsewhere; `newest_below_mark` alone is a
  hint (a path that simply followed the newest regens looks the same), shown beside it
- `suggest`: the leaf her latest words sit on, as a pointer, when her latest words live elsewhere

the same reveal also served a search result (`/c/<chat>?message=<id>`), which leaves no mark: `all` reads every chat
of hers the same way (her internal chats aside), so a chat moved from a search shows too (its latest words elsewhere,
a pick side she left, a reply she thumbed down on the path).

nothing here writes. restoring a path is hers to do (her sibling arrows), or a later door she asks for.
"""

from typing import Any, Optional

MARK_KINDS = ('climax', 'orbit')


def _ts(m: Any) -> float:
    t = m.get('timestamp') if isinstance(m, dict) else None
    if isinstance(t, bool) or not isinstance(t, (int, float)):
        return 0.0
    return t / 1000.0 if t > 1e12 else float(t)


def pointer(mid: Optional[str]) -> Optional[str]:
    return f'#{str(mid)[:8]}' if mid else None


def path_of(messages: dict, current: Optional[str]) -> list:
    """the chosen path, root first (a cycle never loops)"""
    out, seen, cur = [], set(), current
    while cur and cur not in seen and isinstance(messages.get(cur), dict):
        seen.add(cur)
        out.append(cur)
        cur = messages[cur].get('parentId')
    return out[::-1]


def _rating(m: Any) -> Optional[int]:
    a = m.get('annotation') if isinstance(m, dict) else None
    r = a.get('rating') if isinstance(a, dict) else None
    return r if r in (1, -1) else None


def _siblings(messages: dict, mid: str) -> list:
    m = messages.get(mid) or {}
    parent = messages.get(m.get('parentId')) if m.get('parentId') else None
    if isinstance(parent, dict):
        kids = parent.get('childrenIds') or []
    else:  # the roots are siblings of each other
        kids = [k for k, v in messages.items() if isinstance(v, dict) and not v.get('parentId')]
    return [k for k in kids if k != mid and isinstance(messages.get(k), dict)]


def leaf_of_latest_words(messages: dict) -> tuple[Optional[str], Optional[str]]:
    """(her latest message, the leaf below it she wrote on last) · (None, None) in a chat with no message of hers"""
    hers = [k for k, v in messages.items() if isinstance(v, dict) and v.get('role') == 'user']
    if not hers:
        return None, None
    latest = max(hers, key=lambda k: (_ts(messages[k]), k))
    best, best_at, stack, seen = latest, -1.0, [latest], set()
    while stack:
        cur = stack.pop(0)
        if cur in seen:
            continue
        seen.add(cur)
        kids = [k for k in (messages.get(cur) or {}).get('childrenIds') or [] if isinstance(messages.get(k), dict)]
        if kids:
            stack.extend(kids)
        elif _ts(messages[cur]) > best_at:
            best, best_at = cur, _ts(messages[cur])
    return latest, best


def look(chat_id: str, history: dict, marks: list) -> dict:
    """one chat as the page opens it ({messages, currentId}) and the message ids its marks point to"""
    messages = (history or {}).get('messages') or {}
    current = (history or {}).get('currentId')
    path = path_of(messages, current)
    on = set(path)

    left_pick = thumbed_down = 0
    for mid in path:
        m = messages[mid]
        pick = m.get('petal_pick') if isinstance(m.get('petal_pick'), dict) else None
        a = m.get('annotation') if isinstance(m.get('annotation'), dict) else {}
        if pick and a.get('petal_pick') is True and a.get('rating') == -1:
            if any(_rating(messages[s]) == 1 for s in _siblings(messages, mid)):
                left_pick += 1
            continue
        if m.get('role') == 'assistant' and _rating(m) == -1 and any(_rating(messages[s]) == 1 for s in _siblings(messages, mid)):
            thumbed_down += 1

    latest, leaf = leaf_of_latest_words(messages)
    elsewhere = bool(latest) and latest not in on

    marked = [mid for mid in dict.fromkeys(marks) if isinstance(messages.get(mid), dict)]
    marks_on = [mid for mid in marked if mid in on]
    turns = newest = 0
    for mid in marks_on:
        below = path[path.index(mid) + 1:]
        for child in below:
            parent = messages.get(messages[child].get('parentId')) or {}
            kids = [k for k in parent.get('childrenIds') or [] if isinstance(messages.get(k), dict)]
            if len(kids) >= 2:
                turns += 1
                if kids[-1] == child:
                    newest += 1
    out = {
        'chat_id': chat_id,
        'pointer': pointer(chat_id),
        'marks': len(marked),
        'marks_on_path': len(marks_on),
        'left_pick_sides': left_pick,
        'thumbed_down_on_path': thumbed_down,
        'latest_words_elsewhere': elsewhere,
        'turns_with_siblings_below': turns,
        'newest_taken_below': newest,
        'newest_below_mark': turns > 0 and newest == turns,
        'looks_moved': bool(left_pick or thumbed_down or elsewhere),
        'at': pointer(current),
    }
    if elsewhere and leaf:
        out['suggest'] = pointer(leaf)
    return out


def light(role, parent_id, created_at, data) -> dict:
    """a message row as the finder needs it: shape, her thumbs and picks, never its words (data's keys win)"""
    data = data if isinstance(data, dict) else {}
    a = data.get('annotation') if isinstance(data.get('annotation'), dict) else {}
    m = {'role': data.get('role', role), 'parentId': data.get('parentId', parent_id),
         'timestamp': data.get('timestamp', created_at), 'childrenIds': []}
    ann = {k: a[k] for k in ('rating', 'petal_pick') if k in a}
    if ann:
        m['annotation'] = ann
    if isinstance(data.get('petal_pick'), dict):
        m['petal_pick'] = {'slot': data['petal_pick'].get('slot')}
    return m


async def every_chat(user_id: str, db: Any = None) -> dict:
    """{chat_id: {messages, currentId}} for every chat of hers but the internal ones, read light (childrenIds from
    the parent links, oldest first, as the rig rebuilds them)"""
    from sqlalchemy import select

    from open_webui.internal.db import get_async_db_context
    from open_webui.models.chat_messages import ChatMessage
    from open_webui.models.chats import Chat

    out: dict = {}
    async with get_async_db_context(db) as session:
        got = await session.execute(
            select(Chat.id, Chat.meta, Chat.current_message_id, Chat.chat).filter(Chat.user_id == user_id)
        )
        for cid, meta, cur, blob in got.all():
            # ☁️ A-CLOUD · a chat that ever held a cloud turn is never read here (the shared rule: no reader sees one)
            if isinstance(blob, dict) and blob.get('petal_cloud_touched') is True:
                continue
            if not (isinstance(meta, dict) and meta.get('internal') is True):
                out[cid] = {'messages': {}, 'currentId': cur}
        ids = list(out)
        for start in range(0, len(ids), 500):
            got = await session.execute(
                select(ChatMessage.id, ChatMessage.chat_id, ChatMessage.role, ChatMessage.parent_id,
                       ChatMessage.created_at, ChatMessage.data)
                .where(ChatMessage.chat_id.in_(ids[start:start + 500]))
                .order_by(ChatMessage.created_at.asc(), ChatMessage.id.asc())
            )
            for rid, cid, role, parent, created, data in got.all():
                out[cid]['messages'][str(rid).removeprefix(f'{cid}-')] = light(role, parent, created, data)
    for chat in out.values():
        messages = chat['messages']
        for mid, m in messages.items():
            parent = messages.get(m.get('parentId'))
            if isinstance(parent, dict):
                parent['childrenIds'].append(mid)
    return out


def marks_by_chat(events: list) -> dict:
    """the diary's marks that live on a reply, by chat: {chat_id: [message_id, …]} (voided ones are gone already)"""
    out: dict = {}
    for e in events or []:
        e = e if isinstance(e, dict) else getattr(e, '__dict__', {})
        if e.get('kind') in MARK_KINDS and e.get('chat_id') and e.get('message_id') and not e.get('temp'):
            out.setdefault(str(e['chat_id']), []).append(str(e['message_id']))
    return out


def totals(rows: list) -> dict:
    return {
        'chats_with_marks': sum(1 for r in rows if r.get('marks')),
        'looks_moved': sum(1 for r in rows if r.get('looks_moved')),
        'left_pick_sides': sum(1 for r in rows if r.get('left_pick_sides')),
        'thumbed_down_on_path': sum(1 for r in rows if r.get('thumbed_down_on_path')),
        'latest_words_elsewhere': sum(1 for r in rows if r.get('latest_words_elsewhere')),
        'newest_below_mark': sum(1 for r in rows if r.get('newest_below_mark')),
        'gone': sum(1 for r in rows if r.get('gone')),
    }

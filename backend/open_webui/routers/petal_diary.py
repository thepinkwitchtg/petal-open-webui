"""
petal_diary 📔 — Lily's diary (slice A11). A thin door over utils/petal_diary.py (self-tested):
    python3 backend/open_webui/utils/petal_diary.py

Home: $PETAL_APP_DATA/petal-diary/diary.jsonl   (gold tier · 700/600 · append-only)
Admin-only. Nothing here reaches Petal: `petal_sees` only marks what she may read one day.

    GET  /api/v1/petal/diary/stream?q&before&limit  → { items: [note | orbit | climax | trip | vow | vow_end], more }
    POST /api/v1/petal/diary   { kind: note|amend|void, via, … }  → { id }
    GET  /api/v1/petal/diary/stats                   → numbers only
    GET  /api/v1/petal/diary/paths                   → A61 · did a goto ever move a chat's chosen path? (numbers, ids,
                                                        never her text: utils/petal_paths.py)
    GET  /api/v1/petal/diary/paths/review            → A61c · her review of moved paths: one card per candidate, her
                                                        recent put-backs (utils/petal_path_review.py)
    POST /api/v1/petal/diary/paths/restore           {chat_ids[], dry_run: true} → put back on the newest leaf (dry by
                                                        default: what it would do)
    POST /api/v1/petal/diary/paths/undo              {chat_id} → the last put-back of a chat, reversed
    POST /api/v1/petal/diary/paths/keep              {chat_id} → keep, my pick (siblings: the ledger hears it)
"""

import logging
import time
from typing import Optional

from fastapi import APIRouter, Body, Depends, HTTPException
from pydantic import BaseModel

from open_webui.utils import petal_diary as diary
from open_webui.utils import petal_markers_core as core
from open_webui.utils import petal_paths
from open_webui.utils.auth import get_admin_user

log = logging.getLogger(__name__)
router = APIRouter()


def _guard(fn):
    try:
        return fn()
    except (diary.DiaryError, core.MarkerError) as e:
        raise HTTPException(400, detail=str(e))
    except OSError as e:
        log.exception('petal diary: disk')
        raise HTTPException(500, detail=f'the diary could not touch the page: {e.strerror or e}')


# sync handlers on purpose: FastAPI runs them in its threadpool, so the file locks never block the loop


@router.get('/diary/stream')
def diary_stream(q: Optional[str] = None, before: Optional[int] = None, limit: int = 300, user=Depends(get_admin_user)):
    def go():
        g = core.Garden()
        g.ensure()
        mview, _ = core.settle(g, int(time.time()))  # any reader notices crossed boundaries
        return diary.stream(diary.Diary(), mview, q=q, before=before, limit=limit)

    return _guard(go)


@router.post('/diary')
def diary_write(body: dict = Body(...), user=Depends(get_admin_user)):
    return _guard(lambda: diary.write(diary.Diary(), body))


@router.get('/diary/stats')
def diary_stats(user=Depends(get_admin_user)):
    return _guard(lambda: diary.stats(diary.Diary()))


@router.get('/diary/paths')
async def diary_paths(all: bool = False, user=Depends(get_admin_user)):
    """🌸 A61 · every chat a diary mark points into, as the page opens it: does its chosen path look moved by an
    older goto (a pick side she left, a reply she thumbed down, her latest words on another branch)? read-only ·
    `all=true`: every chat of hers is read too (a search result opened a chat the same way, and leaves no mark);
    those come back only when they look moved"""
    import asyncio

    from open_webui.models.chats import Chats

    def marks():
        g = core.Garden()
        g.ensure()
        view, _ = core.settle(g, int(time.time()))
        return petal_paths.marks_by_chat(core.events_in(view, 0, int(time.time()) + 86400))

    by_chat = await asyncio.to_thread(_guard, marks)
    rows = []
    for chat_id, mids in by_chat.items():
        chat = await Chats.get_chat_by_id(chat_id)
        if chat is None or chat.user_id != user.id:
            rows.append({'chat_id': chat_id, 'pointer': petal_paths.pointer(chat_id), 'gone': True, 'marks': len(set(mids))})
            continue
        history = (chat.chat or {}).get('history') or {}
        rows.append(petal_paths.look(chat_id, history, mids))
    read = len(rows)
    if all:
        every = await petal_paths.every_chat(user.id)
        read = len(set(every) | set(by_chat))
        for chat_id, history in every.items():
            if chat_id in by_chat:
                continue
            row = petal_paths.look(chat_id, history, [])
            if row['looks_moved']:
                rows.append(row)
    rows.sort(key=lambda r: (not r.get('looks_moved'), not r.get('newest_below_mark'), r.get('chat_id')))
    return {'totals': {**petal_paths.totals(rows), 'chats_read': read}, 'chats': rows}


# ── 🌿 A61c · her review of moved paths (every write is hers: a tap on a card) ──────────────────────────────────────
class PathRestoreForm(BaseModel):
    chat_ids: list[str] = []
    dry_run: bool = True


class PathChatForm(BaseModel):
    chat_id: str


@router.get('/diary/paths/review')
async def diary_paths_review(user=Depends(get_admin_user)):
    from open_webui.utils import petal_path_review

    return await petal_path_review.review(user)


@router.post('/diary/paths/restore')
async def diary_paths_restore(form: PathRestoreForm, user=Depends(get_admin_user)):
    from open_webui.utils import petal_path_review

    return await petal_path_review.restore(user, form.chat_ids, dry_run=form.dry_run)


@router.post('/diary/paths/undo')
async def diary_paths_undo(form: PathChatForm, user=Depends(get_admin_user)):
    from open_webui.utils import petal_path_review

    out = await petal_path_review.undo(user, form.chat_id)
    if not out.get('ok'):
        raise HTTPException(out.get('code') or 400, detail=out.get('why'))
    return out


@router.post('/diary/paths/keep')
async def diary_paths_keep(form: PathChatForm, user=Depends(get_admin_user)):
    from open_webui.utils import petal_path_review

    out = await petal_path_review.keep(user, form.chat_id)
    if not out.get('ok'):
        raise HTTPException(out.get('code') or 400, detail=out.get('why'))
    return out


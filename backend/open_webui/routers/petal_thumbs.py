"""
petal_thumbs 👍🏻 — one verdict per reply, in one small request (slice A23 · instant thumbs).

The page lights the thumb on the tap's frame and queues the verdict (src/lib/utils/petal-thumbs.ts). This
door lands it with the same effect as OWUI's two-step thumb (GET the chat → POST /evaluations/feedback with
the chat as its snapshot → POST the whole chat back), without the page carrying the chat both ways:

    POST /api/v1/petal/thumbs  { chat_id, message_id, feedback_id?, annotation, model_id,
                                 sibling_model_ids?, meta }
         → { feedback_id, created, annotation, updated_at }

- **one row per reply.** the row is found by `feedback_id`, else by the reply (`meta.message_id`, newest
  first, the order petal_state reads), else created. double taps, flips, retries and replays all land on it
- **the row reads exactly as before:** `data` = the reply's annotation + `model_id` (+ `sibling_model_ids`),
  `meta` as the page computed it, `snapshot.chat` = OWUI's own GET /chats/{id} answer (the same route
  function, through its response model), taken before the annotation is saved, as the page did. the
  resolved system stamp rides inside it untouched (`system` on the reply, guarded by merge_history)
- **a tags-only follow-up keeps the snapshot** (OWUI's tag step re-sent the tap's snapshot)
- **the chat keeps only what the thumb changed:** `annotation` + `feedbackId` merged into that one reply
  (owner only, as POST /chats/{id} was), never a whole history sent back
- the annotation merges over the stored one, key by key: the page sends what it knows (after a reload,
  only the verdict: ids, rating, reason, the 1–10), the stored note and tags stay
- contract 0: temporary chats record nothing (the page shows no thumbs there either)
- 👍🏻 A-BLOOM · her same thumb again takes it back: the verdict lands with `rating: null` (reason and 1–10 cleared,
  her note's words kept). the row stays (one per reply, its snapshot, her note) and says what was taken back:
  `data.petal_cleared = {was: 1 | -1, at: <epoch s>}` beside `rating: null` (kept while the rating stays null, gone
  the moment she thumbs again). the reply's annotation keeps `rating: null` only. no verdict: nothing learns from
  it (the arms learn on a 👍🏻 only), OWUI's leaderboard skips it (only '1' / '-1' count), petal_state shows no thumb
  · no row for the reply (none ever, or hers deleted): none is minted, the reply's copy forgets its thumb, and the
  answer says `nothing: true` (feedback_id null)
- events as before: feedback.created | feedback.updated, then chat.updated

    POST /api/v1/petal/thumbs/tags  { chat_id, message_id }  → { tags, annotation, feedback_id }

- OWUI's tag step (her first thumb of a reply), run here instead of from the page: the same task
  (routers/system_model.generate_chat_tags: her tag template, the task model) over the same messages (root → this
  reply), read from the chat on the rig, so the phone never uploads the conversation. its answer is read the
  way the page read it (the JSON block's `tags`, [] on any failure, as the page saved). the tags land in the
  row's `data` and the reply's annotation, the snapshot kept (as OWUI's tag step re-sent the tap's)

💗 A26 · her thank-yous (utils/petal_thanks.py): a landed verdict also answers `thanks`, the next line Petal wrote
ahead of time (shown once, then retired; null when none is ready). the take is a file read, never a model call;
it wakes one refill in the background, written when vLLM is quiet. it is handed only the reply's model id: never
the verdict, never the note
💗 A27 · one line per feedback: the page asks (`"thanks": true`) only on a feedback's first landing (the thumb),
never on the note that follows it or a flip while the note is open; unasked, `thanks` is null and nothing is taken
✍🏻 HUSH-THUMB · retired: `thanks` is always null (the field is still read, so an older page lands as before). Petal
writes the whisper after her thumb right then, in hush (routers/tasks.py, mode thumb), never ahead of time

🍒 A30b · her 💗 on an arm (the chosen reply of a pick whose replies differ only in pull) teaches the strength
search (utils/petal_arms.py): the reply's arm as the server recorded it says whether the pulled one won. once per
arm: a verdict sent again teaches nothing more
🍒 A60 · each pick row's `arm` is the server's own record (who chose: `by`; a check's `decision_id`, `check`), as its
`baseline` is (A54). her 💗 on a **check** (the decision service asked to verify what she taught in this kind of
moment) tells it how the check went (utils/petal_decide.py: `{pull as sent, strength, won: pulled | plain}`), once:
the service answers renewed · confirmed · noted, kept on the chosen reply's record (`arm.told`) and handed back
(`told`). away: said once in the log, never retried (the arm still reaches it through her ledger)

    GET  /api/v1/petal/thumbs/thanks         (admin) → { ready, target, recent, written, shown, writing, last }
    POST /api/v1/petal/thumbs/thanks/refill  (admin) → the same, after waking a refill

🌕 A34 · the fusion check (utils/petal_fusion.py): how is a stretch of conversation going? her three moons ride this
door too, quietly, beside her thumbs:

    POST /api/v1/petal/fusion/ask  { chat_id, message_id, rules: {on, start, floor} }
         → { ask, why, stamp? }

- asked by the page once a reply is finished. the rails, then the one decider (petal_pick.ask_fusion · v1: her rate,
  aggressive at first, calming as her moons accumulate). a yes stamps the reply (`petal_fusion`, a top-level key:
  never replayed to the model) without moving the chat in her sidebar, and hands the stamp back for the card

    POST /api/v1/petal/thumbs  { chat_id, message_id, annotation: {}, fusion: 'flowing' | 'mixed' | 'off' }
         → { feedback_id, created, score, changes }

    GET  /api/v1/petal/fusion/audit?days=N   (admin) → A61 · how the moons have grown, numbers only, changes nothing

- her moon: a `petal_fusion` row (one per reply: data = the score with its provenance, meta = chat, reply, turn), no
  snapshot. a change replaces the score and keeps the one it replaced in `history`; the same moon again changes
  nothing. the reply's stamp learns the score. only under a reply that was asked; temporary chats keep no moons.
  never a thank-you, a tag step or a lesson for the arms, and her annotation (what petal_state reads) is never touched

    GET  /api/v1/petal/fusion/rate?on&start&floor  → { on, every, rate, answers, counts, start, floor, reads,
                                                       learner: {hits, misses, hit_rate, weighted, trust},
                                                       half_days, weight_floor } (A58: learns from results)

- numbers only: how often a finished reply asks now, and her moons so far (Settings → 🌸 Petal)
"""

import asyncio
import json
import logging
import re
import time
from collections import defaultdict
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, ConfigDict
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from open_webui.constants import ERROR_MESSAGES
from open_webui.events import EVENTS, publish_event
from open_webui.internal.db import get_async_db_context, get_async_session
from open_webui.models.chats import ChatResponse, Chats
from open_webui.models.feedbacks import Feedback, FeedbackForm, Feedbacks
from open_webui.routers.chats import get_chat_by_id as read_chat_as_the_page_did
from open_webui.utils import petal_cloud  # ☁️ A-CLOUD · no thumb on a cloud reply · a room's thumbs shelved
from open_webui.routers.system_model import generate_chat_tags  # 0.14 · the old tasks router became system_model
from open_webui.utils import petal_arms, petal_decide, petal_fusion, petal_homecoming, petal_pick, petal_thanks
from open_webui.utils.auth import get_admin_user, get_verified_user
from open_webui.utils.chat_id import is_saved_chat_id
from open_webui.utils.misc import get_message_list

log = logging.getLogger(__name__)
router = APIRouter()

MAX_ANNOTATION_BYTES = 64 * 1024
_locks: dict = defaultdict(asyncio.Lock)  # one verdict at a time per (user, reply): two tabs never mint two rows


class ThumbForm(BaseModel):
    chat_id: str
    message_id: str
    feedback_id: Optional[str] = None
    annotation: dict
    model_id: Optional[str] = None
    sibling_model_ids: Optional[list[str]] = None
    meta: dict = {}
    thanks: bool = False  # 💗 A27 · this landing begins a feedback: hand back her next line (once per feedback)
    fusion: Optional[str] = None  # 🌕 A34 · her moon on a fusion check (flowing · mixed · off): a petal_fusion row
    model_config = ConfigDict(extra='ignore', protected_namespaces=())


async def _row_for(user, form: ThumbForm, db: AsyncSession):
    """the reply's row: by id when it's hers and this reply's, else the newest for the reply"""
    if form.feedback_id:
        row = await Feedbacks.get_feedback_by_id(id=form.feedback_id, db=db)
        if row and (row.user_id == user.id) and (row.meta or {}).get('message_id') == form.message_id:
            return row
    async with get_async_db_context(db) as session:
        result = await session.execute(
            select(Feedback)
            .filter(
                Feedback.user_id == user.id,
                Feedback.type == 'rating',
                Feedback.meta['message_id'].as_string() == form.message_id,
            )
            .order_by(Feedback.created_at.desc())
            .limit(1)
        )
        found = result.scalars().first()
    return await Feedbacks.get_feedback_by_id(id=found.id, db=db) if found else None


@router.post('/thumbs')
async def land_thumb(
    request: Request,
    form: ThumbForm,
    user=Depends(get_verified_user),
    db: AsyncSession = Depends(get_async_session),
):
    # 💗 A54 · she's here (a pick, a thumb, a moon): after a pause, the 💗 slider goes home first
    await petal_homecoming.touch(request, user, 'pick' if (form.annotation or {}).get('petal_pick') is True else 'thumb')
    if form.fusion is not None:  # 🌕 A34 · a moon, not a thumb: its own row, quietly
        return await _land_fusion(request, form, user, db)
    if not is_saved_chat_id(form.chat_id):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='temporary chats keep no thumbs')
    if len(repr(form.annotation)) > MAX_ANNOTATION_BYTES:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=ERROR_MESSAGES.DEFAULT('too large'))

    if len(_locks) > 256:  # forget the quiet ones now and then
        for k in [k for k, lock in _locks.items() if not lock.locked()]:
            _locks.pop(k, None)
    async with _locks[(user.id, form.message_id)]:
        # the snapshot, read the way the page read it (GET /chats/{id}), before anything is saved
        page_view = await read_chat_as_the_page_did(form.chat_id, request, user=user, db=db)
        chat_json = ChatResponse.model_validate(page_view).model_dump(mode='json')
        stored = ((chat_json.get('chat') or {}).get('history') or {}).get('messages', {}).get(form.message_id)
        if not isinstance(stored, dict):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=ERROR_MESSAGES.NOT_FOUND)
        if petal_cloud.cloud_turn(stored):  # ☁️ A-CLOUD · a cloud's reply carries no thumbs
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail='☁️ a cloud reply keeps no thumbs')
        shelved = await petal_cloud.cloud_context(form.chat_id)  # ☁️ a room's thumbs and picks: quarantined

        stored_annotation = stored.get('annotation') if isinstance(stored.get('annotation'), dict) else {}
        annotation = {**stored_annotation, **form.annotation}
        data = {
            **annotation,
            'model_id': form.model_id,
            **({'sibling_model_ids': form.sibling_model_ids} if form.sibling_model_ids else {}),
        }
        # 🍒 A54 · a pick's row carries the baseline that side actually played, beside its arm (the server's own record)
        record = stored.get('petal_pick') if isinstance(stored.get('petal_pick'), dict) else None
        if annotation.get('petal_pick') is True and record and isinstance(record.get('baseline'), dict):
            data['baseline'] = record['baseline']
        # 🍒 A60 · and its arm as the server recorded it (who chose the strength, a check's decision): never the page's copy
        if annotation.get('petal_pick') is True and record and isinstance(record.get('arm'), dict):
            data['arm'] = record['arm']

        row = await _row_for(user, form, db)
        # 👍🏻 A-BLOOM · a thumb taken back: no verdict, and which one it was (kept while she leaves it untouched)
        if _thumb(annotation.get('rating')) is None:
            was = _thumb(stored_annotation.get('rating')) if 'rating' in form.annotation else None
            if not row:
                # no row ever held a verdict here (or hers was deleted): no empty row is minted · the reply's own copy
                # forgets the thumb it still showed
                if was is not None and chat_json.get('user_id') == user.id:
                    await Chats.upsert_message_to_chat_by_id_and_message_id(
                        form.chat_id, form.message_id, {'annotation': annotation}
                    )
                return {'feedback_id': None, 'created': False, 'annotation': annotation, 'thanks': None, 'nothing': True}
            kept = (row.data or {}).get('petal_cleared')
            if was is not None:
                data['petal_cleared'] = {'was': was, 'at': int(time.time())}
            elif isinstance(kept, dict):
                data['petal_cleared'] = kept
        tags_only = set(form.annotation) <= {'tags'}
        if shelved:  # ☁️ A-CLOUD · kept, never trained, never dropped, never exported, until Lily decides
            data['cloud_touched'] = True
        feedback_form = FeedbackForm(
            type='rating',
            data=data,
            meta={**(form.meta or {}), 'cloud_touched': True} if shelved else form.meta,
            snapshot=None if (row and tags_only) else {'chat': chat_json},
        )
        if row:
            if user.role == 'admin':
                landed = await Feedbacks.update_feedback_by_id(id=row.id, form_data=feedback_form, db=db)
            else:
                landed = await Feedbacks.update_feedback_by_id_and_user_id(
                    id=row.id, user_id=user.id, form_data=feedback_form, db=db
                )
            created = False
        else:
            landed = await Feedbacks.insert_new_feedback(user_id=user.id, form_data=feedback_form, db=db)
            created = True
        if not landed:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=ERROR_MESSAGES.DEFAULT())

        await publish_event(
            request,
            EVENTS.FEEDBACK_CREATED if created else EVENTS.FEEDBACK_UPDATED,
            actor=user,
            subject_id=landed.id,
            data={'rating': (landed.data or {}).get('rating')},
        )

        # the chat keeps the thumb: annotation + feedbackId on that one reply (owner only, like POST /chats/{id})
        if chat_json.get('user_id') == user.id:
            saved = await Chats.upsert_message_to_chat_by_id_and_message_id(
                form.chat_id, form.message_id, {'annotation': annotation, 'feedbackId': landed.id}
            )
            if saved:
                await publish_event(
                    request,
                    EVENTS.CHAT_UPDATED,
                    actor=user,
                    subject_id=form.chat_id,
                    data={'title': saved.title},
                )

        # 🍒 A30b · her 💗 on an arm teaches the strength search: the arm as the server recorded it, learned once
        # ☁️ A-CLOUD · a room's verdict teaches nothing (shelved: neither the search nor the decision service hears it)
        told = None
        if annotation.get('petal_pick') is True and annotation.get('rating') == 1 and not shelved:
            record = stored.get('petal_pick') if isinstance(stored.get('petal_pick'), dict) else {}
            arm = record.get('arm') if isinstance(record.get('arm'), dict) else None
            if arm is not None and isinstance(arm.get('steered'), bool):
                try:
                    await asyncio.to_thread(petal_arms.learn, form.message_id, arm['steered'])
                except Exception as e:  # the search never costs her the verdict
                    log.warning(f'🍒 the strength search did not learn ({e!r})')
            # 🍒 A60 · a check: the decision service hears how it went, once
            if arm is not None and arm.get('check') is True and arm.get('decision_id') and not arm.get('told'):
                try:
                    told = await _tell_check(form, record, arm, chat_json)
                except Exception as e:  # a check never costs her the verdict
                    log.warning(f'🍒 a check could not be told ({e!r})')

        return {
            'feedback_id': landed.id,
            'created': created,
            'annotation': annotation,
            'updated_at': landed.updated_at,
            # 💗 A26 · A27 · ✍🏻 HUSH-THUMB: retired. nothing is written ahead of time any more: her thumb's whisper is
            # written live in hush, so a landing never hands a line
            'thanks': None,
            **({'told': told} if told else {}),  # 🍒 A60 · what the decision service made of a check
        }


def _thumb(rating) -> Optional[int]:
    """1 · -1 · None, from a stored rating (an int or OWUI's string)"""
    try:
        r = int(rating)
    except (TypeError, ValueError):
        return None
    return r if r in (1, -1) else None


_telling: set = set()  # 🍒 A60 · checks told (or being told) since boot: a verdict sent twice tells once


async def _tell_check(form: ThumbForm, record: dict, arm: dict, chat_json: dict) -> str | None:
    """🍒 A60 · her 💗 on a check, told: the steered side's pull as it was sent (none at home), its strength, and
    which side won · the answer kept on the chosen reply's record (`arm.told`) · → renewed · confirmed · noted"""
    did = str(arm['decision_id'])
    if did in _telling:
        return None
    _telling.add(did)
    if len(_telling) > 512:
        _telling.clear()
        _telling.add(did)
    messages = ((chat_json.get('chat') or {}).get('history') or {}).get('messages') or {}
    if arm.get('steered') is True:
        pulled = record
    else:
        other = next((m for m in (record.get('pair') or []) if m != form.message_id), None)
        sib = messages.get(other) if other else None
        pulled = sib.get('petal_pick') if isinstance(sib, dict) and isinstance(sib.get('petal_pick'), dict) else {}
    pulled_arm = pulled.get('arm') if isinstance(pulled.get('arm'), dict) else {}
    outcome = {
        'pull': pulled.get('pull'),  # the steer as sent (the service reads its played strength itself)
        'strength': pulled_arm.get('strength', 0),
        'won': 'pulled' if arm.get('steered') is True else 'plain',
    }
    said = await petal_decide.tell(did, outcome)
    if said is None:  # said once in the log, never retried: the arm still reaches the service through her ledger
        return None
    kept = {**record, 'arm': {**arm, 'told': said}}
    await Chats.upsert_message_to_chat_by_id_and_message_id(form.chat_id, form.message_id, {'petal_pick': kept})
    log.info(f'🍒 a check was told: {said}')
    return said


async def _land_fusion(request: Request, form: ThumbForm, user, db: AsyncSession):
    """🌕 A34 · her moon on a fusion check: one petal_fusion row per reply, its history kept, the stamp told"""
    score = form.fusion
    if score not in petal_fusion.SCORES:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='a moon is flowing, mixed or off')
    if not is_saved_chat_id(form.chat_id):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='temporary chats keep no moons')

    async with _locks[(user.id, f'fusion:{form.message_id}')]:
        chat = await Chats.get_chat_by_id_and_user_id(form.chat_id, user.id, db=db)  # her own chat only
        messages = (((chat.chat or {}).get('history') or {}).get('messages') or {}) if chat else {}
        reply = messages.get(form.message_id)
        if not isinstance(reply, dict):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=ERROR_MESSAGES.NOT_FOUND)
        if petal_cloud.cloud_turn(reply):  # ☁️ A-CLOUD
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail='☁️ a cloud reply keeps no moons')
        stamp = reply.get('petal_fusion')
        if not isinstance(stamp, dict) or not stamp.get('asked_at'):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='no fusion check was asked here')

        row = await petal_fusion.row_for(user.id, form.message_id, db)
        prior = dict(row.data or {}) if row else None
        data = petal_fusion.row_data(stamp, score, form.chat_id, form.message_id, prior, model_id=reply.get('model'))
        if await petal_cloud.cloud_context(form.chat_id):  # ☁️ A-CLOUD · a room's moon: shelved with its thumbs
            data['cloud_touched'] = True
        if row and prior and prior.get('score') == score:
            landed, created = row, False  # the same moon again: nothing changes
        else:
            feedback_form = FeedbackForm(
                type=petal_fusion.TYPE,
                data=data,
                meta={'chat_id': form.chat_id, 'message_id': form.message_id, 'turn_index': stamp.get('turn_index')},
                snapshot=None,
            )
            if row:
                landed = await Feedbacks.update_feedback_by_id_and_user_id(
                    id=row.id, user_id=user.id, form_data=feedback_form, db=db
                )
                created = False
            else:
                landed = await Feedbacks.insert_new_feedback(user_id=user.id, form_data=feedback_form, db=db)
                created = True
            if not landed:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=ERROR_MESSAGES.DEFAULT())
            await publish_event(
                request,
                EVENTS.FEEDBACK_CREATED if created else EVENTS.FEEDBACK_UPDATED,
                actor=user,
                subject_id=landed.id,
                data={'type': petal_fusion.TYPE},
            )

        kept = landed.data or data
        told = {
            **stamp,
            'score': score,
            'feedback_id': landed.id,
            'answered_at': kept.get('answered_at'),
            'changes': len(kept.get('history') or []),
        }
        if told != stamp:  # her sidebar keeps its order: a moon never moves the chat
            await Chats.upsert_message_to_chat_by_id_and_message_id(
                form.chat_id, form.message_id, {'petal_fusion': told}, touch=False
            )
        return {'feedback_id': landed.id, 'created': created, 'score': score, 'changes': told['changes']}


class FusionAskForm(BaseModel):
    chat_id: str
    message_id: str
    rules: dict = {}  # her settings (Settings → 🌸 Petal): {on, start, floor}, kept inside their ranges here


@router.post('/fusion/ask')
async def fusion_ask(
    request: Request,
    form: FusionAskForm,
    user=Depends(get_verified_user),
    db: AsyncSession = Depends(get_async_session),
):
    """🌕 A34 · a reply is finished: may it ask her how the fusion is going? (the rails, then the one decider)"""
    if not is_saved_chat_id(form.chat_id):
        return {'ask': False, 'why': 'temporary chats never ask'}
    async with _locks[(user.id, f'fusion-ask:{form.chat_id}')]:  # two replies finishing at once: one ask a stretch
        chat = await Chats.get_chat_by_id_and_user_id(form.chat_id, user.id, db=db)
        if not chat:
            return {'ask': False, 'why': 'not her chat'}
        if petal_cloud.chat_touched(chat.chat) or (await petal_cloud.chat_state(form.chat_id))['in_room']:
            return {'ask': False, 'why': 'a cloud room ☁️: Petal never asks here'}
        context = await petal_fusion.context_for(user, chat, form.message_id, form.rules, db=db)
        ask, why = petal_pick.ask_fusion(context)
        if not ask:
            return {'ask': False, 'why': why}
        stamp = await asyncio.to_thread(petal_fusion.stamp_for, context, why)  # 👁 is read once, for the pull
        saved = await Chats.upsert_message_to_chat_by_id_and_message_id(
            form.chat_id, form.message_id, {'petal_fusion': stamp}, touch=False
        )
        if not saved:
            return {'ask': False, 'why': 'the ask could not be kept'}
        # 🌕 A58 · Petal reads the stretch now, in the background: kept beside the ask, never shown before her moon
        task = asyncio.create_task(_read_and_keep(request.app, user, form.chat_id, form.message_id, stamp.get('stretch_replies')))
        _READS.add(task)
        task.add_done_callback(_READS.discard)
        return {'ask': True, 'why': why, 'stamp': stamp}


_READS: set = set()


async def _read_and_keep(app, user, chat_id: str, message_id: str, replies) -> None:
    """🌕 A58 · Petal's read, kept on the ask's stamp; when her moon landed first, its row learns the hit too"""
    got = await petal_fusion.read(app, user, chat_id, message_id, replies)
    try:
        async with _locks[(user.id, f'fusion:{message_id}')]:  # one writer of the stamp at a time (her moon too)
            reply = await Chats.get_message_by_id_and_message_id(chat_id, message_id)
            stamp = (reply or {}).get('petal_fusion')
            if not isinstance(stamp, dict) or isinstance(stamp.get('read'), dict):
                return
            await Chats.upsert_message_to_chat_by_id_and_message_id(
                chat_id, message_id, {'petal_fusion': {**stamp, 'read': got}}, touch=False
            )
            row = await petal_fusion.row_for(user.id, message_id)
            if row and isinstance(row.data, dict):
                data = {**row.data, 'read': got, 'hit': petal_fusion.hit_of(got, row.data.get('score'))}
                await Feedbacks.update_feedback_by_id_and_user_id(
                    id=row.id,
                    user_id=user.id,
                    form_data=FeedbackForm(type=petal_fusion.TYPE, data=data, meta=row.meta, snapshot=None),
                )
        log.info('🌕 petal fusion: her read kept (%s)', got.get('score') or f"none · {got.get('failed')}")
    except Exception as e:
        log.warning('🌕 petal fusion: her read was not kept (%s)', type(e).__name__)


@router.get('/fusion/rate')
async def fusion_rate(on: bool = True, start: int = petal_fusion.START, floor: int = petal_fusion.FLOOR, user=Depends(get_verified_user)):
    """🌕 A34 · numbers only: how often a finished reply asks now, and her moons so far"""
    r = petal_fusion.rules({'on': on, 'start': start, 'floor': floor})
    got = await petal_fusion.moons(user.id)
    counts = got['counts']
    learner = petal_fusion.learned(got['results'])
    p = petal_fusion.rate(learner, r['start'], r['floor'])
    return {
        'on': r['on'],
        'every': petal_fusion.every(p),
        'rate': round(p, 4),
        'answers': counts['flowing'] + counts['off'],
        'counts': counts,
        'start': r['start'],
        'floor': r['floor'],
        # 🌕 A58 · what her moons taught: Petal's reads against them (numbers only)
        'reads': got['reads'],
        'learner': learner,
        'half_days': petal_fusion.HALF_DAYS,
        'weight_floor': petal_fusion.W_FLOOR,
    }


@router.get('/fusion/audit')
async def fusion_audit(days: int = 0, user=Depends(get_admin_user)):
    """🌕 A61 · how the moons have grown, numbers only (utils/petal_fusion_audit.py): how often the moon showed, how
    often she answered, what followed a flowing moon · days=0: since her first moon · reads only, changes nothing"""
    from open_webui.utils import petal_fusion_audit as audit

    chats, rows = await audit.load(user.id)
    got = await petal_fusion.moons(user.id)
    ui = (user.settings.ui if getattr(user, 'settings', None) else None) or {}
    return audit.audit(chats, rows, days=max(0, int(days or 0)), rules=ui.get('petalFusion'),
                       learner=petal_fusion.learned(got['results']))


@router.get('/thumbs/thanks')
async def thanks_status(user=Depends(get_admin_user)):
    """numbers only: how many lines wait, how many were shown, how the last refill went"""
    return await petal_thanks.status()


@router.post('/thumbs/thanks/refill')
async def thanks_refill(request: Request, user=Depends(get_admin_user)):
    """✍🏻 HUSH-THUMB · retired: nothing is written ahead of time any more, so this wakes nothing · the pool's numbers
    as it was left, with `retired`"""
    petal_thanks.wake(request.app, user)
    return await petal_thanks.status()


class TagsForm(BaseModel):
    chat_id: str
    message_id: str


def _truthy(value) -> bool:
    """the page's `!annotation?.tags` test: an empty list counts as tags already there"""
    return value is not None and value is not False and value != '' and not (isinstance(value, (int, float)) and value == 0)


def _tags_from(answer) -> list:
    """the page's parse of the tag task's answer: the JSON block's `tags` list, else []"""
    try:
        if not isinstance(answer, dict):
            return []  # tags switched off, a refused model, an error: the page saved [] for these
        content = ((answer.get('choices') or [{}])[0].get('message') or {}).get('content') or ''
        text = re.sub(r"['‘’`]", '"', content)
        start, end = text.find('{'), text.rfind('}')
        if start == -1 or end == -1:
            return []
        parsed = json.loads(text[start : end + 1])
        tags = parsed.get('tags') if isinstance(parsed, dict) else None
        return tags if isinstance(tags, list) else []
    except Exception:
        return []


@router.post('/thumbs/tags')
async def tag_thumb(
    request: Request,
    form: TagsForm,
    user=Depends(get_verified_user),
    db: AsyncSession = Depends(get_async_session),
):
    if not is_saved_chat_id(form.chat_id):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='temporary chats keep no thumbs')
    chat = await Chats.get_accessible_chat_by_id(form.chat_id, user, db=db)
    messages_map = (((chat.chat or {}).get('history') or {}).get('messages') or {}) if chat else {}
    reply = messages_map.get(form.message_id)
    if not isinstance(reply, dict):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=ERROR_MESSAGES.NOT_FOUND)
    if _truthy((reply.get('annotation') or {}).get('tags')):
        return {'tags': None, 'annotation': None, 'feedback_id': None, 'skipped': True}
    if petal_cloud.chat_touched(chat.chat if chat else None) or (await petal_cloud.chat_state(form.chat_id))['in_room']:
        # ☁️ A-CLOUD · a room's thumb is never tagged by a model (its pairs would reach the cloud)
        return {'tags': None, 'annotation': None, 'feedback_id': None, 'skipped': True}

    # the task itself, outside the reply's lock: a flip never waits on a model
    try:
        answer = await generate_chat_tags(
            request,
            {'model': reply.get('model'), 'messages': get_message_list(messages_map, form.message_id), 'chat_id': form.chat_id},
            user=user,
        )
        tags = _tags_from(answer)
    except Exception as e:
        log.debug(f'thumb tags: {e}')
        tags = []

    async with _locks[(user.id, form.message_id)]:
        row = await _row_for(user, ThumbForm(chat_id=form.chat_id, message_id=form.message_id, annotation={}), db)
        if not row:
            return {'tags': tags, 'annotation': None, 'feedback_id': None}
        fresh = await Chats.get_chat_by_id(form.chat_id, db=db)
        stored = ((((fresh.chat or {}).get('history') or {}).get('messages') or {}).get(form.message_id) or {}) if fresh else {}
        annotation = {**(stored.get('annotation') if isinstance(stored.get('annotation'), dict) else {}), 'tags': tags}
        feedback_form = FeedbackForm(type='rating', data={**(row.data or {}), 'tags': tags}, meta=row.meta, snapshot=None)
        if user.role == 'admin':
            landed = await Feedbacks.update_feedback_by_id(id=row.id, form_data=feedback_form, db=db)
        else:
            landed = await Feedbacks.update_feedback_by_id_and_user_id(
                id=row.id, user_id=user.id, form_data=feedback_form, db=db
            )
        if landed:
            await publish_event(
                request,
                EVENTS.FEEDBACK_UPDATED,
                actor=user,
                subject_id=landed.id,
                data={'rating': (landed.data or {}).get('rating')},
            )
        if fresh and fresh.user_id == user.id:
            saved = await Chats.upsert_message_to_chat_by_id_and_message_id(
                form.chat_id, form.message_id, {'annotation': annotation, 'feedbackId': row.id}
            )
            if saved:
                await publish_event(
                    request, EVENTS.CHAT_UPDATED, actor=user, subject_id=form.chat_id, data={'title': saved.title}
                )
        return {'tags': tags, 'annotation': annotation, 'feedback_id': row.id}

"""
😴 the sleep check's doors (slice A61b · utils/petal_sleep.py says what it is)

    POST /api/v1/petal/sleep/ask     {chat_id, message_id}            (admin) a reply just finished: its check?
         → {show, why[, stamp]}
    POST /api/v1/petal/sleep/label   {chat_id, message_id, verdict}   (admin) her tap: right · wrong
         → {ok, stamp, sent[, why]}   · sent from the rig to the watcher, never from the page
    GET  /api/v1/petal/sleep/status                                   (admin) numbers for her settings
"""

import asyncio
from collections import defaultdict

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from open_webui.internal.db import get_async_session
from open_webui.models.chats import Chats
from open_webui.utils import petal_sleep
from open_webui.utils.auth import get_admin_user
from open_webui.utils.chat_id import is_saved_chat_id

router = APIRouter()
_locks: dict = defaultdict(asyncio.Lock)  # one tap at a time per reply: two tabs never send twice at once


class SleepAskForm(BaseModel):
    chat_id: str
    message_id: str


class SleepLabelForm(SleepAskForm):
    verdict: str


@router.post('/sleep/ask')
async def sleep_ask(form: SleepAskForm, user=Depends(get_admin_user), db: AsyncSession = Depends(get_async_session)):
    if not is_saved_chat_id(form.chat_id):
        return {'show': False, 'why': 'temporary chats keep no check'}
    chat = await Chats.get_chat_by_id_and_user_id(form.chat_id, user.id, db=db)
    if not chat:
        return {'show': False, 'why': 'not her chat'}
    reply = await Chats.get_message_by_id_and_message_id(form.chat_id, form.message_id)
    return await petal_sleep.ask(user, form.chat_id, form.message_id, reply, chat.meta)


@router.post('/sleep/label')
async def sleep_label(form: SleepLabelForm, user=Depends(get_admin_user), db: AsyncSession = Depends(get_async_session)):
    if form.verdict not in petal_sleep.VERDICTS:
        raise HTTPException(400, detail='right or wrong')
    if not is_saved_chat_id(form.chat_id) or not await Chats.get_chat_by_id_and_user_id(form.chat_id, user.id, db=db):
        raise HTTPException(404, detail='not her chat')
    async with _locks[(user.id, form.message_id)]:
        reply = await Chats.get_message_by_id_and_message_id(form.chat_id, form.message_id)
        out = await petal_sleep.label(user, form.chat_id, form.message_id, reply, form.verdict)
    if not out.get('ok'):
        raise HTTPException(404 if out.get('why') == 'no check on this reply' else 400, detail=out.get('why'))
    return out


@router.get('/sleep/status')
async def sleep_status(user=Depends(get_admin_user)):
    return await petal_sleep.status(user)

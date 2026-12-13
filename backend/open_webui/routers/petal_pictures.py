"""
petal_pictures 🖼️ — pictures in long chats and her hands (A58 · A59 · utils/petal_pictures.py holds the rest)

    GET  /api/v1/petal/pictures/chat/{chat_id}   → {keep, expire, after, pictures, noted, fading, waiting, messages,
                                                   holds, events} (her own chat: her notes are hers to read)
    POST /api/v1/petal/pictures/chat/{chat_id}   {keep: bool} → the same, after the pin (a pin / unpin event on the chat)
    GET  /api/v1/petal/hands/chat/{chat_id}      → the same state (the page's name for it)
    POST /api/v1/petal/hands/chat/{chat_id}      {msg, pic?, did: forget | bring_back} → the same, after her tap
                                                   (400 an odd tap · 404 not hers, or no such message or picture)
    GET  /api/v1/petal/pictures/status           → numbers only (admin): notes written · failed · pictures faded and
                                                   named · replies stamped and what they held · her hands' events ·
                                                   the ids' mode (local · all · off) · her words' state (seen.md)
"""

import asyncio
import time

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel

from open_webui.models.chats import Chats
from open_webui.utils import petal_held_core, petal_pictures
from open_webui.utils.auth import get_admin_user, get_verified_user
from open_webui.utils.chat_id import is_saved_chat_id

router = APIRouter()


class PinForm(BaseModel):
    keep: bool


class HandForm(BaseModel):
    msg: str
    pic: str | None = None
    did: str


async def _hers(chat_id: str, user):
    if not is_saved_chat_id(chat_id):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='temporary chats keep no pictures')
    chat = await Chats.get_chat_by_id_and_user_id(chat_id, user.id)
    if not chat:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='no such chat of hers')
    return chat


@router.get('/pictures/chat/{chat_id}')
async def chat_pictures(chat_id: str, user=Depends(get_verified_user)):
    return await petal_pictures.chat_state(await _hers(chat_id, user), user)


@router.post('/pictures/chat/{chat_id}')
async def pin_pictures(chat_id: str, form: PinForm, user=Depends(get_verified_user)):
    chat = await _hers(chat_id, user)
    was = await asyncio.to_thread(petal_pictures.pinned, chat.id)
    await asyncio.to_thread(petal_pictures.set_pin, chat.id, form.keep)
    if was != form.keep:  # 🖐️ A59 · a dated event on the chat
        await petal_pictures.add_events(chat.id, [petal_held_core.event('', 'pin' if form.keep else 'unpin', by='lily',
                                                                         at=time.time())])
        chat = await Chats.get_chat_by_id(chat.id) or chat
    return await petal_pictures.chat_state(chat, user)


@router.get('/hands/chat/{chat_id}')
async def chat_hands(chat_id: str, user=Depends(get_verified_user)):
    return await petal_pictures.chat_state(await _hers(chat_id, user), user)


@router.post('/hands/chat/{chat_id}')
async def hand(chat_id: str, form: HandForm, user=Depends(get_verified_user)):
    """🖐️ A59 · her tap on a picture or a message: forget it now, or bring it back (no confirm: the same tap undoes)"""
    chat = await _hers(chat_id, user)
    if form.did not in ('forget', 'bring_back') or (form.pic is not None and not form.pic.strip()):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='a tap is {msg, pic?, did: forget | bring_back}')
    got, why = await petal_pictures.hand(chat, user, form.msg, form.pic, form.did)
    if got is None:
        code = status.HTTP_404_NOT_FOUND if why and why.startswith('no such') else status.HTTP_409_CONFLICT
        raise HTTPException(status_code=code, detail=why or 'not kept')
    return got


@router.get('/pictures/status')
async def pictures_status(user=Depends(get_admin_user)):
    return petal_pictures.status()

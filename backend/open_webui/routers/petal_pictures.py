"""
petal_pictures 🖼️ — pictures in long chats, her heart's row (A58 · A58b · utils/petal_pictures.py holds the rest)

    GET  /api/v1/petal/pictures/chat/{chat_id}   → {keep, expire, after, pictures, noted, fading, waiting}
    POST /api/v1/petal/pictures/chat/{chat_id}   {keep: bool} → the same, after the pin
    GET  /api/v1/petal/pictures/status           → numbers only (admin): notes written · failed · pictures faded ·
                                                   pictures named at the send · the ids' mode (local · all · off) ·
                                                   her words' state (seen.md: yours or shipped, by section)

her own chats only (a chat of someone else reads as not found) · temporary chats keep nothing (contract 0)
"""

import asyncio

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel

from open_webui.models.chats import Chats
from open_webui.utils import petal_pictures
from open_webui.utils.auth import get_admin_user, get_verified_user
from open_webui.utils.chat_id import is_saved_chat_id

router = APIRouter()


class PinForm(BaseModel):
    keep: bool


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
    await asyncio.to_thread(petal_pictures.set_pin, chat.id, form.keep)
    return await petal_pictures.chat_state(chat, user)


@router.get('/pictures/status')
async def pictures_status(user=Depends(get_admin_user)):
    return petal_pictures.status()

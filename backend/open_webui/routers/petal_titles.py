"""
📜 petal titles (A53) · her doors · the work lives in utils/petal_titles.py

  GET    /titles/ask                          the ask she edits: her copy or the shipped words, and its state (§11.10)
  PUT    /titles/ask           {text}         her copy, written whole (600) · an emptied ask writes no titles
  DELETE /titles/ask                          her copy let go: moved aside to let-go/ (never deleted), shipped speaks
  GET    /titles/chat/{id}                    one chat: its titles (newest first), the lock, evolve, the next look
  POST   /titles/chat/{id}/restore {index}    an older title worn again (it locks the chat, as a rename does)
  POST   /titles/chat/{id}/evolve  {on}       "evolve again": a locked or older chat grows with her titles again
  POST   /titles/chat/{id}/now                Petal writes one title now (the answer arrives as `petal:title`)
  GET    /titles/status                       numbers only

admin only (her rig) · a chat door needs the chat to be hers · temporary chats have no titles to grow (contract 0)
"""

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel

from open_webui.models.chats import Chats
from open_webui.utils import petal_titles as titles
from open_webui.utils.auth import get_admin_user
from open_webui.utils.chat_id import is_saved_chat_id

router = APIRouter()


class AskForm(BaseModel):
    text: str


class RestoreForm(BaseModel):
    index: int


class EvolveForm(BaseModel):
    on: bool


def _ask_out(st: dict) -> dict:
    keys = ('by', 'text', 'shipped', 'words_empty', 'identical', 'stale', 'from_sha', 'shipped_sha', 'path', 'moved')
    return {**{k: st.get(k) for k in keys if k in st}, 'slots': list(titles.SLOTS), 'max_chars': titles.MAX_CHARS}


@router.get('/titles/ask')
async def get_ask(user=Depends(get_admin_user)):
    return _ask_out(titles.ask_state())


@router.put('/titles/ask')
async def put_ask(form: AskForm, user=Depends(get_admin_user)):
    try:
        return _ask_out(titles.save_ask(form.text))
    except ValueError as e:
        raise HTTPException(status_code=413, detail=f'📜 {e}')
    except OSError as e:
        raise HTTPException(status_code=500, detail=f'📜 her copy could not be written ({type(e).__name__})')


@router.delete('/titles/ask')
async def delete_ask(user=Depends(get_admin_user)):
    try:
        return _ask_out(titles.let_go())
    except OSError as e:
        raise HTTPException(status_code=500, detail=f'📜 her copy could not be moved aside ({type(e).__name__})')


async def _her_chat(chat_id: str, user):
    if not is_saved_chat_id(chat_id):
        raise HTTPException(status_code=404, detail='📜 a temporary chat keeps no titles')
    chat = await Chats.get_chat_by_id_and_user_id(chat_id, user.id)
    if chat is None:
        raise HTTPException(status_code=404, detail='📜 no such chat')
    return chat


@router.get('/titles/chat/{chat_id}')
async def get_chat_titles(chat_id: str, user=Depends(get_admin_user)):
    return await titles.state_of(await _her_chat(chat_id, user), user)


@router.post('/titles/chat/{chat_id}/restore')
async def restore_title(chat_id: str, form: RestoreForm, user=Depends(get_admin_user)):
    chat = await _her_chat(chat_id, user)
    try:
        await titles.restore(chat, user, form.index)
    except LookupError as e:
        raise HTTPException(status_code=404, detail=f'📜 {e}')
    return await titles.state_of(await _her_chat(chat_id, user), user)


@router.post('/titles/chat/{chat_id}/evolve')
async def evolve_title(chat_id: str, form: EvolveForm, user=Depends(get_admin_user)):
    chat = await _her_chat(chat_id, user)
    await titles.set_evolve(chat, form.on)
    return await titles.state_of(chat, user)


@router.post('/titles/chat/{chat_id}/now')
async def title_now(request: Request, chat_id: str, user=Depends(get_admin_user)):
    chat = await _her_chat(chat_id, user)
    from open_webui.utils import petal_cloud  # ☁️ A-CLOUD · Petal never reads a room's chat for a title

    if await petal_cloud.cloud_context(chat_id):
        raise HTTPException(status_code=409, detail='📜 a cloud room ☁️: its titles are its own')
    out = await titles.ask_now(request.app, user, chat)
    if out.get('state') == 'busy':
        raise HTTPException(status_code=409, detail='📜 she is writing its title already')
    return out


@router.get('/titles/status')
async def titles_status(user=Depends(get_admin_user)):
    return titles.status()

"""
☁️ petal cloud — her doors for cloud rooms (A-CLOUD): the rules live in utils/petal_cloud.py

    POST /api/v1/petal/cloud/pair  {chat_id, message_id, shown}  → {changed: [ids], shown}
         a summoned pair (her message + Petal's reply in a room) shown to the cloud, or hidden again: both halves at
         once · her own chat only
    GET  /api/v1/petal/cloud/status  (admin) → {models: {id: local | cloud}, connections: {id: scheme://host[:port]}}
         what each model is, from its connection: nothing else is ever read
"""

import logging

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel

from open_webui.models.chats import Chats
from open_webui.utils import petal_cloud
from open_webui.utils.auth import get_admin_user, get_verified_user

log = logging.getLogger(__name__)
router = APIRouter()


class PairForm(BaseModel):
    chat_id: str
    message_id: str
    shown: bool


@router.post('/cloud/pair')
async def show_pair(form: PairForm, user=Depends(get_verified_user)):
    chat = await Chats.get_chat_by_id_and_user_id(form.chat_id, user.id)
    if not chat:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='not her chat')
    changed = await Chats.petal_cloud_pair(form.chat_id, form.message_id, shown=form.shown)
    if changed is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='the pair could not be changed')
    return {'changed': changed, 'shown': form.shown}


@router.get('/cloud/status')
async def cloud_status(request: Request, user=Depends(get_admin_user)):
    from open_webui.utils.models import get_all_models

    if not request.app.state.MODELS:
        await get_all_models(request, user=user)
    sides = await petal_cloud.sides(dict(request.app.state.MODELS.items()))
    return {
        'models': {mid: side for mid, (side, _) in sides.items()},
        'connections': {mid: conn for mid, (_, conn) in sides.items()},
    }

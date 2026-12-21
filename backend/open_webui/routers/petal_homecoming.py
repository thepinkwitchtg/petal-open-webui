"""
💗 petal homecoming — the slider comes home by itself (slice A54 · utils/petal_homecoming.py)

  POST /api/v1/petal/homecoming/seen    {by: 'typing'} · the page's ping while she types (at most one a minute)
                                        → {away_s, home, moved, note} · `note` only when this ping brought the slider
                                        home: the page says it there and then, so the next reply doesn't say it again
  GET  /api/v1/petal/homecoming/status  her setting, when she was last seen and by what, the filter and the valves it
                                        watches and where they stand, the last homecoming (numbers and names only)

her own record only: a user sees and moves nothing but her own.
"""

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, ConfigDict

from open_webui.utils import petal_homecoming
from open_webui.utils.auth import get_verified_user

router = APIRouter()


class SeenForm(BaseModel):
    by: str = 'typing'
    model_config = ConfigDict(extra='ignore')


@router.post('/homecoming/seen')
async def seen(request: Request, form: SeenForm, user=Depends(get_verified_user)):
    got = await petal_homecoming.touch(request, user, 'typing')  # the page only ever types: nothing else rides here
    note = petal_homecoming.take_note(user.id) if got.get('home') else None
    return {
        'away_s': got.get('away_s'),
        'home': bool(got.get('home')),
        'moved': got.get('moved') or {},
        'note': note,
    }


@router.get('/homecoming/status')
async def homecoming_status(request: Request, user=Depends(get_verified_user)):
    return await petal_homecoming.status(request, user)

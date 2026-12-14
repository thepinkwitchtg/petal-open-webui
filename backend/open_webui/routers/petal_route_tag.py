"""
🧭 the route tag's door (A61c addendum · utils/petal_route_tag.py says what it is)

    GET /api/v1/petal/route/status   (admin) her map's shape · what each known model would wear · replies stamped since
        → {map: {file, ok, why?, names: {creative, everyday}}, models: [{id, served_as, adapter, route, why?}],
           since_boot: {creative, everyday, unsorted, both, no_map}}   · never a word of a message
"""

from fastapi import APIRouter, Depends, Request

from open_webui.utils import petal_route_tag
from open_webui.utils.auth import get_admin_user

router = APIRouter()


@router.get('/route/status')
async def route_status(request: Request, user=Depends(get_admin_user)):
    return petal_route_tag.status(request)

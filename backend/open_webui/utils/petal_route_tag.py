"""🧭 the route tag (A61c addendum): which weights answered a reply, stamped once as its meta.route

her request reaches the weights by name: the model it asks for is the param that routes it (a vLLM adapter answers to
its own name, the base to its own). her map says which names are which route:
    creative → the base's name · everyday → the adapter's name
the reply is stamped when it finishes, from the name it was actually served by (a workspace preset is read through to
its base, the weights that answered). nothing else decides it:
  · no map, a name the map doesn't hold, or a name both routes claim → no stamp: the reply stays unsorted
  · older replies are never touched: a tag is born with its reply, nothing is guessed backwards
  · the stamp lives in the reply's meta (meta.route), where the ledger and the mirror read it · meta never reaches the
    model (the replay strips it) · the rig's copy wins over a page's save (models/chats.py)

her map: Petal-App-Data/petal-open-webui/routes.json (hers, 600)
    {"creative": ["<a served name>", …], "everyday": ["<a served name>", …]}
  · each route takes a string or a list · names match whole, or with * and ? (case kept) · other keys are ignored
  · read again whenever it changes · GET /api/v1/petal/route/status shows what each of her models would wear
"""

from __future__ import annotations

import fnmatch
import json
import logging
import threading
from pathlib import Path

from open_webui.utils import petal_home

log = logging.getLogger(__name__)

ROUTES = ('creative', 'everyday')
FILE = 'routes.json'
MAX_NAMES = 64

_lock = threading.Lock()
_cache: dict = {'key': None, 'map': None, 'why': 'no map yet'}
_counts = {'creative': 0, 'everyday': 0, 'unsorted': 0, 'both': 0, 'no_map': 0}  # replies since boot, numbers only


def path() -> Path:
    return petal_home.home() / FILE


def _names(v) -> list[str]:
    vals = [v] if isinstance(v, str) else (v if isinstance(v, list) else [])
    return [s.strip() for s in vals if isinstance(s, str) and s.strip()][:MAX_NAMES]


def parse(doc) -> tuple[dict | None, str | None]:
    """her map's words → ({route: [names]}, None) · (None, why) when it names nothing"""
    if not isinstance(doc, dict):
        return None, 'the map is not an object'
    m = {r: _names(doc.get(r)) for r in ROUTES}
    return (m, None) if any(m.values()) else (None, 'the map names no model')


def read_map() -> tuple[dict | None, str | None]:
    """her map, read again only when the file changed → (map, None) · (None, why): absent, unreadable or empty"""
    p = path()
    try:
        st = p.stat()
    except FileNotFoundError:
        return None, 'no map yet'
    except OSError as e:
        return None, f'the map is unreadable ({type(e).__name__})'
    key = (st.st_ino, st.st_mtime_ns, st.st_size)
    with _lock:
        if _cache['key'] == key:
            return _cache['map'], _cache['why']
    try:
        got = parse(json.loads(p.read_text(encoding='utf-8')))
    except (OSError, ValueError) as e:
        got = (None, f'the map is unreadable ({type(e).__name__})')
    with _lock:
        _cache.update(key=key, map=got[0], why=got[1])
    return got


def served(models: dict | None, model_id) -> list[str]:
    """the names a request was served by: its model read through a preset to its base (the weights that answered), plus
    that model's own upstream id when its connection names it differently · [] when nothing is known"""
    if not isinstance(model_id, str) or not model_id:
        return []
    models = models if isinstance(models, dict) else {}
    m = models.get(model_id) if isinstance(models.get(model_id), dict) else {}
    info = m.get('info') if isinstance(m.get('info'), dict) else {}
    base = info.get('base_model_id')
    if isinstance(base, str) and base:
        model_id = base
        m = models.get(base) if isinstance(models.get(base), dict) else {}
    up = m.get('openai') if isinstance(m.get('openai'), dict) else {}
    raw = up.get('id')
    return [model_id] + ([raw] if isinstance(raw, str) and raw and raw != model_id else [])


def route_of(names: list[str], routes: dict | None) -> tuple[str | None, str]:
    """→ (route, why) · route None when there's no map, no served name, no match, or both routes claim the name"""
    if not routes:
        return None, 'no map'
    if not names:
        return None, 'no served name'
    hits = [r for r in ROUTES if any(fnmatch.fnmatchcase(n, pat) for pat in routes.get(r) or [] for n in names)]
    if len(hits) == 1:
        return hits[0], 'mapped'
    return None, ('both routes name it' if hits else 'not in the map')


def _count(key: str) -> None:
    with _lock:
        _counts[key] = _counts.get(key, 0) + 1


def stamp(request, model_id) -> dict:
    """what a finished reply's meta gains: {'route': 'creative' | 'everyday'} when her map names what served it, else {}
    · never raises (a tag never costs her a reply)"""
    try:
        routes, _ = read_map()
        if not routes:
            _count('no_map')
            return {}
        models = getattr(getattr(getattr(request, 'app', None), 'state', None), 'MODELS', None)
        route, why = route_of(served(models, model_id), routes)
        _count(route or ('both' if why == 'both routes name it' else 'unsorted'))
        return {'route': route} if route else {}
    except Exception as e:  # noqa: BLE001
        log.debug(f'🧭 route tag: skipped ({type(e).__name__})')
        return {}


def status(request) -> dict:
    """for her eyes (admin): the map's shape, what each known model would wear, the replies stamped since boot"""
    routes, why = read_map()
    models = getattr(request.app.state, 'MODELS', None) or {}
    rows = []
    for mid in sorted(k for k in models if isinstance(k, str)):
        m = models.get(mid) if isinstance(models.get(mid), dict) else {}
        names = served(models, mid)
        route, how = route_of(names, routes)
        up = m.get('openai') if isinstance(m.get('openai'), dict) else {}
        rows.append({'id': mid, 'served_as': names[0] if names else None, 'adapter': bool(up.get('parent')),
                     'route': route, **({} if route else {'why': how})})
    with _lock:
        counts = dict(_counts)
    return {'map': {'file': path().exists(), 'ok': routes is not None, **({'why': why} if why else {}),
                    'names': {r: len((routes or {}).get(r) or []) for r in ROUTES}},
            'models': rows, 'since_boot': counts}

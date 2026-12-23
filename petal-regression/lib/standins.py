"""🧪 petal-regression · stand-ins installed on the replica through its own doors (never on her rig)

  a filter that always runs (attached to the card): its inlet writes what it saw into the system prompt and both
  its inlet and its outlet log a line (in the replica's own app data), so a suite can tell inlets ran and outlets
  didn't · a toggle filter (on only when a chat turns it on: the card names it in defaultFilterIds) · a card over the
  stand-in model, with its own system prompt
"""

from __future__ import annotations

import json
from pathlib import Path

FILTER_ID = 'standin_garden'
TOGGLE_ID = 'standin_toggle'
CARD_ID = 'standin-card'
CARD_SYSTEM = 'You are the stand-in card. The garden keeps its own hours.'

_FILTER = '''"""
title: Stand-in Garden Filter
description: petal-regression's stand-in for her filters (a replica only)
"""

import json
import os
import time
from pathlib import Path


class Filter:
    def __init__(self):
        self.toggle = {toggle}

    def _log(self, what, meta):
        root = Path(os.environ.get("PETAL_APP_DATA", "/nonexistent")) / "standin-filter"
        root.mkdir(parents=True, exist_ok=True)
        meta = meta or {{}}
        ask = meta.get("petal_ask")
        with open(root / f"{name}-{{what}}.jsonl", "a") as f:
            f.write(json.dumps({{"at": time.time(), "ask": ask if isinstance(ask, dict) else None,
                                "chat_id": meta.get("chat_id"), "message_id": meta.get("message_id")}}) + "\\n")

    def inlet(self, body: dict, __metadata__: dict = None) -> dict:
        self._log("inlets", __metadata__)
        ask = (__metadata__ or {{}}).get("petal_ask")
        saw = f"asked by {{ask.get('from')}} ({{ask.get('kind')}})" if isinstance(ask, dict) else "her own turn"
        line = f"[{name} saw: {{saw}}]"
        msgs = body.get("messages") or []
        if msgs and msgs[0].get("role") == "system" and isinstance(msgs[0].get("content"), str):
            msgs[0]["content"] = msgs[0]["content"] + "\\n" + line
        else:
            msgs.insert(0, {{"role": "system", "content": line}})
        body["messages"] = msgs
        return body

    def outlet(self, body: dict, __metadata__: dict = None) -> dict:
        self._log("outlets", __metadata__)
        return body
'''


NOW_ID = 'standin_now'  # A58 · fills a live slot the way her states filter does: {{readout}}, new every turn
PICTURES_CARD = 'standin-pictures'  # her card as it is: the live slot inside the system prompt
NOW_SLOT_LINE = '## the garden now'

_NOW_FILTER = '''"""
title: Stand-in Now Filter
description: petal-regression's stand-in for her live slots (a replica only)
"""

import time


class Filter:
    def inlet(self, body: dict, __metadata__: dict = None) -> dict:
        meta = __metadata__ if isinstance(__metadata__, dict) else {}
        variables = meta.get("variables")
        if isinstance(variables, dict):  # in place, as her filters do: OWUI keeps this dict
            text = f"the garden clock reads {time.time():.6f}"
            variables["{{readout}}"] = text
            meta.setdefault("petal_eyes_parts", []).append({"source": "🌙 stand-in readout", "text": text})
        return body
'''


def install_pictures(A) -> dict:
    """A58 · the now-filter and her card over the stand-in model: her live slot inside the system prompt, as her own
    start changes every turn (idempotent)"""
    have = A.get(f'/api/v1/functions/id/{NOW_ID}')
    if have.status != 200:
        r = A.post('/api/v1/functions/create', {'id': NOW_ID, 'name': 'Stand-in Now Filter', 'content': _NOW_FILTER,
                                                'meta': {'description': 'petal-regression stand-in'}})
        assert r.status == 200, r
        have = A.get(f'/api/v1/functions/id/{NOW_ID}')
    if not (have.json or {}).get('is_active'):
        r = A.post(f'/api/v1/functions/id/{NOW_ID}/toggle')
        assert r.status == 200 and r.json.get('is_active'), r
    for cid, system in ((PICTURES_CARD, f'{CARD_SYSTEM}\n{NOW_SLOT_LINE}\n{{{{readout}}}}'),):
        card = A.get(f'/api/v1/models/model?id={cid}')
        if card.status != 200 or not card.json:
            r = A.post('/api/v1/models/create', {
                'id': cid, 'base_model_id': 'stub', 'name': cid.replace('-', ' ').title(),
                'meta': {'description': 'petal-regression stand-in', 'filterIds': [NOW_ID, FILTER_ID],
                         'capabilities': {'vision': True, 'usage': True}},
                'params': {'system': system, 'temperature': 0.7}})
            assert r.status == 200, r
    return {'now': NOW_ID, 'cards': [PICTURES_CARD]}


def filter_source(name: str, toggle: bool) -> str:
    return _FILTER.format(toggle='True' if toggle else 'False', name=name)


def install(A) -> dict:
    """idempotent: the two filters (active) and the card · → their ids"""
    for fid, name, toggle in ((FILTER_ID, 'Stand-in Garden Filter', False), (TOGGLE_ID, 'Stand-in Toggle Filter', True)):
        have = A.get(f'/api/v1/functions/id/{fid}')
        if have.status != 200:
            r = A.post('/api/v1/functions/create', {'id': fid, 'name': name, 'content': filter_source(fid, toggle),
                                                    'meta': {'description': 'petal-regression stand-in'}})
            assert r.status == 200, r
            have = A.get(f'/api/v1/functions/id/{fid}')
        if not (have.json or {}).get('is_active'):
            r = A.post(f'/api/v1/functions/id/{fid}/toggle')
            assert r.status == 200 and r.json.get('is_active'), r
    card = A.get(f'/api/v1/models/model?id={CARD_ID}')
    if card.status != 200 or not card.json:
        r = A.post('/api/v1/models/create', {
            'id': CARD_ID, 'base_model_id': 'stub', 'name': 'Stand-in Card',
            'meta': {'description': 'petal-regression stand-in', 'filterIds': [FILTER_ID, TOGGLE_ID],
                     'defaultFilterIds': [TOGGLE_ID]},
            'params': {'system': CARD_SYSTEM, 'temperature': 0.7}})
        assert r.status == 200, r
    return {'filter': FILTER_ID, 'toggle': TOGGLE_ID, 'card': CARD_ID}


# ── 🍒 A60 · a stand-in shelf (one ♡'d string) and a stand-in pull filter ─────────────────────────────────────────
SHELF_STRING = 'rose-thread'  # a stand-in name: the fork names none of hers
SHELF_BODY = 'standin-body'
SHELF_END = 0.3  # where the stand-in card ends (as her daemon interface's does)
PULL_ID = 'standin_pull'
PULLED_CARD = 'standin-pulled'  # a card over the stand-in model wearing the pull filter (no other suite's turns do)

_PULL_FILTER = '''"""
title: Stand-in Pull Filter
description: petal-regression's stand-in for her 💗 slider (a replica only)
"""

import json
import os
from pathlib import Path


class Filter:
    def inlet(self, body: dict, __metadata__: dict = None) -> dict:
        p = Path(os.environ.get("PETAL_APP_DATA", "/nonexistent")) / "standin-pull" / "pull.json"
        try:
            want = json.loads(p.read_text())
        except (OSError, ValueError):
            return body
        if isinstance(want, dict) and want.get("strength") is not None:
            xargs = dict(body.get("vllm_xargs") or {})
            xargs["petal_steer"] = {"strings": {want.get("string", "rose-thread"): want["strength"]}, "strength": 1}
            body["vllm_xargs"] = xargs
        return body
'''


def install_shelf(app: Path) -> dict:
    """a stand-in shelf in the replica's own Petal-App-Data, found through its own home.json (so a suite on her rig never
    falls through to her shelf): one ♡'d string, its card ending at 0.3"""
    home = Path(app) / 'petal-emotions'
    shelf, notes = home / 'shelf', home / 'notes'
    (shelf / SHELF_BODY).mkdir(parents=True, exist_ok=True)
    notes.mkdir(parents=True, exist_ok=True)
    (home / 'home.json').write_text(json.dumps({'v': 1, 'home': str(home), 'shelf': str(shelf), 'notes': str(notes)}))
    (shelf / 'index.json').write_text(json.dumps({'current': SHELF_BODY}))
    (shelf / SHELF_BODY / 'manifest.json').write_text(json.dumps({
        'vectors': [{'id': SHELF_STRING, 'name': 'rose thread', 'range': [0, SHELF_END]}], 'blends': []}))
    return {'string': SHELF_STRING, 'end': SHELF_END}


def install_pull(A) -> str:
    """the stand-in pull filter (active) and a card that wears it (`standin-pulled`): it sets the pull her slider
    would, from `standin-pull/pull.json` in the replica's app data ({"strength": s} · absent: nothing pulls) ·
    idempotent → the card's id"""
    have = A.get(f'/api/v1/functions/id/{PULL_ID}')
    if have.status != 200:
        r = A.post('/api/v1/functions/create', {'id': PULL_ID, 'name': 'Stand-in Pull Filter', 'content': _PULL_FILTER,
                                                'meta': {'description': 'petal-regression stand-in'}})
        assert r.status == 200, r
        have = A.get(f'/api/v1/functions/id/{PULL_ID}')
    if not (have.json or {}).get('is_active'):
        r = A.post(f'/api/v1/functions/id/{PULL_ID}/toggle')
        assert r.status == 200 and r.json.get('is_active'), r
    card = A.get(f'/api/v1/models/model?id={PULLED_CARD}')
    if card.status != 200 or not card.json:
        r = A.post('/api/v1/models/create', {
            'id': PULLED_CARD, 'base_model_id': 'stub', 'name': 'Stand-in Pulled',
            'meta': {'description': 'petal-regression stand-in', 'filterIds': [PULL_ID]},
            'params': {'system': CARD_SYSTEM, 'temperature': 0.7}})
        assert r.status == 200, r
    return PULLED_CARD


def pull(A, strength=None) -> None:
    """what the stand-in slider pulls now (None: nothing)"""
    p = Path(A.state['app']) / 'standin-pull' / 'pull.json'
    p.parent.mkdir(parents=True, exist_ok=True)
    if strength is None:
        p.unlink(missing_ok=True)
    else:
        p.write_text(json.dumps({'string': SHELF_STRING, 'strength': strength}))


HEART_ID = 'standin_heart'  # 🤍 A-ECHO · a pinned 💗 toggle filter that pulls the way her heartstrings do
HEARTED_CARD = 'standin-hearted'
_HEART_FILTER = '''"""
title: Stand-in Heart
description: petal-regression's stand-in for a 💗 pinned to the heart (a replica only)
"""

import json
import os
from pathlib import Path


class Filter:
    def __init__(self):
        self.toggle = True
        self.icon = "data:image/svg+xml;base64,PHN2Zy8+#petal-pinned:%F0%9F%92%97"

    def inlet(self, body: dict, __metadata__: dict = None) -> dict:
        p = Path(os.environ.get("PETAL_APP_DATA", "/nonexistent")) / "standin-pull" / "pull.json"
        try:
            want = json.loads(p.read_text())
        except (OSError, ValueError):
            return body
        if isinstance(want, dict) and want.get("strength") is not None:
            xargs = dict(body.get("vllm_xargs") or {})
            xargs["petal_steer"] = {"strings": {want.get("string", "rose-thread"): want["strength"]}, "strength": 1}
            body["vllm_xargs"] = xargs
        return body
'''


def install_heart(A, persona: str | None = None) -> str:
    """🤍 A-ECHO · the stand-in 💗 (a toggle filter whose icon carries `#petal-pinned:💗`, on by default in every chat of
    its card, pulling from `standin-pull/pull.json` as her slider would) and a card that wears it (`standin-hearted`),
    its meta naming `persona` when given · idempotent → the card's id"""
    have = A.get(f'/api/v1/functions/id/{HEART_ID}')
    if have.status != 200:
        r = A.post('/api/v1/functions/create', {'id': HEART_ID, 'name': 'Stand-in Heart', 'content': _HEART_FILTER,
                                                'meta': {'description': 'petal-regression stand-in'}})
        assert r.status == 200, r
        have = A.get(f'/api/v1/functions/id/{HEART_ID}')
    if not (have.json or {}).get('is_active'):
        r = A.post(f'/api/v1/functions/id/{HEART_ID}/toggle')
        assert r.status == 200 and r.json.get('is_active'), r
    meta = {'description': 'petal-regression stand-in', 'filterIds': [HEART_ID], 'defaultFilterIds': [HEART_ID],
            **({'persona': persona} if persona else {})}
    card = A.get(f'/api/v1/models/model?id={HEARTED_CARD}')
    form = {'id': HEARTED_CARD, 'base_model_id': 'stub', 'name': 'Stand-in Hearted', 'meta': meta,
            'params': {'system': CARD_SYSTEM, 'temperature': 0.7}}
    if card.status != 200 or not card.json:
        r = A.post('/api/v1/models/create', form)
    else:
        r = A.post('/api/v1/models/model/update', form)
    assert r.status == 200, r
    A.get('/api/models')  # the model list read again: the card and its filters are what the page sees
    return HEARTED_CARD


def lines(A, fid: str, what: str) -> list[dict]:
    p = Path(A.state['app']) / 'standin-filter' / f'{fid}-{what}.jsonl'
    if not p.exists():
        return []
    return [json.loads(x) for x in p.read_text().splitlines() if x.strip()]

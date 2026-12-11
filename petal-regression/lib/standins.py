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


def lines(A, fid: str, what: str) -> list[dict]:
    p = Path(A.state['app']) / 'standin-filter' / f'{fid}-{what}.jsonl'
    if not p.exists():
        return []
    return [json.loads(x) for x in p.read_text().splitlines() if x.strip()]

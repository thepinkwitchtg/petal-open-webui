"""
petal_persona 🪪 — whose voice a reply is (slice A-ECHO).

a model card may name a persona in its meta (`persona: <name>`, the model editor's persona field): every reply that
card answers carries `petal_persona: "<name>"` at the top level of the message (never in meta, never sent to the
model), so each reader can keep a persona's replies together or apart, by its own choice (petal-chats exposes the
stamp; readers decide). a card without one stamps nothing: no stamp, no persona.

- **where it is stamped:** the reply's placeholder, the moment the turn is written (a new chat's first turn, every
  later turn, a regeneration), and the replies the rig writes on its own (her stream's words, a replay she brought in)
- **a page's save never drops it** (models/chats.py PETAL_STAMPS: the rig's copy wins), and a ✂️ copy keeps it (the
  same card's words)
- the fork names no persona: the name is the card's, as she wrote it (one line, spaces folded, at most 64 characters)
"""

from typing import Any

KEY = 'petal_persona'
MAX = 64


def persona_of(model: Any) -> str | None:
    """the persona a model card names (`info.meta.persona`, or a bare card's `meta.persona`) · None: it names none"""
    if not isinstance(model, dict):
        return None
    info = model.get('info') if isinstance(model.get('info'), dict) else model
    meta = info.get('meta') if isinstance(info, dict) else None
    raw = meta.get('persona') if isinstance(meta, dict) else None
    if not isinstance(raw, str):
        return None
    name = ' '.join(raw.split())
    return name[:MAX] if name else None


def stamp(model: Any) -> dict:
    """{petal_persona: <name>} for a reply this card answers · {} when it names none"""
    name = persona_of(model)
    return {KEY: name} if name else {}


def stamp_of(entry: Any) -> dict:
    """the stamp an assistant entry already carries (main.py puts it on each `message_ids` entry) · {} without one"""
    name = entry.get(KEY) if isinstance(entry, dict) else None
    return {KEY: name} if isinstance(name, str) and name else {}

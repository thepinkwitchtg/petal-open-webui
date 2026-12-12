"""
🌸🏷️ petal kind — who is asking, as the wellspring reads it (A51 · W-INFLIGHT's X-Petal-Kind)
──────────────────────────────────────────────────────────────────────────────────────────────
OWUI's own turns reach petal-wellspring as `Python/<v> aiohttp/<v>`, so every one of them read as Lily's turn: her
hush and her stream too, and Anamnesis II paused for each of them (ANA-GUEST: "busy = her turn"). the wellspring
knows a header for that (W-INFLIGHT: chat · whisper · stream · task · worker · test); the fork names three:

  hush      a whisper she'll find in her empty chat field (tasks.py's hush block: task "petal_hush")  →  whisper
  Stream    Petal speaking first in a chat opened to it (routers/petal_lounge.py: metadata petal_stream)  →  stream
  titles    Petal naming one of her chats (utils/petal_titles.py: task "petal_titles", A53)  →  task
  notes     Petal keeping a note of a picture she saw (utils/petal_pictures.py: task "petal_seen", A58)  →  task
  a read    Petal reading how the fusion goes, when a moon is asked (utils/petal_fusion.py: "petal_fusion_read")  →  task
  an ask    a Petal app at the ask door (utils/petal_ask.py, A56): the kind it names (whisper · task · stream)

every other turn goes as it always did (no header: the wellspring reads it as hers, the safe side). the header is
stamped on every call that reaches the model through routers/openai.py's one door, so nothing else needs to know.
"""

HEADER = 'X-Petal-Kind'
ASK_KINDS = ('whisper', 'task', 'stream')  # the kinds a caller of the ask door may name (A56)


def kind_of(metadata) -> str | None:
    """an ask's own kind (A56) · whisper (hush) · stream (her Stream) · task (her titles) · None: a turn of hers"""
    if not isinstance(metadata, dict):
        return None
    ask = metadata.get('petal_ask')  # 🚪 A56 · a Petal app at the ask door names its own kind
    if isinstance(ask, dict) and ask.get('kind') in ASK_KINDS:
        return ask['kind']
    if metadata.get('task') == 'petal_hush':
        return 'whisper'
    if metadata.get('task') in ('petal_titles', 'petal_seen', 'petal_fusion_read'):  # 📜 A53 · 🖼️ 🌕 A58
        return 'task'
    if isinstance(metadata.get('petal_stream'), dict):
        return 'stream'
    return None


def stamp(headers, metadata):
    """the request's headers, named when it's hush, her Stream or her titles (never anything else changes)"""
    k = kind_of(metadata)
    if k and isinstance(headers, dict):
        headers[HEADER] = k
    return headers

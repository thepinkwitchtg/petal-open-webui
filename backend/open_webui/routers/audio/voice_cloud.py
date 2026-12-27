"""
☁️ voice cloud (B-CLOUD, dec 26) — a room's voice keeps nothing
────────────────────────────────────────────────────────────────
a chat in a cloud room, or one that ever held a cloud turn, still speaks in her voice; nothing of what is said there
stays behind on the rig. the page says so on the two doors that make her speak (POST /audio/petal-stream and
/audio/speech):

    X-Petal-Cloud: touched

defence in depth: the header missing, but a chat id given (the stream's meta.chat_id and its followed replies', a clip's
petal.chat_id) that petal_cloud.chat_state knows as a room's or a touched one: treated as touched, and counted. a state
that can't be read is touched too (the safe side). a header with any value at all is a yes.

what a touched take leaves:
  her welfare guard   judges it as ever (welfare is care) · no voice pair, no welfare-audit take, no killed audio held ·
                      its welfare.jsonl row is counts and reasons: no chat, message, sentence place, seed or measures
  her voice's gate    asked without the chat's, message's or model's name, with X-Petal-Cloud: touched beside it, so the
                      gate can keep its own pairs, tails and records away too (petal-voice's to honour)
  her voices' usage   no line in voice-usage.jsonl (as for a temporary chat)
  the speech cache    never written: the clip is made in a throwaway folder, read, and gone before it's answered
  a 🚩 she taps       her choice, so it's honoured (contract 0): planted on this side, never at the gate (whose flag door
                      opens a voice pair), with no chat or message link and `cloud_touched: true` · a broken stop never
                      flags itself there

GET /api/v1/audio/petal-stream/status (admin) shows counts since boot, nothing else.
"""

from __future__ import annotations

import logging

log = logging.getLogger(__name__)

HEADER = "X-Petal-Cloud"
VALUE = "touched"
DOORS = ("stream", "speech")
# header: the page said it · missed: it didn't, the chat did · unreadable: the chat's state couldn't be read
HOWS = ("header", "missed", "unreadable")

_counts: dict[str, dict[str, int]] = {d: dict.fromkeys(HOWS, 0) for d in DOORS}


def status() -> dict:
    """counts since boot, per door (never an id, never a word)"""
    return {d: dict(_counts[d]) for d in DOORS}


def _count(door: str, how: str) -> None:
    _counts[door][how] += 1
    if how != "header":
        log.info("☁️ her voice: a %s ask came without its cloud header (%s) · treated as touched · %d so far",
                 door, how, _counts[door][how])


async def touched(request, door: str, chat_ids=()) -> bool:
    """does this ask speak for a cloud room's chat (or a touched one)? · counted once per ask"""
    if (request.headers.get(HEADER) or "").strip():
        _count(door, "header")
        return True
    from open_webui.utils import petal_cloud

    for cid in dict.fromkeys(c for c in chat_ids if isinstance(c, str) and c):
        try:
            state = await petal_cloud.chat_state(cid)
            hit = state["touched"] or state["in_room"]
        except Exception as e:  # noqa: BLE001 — never costs her the voice; what can't be read keeps nothing
            log.warning("☁️ her voice: a chat's cloud state couldn't be read (%s)", e.__class__.__name__)
            _count(door, "unreadable")
            return True
        if hit:
            _count(door, "missed")
            return True
    return False

"""
petal_steady 🧭 — a steady start (A58): what changes from turn to turn rides after the history

vLLM keeps what a request shares with the requests before it, from its first token up to the first change (its prefix
cache, block by block), and computes only the rest. a picture inside that shared start is read by the vision tower
once and reused; after the first change everything is computed again, pictures included. so the start of her prompt
stays steady and what changes per turn rides after the history, where a change moves nothing before it:

- **her card's now-section.** a line holding only `{{petal_now}}` in her card's system prompt: what she wrote after
  it (her live slots, the readout, the hour…) leaves the system message and rides at the end of her latest message,
  filled exactly as before. without the marker nothing of her card moves. the marker never reaches a model: with the
  steady start off (or in a ground built from her card: titles, thanks) its line is let go and the section stays
  where she wrote it
- **the state trail** (petal_state's block in her system context: retention, orbits, charges, told in hours and days)
  joins her now-section when her card has one, and stays where it was when it hasn't
- **her latest message keeps her pictures beside her words:** what a filter or the rig set after her words (the
  memory block, the 🪶 after-note) and the now-section go after her pictures. next turn, once those notes have left
  that message, everything up to and including its pictures is still byte for byte what vLLM already read
- her setting: `petalPictures.steady` (Settings → 🌸 Petal → 🖼️, on by default) · her eyes show what moved
  (`🧭 now`, the section where it landed) · nothing is saved anywhere: only what she receives is shaped
"""

from __future__ import annotations

import copy
import logging
import math
import re
from typing import Any, Optional

log = logging.getLogger(__name__)

SETTING = 'petalPictures'  # her user setting (Settings → 🌸 Petal → 🖼️ pictures & long chats)
DEFAULTS = {'steady': True, 'expire': False, 'after': 3}
AFTER_RANGE = (1, 50)  # her replies a picture stays for
NOW_KEY = 'petal_now'  # metadata: her card's now-section, cut at the system prompt, placed at the send
MARK = re.compile(r'^[ \t]*\{\{\s*petal_now\s*\}\}[ \t]*$\n?', re.M)
PART = '🧭 now'  # her eyes: the section where it landed


# ── her setting ─────────────────────────────────────────────────────────────────────────────────────────────────────
def prefs_of(user: Any) -> dict:
    """her `petalPictures` setting over the defaults · anything unreadable keeps its default"""
    try:
        ui = (user.settings.ui if getattr(user, 'settings', None) else None) or {}
    except Exception:
        ui = {}
    raw = ui.get(SETTING) if isinstance(ui, dict) else None
    out = dict(DEFAULTS)
    if isinstance(raw, dict):
        for key in ('steady', 'expire'):
            if isinstance(raw.get(key), bool):
                out[key] = raw[key]
        n = raw.get('after')
        if isinstance(n, (int, float)) and not isinstance(n, bool) and math.isfinite(n):
            out['after'] = int(min(max(round(n), AFTER_RANGE[0]), AFTER_RANGE[1]))
    return out


# ── the marker ──────────────────────────────────────────────────────────────────────────────────────────────────────
def unmark(text: Optional[str]) -> Optional[str]:
    """her card with the marker's line let go (the section stays where she wrote it)"""
    if not isinstance(text, str) or '{{' not in text:
        return text
    return MARK.sub('', text)


def split(text: str) -> tuple[str, Optional[str]]:
    """(the card before the marker, her now-section) · (text, None) when there's no marker · a second marker is let go"""
    if not isinstance(text, str):
        return text, None
    m = MARK.search(text)
    if not m:
        return text, None
    head = text[: m.start()].rstrip()
    now = MARK.sub('', text[m.end():]).strip('\n')
    return head, now


def split_card(template: Optional[str], metadata: Optional[dict], user: Any = None) -> tuple[Optional[str], Optional[str]]:
    """routers/openai.py, before her card is filled: (the card up to the marker, her now-section) when this is a turn
    of hers (or an ask) and the steady start is on · (her card as it is, None) otherwise: then the marker's line is let
    go where the card is filled (payload.py) and the section stays where she wrote it · never raises"""
    try:
        if not isinstance(template, str) or '{{' not in template:
            return template, None
        if not isinstance(metadata, dict) or metadata.get('task') or not prefs_of(user)['steady']:
            return template, None
        head, now = split(template)
        return (head, now) if now is not None else (template, None)
    except Exception as e:  # her card always reaches her
        log.warning('🧭 petal steady: the card kept as it was (%s)', type(e).__name__)
        return template, None


async def keep_now(now_template: Optional[str], metadata: Optional[dict], user: Any = None) -> None:
    """her now-section filled exactly as her card is (her filters' slots, OWUI's variables, the hour), kept aside for
    the send (metadata[NOW_KEY]) · a section that fails to fill rides unfilled rather than being lost"""
    if not isinstance(now_template, str) or not isinstance(metadata, dict):
        return
    try:
        from open_webui.utils.payload import resolve_system_prompt

        filled = await resolve_system_prompt(now_template, metadata, user)
    except Exception as e:
        log.warning('🧭 petal steady: the now-section rides as written (%s)', type(e).__name__)
        filled = now_template
    metadata[NOW_KEY] = filled if isinstance(filled, str) else ''


# ── the send ────────────────────────────────────────────────────────────────────────────────────────────────────────
def _text_of(content) -> Optional[str]:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = [p.get('text', '') for p in content if isinstance(p, dict) and p.get('type') == 'text']
        return '\n'.join(parts) if parts else None
    return None


def _is_picture(part: Any) -> bool:
    return isinstance(part, dict) and part.get('type') in ('image_url', 'input_image', 'image')


def _last_user_index(messages: list) -> Optional[int]:
    for i in range(len(messages) - 1, -1, -1):
        m = messages[i]
        if isinstance(m, dict) and m.get('role') == 'user':
            return i
    return None


def _cut_trail(messages: list, trail: Optional[str]) -> bool:
    """the state trail out of the system message (it sits at its end: petal_state appends it) · False: not found"""
    if not trail or not messages or not isinstance(messages[0], dict) or messages[0].get('role') != 'system':
        return False
    content = messages[0].get('content')
    if not isinstance(content, str) or trail not in content:
        return False
    at = content.rfind(trail)
    rest = (content[:at].rstrip('\n') + content[at + len(trail):]).rstrip()
    if rest.strip():
        messages[0] = {**messages[0], 'content': rest}
    else:
        messages.pop(0)  # nothing else lived there: no empty system message
    return True


def _after_pictures(target: dict, words: Optional[str]) -> tuple[bool, list]:
    """her latest message as [her words] [her pictures] [what was set after her words] · (moved, the new content) ·
    nothing moves when it holds no picture, or her words can't be found as she sent them"""
    from open_webui.utils.petal_memory import _cut

    content = target.get('content')
    if not isinstance(content, list) or not any(_is_picture(p) for p in content):
        return False, content if isinstance(content, list) else []
    texts = [i for i, p in enumerate(content) if isinstance(p, dict) and p.get('type') == 'text']
    first_picture = next(i for i, p in enumerate(content) if _is_picture(p))
    if not words or not texts or texts[0] > first_picture:
        return False, content
    i = texts[0]
    text = content[i].get('text') if isinstance(content[i].get('text'), str) else ''
    end = _cut(text, words)
    if end is None:  # nothing after her words, or her words woven into something new: as it was
        return False, content
    head, tail = text[:end], text[end:].strip('\n')
    out = copy.copy(content)
    out[i] = {**content[i], 'text': head}
    out.append({'type': 'text', 'text': tail})
    return True, out


def at_send(payload: dict, metadata: Optional[dict], user: Any = None) -> dict:
    """routers/openai.py, right before the request leaves (before a pick serves its frame twice): her now-section and
    the state trail after the history, her latest message's notes after her pictures · in place, never raises"""
    if not isinstance(payload, dict) or not isinstance(metadata, dict) or metadata.get('task'):
        return payload
    now = metadata.pop(NOW_KEY, None)
    try:
        messages = payload.get('messages')
        if not isinstance(messages, list) or not messages:
            return payload
        if not prefs_of(user)['steady']:
            return payload
        messages = list(messages)
        moved = {'now': 0, 'trail': 0, 'notes': 0}
        if isinstance(now, str):
            trail = ((metadata.get('petal_state') or {}).get('system')) if isinstance(metadata.get('petal_state'), dict) else None
            if isinstance(trail, str) and trail.strip() and _cut_trail(messages, trail):
                now = f'{now}\n{trail}' if now.strip() else trail
                moved['trail'] = len(trail)
        at = _last_user_index(messages)
        if at is None:
            payload['messages'] = messages
            return payload
        target = dict(messages[at])
        from open_webui.utils.petal_memory import words_of

        shifted, content = _after_pictures(target, words_of(metadata))
        if shifted:
            target['content'] = content
            moved['notes'] = len(content[-1].get('text') or '')
        if isinstance(now, str) and now.strip():
            content = target.get('content')
            if isinstance(content, list) and any(_is_picture(p) for p in content):
                parts = list(content)  # after her pictures, always: before them it would change what they follow
                if shifted:  # the 🪶 note stays the last words of her turn: the now-section sits before what was set after her words
                    parts.insert(len(parts) - 1, {'type': 'text', 'text': now})
                else:
                    parts.append({'type': 'text', 'text': now})
                target['content'] = parts
            elif isinstance(content, list):
                parts = list(content)
                i = next((k for k, p in enumerate(parts) if isinstance(p, dict) and p.get('type') == 'text'
                          and isinstance(p.get('text'), str)), None)
                if i is None:
                    parts.append({'type': 'text', 'text': now})
                else:
                    parts[i] = {**parts[i], 'text': _place_in_text(parts[i]['text'], now, metadata)}
                target['content'] = parts
            elif isinstance(content, str):
                target['content'] = _place_in_text(content, now, metadata)
            moved['now'] = len(now)
            from open_webui.utils import petal_eyes

            petal_eyes.part(metadata, PART, now)
        messages[at] = target
        payload['messages'] = messages
        if any(moved.values()):
            metadata['petal_steady'] = {k: v for k, v in moved.items() if v}
            log.info('🧭 petal steady: after the history · now %d · trail %d · notes after pictures %d chars',
                     moved['now'], moved['trail'], moved['notes'])
    except Exception as e:  # what she receives is never lost to a shape: as it was
        log.warning('🧭 petal steady: sent as it was (%s)', type(e).__name__)
    return payload


def _place_in_text(text: str, now: str, metadata: dict) -> str:
    """her now-section in a plain-text message: after her words and before what a filter set after them (the 🪶
    note stays last) · at the end when her words can't be found as she sent them"""
    from open_webui.utils.petal_memory import _cut, words_of

    words = words_of(metadata)
    end = _cut(text, words) if words else None
    if end is None:
        return f'{text}\n\n{now}' if text.strip() else now
    return f'{text[:end]}\n\n{now}\n{text[end:].lstrip(chr(10))}'

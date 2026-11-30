"""
petal_memory 🪶 — OWUI's memory block and the 🪶 after-note (A52 · §11.10's known seam).

with her Memory on, OWUI recalls memories for each turn. with legacy tool calling it appends a
`<memory_context>…</memory_context>` block to her latest message, after every inlet has run; the forge's 🪶 after-note
(Petal States) is already at the end of that message by then, so the block landed after the note: the note was no
longer the last words of her turn (her probes, contract 10.2: the last words steer), and the recall searched with the
note as if she had written it. what changes:

  · her words are kept the moment before the inlets run (`remember`): exactly what she sent, nothing a filter set
  · the recall searches with her words (`query_messages`), on both paths: the block in her message, and native tool
    calling's preloaded `recall_memories` tool result
  · the block goes right after her words (`place`), so whatever a filter set after them (the 🪶 after-note) stays
    after the block: outside it, and last. when her words can't be found as she sent them (a filter wove them into
    something new: 🎭 woven), the block goes at the end, as upstream puts it
  · native tool calling keeps upstream's shape: the recall is a hidden tool result after her message (later turns
    replay it unchanged), and the note stays the end of her own message, outside that block

nothing is written anywhere; the log says numbers only.
"""

import copy
import logging

log = logging.getLogger(__name__)

KEY = 'petal_her_words'  # metadata: her latest message's words as she sent them (before the inlets)


def _text(content) -> str | None:
    """a message's words: its string, or the text parts of a list joined as OWUI reads them"""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = [p.get('text', '') for p in content if isinstance(p, dict) and p.get('type') == 'text']
        return '\n'.join(parts) if parts else None
    return None


def _last_user(messages) -> dict | None:
    for message in reversed(messages or []):
        if isinstance(message, dict) and message.get('role') == 'user':
            return message
    return None


def remember(form_data: dict, metadata: dict | None) -> None:
    """her words, the moment before any filter touches her message (once per request)"""
    try:
        if not isinstance(metadata, dict) or KEY in metadata:
            return
        words = _text((_last_user(form_data.get('messages')) or {}).get('content'))
        if isinstance(words, str) and words.strip():
            metadata[KEY] = words
    except Exception as e:  # her memories never cost her the turn
        log.debug('🪶 petal memory: her words were not kept (%s)', e.__class__.__name__)


def words_of(metadata: dict | None) -> str | None:
    words = metadata.get(KEY) if isinstance(metadata, dict) else None
    return words if isinstance(words, str) and words.strip() else None


def query_messages(messages: list, metadata: dict | None) -> list:
    """the messages the recall searches with: her latest message as she sent it (a shallow copy of the list, so the
    system message stays the same object: the recall still tidies a stale block out of it in place)"""
    words = words_of(metadata)
    target = _last_user(messages)
    if not words or target is None or _text(target.get('content')) == words:
        return messages
    out = list(messages)
    for i in range(len(out) - 1, -1, -1):
        if out[i] is target:
            out[i] = {**target, 'content': words}
            break
    return out


def _cut(text: str, words: str) -> int | None:
    """where her words end inside the text her filters dressed: their first appearance as whole lines (a short word
    inside a longer one, or inside a note's line, never counts) · None when they can't be found as she sent them, or
    nothing follows them (then the end is already the right place)"""
    start = 0
    while True:
        at = text.find(words, start)
        if at < 0:
            return None
        end = at + len(words)
        if (at == 0 or text[at - 1] == '\n') and (end == len(text) or text[end] == '\n'):
            return end if text[end:].strip() else None
        start = at + 1


def place(target: dict, context: str, metadata: dict | None) -> bool:
    """the memory block right after her words, so what a filter set after them stays after it (and outside it) ·
    False when there's nothing after her words to keep last, or they can't be found (the caller appends)"""
    words = words_of(metadata)
    if not words or not context or not isinstance(target, dict):
        return False
    content = target.get('content')
    try:
        if isinstance(content, str):
            end = _cut(content, words)
            if end is None:
                return False
            target['content'] = f'{content[:end]}\n{context}{content[end:]}'
            log.info('🪶 petal memory: the block sits after her words, %d chars after it kept last', len(content) - end)
            return True
        if isinstance(content, list):
            for i in range(len(content) - 1, -1, -1):
                part = content[i]
                if not (isinstance(part, dict) and part.get('type') == 'text' and isinstance(part.get('text'), str)):
                    continue
                end = _cut(part['text'], words)
                if end is None:
                    continue
                new = copy.copy(content)
                new[i] = {**part, 'text': f"{part['text'][:end]}\n{context}{part['text'][end:]}"}
                target['content'] = new
                log.info('🪶 petal memory: the block sits after her words (a part of %d)', len(content))
                return True
    except Exception as e:  # upstream's place is always there
        log.debug('🪶 petal memory: placed as upstream does (%s)', e.__class__.__name__)
    return False

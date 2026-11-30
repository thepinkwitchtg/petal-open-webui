"""🌸 petal · hush stream (A47) · her whisper reaches the field as she writes it

hush's line used to arrive whole (`stream: False`) and the page replayed it at a typing pace, so a
finished line was animated instead of streamed. now the route streams her words as the model writes
them, and at every step it hands the page the part of the line that is already certain: the start of
exactly what `_petal_hush_clean` keeps from the whole answer. nothing she writes waits longer than it
takes to know it belongs to the line:

  · a <think> block holds until its </think> (her thinking is never shown)
  · blank lines and opening quotation marks before her words are dropped as they come
  · a possible label ('line:', 'whisper:', "here's …:") holds until it is known to be one (then
    dropped) or not; a line opening on "here" holds for its first 32 characters, where a label finds
    its colon (the rule can reach a later colon too: then the last word corrects the line, rarely)
  · closing quotes and stars hold until a letter follows them (a closing quote never flashes)
  · the end of the first line ends the whisper: the model is stopped there (a whisper is one line)
  · a line past max_chars / max_words is known to be too big the moment it passes: the route stops
    the model and asks once more, shorter, as it always did

this module only reads text: no network, no state between whispers.

A48 · how it streamed, told in numbers: every live line's last word carries `how {steps, first_ms, span_ms, pieces,
chunks, thinking, whole?}` (the route logs the same line), so a line that seems to land whole names why: the model
answered whole, her stream carried only thinking, one piece, or simply that she wrote it in a blink (span_ms).

A52 · a calmer line:
  · the length guard has her switch (§11.10: measure | ask | off). measure (the default) never asks twice: a line
    that grows past the field is let go at a word boundary, the model stopped there, and what the field shows is
    only ever whole words that will stay (so nothing is rewritten in front of her: an ellipsis is all that joins at
    the end). ask is the old second ask, shorter. off lets a line be as long as she writes it
  · stray markdown is cleaned gently (`unmark`): a quote (`> "…"`, from her Honeyfeed habit) becomes a flag the
    page draws as a pink quote, never a raw `>`; emphasis, code and strike marks fall away; a link keeps its words;
    a heading's # and a list's marker leave. the same rules on the stream and on the whole answer
"""

from __future__ import annotations

import json
import re
from typing import AsyncIterator

# the same rules as routers/tasks.py `_petal_hush_clean` (kept in step by the tests)
THINK = re.compile(r'<think>.*?</think>', re.S | re.I)
LABEL = re.compile(r"^(line|whisper|here'?s?[^:]*):\s*", re.I)
STRIP = '"“”\'‘’`*_ '
# str.splitlines() ends a line at any of these
NEWLINE = re.compile(r'[\n\r\v\f\x1c\x1d\x1e\x85  ]')
_TAGS = ('<think>', '</think>')
_LABEL_WORDS = ('line', 'whisper')

# 🌸 A52 · stray markdown, cleaned gently (the same on the stream and on the whole answer)
QUOTE = re.compile(r'^\s*(?:>\s*)+')  # a markdown quote: one or more > at the start of her line
HEADING = re.compile(r'^\s*#{1,6}\s+')
LISTMARK = re.compile(r'^\s*(?:[-+•]|\d{1,3}[.)])\s+')  # a "* " list marker falls with the stars
LINK = re.compile(r'!?\[([^\]\n]*)\]\(([^)\n]*)\)')
TAG = re.compile(r'</?[A-Za-z][^<>\n]{0,40}>')
UNDERSCORES = re.compile(r'(?<!\w)_+|_+(?!\w)')  # emphasis underscores (snake_case keeps its own)
ESCAPABLE = set('\\`*_{}[]()#+-.!>~|')
GUARDS = ('measure', 'ask', 'off')
ELLIPSIS = '…'
ENDS = '.!?~…'  # a line let go right after one of these needs no ellipsis
LET_GO = ' ,;:–—-·'  # what a trimmed line lets go of at its end before the ellipsis


def unmark(line: str, done: bool = True) -> tuple[str, bool]:
    """(line, quote) · her line with stray markdown let go: a quote marker becomes the flag (the page draws a pink
    quote), emphasis / code / strike marks fall away, a link keeps its words, a heading's # and a list marker leave,
    a tag (<br>, <i>) leaves. while she's still writing (done False), a link or a tag not closed yet is held"""
    quote = False
    m = QUOTE.match(line)
    if m:
        line, quote = line[m.end():], True
    line = HEADING.sub('', line, count=1)
    line = LISTMARK.sub('', line, count=1)
    line = LINK.sub(lambda mm: mm.group(1), line)
    if not done:  # a link or a tag still being written: held from where it opens (it shows once it closes)
        k = line.rfind('[')
        if k >= 0 and ')' not in line[k:]:
            line = line[:k]
        k = line.rfind('<')
        if k >= 0 and '>' not in line[k:] and k + 1 < len(line) and (line[k + 1].isalpha() or line[k + 1] == '/'):
            line = line[:k]
        elif line.endswith('<'):
            line = line[:-1]
    line = TAG.sub('', line)
    out, i = [], 0
    while i < len(line):
        ch = line[i]
        if ch == '\\' and i + 1 < len(line) and line[i + 1] in ESCAPABLE:
            out.append(line[i + 1])
            i += 2
            continue
        if ch in '*`':
            i += 1
            continue
        if line.startswith('~~', i):
            i += 2
            continue
        out.append(ch)
        i += 1
    line = UNDERSCORES.sub('', ''.join(out))
    line = re.sub(r'[ \t]{2,}', ' ', line)
    return line, quote


def fits(line: str, max_chars: int, max_words: int) -> bool:
    return len(line) <= max_chars and len(line.split()) <= max_words


def fit_words(line: str, max_chars: int, max_words: int, room: int = 1) -> str:
    """the whole words of `line` that fit with `room` characters kept for an ellipsis (a line that fits whole, room
    included, is kept as it is)"""
    if len(line) + room <= max_chars and len(line.split()) <= max_words:
        return line
    out = []
    for word in line.split():
        cand = ' '.join(out + [word])
        if len(out) + 1 > max_words or len(cand) + room > max_chars:
            break
        out.append(word)
    return ' '.join(out)


def trim(line: str, max_chars: int, max_words: int) -> str:
    """🌸 A52 · a graceful cut: the whole words that fit, a trailing comma / dash / colon let go, then an ellipsis
    (none when it stops on a sentence's end) · a line with no word short enough is cut by characters"""
    if fits(line, max_chars, max_words):
        return line
    kept = fit_words(line, max_chars, max_words).rstrip(LET_GO)
    if not kept:
        return line[: max(1, max_chars - 1)].rstrip(LET_GO) + ELLIPSIS
    return kept if kept[-1] in ENDS else kept + ELLIPSIS


def guard_of(value) -> str:
    """her length guard: measure (the default) · ask · off"""
    return value if value in GUARDS else 'measure'


def _partial_tag_tail(text: str) -> int:
    """how many characters at the end of `text` could still grow into <think> or </think> (held)"""
    low = text[-9:].lower()
    for n in range(min(len(low), 8), 0, -1):
        tail = low[-n:]
        if any(t.startswith(tail) for t in _TAGS):
            return n
    return 0


HERE_HOLD = 32  # a label opening on "here" ("here's one:", "here is a line for you:") reaches its colon by then


def _maybe_label(line: str) -> bool:
    """could this unfinished first line still turn out to start with a label? (then it holds)"""
    low = line.lower()
    for word in _LABEL_WORDS:
        if word.startswith(low):  # 'wh', 'whisp', 'line' (its colon may be next)
            return True
    if 'here'.startswith(low):  # 'h', 'he', 'her'
        return True
    # "here's the line: …": held while a label could still reach its colon; past HERE_HOLD it shows (the rule can
    # still strip up to a later colon: the route's last word then carries the line as hush always cut it)
    return low.startswith('here') and len(low) <= HERE_HOLD


class LineCut:
    """feed it what the model writes, piece by piece; read `visible` after each piece

    visible: the part of the line already certain (a prefix of the final clean line, as a rule)
    done:    the first line has ended (a newline after her words): nothing more belongs to it
    over:    the line is already past max_chars or max_words: it can only be trimmed, never fit
    quote:   🌸 A52 · her line is a markdown quote (> "…"): the page draws it as a pink quote
    guard:   🌸 A52 · measure (whole words only, never one the trim would let go) · ask (the line as it comes, the
             route asks again when it's over) · off (no limit: the line is as long as she writes it)
    """

    def __init__(self, max_chars: int = 72, max_words: int = 14, guard: str = 'ask'):
        self.guard = guard if guard in GUARDS else 'ask'
        if self.guard == 'off':
            max_chars, max_words = 10_000, 2_000
        self.max_chars = max_chars
        self.max_words = max_words
        self.text = ''
        self.visible = ''
        self.done = False
        self.over = False
        self.quote = False

    def feed(self, piece: str) -> str:
        if piece and not self.done:
            self.text += piece
            self._read()
        return self.visible

    def _read(self) -> None:
        t = THINK.sub('', self.text)
        if '<think>' in self.text and '</think>' not in self.text:
            return  # an open thought: nothing of it is shown, and nothing after it is known yet
        t = t.split('</think>')[-1]
        hold = _partial_tag_tail(t)
        if hold:
            t = t[:-hold]
        s = t.lstrip()
        if not s:
            return
        m = NEWLINE.search(s)
        done = m is not None
        line = (s[: m.start()] if done else s).strip()
        label = LABEL.match(line)
        if label:
            line = line[label.end():]
        elif not done and _maybe_label(line):
            return  # it may still be a label: held (a few letters, or a line opening on "here")
        line, self.quote = unmark(line, done)  # 🌸 A52 · a quote is a flag, stray markdown falls away
        line = line.lstrip(STRIP).lstrip()
        line = line.strip(STRIP).strip() if done else line.rstrip(STRIP).rstrip()
        over = len(line) > self.max_chars or len(line.split()) > self.max_words
        if self.guard == 'measure':
            # 🌸 A52 · only whole words she will keep: a word still arriving waits for its space (or her line's end),
            # and a word the trim would let go is never shown (her field is never rewritten in front of her)
            whole = line if done else line[: max(line.rfind(' '), 0)].rstrip()
            line = fit_words(whole, self.max_chars, self.max_words, room=1 if (over or not done) else 0)
            line = line.rstrip(STRIP).rstrip() if not done else line
        self.visible = line
        self.done = done and bool(line)
        if over:
            self.over = True


async def deltas(body_iterator, seen: dict | None = None) -> AsyncIterator[str]:
    """the text pieces of an OpenAI-style SSE stream (chat chunks, or Responses' output_text deltas);
    her reasoning pieces are never yielded · A48: `seen` (a dict) counts what came, numbers only: chunks (network
    pieces), pieces (text pieces yielded), thinking (reasoning pieces, never shown)"""
    seen = seen if seen is not None else {}
    for k in ('chunks', 'pieces', 'thinking'):
        seen.setdefault(k, 0)
    buf = b''
    async for chunk in body_iterator:
        if isinstance(chunk, str):
            chunk = chunk.encode('utf-8')
        elif not isinstance(chunk, (bytes, bytearray)):
            continue  # an object in the stream is no text: never a crash mid-line
        seen['chunks'] += 1
        buf += chunk
        while b'\n' in buf:
            raw, buf = buf.split(b'\n', 1)
            piece = _piece(raw, seen)
            if piece is None:
                continue
            if piece is _END:
                return
            seen['pieces'] += 1
            yield piece
    piece = _piece(buf, seen)
    if piece and piece is not _END:
        seen['pieces'] += 1
        yield piece


_END = object()


def _piece(raw: bytes, seen: dict | None = None):
    line = raw.strip()
    if not line.startswith(b'data:'):
        return None
    data = line[5:].strip()
    if data == b'[DONE]':
        return _END
    try:
        obj = json.loads(data)
    except Exception:
        return None
    if not isinstance(obj, dict):
        return None
    if obj.get('type') == 'response.output_text.delta' and isinstance(obj.get('delta'), str):
        return obj['delta']
    if obj.get('type') == 'response.reasoning_text.delta':
        if seen is not None:
            seen['thinking'] = seen.get('thinking', 0) + 1
        return None
    try:
        delta = obj['choices'][0].get('delta') or {}
    except (KeyError, IndexError, TypeError, AttributeError):
        return None
    if not isinstance(delta, dict):
        return None
    if seen is not None and (delta.get('reasoning_content') or delta.get('reasoning')):
        seen['thinking'] = seen.get('thinking', 0) + 1
    text = delta.get('content')
    return text if isinstance(text, str) and text else None


def how(seen: dict, steps: int, first_ms: int | None, span_ms: int | None, answered_whole: bool = False) -> dict:
    """🌸 A48 · how a live line reached the page, numbers only (the route's last word carries it, her console reads
    it: petalHush.why()) · whole: why it came in one step, when it did"""
    out = {'steps': steps, 'first_ms': first_ms, 'span_ms': span_ms, 'pieces': seen.get('pieces', 0),
           'chunks': seen.get('chunks', 0), 'thinking': seen.get('thinking', 0)}
    if answered_whole:
        out['whole'] = 'the model answered whole (it does not stream: a pipe, or a server without streaming)'
    elif not seen.get('pieces') and seen.get('thinking'):
        out['whole'] = 'her stream carried only thinking, no words (a reasoning parser with thinking off?)'
    elif seen.get('pieces') == 1 and steps <= 1:
        out['whole'] = 'her stream carried the whole line in one piece'
    elif steps == 1 and seen.get('pieces', 0) > 1:
        out['whole'] = 'every piece of her line came in one network read (her words arrived together)'
    return out


def event(kind: str, **data) -> bytes:
    """one line of the page's stream (application/x-ndjson)"""
    return (json.dumps({'t': kind, **data}, ensure_ascii=False) + '\n').encode('utf-8')

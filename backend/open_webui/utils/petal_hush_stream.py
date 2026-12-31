"""🌸 petal · hush stream (A47) · her whisper reaches the field as she writes it

hush's line used to arrive whole (`stream: False`) and the page replayed it at a typing pace, so a
finished line was animated instead of streamed. now the route streams her words as the model writes
them, and at every step it hands the page the part of the line that is already certain: the start of
exactly what `_petal_hush_clean` keeps from the whole answer. nothing she writes waits longer than it
takes to know it belongs to the line:

  · a <think> block holds until its </think> (her thinking is never shown)
  · blank lines and opening quotation marks before her words are dropped as they come
  · a possible label ('line:', 'whisper:', "here's one for you:") holds until it is known to be one
    (then dropped) or not · 🤫 A-SKIN-b: a line opening on "Here" is hers, from its first word, unless
    it is an intro (below)
  · closing quotes and stars hold until a letter follows them (a closing quote never flashes)
  · the end of her line ends the whisper: the model is stopped there (a whisper is one line)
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

A53 · hush grows and speaks markdown:
  · her light markdown is kept as marks (`markdown`): **bold** · __bold__ · *italic* · _italic_ · `code`, over the
    text with every marker let go, nested as she nests them ([[start, end, kind]], kind b · i · code). the page draws
    them styled; a marker never shows. a marker that never closes, or crosses another, lets its words stay plain,
    never half-styled. while she's still writing, a marker at the very end waits for the next letter, and a code span
    still open waits for its closing backticks (it shows once it closes)
  · the guard's default is off (A53): a line that fits the grown field (a few rows) is never cut; past the grown
    field's cap it's let go gracefully at a word, as measure does at one row (the route passes the cap)

🎨🏻 A-SMALL 3 · porcelain only where skin lives: a skin tone (🏻…🏿) stays only right after an emoji that can wear one
(utils/petal_tones.py), anywhere else it leaves before her marks are read (so they count the letters that stay): her
phone drew a homeless one as a little square of skin (dec 20, between 👁️ and 🎀). the stream shows the same as the whole
answer: a tone is judged by the letter before it, which has always arrived already

🤫 A-HUSH-c · a first line that looks empty (lily dec 30: one chat whose reply whisper never came). Petal mirrors the shape
of the replies she's given, so her answer can open on a divider, a lone marker, a label, an empty quote, a tag, one emoji.
hush kept only her first line: there it cleaned to nothing, the model wrote on to its own end, and no whisper came
  · `her_line` walks her lines: one that looks empty is passed over, the first that counts is her whisper. a line
    counts from 3 characters once it's cleaned (as before), a letter or a number among them. the route reads the whole
    answer with it and LineCut the answer still coming: one rule, the tests hold both to it
  · the live line starts at the line that counts: while a line could still turn out empty-looking it's held (up to its
    third character and its first letter), so nothing of a passed one is ever drawn
  · at most PASS_MAX are passed over (blank lines never count): one more, and the model is stopped with "no line with
    words". a whisper of emojis alone, 3 characters or more, is still hers when no words come after it
  · which kinds were passed over is told in numbers (`passed_over`), never a word of hers

🤫 A-SKIN-b · a whisper that opens on "Here" keeps its start (lily dec 30: "Here, at 11:11, the garden opens for you" lost
all of it up to its colon). what leaves is an intro, and nothing else:
  · in front of her words: here's · here is · here are, then the whisper by name (whisper · line · one · another ·
    placeholder, three words before it at most), then a colon that isn't a clock's: "Here's one, just for you: …"
  · alone on its line, her words on the next one: the same, "Here:", "Here you go:", or a short "Here's …:" (up to
    HERE_HOLD characters) · with words after its colon it's hers ("Here's to us: the two of us, all night")
  · one rule in both cuts: still writing, a line is held only while it may yet be one of these (`_maybe_label`)

🍄 A-DIARY · a label in her marks ("**Whisper:** come back" kept its label, seen while A-SKIN-b was built): the label is
read again once her marks are let go, so bold, italic, in quotes, inside the bold with her words, or after a quote's >, it
leaves as a plain one does, and her words keep their own marks. the same in both cuts: nothing of it is ever drawn
"""

from __future__ import annotations

import json
import re
import unicodedata
from typing import AsyncIterator, NamedTuple

from open_webui.utils import petal_tones  # 🎨🏻 A-SMALL 3 · porcelain only where skin lives

# the same rules as routers/tasks.py `_petal_hush_clean` (kept in step by the tests · A-HUSH-c: both read `her_line`)
THINK = re.compile(r'<think>.*?</think>', re.S | re.I)
LABEL = re.compile(r'^(?:line|whisper):\s*', re.I)
STRIP = '"“”\'‘’`*_ '
# str.splitlines() ends a line at any of these
NEWLINE = re.compile(r'[\n\r\v\f\x1c\x1d\x1e\x85  ]')
_TAGS = ('<think>', '</think>')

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

# 🤫 A-HUSH-c · what stands on a line in place of words
COUNTS_FROM = 3  # characters a cleaned line needs to count
PASS_MAX = 4  # empty-looking lines passed over, at most
NO_WORDS = 'no line with words'
DASHES = set('-‐‑‒–—―─━┄┅┈┉╌╍═')
RULES = DASHES | set('=_*~+·•‧∙⋅◦.⋯:|⋆')  # three or more of them, and no word: a divider
QUOTATION = set('"“”„‟\'‘’‚‛«»‹›「」『』')
MARKERS = set('*_`~#>+-•|\\')
# 🤫 A-SKIN-b · what an intro is made of (a line opening on "Here" that is none of these is hers whole)
HERE_HOLD = 32  # a short "here's …:" alone on its line reaches its colon by then ("Here's a little something:")
INTRO_HOLD = 96  # one that names the whisper may run on: "Here's a soft one for your quiet night, just before you go:"
_HANDS = r"here(?:['’]?s| is| are)"


def _named(names: str) -> str:
    """three words at most, one of `names`, then what may still stand before its colon: for …, from …, a pause and more"""
    return (r"\s+(?:[\w'’*-]+\s+){0,3}?[*_]*(?:" + names + r")(?![^\W_])[*_]*"
            r"(?:(?:\s*[,(–—]|\s+-)[^:]*|\s+(?:for|from)\b[^:]*|\s*)")


def intro(names: str) -> re.Pattern:
    """an intro that calls what follows by one of `names` ("Here's one for you: …") · its colon is never a clock's"""
    return re.compile(_HANDS + _named(names) + r':(?!\d)\s*', re.I)


NAMES = r'(?:(?:one-)?(?:whisper|line|liner)|placeholder)s?|one|another'  # what she's asked for, by name
HANDS = re.compile(_HANDS + r'\b', re.I)
INTRO = intro(NAMES)
# …still writing: up to three words and the start of the next, or the whisper named and what follows its name
INTRO_SO_FAR = re.compile(_HANDS + r"(?:\s+(?:[\w'’*-]+\s+){0,3}[\w'’*-]*|" + _named(NAMES) + r'(?:\s+f(?:o|r|ro)?)?)', re.I)
LABEL_ALONE = re.compile(r'(?:line|whisper)\s*:?|here(?: you go| you are| it is| we go)?\s*:')  # "**Whisper:**", "*Here:*", cleaned
_LABEL_STARTS = ('line:', 'whisper:', "here's", 'heres', 'here is', 'here are',
                 'here:', 'here you go:', 'here you are:', 'here it is:', 'here we go:')
LIST_ALONE = re.compile(r'\d{1,3}[.)]')  # "1." and nothing after it
LIST_MAYBE = re.compile(r'\d{1,3}[.)]?')  # …still writing
FENCE = re.compile(r'(?:`{3,}|~{3,})\s*[\w+#.-]*')  # a code fence, with its language or without
KEYCAP = re.compile(r'[0-9#*]\ufe0f?\u20e3')  # 1️⃣ is an emoji: its digit is no word
STAYS = ('emoji-only', 'short')  # kinds a whisper may still be made of, when no line with words comes


def _opening(line: str) -> tuple[int, bool]:
    """(how much of its start is a line's shape and not her words, is it a quote): a quote marker, a heading's #, a list
    marker"""
    m = QUOTE.match(line)
    at, quote = (m.end(), True) if m else (0, False)
    for shape in (HEADING, LISTMARK):
        m = shape.match(line[at:])
        at += m.end() if m else 0
    return at, quote


def _prepare(line: str, done: bool) -> tuple[str, bool]:
    """the line before its marks are read: a quote marker becomes the flag, a heading's # and a list marker leave, a
    link keeps its words, a tag leaves · while she's still writing, a link or a tag not closed yet is held · 🎨🏻 a skin tone
    with no emoji under it that can wear one leaves first (A-SMALL 3)"""
    line = petal_tones.mend(line)
    at, quote = _opening(line)
    line = LINK.sub(lambda mm: mm.group(1), line[at:])
    if not done:  # a link or a tag still being written: held from where it opens (it shows once it closes)
        k = line.rfind('[')
        if k >= 0 and ')' not in line[k:]:
            line = line[:k]
        k = line.rfind('<')
        if k >= 0 and '>' not in line[k:] and k + 1 < len(line) and (line[k + 1].isalpha() or line[k + 1] == '/'):
            line = line[:k]
        elif line.endswith('<'):
            line = line[:-1]
    return TAG.sub('', line), quote


def markdown(line: str, done: bool = True) -> tuple[str, list, bool]:
    """🌸 A53 · (text, marks, quote) · her words with every marker let go, her light markdown kept as marks over them:
    [[start, end, kind]], kind b (**…** · __…__) · i (*…* · _…_) · code (`…`), nested as she nests them · a marker
    that never closes, or crosses another, styles nothing (its words stay plain) and never shows · snake_case keeps
    its own underscores, code its own words · while she's still writing (done False), a marker run at the very end
    waits for the next letter and a code span still open waits for its closing backticks"""
    line, quote = _prepare(line, done)
    out: list = []
    marks: list = []
    stack: list = []  # openers still waiting: [char, run left, where in the text]

    def put(chars: str) -> None:
        for c in chars:
            if c in ' \t' and out and out[-1] in ' \t':
                continue  # a marker let go between two spaces never leaves two
            out.append(c)

    i, n = 0, len(line)
    while i < n:
        ch = line[i]
        if not done and i == n - 1 and ch in '~\\':
            break  # 🍄 A-DIARY · half of a ~~ or of an escape, maybe: it waits for the next letter, as * and _ do
        if ch == '\\' and i + 1 < n and line[i + 1] in ESCAPABLE:
            if line[i + 1] not in '*_`>':
                put(line[i + 1])  # an escaped mark that isn't hers to hide shows as itself
            i += 2  # an escaped * _ ` > leaves too: a raw one never shows
            continue
        if ch == '`':
            j = i
            while j < n and line[j] == '`':
                j += 1
            run, k, close = j - i, j, -1
            while k < n:  # a closing run of exactly as many backticks
                if line[k] == '`':
                    e = k
                    while e < n and line[e] == '`':
                        e += 1
                    if e - k == run and (done or e < n):  # (still writing: one at the very end may yet grow)
                        close = k
                        break
                    k = e
                else:
                    k += 1
            if close >= 0:
                start = len(out)
                put(line[j:close])
                if len(out) > start:
                    marks.append([start, len(out), 'code'])
                i = close + run
                continue
            if not done:
                break  # a code span still being written: held from its backticks (it shows once it closes)
            i = j  # never closed: its backticks leave, its words stay plain
            continue
        if line.startswith('~~', i):
            i += 2
            continue
        if ch in '*_':
            j = i
            while j < n and line[j] == ch:
                j += 1
            if not done and j == n:
                break  # a marker run at the very end: it waits for the letter after it
            run = j - i
            before = out[-1] if out else ''
            after = line[j] if j < n else ''
            if ch == '_' and before.isalnum() and after.isalnum():
                put(line[i:j])  # snake_case keeps its own
                i = j
                continue
            can_open = bool(after) and not after.isspace() and not (ch == '_' and before.isalnum())
            can_close = bool(before) and not before.isspace() and not (ch == '_' and after.isalnum())
            pos = len(out)
            if can_close:
                while run:
                    # the nearest opener of the same mark: a single closes a single, a double a double (a triple run
                    # can give or take either) · anything opened after it and still open never styles
                    k = len(stack) - 1
                    while k >= 0 and not (stack[k][0] == ch and (stack[k][1] == run or stack[k][1] >= 3 or run >= 3)):
                        k -= 1
                    if k < 0:
                        break
                    del stack[k + 1:]  # openers crossed inside it never style: plain, never half-styled
                    opener = stack[-1]
                    use = 2 if run >= 2 and opener[1] >= 2 else 1
                    if pos > opener[2]:
                        marks.append([opener[2], pos, 'b' if use == 2 else 'i'])
                    run -= use
                    opener[1] -= use
                    if not opener[1]:
                        stack.pop()
            if run and can_open:
                stack.append([ch, run, pos])
            i = j  # whatever is left of the run leaves: a raw * or _ never shows
            continue
        put(ch)
        i += 1
    marks.sort(key=lambda m: (m[0], -m[1]))
    return ''.join(out), marks, quote


def unmark(line: str, done: bool = True) -> tuple[str, bool]:
    """(line, quote) · her line with stray markdown let go (A52), read through `markdown` since A53: a quote marker
    becomes the flag, emphasis / code / strike marks fall away, a link keeps its words, a heading's # and a list marker
    leave, a tag (<br>, <i>) leaves. while she's still writing (done False), a link or a tag not closed yet is held"""
    text, _marks, quote = markdown(line, done)
    return text, quote


def shift_marks(marks: list, start: int, length: int) -> list:
    """🌸 A53 · the marks of text[start:start + length], counted from its new start (a mark cut off ends there)"""
    out = []
    for a, b, kind in marks:
        a2, b2 = max(a - start, 0), min(b - start, length)
        if b2 > a2:
            out.append([a2, b2, kind])
    return out


def strip_marked(text: str, marks: list, chars: str, left: bool = True, right: bool = True) -> tuple[str, list]:
    """🌸 A53 · str.strip(chars) on one side or both, its marks following the words"""
    s, e = 0, len(text)
    if left:
        while s < e and text[s] in chars:
            s += 1
    if right:
        while e > s and text[e - 1] in chars:
            e -= 1
    return text[s:e], shift_marks(marks, s, e - s)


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


def fit_prefix(line: str, max_chars: int, max_words: int, room: int = 1) -> int:
    """🌸 A53 · how much of `line` its whole words fill with `room` kept for an ellipsis: an index, so the text kept is
    always a prefix of the line (its marks keep their places) · a line that fits whole, room included, keeps it all"""
    if len(line) + room <= max_chars and len(line.split()) <= max_words:
        return len(line)
    end, words = 0, 0
    for m in re.finditer(r'\S+', line):
        if words + 1 > max_words or m.end() + room > max_chars:
            break
        end, words = m.end(), words + 1
    return end


def trim_marked(line: str, marks: list, max_chars: int, max_words: int) -> tuple[str, list]:
    """🌸 A53 · the graceful cut with her marks: they keep their words, and stop where the line stops"""
    if fits(line, max_chars, max_words):
        return line, marks
    end = fit_prefix(line, max_chars, max_words)
    kept = line[:end].rstrip(LET_GO)
    if not kept:
        kept = line[: max(1, max_chars - 1)].rstrip(LET_GO)
    cut = shift_marks(marks, 0, len(kept))
    return (kept if kept and kept[-1] in ENDS else kept + ELLIPSIS), cut


def guard_of(value) -> str:
    """her length guard: off (the default since A53: never cut while it fits the grown field) · measure · ask"""
    return value if value in GUARDS else 'off'


def _partial_tag_tail(text: str) -> int:
    """how many characters at the end of `text` could still grow into <think> or </think> (held)"""
    low = text[-9:].lower()
    for n in range(min(len(low), 8), 0, -1):
        tail = low[-n:]
        if any(t.startswith(tail) for t in _TAGS):
            return n
    return 0


def _label(line: str) -> int:
    """where the label her line opens on ends, 0 when it opens on none: "Line:", "Whisper:", or an intro that names the
    whisper ("Here's one for you: …") · 🤫 A-SKIN-b: any other line opening on "Here" is hers from its first word"""
    m = LABEL.match(line)
    if m:
        return m.end()
    m = INTRO.match(line)
    return m.end() if m and len(m.group().rstrip()) <= INTRO_HOLD else 0


def _maybe_label(line: str) -> bool:
    """could this unfinished line still turn out to be a label, or open on one? (then it holds)"""
    low = line.lower().replace('’', "'")
    if any(w.startswith(low) for w in _LABEL_STARTS):  # 'wh', 'whisp', 'line' (its colon may be next), 'here', "here's"
        return True
    if not HANDS.match(low):
        return False
    colon, after = low.partition(':')[1:]
    if colon:  # the colon ends it so far: it may stand alone on its line · words after it: hers (an intro left already)
        return not after.strip() and (len(low) <= HERE_HOLD or _label(line) > 0)
    return len(low) <= HERE_HOLD or (len(low) <= INTRO_HOLD and bool(INTRO_SO_FAR.fullmatch(low)))


# ── 🤫 A-HUSH-c · the first line that counts ───────────────────────────────


def has_words(text: str) -> bool:
    """a letter or a number in it (never a keycap's digit, nor the ﾟ of a ･ﾟ✧)"""
    return any((k := unicodedata.category(c))[0] in 'LN' and k != 'Lm' for c in KEYCAP.sub('', text))


def _only_label(text: str, done: bool) -> bool:
    """a cleaned line that is a label and nothing else (in bold, in italics, in quotes, or the word with its colon
    forgotten) · while she's still writing: one that may yet be (opening on "here's" it's held as its plain twin is;
    *Here, with you* is drawn from its comma)"""
    low = text.lower().replace('’', "'")
    if LABEL_ALONE.fullmatch(low):
        return True
    if not done:
        return _maybe_label(text)
    if not (low.endswith(':') and HANDS.match(low)):
        return False
    return (len(low) <= HERE_HOLD and low.count(':') == 1) or _label(text) == len(text)


def _kind(line: str, text: str, labelled: bool) -> str:
    """what an empty-looking line is, read from its signs (`line` as she wrote it, its label let go; `text` what's left
    of it): divider · marker · label · quote · tag (a tag, or a picture with no words) · emoji-only · short (a word or a
    sign or two: "hi", "?!")"""
    if _only_label(text, True) or (labelled and not text):
        return 'label'
    signs = ''.join((text or TAG.sub('', LINK.sub(lambda m: m.group(1), line))).split()).replace(ELLIPSIS, '...')
    if not signs:
        return 'tag'
    have = set(signs)
    if have <= QUOTATION | MARKERS and (have & QUOTATION or line[0] == '>'):
        return 'quote'
    if sum(c in RULES for c in signs) >= 3 or (have <= DASHES and signs != '-'):
        return 'divider'
    if have <= MARKERS or LIST_ALONE.fullmatch(text) or FENCE.fullmatch(line):
        return 'marker'
    if any(unicodedata.category(c) in ('So', 'Me') or petal_tones.is_tone(c) for c in signs):
        return 'emoji-only'
    return 'short'


def read_line(raw: str, done: bool = True, least: int = COUNTS_FROM) -> tuple[str, list, bool, str | None]:
    """(text, marks, quote, kind) · one line of hers, cleaned by hush's rules: a label let go (plain, or in her marks), her
    markdown kept as marks, quotes and stars off its ends · kind None: it counts (`least` characters, a letter or a number
    among them) · else it looks empty, and kind names what it is · while she's still writing it (done False) it counts once
    nothing to come could make it look empty"""
    line = raw.strip()
    label = _label(line)
    if label:
        line = line[label:]
    elif not done and _maybe_label(line):
        return '', [], False, 'label'  # it may still be a label: held (a few letters, or a line opening on "here's")
    # 🌸 A52 · a quote is a flag · A53 · her markdown kept as marks over the words (a marker never shows)
    text, marks, quote = markdown(line, done)
    text, marks = strip_marked(text, marks, STRIP)  # (still writing: a closing quote waits)
    while named := _label(text):  # 🍄 A-DIARY · "**Whisper:** come back": a label in her marks leaves too, her words stay
        at, quoted = _opening(text[named:])
        label, quote = named, quote or quoted
        text, marks = strip_marked(text[named + at:], shift_marks(marks, named + at, len(text)), STRIP)
    empty = (len(text) < least or not has_words(text) or _only_label(text, done) or FENCE.fullmatch(line)
             or (LIST_ALONE if done else LIST_MAYBE).fullmatch(text))
    return text, marks, quote, _kind(line, text, bool(label)) if empty else None


class Read(NamedTuple):
    """what her lines say so far (`her_line`)"""

    line: str | None  # her whisper, cleaned (still writing: as far as she's come) · None: none yet, or none at all
    marks: list
    quote: bool
    passed: list  # the empty-looking lines before it, by kind, in her order
    ended: bool  # nothing more belongs to it: its end came, or one empty-looking line too many
    held: str = ''  # still writing: a last line that may yet look empty, never drawn


def her_line(text: str, whole: bool = True, read=read_line, least: int = COUNTS_FROM) -> Read:
    """her whisper in what she wrote: the first line that counts, the empty-looking ones before it passed over (PASS_MAX
    at most, blank ones never counted) · whole False: she's still writing, the last line has no end yet · when no line
    with words comes, the first of emojis or signs alone (3 characters or more) is still her whisper · 🤫 A-SKIN-b: a
    chat's title walks its lines here too, with its own `read` and its own `least` (petal_titles.clean_title)"""
    passed: list = []
    kept: Read | None = None
    rest = text.lstrip()
    while rest:
        m = NEWLINE.search(rest)
        done = whole or m is not None
        line, marks, quote, kind = read(rest[: m.start()] if m else rest, done)
        if kind is None:
            return Read(line, marks, quote, passed, done)
        if not done:
            return Read(None, [], False, passed, False, line)
        if kept is None and kind in STAYS and len(line) >= least:
            kept = Read(line, marks, quote, list(passed), True)
        if len(passed) == PASS_MAX:
            return kept or Read(None, [], False, passed, True)
        passed.append(kind)
        rest = rest[m.end():].lstrip() if m else ''
    if whole:
        return kept or Read(None, [], False, passed, True)
    return Read(None, [], False, passed, False)


def passed_over(kinds) -> dict:
    """the lines passed over, for her debug numbers: {count, kinds: {kind: how many}}"""
    kinds = list(kinds)
    return {'count': len(kinds), 'kinds': {k: kinds.count(k) for k in dict.fromkeys(kinds)}}


class LineCut:
    """feed it what the model writes, piece by piece; read `visible` after each piece

    visible: the part of the line already certain (a prefix of the final clean line, as a rule)
    marks:   🌸 A53 · her markdown over `visible` ([[start, end, kind]]: b · i · code), closed spans only
    done:    her line has ended (a newline after her words): nothing more belongs to it · 🤫 A-HUSH-c: or one
             empty-looking line too many came, and there's no line (visible stays empty)
    over:    the line is already past max_chars or max_words: it can only be trimmed, never fit
    quote:   🌸 A52 · her line is a markdown quote (> "…"): the page draws it as her display quote
    guard:   🌸 A52 · measure (whole words only, never one the trim would let go) · ask (the line as it comes, the
             route asks again when it's over) · off (no limit: the line is as long as she writes it · A53: the route
             reads off as measure at the grown field's cap, so a line that fits is never cut)
    passed:  🤫 A-HUSH-c · the empty-looking lines before it, by kind (never drawn)
    """

    def __init__(self, max_chars: int = 72, max_words: int = 14, guard: str = 'ask'):
        self.guard = guard if guard in GUARDS else 'ask'
        if self.guard == 'off':
            max_chars, max_words = 10_000, 2_000
        self.max_chars = max_chars
        self.max_words = max_words
        self.text = ''
        self.visible = ''
        self.marks: list = []
        self.done = False
        self.over = False
        self.quote = False
        self.passed: list = []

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
        got = her_line(t, whole=False)  # 🤫 A-HUSH-c · the empty-looking lines passed over, by the route's own rule
        self.passed = got.passed
        line, marks, done = got.line or '', got.marks, got.ended
        size = got.held or line  # (a line held runs no further than one drawn would)
        over = len(size) > self.max_chars or len(size.split()) > self.max_words
        if self.guard == 'measure' and line:
            # 🌸 A52 · only whole words she will keep: a word still arriving waits for its space (or her line's end),
            # and a word the trim would let go is never shown (her field is never rewritten in front of her)
            whole = len(line) if done else len(line[: max(line.rfind(' '), 0)].rstrip())
            end = fit_prefix(line[:whole], self.max_chars, self.max_words, room=1 if (over or not done) else 0)
            line, marks = line[:end], shift_marks(marks, 0, end)
            if not done:
                line, marks = strip_marked(line, marks, STRIP + ' ', left=False)
        self.visible = line
        self.marks = marks
        self.quote = got.quote
        self.done = done and (bool(line) or got.line is None)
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

"""
🌸🌀 petal runaway — the collapse guard, on the rig too (A-SKIN)
────────────────────────────────────────────────────────────────
A-ECHO taught the page to fold a reply that runs away (a storm of synonyms and emoji, one token over and over) and to
stop her voice there. but since A45 the rig itself follows a reply into her voice, and it knew nothing of storms: the
last "sentence" of a storm is the whole storm, handed to her voice the moment the reply ends. a page that is awake and
quick stops it in time; a busy page is late, and a phone with its screen off never looks at all. so the follower asks
here before it gives a word (petal_follow.py).

a faithful twin of the page's src/lib/utils/petal-runaway.ts (RUNAWAY_V 1), verdict for verdict:
  repeat  one token over and over, 32 times in a row
  loop    a short phrase (2–8 tokens) going round, 24 times in a row
  blob    one unbroken token past 400 characters, built from ≤ 4 different ones
  drift   a reply past 6000 characters whose last 600 tokens hold few different words, almost none of the small ones
          and almost no punctuation: no sentences left
read in linear time over its tail, fenced code never counted. JavaScript's habits are kept where they change an answer:
lengths count UTF-16 units, the tail is cut on them, its whitespace is JavaScript's own. both sides read the same cases
(petal-regression/fixtures/runaway-cases.json).

pure: no I/O, no imports from OWUI, and only numbers leave it, never a word.
"""

from __future__ import annotations

import math

import regex as re  # OWUI pins it: \p{L} · \p{N} · \p{Extended_Pictographic}, as the page's /u regexes use

RUNAWAY_V = 1
RUN = {
    "repeat": 32,
    "repeat_chars": 240,
    "loop": 24,
    "loop_chars": 800,
    "blob": 400,
    "drift": 6000,
    "window": 600,
    "variety": 0.2,
    "small": 0.03,
    "punct": 0.02,
    "tail": 24000,
}
STEP = 1500  # a growing reply is read again every so many new characters, as on the page

_WS = "\t\n\v\f\r \u00a0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000\ufeff"  # JavaScript's \s
_SPLIT = re.compile(f"[{_WS}]+")
_FENCE = re.compile(rf"[{_WS}]{{0,3}}(`{{3,}}|~{{3,}})")
_EDGE = re.compile(r"^[^\p{L}\p{N}\p{Extended_Pictographic}]+|[^\p{L}\p{N}\p{Extended_Pictographic}]+\Z")
_END = re.compile(r"[.!?…,;:。！？，、][\"'”’)\]]*\Z")
_SMALL = frozenset(
    (
        "the a an and or but of to in on at for with from by as is are was were be been being it its that this these "
        "those i you he she we they me him us them my your his her our their mine yours not no so if then than there "
        "here what when where who how all just into over up down out do does did have has had can will would could "
        "should may might let like i'm it's you're don't im youre dont "
        "le la les un une des de du et ou mais je tu il elle nous vous ils elles en dans sur pour avec que qui ne pas "
        "est sont au aux ce cette ces mon ma mes ton ta tes son sa ses l' d' j' c' qu'"
    ).split()
)


def _len(s: str) -> int:
    """a string's length as JavaScript counts it (an emoji is two)"""
    return len(s.encode("utf-16-le", "surrogatepass")) // 2


def _tail(s: str, n: int) -> str:
    """its last n UTF-16 units (a pair cut in half stays half, as slice() leaves it)"""
    return s.encode("utf-16-le", "surrogatepass")[-2 * n:].decode("utf-16-le", "surrogatepass")


def _round(x: float) -> int:
    return math.floor(x + 0.5)  # Math.round


def prose(text: str) -> str:
    """the text outside fenced code (``` or ~~~ fences, an unclosed one runs to the end)"""
    if "```" not in text and "~~~" not in text:
        return text
    out: list[str] = []
    fence: str | None = None
    for line in text.split("\n"):
        m = _FENCE.match(line)
        if fence is not None:
            if m and m[1][0] == fence[0] and len(m[1]) >= len(fence) and not line[m.end():].strip(_STRIP):
                fence = None
            continue
        if m:
            fence = m[1]
            continue
        out.append(line)
    return "\n".join(out)


_STRIP = "".join(chr(c) for c in (*range(9, 14), 32, 0xA0, 0x1680, *range(0x2000, 0x200B), 0x2028, 0x2029, 0x202F, 0x205F, 0x3000, 0xFEFF))


def _norm(t: str) -> str:
    return _EDGE.sub("", t.lower()) or t


def runaway(text, **limits) -> dict | None:
    """does this reply run away? → its verdict (numbers only) · None: it reads as words"""
    if not isinstance(text, str) or _len(text) < 200:
        return None
    k = {**RUN, **limits}
    chars = _len(text)
    words = prose(text)
    size = _len(words)
    cut = size > k["tail"]
    raw = [t for t in _SPLIT.split(_tail(words, k["tail"]) if cut else words) if t]
    if len(raw) > 1 and cut:
        raw.pop(0)  # the window's first token may be cut in half (one alone stays)
    base = {"v": RUNAWAY_V, "chars": chars}

    for t in raw:  # blob: one unbroken token, a handful of characters going round
        if _len(t) < k["blob"]:
            continue
        kinds = len(set(t))
        if len(t) >= k["blob"] and kinds <= 4:
            return {**base, "why": "blob", "times": _round(len(t) / kinds)}

    toks = [_norm(t) for t in raw]
    size_of = [_len(t) + 1 for t in raw]

    run, run_chars = 1, size_of[0] if size_of else 0  # repeat: one token, again and again
    for i in range(1, len(toks)):
        if toks[i] == toks[i - 1]:
            run += 1
            run_chars += size_of[i]
            if run >= k["repeat"] and run_chars >= k["repeat_chars"]:
                return {**base, "why": "repeat", "times": _count_run(toks, i)}
        else:
            run, run_chars = 1, size_of[i]

    for p in range(2, 9):  # loop: a short phrase going round (each token equal to the one a period back)
        same = same_chars = 0
        for i in range(p, len(toks)):
            if toks[i] == toks[i - p]:
                same += 1
                same_chars += size_of[i]
                if same // p + 1 >= k["loop"] and same_chars >= k["loop_chars"]:
                    return {**base, "why": "loop", "period": p, "times": _loop_times(toks, i, p)}
            else:
                same = same_chars = 0

    if chars >= k["drift"] and len(toks) >= k["window"]:  # drift: long, and no sentences left in its tail
        w, rw = toks[-k["window"]:], raw[-k["window"]:]
        variety = len(set(w)) / len(w)
        small = sum(1 for t in w if t in _SMALL) / len(w)
        punct = sum(1 for t in rw if _END.search(t)) / len(rw)
        if variety < k["variety"] and small < k["small"] and punct < k["punct"]:
            return {**base, "why": "drift", "variety": _round(variety * 1000) / 1000, "small": _round(small * 1000) / 1000,
                    "punct": _round(punct * 1000) / 1000}
    return None


def _count_run(toks: list[str], i: int) -> int:
    a = b = i
    while a > 0 and toks[a - 1] == toks[i]:
        a -= 1
    while b + 1 < len(toks) and toks[b + 1] == toks[i]:
        b += 1
    return b - a + 1


def _loop_times(toks: list[str], i: int, p: int) -> int:
    a = b = i
    while a - p >= 0 and toks[a] == toks[a - p]:
        a -= 1
    while b + 1 < len(toks) and toks[b + 1] == toks[b + 1 - p]:
        b += 1
    return (b - a + p) // p


class Watch:
    """one reply as it grows: read again every STEP new characters and once when it is whole; a verdict stays (the page's
    runawayOf, without its memory of other replies)"""

    def __init__(self):
        self.len = 0
        self.done = False
        self.verdict: dict | None = None

    def look(self, text: str, finished: bool) -> dict | None:
        if self.verdict is not None:
            return self.verdict
        n = _len(text or "")
        if n < self.len:  # its words shrank (an edit): read fresh
            self.len, self.done = 0, False
        if not finished and n - self.len < STEP:
            return None
        if finished and self.done and n == self.len:
            return None
        self.len, self.done, self.verdict = n, finished, runaway(text)
        return self.verdict

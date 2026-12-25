"""
🌸🎙️ petal voice tags — her voice by tag (A51), the rig's twin of the page's src/lib/utils/petal-voice-tags.ts
──────────────────────────────────────────────────────────────────────────────────────────────────────────────────
Petal wraps a passage in <voice name="nova">…</voice> and that passage is read in that voice; outside any tag she
speaks her home voice (the reply's model card, else her own). the follower (utils/petal_follow.py) reads a reply as
it's written, so it must cut it exactly as the page does: the twin test runs both on a corpus and a fuzz and asks for
the same runs, parts and counts. keep the two in step: ASCII whitespace only, no IGNORECASE (the classes spell both
cases), `\\Z` where the page writes `$`.

  · forgiving: the name in any case, quotes optional (<voice name=nova>, <voice name='Nova'>, <voice="nova">,
    <VOICE NAME="NOVA"/>), a bare word too (<voice nova>)
  · never nested: a new opening tag closes the open one · an unclosed tag runs to the end of the reply · a closing
    tag with nothing open is stray (counted, dropped)
  · only outside code (``` blocks and `inline`): a tag written as code stays code
  · a half-written tag at the very end (<voi…) is held back: never spoken
  · a tag boundary is a hard sentence cut: no sentence spans two voices

pure: no I/O, no imports from OWUI.
"""

from __future__ import annotations

import re

_WS = r"[ \t\n\r\f\v]"
_OUTSIDE = re.compile(r"(```[\s\S]*?```|`[\s\S]*?`)")
_TAG = re.compile(r"<(/[ \t\n\r\f\v]*)?[Vv][Oo][Ii][Cc][Ee](?=[ \t\r\f\v=/>])([^<>\n]*)>")
_PARTIAL = re.compile(r"<(?:/[ \t\n\r\f\v]*)?[Vv](?:[Oo](?:[Ii](?:[Cc](?:[Ee](?:[ \t\r\f\v=/][^<>\n]*)?)?)?)?)?\Z")
_VALUE = r"""(?:"([^"]*)"|'([^']*)'|“([^”]*)”|‘([^’]*)’|([^ \t\n\r\f\v"'“”‘’/]+))"""
_NAME_EQ = re.compile(rf"^{_WS}*={_WS}*{_VALUE}")
_NAME_ATTR = re.compile(rf"(?:^|{_WS})[Nn][Aa][Mm][Ee]{_WS}*={_WS}*{_VALUE}")
_NAME_BARE = re.compile(r"^[ \t\n\r\f\v]+([^ \t\n\r\f\v\"'“”‘’=/]+)[ \t\n\r\f\v]*/?[ \t\n\r\f\v]*\Z")
_EDGES = re.compile(r"^[ \t\n\r\f\v]+|[ \t\n\r\f\v]+\Z")
_LEAD = re.compile(r"^[ \t\n\r\f\v]*")
_SPACE = " \t\n\r\f\v"
_KEY_RUN = re.compile(r"[ \t\n\r\f\v_\-]+")


def _value(m) -> str | None:
    if not m:
        return None
    return next((g for g in m.groups() if g is not None), None)


def tag_name(attrs: str) -> str:
    """the name a tag gives (its attributes, as written) · '' when it gives none"""
    v = _value(_NAME_EQ.search(attrs))
    if v is None:
        v = _value(_NAME_ATTR.search(attrs))
    if v is None:
        v = _value(_NAME_BARE.search(attrs))
    return _EDGES.sub("", v or "")


def runs(content: str) -> tuple[list[dict], dict]:
    """the reply cut into its voices → ([{voice: str|None, text}], {tags, unclosed, stray, partial}) · voice None is her
    home voice, '' a tag with no name"""
    counts = {"tags": 0, "unclosed": 0, "stray": 0, "partial": 0}
    out: list[dict] = []
    cur = {"voice": None, "text": ""}
    is_open = False
    segs = _OUTSIDE.split(content or "")
    for s, seg in enumerate(segs):
        if s % 2 == 1:
            cur["text"] += seg  # code: words as they are, whatever voice they sit in
            continue
        if s == len(segs) - 1:
            p = _PARTIAL.search(seg)
            if p:
                seg = seg[: p.start()]
                counts["partial"] = 1
        at = 0
        for m in _TAG.finditer(seg):
            cur["text"] += seg[at: m.start()]
            at = m.end()
            if m.group(1) is not None:
                if is_open:
                    out.append(cur)
                    cur = {"voice": None, "text": ""}
                    is_open = False
                else:
                    counts["stray"] += 1
            else:
                counts["tags"] += 1
                out.append(cur)
                cur = {"voice": tag_name(m.group(2)), "text": ""}
                is_open = True
        cur["text"] += seg[at:]
    out.append(cur)
    if is_open:
        counts["unclosed"] = 1
    return out, counts


def tag_spans(content: str) -> list[tuple[int, int]]:
    """✂️ A-MEND-b · where the tags sit that a finished reply never shows: [start, end) spans in order, the ones the
    page's voiceShown takes out (outside code; a half-written tag at the very end too) · the page's voiceTagSpans
    (positions in code points here, UTF-16 units there) · the mender (MEND_V 2) reads her words without them"""
    out: list[tuple[int, int]] = []
    if not content or "<" not in content:
        return out
    segs = _OUTSIDE.split(content)
    base = 0
    for s, seg in enumerate(segs):
        if s % 2 == 0:
            body, partial = seg, -1
            if s == len(segs) - 1:
                p = _PARTIAL.search(seg)
                if p:
                    partial, body = p.start(), seg[: p.start()]
            out.extend((base + m.start(), base + m.end()) for m in _TAG.finditer(body))
            if partial >= 0:
                out.append((base + partial, base + len(seg)))
        base += len(seg)
    return out


def tag_counts(content: str, finished: bool = True) -> dict:
    """a finished (or growing) reply's tag counts · a half-written tag left at the end of a finished reply is stray"""
    _, c = runs(content)
    return {"tags": c["tags"], "unclosed": c["unclosed"] if finished else 0,
            "stray": c["stray"] + (c["partial"] if finished else 0)}


def voice_key(name: str) -> str:
    """a voice's name as the rig matches it: case, spaces, dashes and underscores fall away ("Rose Quartz" =
    "rose-quartz" = "rose_quartz" = "RoseQuartz")"""
    return _KEY_RUN.sub("", (name or "").lower())


def voiced_parts(content: str, cut) -> list[dict]:
    """each run through the page's own sentence chain (cut), its parts carrying their voice (home runs carry none) ·
    a run's last sentence ends a paragraph only when a newline sits at its edge · chained: its tag closed the one open
    before it (a name that can't take keeps that voice; otherwise the passage before it was home) · a reply with no
    tags is cut exactly as before"""
    rs, _ = runs(content)
    if len(rs) == 1:
        return cut(rs[0]["text"])
    out: list[dict] = []
    gap = ""
    for k, run in enumerate(rs):
        ps = cut(run["text"])
        if not ps:
            gap += run["text"]
            continue
        if out:
            out[-1]["para_end"] = "\n" in gap + _LEAD.match(run["text"]).group(0)
        chained = run["voice"] is not None and k > 0 and rs[k - 1]["voice"] is not None
        for p in ps:
            if run["voice"] is None:
                out.append(p)
            else:
                out.append({**p, "voice": run["voice"], "chained": True} if chained else {**p, "voice": run["voice"]})
        gap = run["text"][len(run["text"].rstrip(_SPACE)):]
    return out

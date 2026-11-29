"""
🎙️📖 voice book — her voices by name, for the tags Petal writes (A51)
─────────────────────────────────────────────────────────────────────
a reply may hold <voice name="nova">…</voice> passages (utils/petal_voice_tags.py cuts them, the page's twin): each
sentence of a passage reaches the stream carrying the tag's name, and the stream asks the voice for it in the voice
resolved here:

  names         · the gate's GET /v1/audio/voices (id, name, aliases), matched in one form: case, spaces, dashes and
                  underscores fall away ("Rose Quartz" = "rose-quartz" = "RoseQuartz") · plus her own aliases, from
                  the Petal Voices filter's `voices` valve: a line "rose = petal" joins both names (either side may be
                  the one the gate knows)
  home          · outside any tag she speaks the reply's home voice (the model card's voice, else her own): a tag that
                  names it changes nothing (a no-op, counted)
  only hers     · always `audience: me` · a voice the gate marks as not hers (an archetype) never answers a tag: the
                  current voice continues
  the shadow    · a voice behind the veil (the filter's `shadow` valve, "shadow" until she writes her own, or the
                  gate's own mark) speaks only while Lily's open floor covers this stream (V2 · V-VEIL, read by the
                  voice's own sieve, by path): otherwise her home voice reads that passage
  never silence · an unknown name, one refused (a tag's voice is asked strict: the gate's 4xx) or one not carried: the
                  current voice continues (the voice speaking before the tag), and the trace says why

why words, on events, in her trace panel and in voice-usage.jsonl: noop · unknown · not-hers · held · refused · plain
(plain: her "all in her voice" tap: that reading ignores every tag, once)

the tally: what each reply said in which voice (sentences, seconds) and how its tags fared, numbers only: told to the
page as a `voices` event when the stream ends, and kept as one line per reply in
Petal-App-Data/petal-open-webui/voice-usage.jsonl (600) for saved chats (a temporary chat keeps nothing)
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
import re
import threading
import time
from collections import Counter
from pathlib import Path

if __package__:  # inside OWUI
    from open_webui.utils import petal_voice_tags as tags
else:  # on its own, beside its siblings (tests)
    import petal_voice_tags as tags

log = logging.getLogger(__name__)

UA = "petal-open-webui/stream"
VOICES_TTL_S = 30.0  # the gate's list, kept this long (a voice adopted on the rig answers within it)
WORDS_TTL_S = 15.0  # her valves (shadow names, aliases), read again after this
SHADOW_DEFAULT = ("shadow",)  # the filter's own seed, until she writes her `shadow` valve
FILTER_MARK = "PETAL_VOICES_FILTER = True"  # how the Petal Voices filter is known among her functions
WHYS = ("noop", "unknown", "not-hers", "held", "refused", "plain")
REFUSED = (400, 403, 404, 409, 422)  # what the gate answers a voice it won't speak (strict: never a quiet fallback)

APP = Path(os.environ.get("PETAL_APP_DATA", Path.home() / "Gardens/Documents/Petal-App-Data")).expanduser()
USAGE_FILE = APP / "petal-open-webui" / "voice-usage.jsonl"
_usage_lock = threading.Lock()

key = tags.voice_key


# ── the book ─────────────────────────────────────────────────────────────────────────────────────────────────────
def _entry(it) -> dict | None:
    """one voice as the gate lists it (whatever shape: a bare name, {id|voice_id|name}) → its marks, never more"""
    if isinstance(it, str):
        it = {"id": it, "name": it}
    if not isinstance(it, dict):
        return None
    vid = it.get("id") or it.get("voice_id") or it.get("name")
    if not isinstance(vid, str) or not vid.strip():
        return None
    al = it.get("aliases")
    aliases = [a for a in (al if isinstance(al, list) else [al] if isinstance(al, str) else []) if isinstance(a, str)]
    if isinstance(it.get("alias_of"), str):
        aliases.append(it["alias_of"])
    return {"id": vid.strip(), "name": str(it.get("name") or vid).strip(), "aliases": aliases[:32],
            "hers": it.get("hers") is not False, "archetype": it.get("archetype") is True,
            "channel": it.get("channel") is True,
            "shadow": it.get("shadow") is True or it.get("veil") is True or it.get("behind_veil") is True}


class Book:
    """her voices by name: the gate's list, her aliases, her shadow names"""

    def __init__(self, voices: list | None = None, default: str | None = None, shadow=SHADOW_DEFAULT,
                 aliases: list[list[str]] | None = None, known: bool | None = None):
        self.entries = [e for e in (_entry(v) for v in (voices or [])) if e]
        self.known = bool(self.entries) if known is None else known
        self.default = default if isinstance(default, str) and default.strip() else None
        self.by: dict[str, dict] = {}
        for e in self.entries:
            for n in (e["id"], e["name"], *e["aliases"]):
                k = key(n)
                if k:
                    self.by.setdefault(k, e)
        for group in aliases or []:  # her own: each line's names join the voice any of them already names
            hit = next((self.by[key(n)] for n in group if key(n) in self.by), None)
            for n in group:
                if hit is not None and key(n):
                    self.by.setdefault(key(n), hit)
        self.groups = [{key(n) for n in g if key(n)} for g in aliases or []]
        self.shadow = {key(n) for n in shadow if isinstance(n, str) and key(n)}

    def find(self, name: str | None) -> dict | None:
        return self.by.get(key(name or "")) if name else None

    def keys_of(self, name: str) -> set[str]:
        """every form this name goes by (the gate's names for its voice, her aliases)"""
        e = self.find(name)
        out = {key(name)} if key(name) else set()
        if e is not None:
            out |= {key(n) for n in (e["id"], e["name"], *e["aliases"]) if key(n)}
        for g in self.groups:
            if out & g:
                out |= g
        return out

    def same(self, a: str, b: str) -> bool:
        ea, eb = self.find(a), self.find(b)
        if ea is not None and eb is not None:
            return ea is eb
        return bool(self.keys_of(a) & self.keys_of(b))

    def is_shadow(self, name: str) -> bool:
        e = self.find(name)
        return (e is not None and e["shadow"]) or bool(self.keys_of(name) & self.shadow)


def choose(book: Book, tag: str | None, home: str, current: str, floor_open, refused: set[str],
           plain: bool = False) -> tuple[str, str | None]:
    """the voice a part is asked in → (voice, why it isn't the tag's own voice · None when the tag took or there was
    none) · tag None: a home part · current: the voice before this passage (the one its tag closed, else home) ·
    floor_open: a bool, or a callable read only when a shadow asks"""
    if tag is None:
        return home, None
    if plain:
        return home, "plain"
    if not tag.strip():
        return current, "unknown"  # a tag with no name
    if book.same(tag, home):
        return home, "noop"
    e = book.find(tag)
    if e is None and book.known:
        return current, "unknown"
    if e is not None and not e["hers"] and not e["archetype"]:
        return current, "not-hers"  # an unmeasured rack bake: never voiced until it's measured (hers or an archetype)
    # A51 review (lily, nov 29): archetypes are voices she listens to herself (audience: me): a tag may reach them
    if book.is_shadow(tag) and not (floor_open() if callable(floor_open) else floor_open):
        return home, "held"  # behind the veil: her own voice reads it while the floor is closed
    vid = e["id"] if e is not None else tag.strip()[:128]  # the list out of reach: asked by name, strict
    if book.keys_of(vid) & refused:
        return current, "refused"
    return vid, None


# ── what the gate lists, kept a little while ─────────────────────────────────────────────────────────────────────
_listed: dict = {"at": 0.0, "voices": None, "default": None}


async def gate_voices(session, url: str) -> tuple[list | None, str | None]:
    """the gate's /v1/audio/voices → (voices, default) · (None, None) out of reach (the last list it gave stays true
    while it blinks)"""
    import aiohttp

    now = time.monotonic()
    if _listed["voices"] is not None and now - _listed["at"] < VOICES_TTL_S:
        return _listed["voices"], _listed["default"]
    try:
        async with session.get(f"{url.rstrip('/')}/audio/voices", headers={"User-Agent": UA},
                               timeout=aiohttp.ClientTimeout(total=2.5)) as r:
            if r.status == 200:
                d = await r.json(content_type=None)
                items = d.get("voices", d.get("data")) if isinstance(d, dict) else d
                if isinstance(items, list):
                    _listed.update(at=now, voices=items,
                                   default=d.get("default") if isinstance(d, dict) and isinstance(d.get("default"), str) else None)
    except (aiohttp.ClientError, asyncio.TimeoutError, OSError, ValueError):
        pass
    return _listed["voices"], _listed["default"]


# ── her words, from the Petal Voices filter's valves ─────────────────────────────────────────────────────────────
_words: dict = {"at": 0.0, "shadow": SHADOW_DEFAULT, "aliases": []}


def split_names(text: str) -> list[str]:
    """a valve's names: one per line or comma separated · '#' starts a note"""
    out = []
    for line in (text or "").splitlines():
        line = line.split("#", 1)[0]
        out += [n.strip() for n in line.split(",") if n.strip()]
    return out


def alias_groups(voices_valve: str) -> list[list[str]]:
    """her `voices` valve's "a = b" lines (one voice by two names) → [[a, b], …]"""
    out = []
    for line in (voices_valve or "").splitlines():
        line = line.split("#", 1)[0]
        for item in line.split(","):
            names = [n.strip() for n in item.split("=") if n.strip()]
            if len(names) > 1:
                out.append(names[:8])
    return out


async def her_words(app) -> dict:
    """{shadow, aliases} from her Petal Voices filter (its saved valves over its own seed) · the seed when it isn't
    installed: the shadow stays behind the veil either way"""
    now = time.monotonic()
    if now - _words["at"] < WORDS_TTL_S:
        return _words
    shadow, aliases = SHADOW_DEFAULT, []
    try:
        from types import SimpleNamespace

        from open_webui.models.functions import Functions
        from open_webui.utils.plugin import get_function_module_from_cache

        for fn in await Functions.get_functions_by_type("filter"):
            if FILTER_MARK in (fn.content or ""):
                module, _, _ = await get_function_module_from_cache(SimpleNamespace(app=app), fn.id, function=fn)
                saved = await Functions.get_function_valves_by_id(fn.id) or {}
                v = module.Valves(**saved)
                shadow = tuple(split_names(getattr(v, "shadow", "") or ""))
                aliases = alias_groups(getattr(v, "voices", "") or "")
                break
    except Exception as e:  # her functions unreadable: the seed holds (the shadow stays behind the veil)
        log.info("🎙️ voice book: the Petal Voices filter could not be read (%s)", e.__class__.__name__)
    _words.update(at=now, shadow=shadow, aliases=aliases)
    return _words


# ── the tally: what each reply said in which voice ───────────────────────────────────────────────────────────────
class Tally:
    """per reply (message id): sentences and seconds per voice, and how each tag name fared (numbers only)"""

    def __init__(self, home: str, plain: bool = False):
        self.home, self.plain = home, plain
        self.rows: dict[str, dict] = {}

    def _row(self, mid: str) -> dict:
        r = self.rows.get(mid)
        if r is None:
            r = self.rows[mid] = {"voices": {}, "fared": {}, "sentences": 0, "seen": set()}
        return r

    def spoke(self, mid: str | None, voice: str, seconds: float, part=None) -> None:
        """a take that reached her ears · part: its (reply, idx), so a sentence told twice (near-free welfare let a
        take out early, then asked again) counts once, its seconds both times (she heard both)"""
        if not mid:
            return
        r = self._row(mid)
        v = r["voices"].setdefault(voice, {"sentences": 0, "seconds": 0.0, "tags": 0})
        if part is None or part not in r["seen"]:
            if part is not None:
                r["seen"].add(part)
            v["sentences"] += 1
            r["sentences"] += 1
        v["seconds"] = round(v["seconds"] + max(0.0, float(seconds)), 3)

    def fared(self, mid: str | None, name: str, why: str | None, voice: str) -> None:
        """how a tag name fared in this reply (its first passage decides)"""
        if mid:
            self._row(mid)["fared"].setdefault(key(name), (why, voice))

    def line(self, mid: str, text: str | None) -> dict | None:
        """one reply's numbers: per voice {sentences, seconds, tags} · tags (written) · unclosed · stray (her text) ·
        unknown · noop · not-hers · held · refused (how they fared) · plain (her one-tap reading)"""
        r = self.rows.get(mid)
        if not r or not r["sentences"]:
            return None
        voices = {v: dict(n) for v, n in r["voices"].items()}
        out = {"tags": 0, "unclosed": 0, "stray": 0, "unknown": 0, "noop": 0, "not_hers": 0, "held": 0, "refused": 0}
        if text:
            runs, c = tags.runs(text)
            out["tags"], out["unclosed"], out["stray"] = c["tags"], c["unclosed"], c["stray"] + c["partial"]
            written = Counter(key(run["voice"]) for run in runs if run["voice"] is not None)
            for name, n in written.items():
                why, voice = r["fared"].get(name, ("unspoken", None))
                if why in (None, "noop"):
                    voices.setdefault(voice, {"sentences": 0, "seconds": 0.0, "tags": 0})["tags"] += n
                    if why == "noop":
                        out["noop"] += n
                elif why in ("unknown", "held", "refused"):
                    out[why] += n
                elif why == "not-hers":
                    out["not_hers"] += n
        row = {"at": int(time.time()), "message_id": mid, "home": self.home, "voices": voices, **out}
        if self.plain:
            row["plain"] = True
        return row

    def lines(self, texts: dict[str, str]) -> list[dict]:
        return [ln for ln in (self.line(mid, texts.get(mid)) for mid in self.rows) if ln]


def record(lines: list[dict]) -> int:
    """appends her replies' numbers to voice-usage.jsonl (600, folder 700) → how many were written · never raises"""
    if not lines:
        return 0
    try:
        with _usage_lock:
            USAGE_FILE.parent.mkdir(parents=True, exist_ok=True)
            try:
                os.chmod(USAGE_FILE.parent, 0o700)
            except OSError:
                pass
            fd = os.open(USAGE_FILE, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
            with os.fdopen(fd, "a", encoding="utf-8") as f:
                for ln in lines:
                    f.write(json.dumps(ln, ensure_ascii=False, separators=(",", ":")) + "\n")
            try:
                os.chmod(USAGE_FILE, 0o600)
            except OSError:
                pass
        return len(lines)
    except OSError as e:
        log.warning("🎙️ voice usage: not kept (%s)", e.__class__.__name__)
        return 0


# ── the panel's numbers: today · 7 days · all time ───────────────────────────────────────────────────────────────
def her_day(t: float) -> str:
    """her day turns at 05:00 (a late night belongs to the evening it grew from)"""
    return time.strftime("%Y-%m-%d", time.localtime(t - 5 * 3600))


def summary(now: float | None = None, path: Path | None = None) -> dict:
    """per voice, today · 7 days · all time: sentences, seconds, replies that used it; the tag errors beside them; her
    "all in her voice" taps on their own line · a pick's siblings count apart (each its own reply)"""
    now = time.time() if now is None else now
    today = her_day(now)
    week = {her_day(now - d * 86400) for d in range(7)}
    spans = ("today", "week", "all")
    zero = lambda: {"sentences": 0, "seconds": 0.0, "replies": 0}  # noqa: E731
    voices: dict[str, dict] = {}
    seen: dict[tuple, set] = {}
    errs = {s: {"tags": 0, "unclosed": 0, "unknown": 0, "stray": 0, "noop": 0, "not_hers": 0, "held": 0, "refused": 0}
            for s in spans}
    plain = {s: {"taps": 0, "sentences": 0, "seconds": 0.0, "replies": 0} for s in spans}
    plain_seen: dict[str, set] = {s: set() for s in spans}
    lines = bad = 0
    try:
        with open(path or USAGE_FILE, encoding="utf-8") as f:
            rows = f.readlines()
    except OSError:
        rows = []
    for raw in rows:
        try:
            ln = json.loads(raw)
        except ValueError:
            bad += 1
            continue
        if not isinstance(ln, dict) or not isinstance(ln.get("voices"), dict):
            bad += 1
            continue
        lines += 1
        at = float(ln.get("at") or 0)
        day = her_day(at)
        within = [s for s, ok in (("today", day == today), ("week", day in week), ("all", True)) if ok]
        mid = str(ln.get("message_id") or "")
        if ln.get("plain") is True:
            for s in within:
                p = plain[s]
                p["taps"] += 1
                for n in ln["voices"].values():
                    if isinstance(n, dict):
                        p["sentences"] += int(n.get("sentences") or 0)
                        p["seconds"] = round(p["seconds"] + float(n.get("seconds") or 0), 3)
                plain_seen[s].add(mid)
                p["replies"] = len(plain_seen[s])
            continue
        for s in within:
            for k in errs[s]:
                v = ln.get(k)
                errs[s][k] += int(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else 0
        for name, n in ln["voices"].items():
            if not isinstance(n, dict):
                continue
            row = voices.setdefault(str(name), {s: zero() for s in spans})
            for s in within:
                row[s]["sentences"] += int(n.get("sentences") or 0)
                row[s]["seconds"] = round(row[s]["seconds"] + float(n.get("seconds") or 0), 3)
                if int(n.get("sentences") or 0) or int(n.get("tags") or 0):
                    seen.setdefault((name, s), set()).add(mid)
                    row[s]["replies"] = len(seen[(name, s)])
    order = sorted(voices, key=lambda v: (-voices[v]["all"]["seconds"], v))
    return {"v": 1, "today": today, "voices": [{"name": v, **voices[v]} for v in order], "errors": errs,
            "plain": plain, "lines": lines, "unreadable": bad}


def floor_open(group: str | None) -> bool:
    """Lily's open floor for this stream's group, as her voice's own sieve reads it (V2's file, by path) · unknown
    reads closed: the shadow waits"""
    try:
        if __package__:
            from open_webui.routers.audio import tts_sieve
        else:
            import tts_sieve
        return tts_sieve.floor_open(group) is True
    except Exception:
        return False


_SAFE_NAME = re.compile(r"[^\w .\-]+", re.U)


def shown(name: str | None) -> str | None:
    """a voice's name as the page may show it (the gate's id, never more than 64 characters)"""
    if not isinstance(name, str) or not name.strip():
        return None
    return _SAFE_NAME.sub("", name.strip())[:64] or None

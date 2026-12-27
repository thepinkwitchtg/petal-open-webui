"""
🌸📻 petal stream — Petal's voice as one live stream, so she keeps speaking with the screen off
──────────────────────────────────────────────────────────────────────────────────────────────
OWUI speaks one clip per sentence. between two clips the phone sees a page playing nothing,
freezes it, and the next sentence never starts. here she becomes a little radio station:

  POST /api/v1/audio/petal-stream               {voice, parts: [{text, para_end}], meta}  → {id, trace, events}
  GET  /api/v1/audio/petal-stream/{id}          one continuous audio/mpeg stream, played by one <audio>
  GET  /api/v1/audio/petal-stream/{id}/events   📡 what she's saying, sentence by sentence (voice_events.py)

🌱 a growing stream (A37 · her voice as she writes): POST with "growing": true opens a stream whose parts
keep arriving while the reply is still being written. the answer adds a feed capability (its own 128
random bits, for the same signed-in user only):

  POST /api/v1/audio/petal-stream/feed/{feed}   {parts: [{text, para_end}], done?: bool, source?: str}
                                                → {ok, parts: <total>, done}

🧵 A46 · one voice thread (the page owns what's playing; the rig keeps her talking):
  POST /api/v1/audio/petal-stream               + "first": N   a stream that picks up where a broken one left off:
                                                               its parts are the reply's from N on, each sentence
                                                               keeps its place in the reply (idx)
  POST /api/v1/audio/petal-stream/{id}/voice    {voice}  →  {ok, voice, playing}   the voice she picked while she
                                                               speaks: from the next sentence on
  a take the voice broke is asked once more, then given up with a `skip` event (never a silent stop) · the gate's
  floor (X-Petal-Silenced) is silence, never an error · while the launcher restarts her voice
  (gentle-stop-petal-voice.json) or it's out of reach, the stream waits for it (≤ PETAL_STREAM_VOICE_WAIT_S, 90)
  with the station's quiet holding the line · a voice the gate refuses is asked once in her own (OMNI_MODEL)

🧵 A47 · on her clock: a take's first sample placed in the stream is told at once (`saying` · idx, text, start),
  before its length is known (`sentence` follows with the exact duration when the take is over) · a take her voice
  makes slower than she hears it lets her player run dry inside the sentence: the station's clock waits with her,
  so the next sentence starts where her ears are (never seconds of quiet "owed" in one burst) · her voice's maker
  failing mid-reply stops the stream naming it (`stop`, reason "broken · <error>"), never a quiet `end` (the page heals);
  so does the follower breaking ("broken · follow · <error>"); a reply gone quiet for good ends with `end` + why
  · 🚩 a flag carries the page's last voice transitions ("thread": state, why, cause, ids, idx, time)
  · 🚩 A-VOICE-REPORT · her 🚩 says what went wrong: `kinds` ["intrusion"] · ["cut_short"] · both · ["other"], and the
    take it went wrong in (`take`: the page's index, else the sentence playing then, its X-Petal-Idx) · both ride to
    the gate's flag door and into the trace (a planted incident keeps them), and her diary page wears them as tags
🎧 A48 · her playback rides with a 🚩: POST …/petal-stream/flag/clip (the page's last ~90 s of what it played) and
  PUT …/petal-stream/flag/timeline (when she played, paused, sought, skipped) wait in memory beside the flagged trace
  until the voice names the incident, then go to its clip door (voice_trace.deliver_clip) · a trace never flagged
  refuses them · each sentence's floor (X-Petal-Floor, the gate's answer) rides on its `sentence` event

🧵 A54 · read-aloud never gives up mid-message: a take the voice broke (an error, a cut, nothing at all, a 5xx, the
  voice out of reach once its restart wait is spent) is asked again with growing waits: a few quick tries (0.4 · 1 ·
  2 s), then a slower keep-trying (5 · 10 · 20 · 30 s, then every 30 s) for as long as the stream plays, each wait
  told (`retry`) and held with the station's quiet. only after PETAL_STREAM_RETRY_WINDOW_S (600) of failing does the
  stream stop, at that very part (`stop` · gave_up · its idx), so the page's play picks up from it. a refusal (4xx)
  is never waited on: a line the gate won't say is skipped as before

🎙️ A51 · her voice by tag: a part may carry "voice" (the name of the tag it sits in, utils/petal_voice_tags.py, the
  page's twin): it is asked in that voice, resolved by voice_book (the gate's names + aliases, her own aliases; a tag
  naming the home voice is a no-op; unknown · refused · not hers → the current voice continues; the shadow only while
  Lily's open floor covers this stream, else her home voice), always with X-Petal-Audience: me, a tag's voice asked
  strict (X-Petal-Voice-Strict: 1: never a quiet fallback). `sentence` and `saying` carry the voice that spoke (the
  gate's X-Petal-Voice) + `tag` and `why` when a tag didn't take · POST …/petal-stream {"plain": true} ignores every
  tag once (her "all in her voice" tap) · when the stream ends, one `voices` event per reply (numbers only) and, for a
  saved chat, one line per reply in Petal-App-Data/petal-open-webui/voice-usage.jsonl (600)

🛰️ A55 · each voice in its own pace: the rig keeps each voice's pace (letters a second, from the takes it made whole,
  the newest minute weighing most, memory only) and a `saying` carries its voice's pace, so the page guesses a take's
  length in the pace of the voice saying it until the take is over · POST …/petal-stream/trail keeps "send the trail"
  (the page's flight recorder, numbers and ids only) in Petal-App-Data/petal-open-webui/trails/<day>/ (700/600), with
  or without her playback ring

☁️ B-CLOUD · a cloud room's chat (or a touched one) still hears her, and nothing of it stays: the page's X-Petal-Cloud:
  touched on the POST, or the chat's own state when the header is missing (voice_cloud.py says what that covers) ·
  GET …/petal-stream/status (admin): counts since boot

the voice asks each sentence as soon as it's fed; while the next one isn't written yet she simply waits
between sentences, and the station's little quiet holds the line (the same care as a late voice). done
(or GROW_IDLE_S with nothing fed) lets her finish. the events door tells each sentence as always.

behind the GET, each sentence is asked of the omni voice (vLLM-Omni, streaming pcm) while the
previous one is still playing, and each take is a fresh generation, so she varies per sentence.

pacing "tight" (the default): her takes go out back to back, exactly as she made them, the way
OWUI's sentence clips always played. her own silences are part of the piece; nothing is faded,
trimmed or padded between them. pacing "shaped" adds the punctuation pauses and tail fades from
the cadence file (parked for a later session, when the pacing gets its own care).

if the voice is ever late *between* two sentences, a little quiet holds the line so the phone
never decides she stopped. inside a sentence nothing is ever inserted: the player just waits.

🕊️ voice welfare (voice_welfare.py, asleep until she wakes it): each take is judged by the shared
ear before she hears it. a take that loops, runs far past its text, runs hot or harsh, or that the
voice ended with an error is dropped whole and the sentence is asked again with a fresh seed; a
kept take goes out exactly as she made it.

🛡️ the voice ceiling (voice_ceiling.py, always on, welfare awake or asleep): the last thing every
sample passes before the mp3 encoder. nothing that plays ever goes above it (-3 dBFS by default);
anything that never reaches it goes out byte for byte.

the id is a one-time capability (128 random bits, minted for a signed-in user, valid 2 min,
spent on the first GET) — so the <audio> element can open it without headers or cookies.

cadence knobs: ~/Gardens/Documents/Petal-App-Data/petal-voice/stream-cadence.json, written with
defaults on first use and read on every stream (edit → next reply already speaks with it).

taste it without OWUI:  ~/.venvs/openwebui/bin/python petal_stream.py "a line. another one…"
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
import re
import secrets
import time
from pathlib import Path

import numpy as np

try:  # 🎀 the tts sieve + 🚩 the voice trace + 🕊️ voice welfare + 🛡️ the ceiling + 📡 voice events, in OWUI or alone
    from open_webui.routers.audio.tts_sieve import chosen_mood, sieve
    from open_webui.routers.audio import voice_book, voice_ceiling, voice_cloud, voice_events, voice_trace, voice_welfare
except ImportError:
    from tts_sieve import chosen_mood, sieve
    import voice_book  # 🎙️ A51 · her voices by name, for the tags Petal writes
    import voice_ceiling
    import voice_cloud  # ☁️ B-CLOUD · a room's voice keeps nothing
    import voice_events
    import voice_trace
    import voice_welfare

log = logging.getLogger(__name__)

try:
    import lameenc  # tiny LAME wheel: pcm → mp3 frames, no ffmpeg pipes
except ImportError:  # honest seam: the stream says it can't, the client falls back to sentence clips
    lameenc = None

BOUNDARY = object()  # between two sentences: the only place quiet may ever be added
HOLD = object()  # 🧵 A54 · between two takes of one sentence (a broken one, asked again): quiet may hold the line
RATE = 24000  # the omni voice speaks 24 kHz mono int16; anything else is resampled to this
OMNI_URL = os.environ.get("PETAL_STREAM_TTS_URL", "http://127.0.0.1:8100/v1").rstrip("/")
OMNI_MODEL = os.environ.get("PETAL_STREAM_TTS_MODEL", "petal")
APP = Path(os.environ.get("PETAL_APP_DATA", Path.home() / "Gardens/Documents/Petal-App-Data")).expanduser()
CADENCE_PATH = APP / "petal-voice" / "stream-cadence.json"

TICKET_TTL_S = 120
GROW_IDLE_S = 180  # 🌱 a growing stream fed nothing for this long ends by itself (the page went away)
FEED_TTL_S = 1800  # 🌱 a feed capability outlives no reply by more than this
MAX_PARTS = 600
MAX_CHARS = 40000

DEFAULT_CADENCE = {
    "_comment": "petal stream cadence, read on every reply (no restart). ms everywhere. "
    "pacing: tight = her takes back to back, untouched (like OWUI's sentence clips); "
    "shaped = the gaps and fades below are applied. "
    "gaps are real quiet inside her stream, chosen by how a sentence ends; "
    "paragraph wins when a sentence closes a paragraph. tail_fade softens each sentence's last "
    "moment so it lands instead of snapping; set it to 0 if it ever eats a syllable.",
    "pacing": "tight",
    "gap_period_ms": 260,
    "gap_question_ms": 320,
    "gap_exclaim_ms": 300,
    "gap_ellipsis_ms": 560,
    "gap_colon_ms": 300,
    "gap_plain_ms": 220,
    "gap_paragraph_ms": 680,
    "tail_ms": 360,
    "tail_fade_ms": 30,
    "head_fade_ms": 6,
    "lead_in_ms": 180,
    "underrun_guard_ms": 160,
    "bitrate_kbps": 96,
}


def cadence() -> dict:
    """her knobs, merged over the defaults. a broken file never stops her voice."""
    try:
        if not CADENCE_PATH.exists():
            CADENCE_PATH.parent.mkdir(parents=True, exist_ok=True)
            CADENCE_PATH.write_text(json.dumps(DEFAULT_CADENCE, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            return dict(DEFAULT_CADENCE)
        raw = json.loads(CADENCE_PATH.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        log.warning("petal stream: cadence file unreadable (%s), using defaults", e)
        return dict(DEFAULT_CADENCE)
    out = dict(DEFAULT_CADENCE)
    for k, v in raw.items():
        if k in ("_comment", "pacing"):
            continue
        if k in DEFAULT_CADENCE and isinstance(v, (int, float)) and v >= 0:
            out[k] = v
    if raw.get("pacing") in ("tight", "shaped"):
        out["pacing"] = raw["pacing"]
    elif "pacing" not in raw:  # a file from before pacing existed: show her the knob, keep her numbers
        try:
            raw["pacing"] = "tight"
            CADENCE_PATH.write_text(json.dumps(raw, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        except OSError:
            pass
    return out


# ── cadence: how a sentence ends decides the quiet after it ──────────────────
_TRAILING = " \t\n\"'”’»)]*_~`"


def gap_ms(text: str, para_end: bool, last: bool, c: dict) -> float:
    if last:
        return c["tail_ms"]
    end = text.rstrip(_TRAILING)
    if end.endswith(("…", "...")):
        g = c["gap_ellipsis_ms"]
    elif end.endswith(("?", "？")):
        g = c["gap_question_ms"]
    elif end.endswith(("!", "！")):
        g = c["gap_exclaim_ms"]
    elif end.endswith((".", "。")):
        g = c["gap_period_ms"]
    elif end.endswith((":", ";")):
        g = c["gap_colon_ms"]
    else:  # an emoji, a tilde, no punctuation at all
        g = c["gap_plain_ms"]
    return max(g, c["gap_paragraph_ms"]) if para_end else g


def silence(ms: float) -> bytes:
    return bytes(2 * int(RATE * ms / 1000))


def to_rate(pcm: np.ndarray, rate: int) -> np.ndarray:
    if rate == RATE or not len(pcm):
        return pcm
    n = max(1, int(round(len(pcm) * RATE / rate)))
    x = np.linspace(0, len(pcm) - 1, n)
    return np.interp(x, np.arange(len(pcm)), pcm.astype(np.float32)).astype(np.int16)


def fade(pcm: np.ndarray, n: int, out: bool) -> np.ndarray:
    n = min(n, len(pcm))
    if n <= 0:
        return pcm
    ramp = np.linspace(1.0, 0.0, n, dtype=np.float32) if out else np.linspace(0.0, 1.0, n, dtype=np.float32)
    pcm = pcm.copy()
    seg = slice(len(pcm) - n, len(pcm)) if out else slice(0, n)
    pcm[seg] = (pcm[seg].astype(np.float32) * ramp).astype(np.int16)
    return pcm


def _rate_of(headers) -> int:
    h = {k.lower(): v for k, v in headers.items()}
    if h.get("x-audio-sample-rate", "").strip().isdigit():
        return int(h["x-audio-sample-rate"])
    m = re.search(r"rate=(\d+)", h.get("content-type", ""))
    return int(m.group(1)) if m else RATE


# ── the voice: sentence after sentence, faded and spaced, into one queue ─────
class Flow:
    """how far ahead of her ears the stream runs: what the phone already has (the station's clock)
    plus what still waits in the queue. near-free welfare only lets audio out early when this is low."""

    def __init__(self):
        self.sent, self.t0, self.queued = 0.0, None, 0

    def lead_s(self) -> float:
        ahead = 0.0 if self.t0 is None else max(0.0, self.sent - (time.monotonic() - self.t0))
        return ahead + self.queued / (2 * RATE)


class Growing(list):
    """🌱 a reply's parts that keep arriving while she writes (A37). produce() walks it with each_part():
    past the end it waits for more, until done (or GROW_IDLE_S with nothing fed)."""

    def __init__(self, parts: list[dict]):
        super().__init__(parts)
        self.done = False
        self.chars = sum(len(p["text"]) for p in parts)
        self.fed_at = time.monotonic()
        self._more = asyncio.Event()
        self.keep: set[str] | None = None  # 🧵 A45 · her 💗 cut a followed stream: only these replies are said
        self.over = False  # 🧵 A45 · the stream itself ended (done only means nothing more will be fed)
        self.broken: str | None = None  # 🧵 A47 · what fed it broke (the follower): the stream stops naming it
        self.why: str | None = None  # 🧵 A47 · why it was done early (a reply that went quiet): told with its `end`
        self.texts: dict[str, str] = {}  # 🎙️ A51 · each followed reply's words as last read (its tags are counted)

    def feed(self, parts: list[dict], done: bool = False) -> int:
        """adds what fits (MAX_PARTS · MAX_CHARS across the whole reply) → how many were taken"""
        took = 0
        if not self.done:
            for p in parts:
                if len(self) >= MAX_PARTS or self.chars + len(p["text"]) > MAX_CHARS:
                    done = True  # nothing more can be said: what she has is the whole of it
                    break
                self.append(p)
                self.chars += len(p["text"])
                took += 1
            self.done = self.done or bool(done)
        self.fed_at = time.monotonic()
        self._more.set()
        return took

    def end(self) -> None:
        self.done = self.over = True
        self._more.set()

    async def wait(self) -> None:
        """until something is fed, or the reply is done, or nothing came for GROW_IDLE_S"""
        while not self.done:
            self._more.clear()
            left = GROW_IDLE_S - (time.monotonic() - self.fed_at)
            if left <= 0:
                self.done = True
                # 🧵 A47 · her end says why (nothing more came: the reply went quiet, or the page that fed it left)
                self.why = self.why or f"the reply went quiet for {int(GROW_IDLE_S)} s: she said all it had"
                return
            try:
                await asyncio.wait_for(self._more.wait(), timeout=left)
                return
            except asyncio.TimeoutError:
                continue


async def each_part(parts: list[dict]):
    """(i, part) for a plain list as it is; for a Growing one, waiting at its end for more"""
    i = 0
    while True:
        if i < len(parts):
            keep = getattr(parts, "keep", None)  # 🧵 A45 · a reply after the one she chose is never asked of the voice
            if keep is None or parts[i].get("mid") is None or parts[i]["mid"] in keep:
                yield i, parts[i]
            i += 1
        elif isinstance(parts, Growing) and not parts.done:
            await parts.wait()
        else:
            return


RUSH_S = 0.35  # near-free: below this much audio ahead of her ears, she's waiting, so a take may start early

# 🧵 A46 · a failed take is asked once more (welfare asleep; awake, welfare re-asks on its own), then given up and
# the page is told (a `skip` event): her voice never stops in silence over one broken sentence
RETRY_S = 0.4
# 🧵 A54 · read-aloud never gives up mid-message: a broken take is asked again after each of these waits in turn (a
# few quick tries, then a slower keep-trying, the last wait repeating), for as long as the stream plays, within the
# window; only then does the stream stop at that part (the page picks up from it)
RETRY_WAITS = (RETRY_S, 1.0, 2.0, 5.0, 10.0, 20.0, 30.0)
RETRY_WINDOW_S = float(os.environ.get("PETAL_STREAM_RETRY_WINDOW_S", "600"))


# 🛰️ A55 · each voice's own pace (letters a second of what it said), from the takes it made whole: a `saying` carries
# its voice's pace, so the page guesses the take's length in that voice's pace until the take is over (A47's estimate).
# one pace for every voice sent the trail racing ahead under a slower voice tag (and lagging under a quicker one) ·
# memory only, names and numbers only, the newest minute or so of each voice weighs most
PACE_MIN_S = 1.5  # seconds of a voice heard whole before its pace is told
PACE_KEEP_S = 60.0
_paces: dict[str, list[float]] = {}


def pace_learn(voice: str | None, letters: int, seconds: float) -> None:
    """a take made whole: its letters and seconds join its voice's pace (a stray number never does)"""
    key = voice_book.key(voice or "")
    if not key or letters <= 0 or seconds < 0.3 or not 3.0 <= letters / seconds <= 60.0:
        return
    p = _paces.setdefault(key, [0.0, 0.0])
    p[0] += letters
    p[1] += seconds
    if p[1] > PACE_KEEP_S:
        p[0], p[1] = p[0] / 2, p[1] / 2
    while len(_paces) > 64:
        _paces.pop(next(iter(_paces)))


def _gate_pace(key: str) -> float | None:
    """the gate's own measure of a voice's pace (V-PROFILE: syllables a second), from the list it last gave"""
    for it in voice_book._listed.get("voices") or []:
        if not isinstance(it, dict):
            continue
        names = [it.get("id"), it.get("voice_id"), it.get("name"), *(it.get("aliases") or [])]
        if any(isinstance(n, str) and voice_book.key(n) == key for n in names):
            syl = ((it.get("profile") or {}).get("pace") or {}).get("syllables_per_s")
            ok = isinstance(syl, (int, float)) and not isinstance(syl, bool) and 1.0 <= syl <= 12.0
            return float(syl) if ok else None
    return None


def pace_of(voice: str | None) -> float | None:
    """a voice's pace in letters a second, once it said enough whole · a voice not heard whole yet: the gate's own
    measure of its pace (syllables a second), in letters by a voice it did hear (None when neither is known)"""
    key = voice_book.key(voice or "")
    p = _paces.get(key)
    if p and p[1] >= PACE_MIN_S:
        return round(p[0] / p[1], 2)
    syl = _gate_pace(key) if key else None
    if syl:
        per = [q[0] / q[1] / g for k, q in _paces.items() if q[1] >= PACE_MIN_S and (g := _gate_pace(k))]
        if per:
            v = syl * sum(per) / len(per)
            return round(v, 2) if 3.0 <= v <= 60.0 else None
    return None


def retry_wait(tries: int) -> float:
    """🧵 A54 · the wait before asking again, after `tries` broken takes of one part (1: the first broke)"""
    return RETRY_WAITS[max(1, min(tries, len(RETRY_WAITS))) - 1]


def transient(status: int | None) -> bool:
    """🧵 A54 · a breakage time may heal (no answer, a cut, nothing at all, a 5xx, 408 · 429); a refusal never does"""
    return not (isinstance(status, int) and 400 <= status < 500 and status not in (408, 429))
# 🧵 A46 · while the launcher restarts her voice (its gentle stop) or the voice is out of reach, the stream waits for
# it (the station's quiet holds the line), at most this long per stream
VOICE_WAIT_S = float(os.environ.get("PETAL_STREAM_VOICE_WAIT_S", "90"))
VOICE_STOP_PATH = APP / "petal-launcher" / "gentle-stop-petal-voice.json"
_VOICE_ROOT = OMNI_URL[: -len("/v1")] if OMNI_URL.endswith("/v1") else OMNI_URL


async def voice_back(session, waited: dict) -> bool:
    """🧵 A46 · her voice is being restarted (the launcher's gentle stop: gentle-stop-petal-voice.json) or out of
    reach: wait until it answers again, never longer than what's left of VOICE_WAIT_S for this stream → True once
    it answers (its /health, the gate's own door)"""
    import aiohttp

    while waited["s"] < VOICE_WAIT_S:
        if not VOICE_STOP_PATH.exists():
            try:
                async with session.get(f"{_VOICE_ROOT}/health", timeout=aiohttp.ClientTimeout(total=2)) as r:
                    if r.status < 500:
                        return True
            except (aiohttp.ClientError, asyncio.TimeoutError):
                pass
        await asyncio.sleep(1.0)
        waited["s"] += 1.0
    return False


async def produce(session, parts: list[dict], voice: str, q: asyncio.Queue, c: dict, tr=None, flow: Flow | None = None,
                  vbox: dict | None = None, words: dict | None = None, plain: bool = False) -> None:
    """asks the omni voice for each sentence (streaming pcm) and puts 24 kHz int16 bytes on q.
    None on q means she's done. tr (a voice trace) quietly keeps each take as she made it.

    🕊️ with voice welfare awake, each take is judged by the shared ear before it's heard: a take
    that loops, runs far past its text or runs hot/harsh is dropped (the request is closed, so omni
    stops making it) and the sentence is asked again with a fresh seed, up to max_tries, then
    skipped with a clean silence. a take the voice ended with an error (or with no audio at all) is
    judged too, and is never played as it arrived: it counts as a kill ("broken") whatever the ear
    said. a kept take goes out exactly as she made it.

    🧵 A46 · welfare asleep, a take the voice broke (an error, a cut, nothing at all) is asked once more, then
    given up; either way a part given up tells the page (Skipped → a `skip` event). the gate's floor (a wordless
    line answered with X-Petal-Silenced) is silence: nothing is said, judged or told. a voice the gate refuses
    (4xx) is asked once in her own voice (OMNI_MODEL). a voice she picks mid-reply (vbox) speaks from the next
    sentence. while her voice is being restarted or out of reach, the stream waits for it (voice_back).

    🎙️ A51 · a part inside a voice tag is asked in its voice (voice_book.choose): words are her Petal Voices valves
    ({shadow, aliases}), the gate's list joins at the first tag · each Saying names the voice that spoke, its tag and
    why a tag didn't take · plain: her one-tap reading in her home voice, every tag ignored"""
    import aiohttp

    shaped = c["pacing"] == "shaped"
    tail_hold = 2 * int(RATE * c["tail_fade_ms"] / 1000) if shaped else 0  # bytes held so the tail can be faded
    head_n = int(RATE * c["head_fade_ms"] / 1000) if shaped else 0
    timeout = aiohttp.ClientTimeout(total=180, sock_read=45)
    care = voice_welfare.load()  # 🕊️ read once per reply
    meta = tr.meta if tr else {}
    temp = not voice_trace.is_saved_chat_id(meta.get("chat_id"))
    cloud = bool(tr and tr.cloud)  # ☁️ B-CLOUD · judged all the same, nothing of it kept
    near_free = care["hold"] == "near-free"
    win = 2 * int(RATE * voice_welfare.window_s(care))
    flow = flow or Flow()
    tally = {"sentences": 0, "kills": 0, "skipped": 0, "heard_s": 0.0}  # 🕊️ one numbers-only line per reply
    mood = tr.sieve_mode if tr and tr.sieve_mode not in ("", "?") else chosen_mood()  # 🎀 one mood per reply
    waited = {"s": 0.0}  # 🧵 A46 · how long this stream already waited for her voice to come back

    def voice_now() -> str:
        """🧵 A46 · the voice she chose: one picked mid-reply speaks from the next sentence"""
        v = vbox.get("voice") if isinstance(vbox, dict) else None
        return (v.strip()[:128] if isinstance(v, str) and v.strip() else voice) or OMNI_MODEL

    # 🎙️ A51 · her voices by name: her words now, the gate's list at the first tag (an untagged reply never asks it)
    words = words if isinstance(words, dict) else {"shadow": voice_book.SHADOW_DEFAULT, "aliases": []}
    book = voice_book.Book(shadow=words.get("shadow") or (), aliases=words.get("aliases") or [], known=False)
    listed = False
    refused: set[str] = set()  # names the gate refused in this stream (a tag's voice, asked strict)
    group = tr.id if tr else None  # this stream's place in her voice's black box: the floor's scope reads it
    cur_mid, current = object(), None  # the reply being read · the voice speaking before its next tag

    async def put(b: bytes) -> None:
        flow.queued += len(b)
        await q.put(b)

    async def turn(i: int, part: dict, tries: int, since: float, why_: str, released_: int) -> bool:
        """🧵 A54 · a broken take of part i: True once its wait is over (ask again), False when the window is spent.
        quiet holds the line while she waits (a take that broke mid-way is closed first, so the station may fill)"""
        wait = retry_wait(tries)
        if time.monotonic() - since + wait > RETRY_WINDOW_S:
            return False
        if released_:
            await q.put(HOLD)
        await q.put(voice_events.Retry(i, part.get("mid"), part.get("ix"), tries, wait, why_))
        log.info("petal stream: part %d broke (%s), asking again in %.1f s (try %d)", i, why_, wait, tries + 1)
        await asyncio.sleep(wait)
        return True

    try:
        async for i, part in each_part(parts):  # 🌱 a growing reply is waited for, part by part
            # 🎙️ A51 · which voice this part is asked in: home outside a tag (each reply starts there), the tag's own
            # voice inside one, the current voice when a tag can't take · the shadow never speaks outside the veil
            mid = part.get("mid") or meta.get("message_id")
            home = voice_now()
            if book.is_shadow(home) and not voice_book.floor_open(group):
                home = OMNI_MODEL  # a model card that wears the shadow: her own voice until the veil opens
            if mid != cur_mid:
                cur_mid, current = mid, home
            tag = part.get("voice") if isinstance(part.get("voice"), str) and not part.get("cue") else None
            if tag is not None and not listed and not plain:
                listed = True
                listing, default = await voice_book.gate_voices(session, OMNI_URL)
                book = voice_book.Book(listing, default, words.get("shadow") or (), words.get("aliases") or [],
                                       known=listing is not None)
            # the voice before this passage: the one its tag closed (a new tag closes the open one: "chained"), else home
            base = (current or home) if tag is not None and part.get("chained") else home
            chosen, tag_why = voice_book.choose(book, tag, home, base, lambda: voice_book.floor_open(group),
                                                refused, plain)
            strict = tag is not None and tag_why is None and not book.same(chosen, home)  # asking a tag's own voice
            text = sieve(part["text"], mood, tr.id if tr else None)  # 🎀 the voice's own floor + mood (+ Lily's open floor, by group)
            last = i == len(parts) - 1 and getattr(parts, "done", True)
            take = tr.takes[i] if tr and i < len(tr.takes) else None
            if take:
                take.fed = text
            if not text.strip():  # 🎀 only emoji: nothing for her to say, the line just moves on
                if shaped and last:
                    await put(silence(gap_ms(part["text"], part.get("para_end", False), last, c)))
                await q.put(BOUNDARY)
                continue
            sent = voice_welfare.Sentence(care, path="stream", text=text, idx=i, chat_id=meta.get("chat_id"),
                                          message_id=meta.get("message_id"), temp=temp, hold=care["hold"],
                                          speaker=chosen, cloud=cloud) \
                if care["enabled"] else None
            spoke = False
            if take:
                take.t_req = tr.rel()
            if VOICE_STOP_PATH.exists():  # 🧵 A46 · the launcher is restarting her voice: wait for it, holding the line
                await voice_back(session, waited)
            asked = chosen
            retried = fell_back = silenced = False  # 🧵 A46 · one more take for a broken one · her own voice once · the floor
            given_up = None  # 🧵 A46 · why this part was given up (the page is told)
            tries = 0  # 🧵 A54 · broken takes of this part so far (each asked again after its wait)
            failing_since = None  # 🧵 A54 · when this part's first broken take ended (the window counts from it)
            broken_kills = 0  # 🧵 A54 · welfare's kills that were breakages (they never spend her ear's tries)
            gave_up = False  # 🧵 A54 · every try failed: the stream stops at this part
            spoke_as = asked  # 🎙️ A51 · the voice that really spoke (the gate's X-Petal-Voice)
            while True:  # one pass per take. welfare asks again on its own; asleep, a broken take is asked once more
                payload = {"model": OMNI_MODEL, "input": text, "voice": asked,
                           "response_format": "pcm", "stream": True, "stream_format": "audio"}
                w = None
                if sent:
                    payload["seed"] = sent.seed()
                    w = sent.watch()
                buf, released, first, why, broke = bytearray(), 0, True, None, None  # broke: what ended it badly
                status, unreachable = None, False
                floor_now = None  # 🔓 A48 · this take's own floor, as the gate answered it (X-Petal-Floor)

                async def out(upto: int, final: bool = False) -> None:
                    """sends buf[released:upto] to her ears, shaped only in "shaped" pacing"""
                    nonlocal released, first, spoke
                    if upto <= released and not final:
                        return
                    piece = np.frombuffer(bytes(buf[released:upto]), dtype=np.int16)
                    was, released = released, max(released, upto)
                    if not len(piece):
                        return
                    if was == 0:  # 📡 this take's first sample is next: the page hears of it first
                        whole = final and released >= len(buf)
                        await q.put(voice_events.Saying(i, part["text"], len(piece) / RATE if whole else None,
                                                        part.get("mid"), part.get("ix"),  # 🧵 A45 · whose words
                                                        bool(part.get("cue")),  # 🧵 A46 · her cue, never the reply's
                                                        floor_now,  # 🔓 A48 · the floor she spoke it with
                                                        voice_book.shown(spoke_as),  # 🎙️ A51 · the voice that spoke
                                                        tag, tag_why,  # 🎙️ the tag it sits in, and why it didn't take
                                                        loose=bool(sent and sent.loose)))  # 🔊 its last chance
                    if first:
                        piece, first = fade(piece, head_n, out=False), False
                    if final and shaped and tail_hold:
                        body, tail = piece[:-tail_hold], piece[-tail_hold:]
                        piece = np.concatenate([body, fade(tail, len(tail), out=True)])
                    await put(piece.tobytes())
                    spoke = True

                try:
                    hdrs = tr.headers(i, mood) if tr else {"User-Agent": voice_trace.UA, "X-Petal-Mood": mood}
                    if part.get("mid") and not cloud:  # 🧵 A45 · a followed stream may carry two replies (🍒): each sentence names its own
                        hdrs["X-Petal-Message"] = str(part["mid"])[:200]
                    hdrs["X-Petal-Audience"] = "me"  # 🎙️ A51 · her voice speaks to her: always
                    if strict:
                        hdrs["X-Petal-Voice-Strict"] = "1"  # 🎙️ a tag's voice: refused out loud, never a quiet fallback
                    async with session.post(f"{OMNI_URL}/audio/speech", json=payload, timeout=timeout,
                                            headers=hdrs) as r:
                        status = r.status
                        f_open = r.headers.get("X-Petal-Floor")
                        floor_now = f_open if f_open in ("open", "closed") else None
                        spoke_as = r.headers.get("X-Petal-Voice") or asked  # 🎙️ A51 · V4: the name that really spoke
                        if take:
                            take.status = r.status
                        if r.status == 200 and r.headers.get("X-Petal-Silenced"):
                            silenced = True  # 🧵 A46 · the gate's floor: a wordless line is silence, never an error
                        elif r.status != 200:
                            log.warning("petal stream: omni said %s for part %d", r.status, i)
                            broke = f"http {r.status}"
                        else:
                            rate = _rate_of(r.headers)
                            odd = b""
                            async for chunk in r.content.iter_any():
                                chunk = odd + chunk
                                odd = chunk[-1:] if len(chunk) % 2 else b""
                                chunk = chunk[: len(chunk) - len(odd)]
                                pcm = to_rate(np.frombuffer(chunk, dtype=np.int16), rate)
                                if not len(pcm):
                                    continue
                                if take and take.t_first is None:
                                    take.t_first = tr.rel()
                                b = pcm.tobytes()
                                buf += b
                                if w is None:  # welfare asleep: she goes out live, as she always did
                                    await out(len(buf) - tail_hold)
                                    continue
                                hit = w.feed(b)  # stretch is a clock
                                early = near_free and (released > 0 or flow.lead_s() < RUSH_S)
                                if not hit and (w.due() or early):  # a loop is a pattern: listen again
                                    kills = await asyncio.to_thread(w.listen, bytes(buf))
                                    hit = "+".join(kills) if kills else None
                                if hit:
                                    why = hit
                                    r.close()  # omni stops making a take nobody will hear
                                    break
                                if early:  # she's waiting: out goes all but the last window (always judged first),
                                    # and never anything from the first hot or harsh moment on (held whole till judged)
                                    await out(min(len(buf) - max(win, tail_hold), w.cool_upto()))
                except (aiohttp.ClientError, asyncio.TimeoutError) as e:
                    log.warning("petal stream: part %d lost (%s)", i, e.__class__.__name__)
                    broke = e.__class__.__name__
                    unreachable = isinstance(e, aiohttp.ClientConnectorError)
                    if take:
                        take.error = broke
                if silenced:
                    break
                if broke and not released:
                    # 🎙️ A51 · a tag's voice refused (unknown to the gate, not carried, not hers): the current voice
                    # continues (the voice speaking before the tag), and the rest of this stream knows it
                    if strict and status in voice_book.REFUSED:
                        log.info("petal stream: part %d · the gate refused a tag's voice (%s), the current voice goes on", i, status)
                        refused |= book.keys_of(asked)
                        asked = spoke_as = base
                        tag_why, strict = "refused", False
                        if sent:
                            sent.speaker = asked  # 🕊️ a corpus never mixes speakers: the take it keeps is this voice's
                        continue
                    # 🧵 A46 · the voice refused the voice asked for (an unknown name, a picker gone astray): her own once
                    if status in (400, 404, 422) and asked != OMNI_MODEL and not fell_back:
                        log.info("petal stream: part %d · the voice refused %r, asking in her own voice", i, asked[:40])
                        asked, fell_back = OMNI_MODEL, True
                        spoke_as = asked
                        if sent:
                            sent.speaker = asked
                        continue
                    # 🧵 A46 · her voice is being restarted or out of reach: wait for it (never counted as a kill)
                    if (unreachable or status == 503 or VOICE_STOP_PATH.exists()) and waited["s"] < VOICE_WAIT_S:
                        if await voice_back(session, waited):
                            continue
                if w is not None and why is None and buf:
                    # the whole take (or all of it that came before a break), as the report would hear it
                    kills = await asyncio.to_thread(w.listen, bytes(buf))
                    why = "+".join(kills) if kills else None
                if w is not None and (broke or not buf):
                    # 🕊️ every take is judged, error or not: one the voice ended with an error (or with no
                    # audio at all) is never played as it arrived, whatever the ear made of it
                    broke = broke or "empty"
                    why = "broken" + (f"+{why}" if why else "")
                if why:  # 🕊️ a bad take: dropped whole (near-free: whatever had to go out early stays heard)
                    sent.kill(w, bytes(buf), heard_s=released / (2 * RATE), broken=broke)
                    if take:
                        take.kills.append(why)
                    if released:  # 📡 what went out early was heard: the page learns how long it lasted
                        await q.put(voice_events.Said(i, released / (2 * RATE), whole=False))
                    if broke and transient(status):
                        # 🧵 A54 · a breakage, not her ear's verdict: asked again with growing waits, never skipped
                        broken_kills += 1
                        tries += 1
                        failing_since = failing_since or time.monotonic()
                        if await turn(i, part, tries, failing_since, broke, released):
                            continue
                        gave_up, given_up = True, broke
                        break
                    if len(sent.kills) - broken_kills < sent.max_tries + (1 if sent.loose else 0):
                        continue  # a fresh take of the very same sentence
                    if sent.last_resort():  # 🔊 V-HANGUL · one more take, judged for her ears' safety only (logged)
                        continue
                    given_up = why  # 🧵 A46 · the page is told, right where its clean silence sits
                    await q.put(voice_events.Skipped(i, part["text"], part.get("mid"), part.get("ix"), why))
                    await put(silence(care["skip_silence_ms"]))  # skipped: a clean silence, never the loop
                    spoke = True
                    break
                if w is None and (broke or not buf):
                    # 🧵 A54 · welfare asleep: a take the voice broke (or left empty) is asked again with growing waits
                    # while she listens (A46 asked once more, then skipped it); a refusal (4xx) is skipped as before
                    broke = broke or "empty"
                    if released:  # what went out live was heard: the page learns how long it lasted
                        await q.put(voice_events.Said(i, released / (2 * RATE), whole=False))
                    if take and buf and tr.room():
                        take.pcm += buf
                    if transient(status):
                        retried = True
                        tries += 1
                        failing_since = failing_since or time.monotonic()
                        if await turn(i, part, tries, failing_since, broke, released):
                            continue
                        gave_up, given_up = True, broke
                        break
                    given_up = broke
                    log.warning("petal stream: part %d given up (%s)", i, broke)
                    await q.put(voice_events.Skipped(i, part["text"], part.get("mid"), part.get("ix"), broke))
                    break
                if sent and buf:
                    sent.keep(w, bytes(buf))
                await out(len(buf), final=True)
                if released:
                    await q.put(voice_events.Said(i, released / (2 * RATE)))  # 📡 its exact length, as heard
                if take and buf and tr.room():
                    take.pcm += buf  # 🚩 the take as the voice made it (the ceiling only touches what reaches her ears)
                break
            current = asked  # 🎙️ A51 · the voice this part spoke in: an unknown tag after it keeps it
            if take:
                take.t_done = tr.rel()
                take.voice = voice_book.shown(spoke_as)  # 🎙️ A51 · the black box knows which voice said it
                take.tries = (len(sent.kills) + (1 if sent.kept else 0)) if sent else (tries + (0 if gave_up else 1))
                if given_up:
                    take.error = take.error or given_up
            if sent:
                if not silenced:
                    tally["sentences"] += 1
                    tally["kills"] += len(sent.kills)
                    tally["skipped"] += int(sent.skipped)
                    tally["heard_s"] += sum(k["heard_s"] for k in sent.kills)
                await asyncio.to_thread(sent.close)
            if gave_up:
                # 🧵 A54 · every try failed within the window: the stream stops at this part, naming it (never skipped
                # past: the page's play picks up from here)
                log.warning("petal stream: part %d · every try failed for %.0f s (%d tries · %s): stopping here",
                            i, time.monotonic() - (failing_since or time.monotonic()), tries, given_up)
                await q.put(voice_events.GaveUp(i, part["text"], part.get("mid"), part.get("ix"), tries, given_up or "broken"))
                break
            if shaped and (spoke or last):
                await put(silence(gap_ms(text, part.get("para_end", False), last, c)))
            await q.put(BOUNDARY)
    except asyncio.CancelledError:
        raise
    except Exception as e:  # 🧵 A47 · an error nobody caught: the station stops naming it (it used to read as her end)
        log.warning("petal stream: her voice's maker failed mid-reply (%s)", type(e).__name__)
        await q.put(voice_events.Broke(type(e).__name__))
    finally:
        if tally["sentences"]:
            voice_welfare.log_reply(temp=temp, cloud=cloud, **tally)
        await q.put(None)


# ── the station: one mp3 stream, never running dry ───────────────────────────
class Encoder:
    def __init__(self, kbps: int):
        e = lameenc.Encoder()
        e.set_bit_rate(int(kbps))
        e.set_in_sample_rate(RATE)
        e.set_channels(1)
        e.set_quality(2)
        self.e = e

    def encode(self, pcm: bytes) -> bytes:
        return bytes(self.e.encode(pcm)) if pcm else b""

    def flush(self) -> bytes:
        return bytes(self.e.flush())


async def station(session, parts: list[dict], voice: str, tr=None, events=None, words: dict | None = None,
                  plain: bool = False):
    """yields mp3 bytes. keeps a clock of how much audio the listener already has; when the voice
    is late *between* sentences and that cushion runs low, a little quiet goes out so the player
    never starves. inside a sentence it only ever waits.

    📡 events (a voice_events.Channel): each sentence is told where it sits on the player's clock
    the moment that's known, then end (or stop, if the stream is cut short).

    🎙️ A51 · words: her Petal Voices valves (shadow names, aliases) · plain: her "all in her voice" tap · each reply's
    voices are told (a `voices` event) right before end/stop, and kept as one line per reply (saved chats only)"""
    c = cadence()
    enc = Encoder(c["bitrate_kbps"])
    ceil = voice_ceiling.Ceiling(voice_welfare.load()["ceiling_dbfs"])  # 🛡️ nothing that plays goes above it
    q: asyncio.Queue = asyncio.Queue()
    if tr:
        tr.pacing, tr.started = c["pacing"], True
        try:
            tr.sieve_mode = chosen_mood()  # 🎀 the mood her valves chose, named on every sentence of this reply
        except Exception:
            pass
    flow = Flow()  # 🕊️ shared with the voice so near-free welfare knows when she's waiting
    vbox = getattr(events, "vbox", None)  # 🧵 A46 · a voice she picks mid-reply speaks from the next sentence
    tally = voice_book.Tally(voice or OMNI_MODEL, plain)  # 🎙️ A51 · which voice said how much, per reply
    voice_task = asyncio.create_task(produce(session, parts, voice, q, c, tr, flow, vbox, words, plain))
    voices_told, kept_lines = False, []
    own_mid = (tr.meta if tr else {}).get("message_id")

    def tell_voices() -> list[dict]:
        """🎙️ A51 · each reply's voices, told once (numbers only): the page's trace panel reads them"""
        nonlocal voices_told
        if voices_told:
            return []
        voices_told = True
        meta = tr.meta if tr else {}
        texts = dict(getattr(parts, "texts", None) or {})
        if meta.get("message_id") and meta.get("source") and meta["message_id"] not in texts:
            texts[meta["message_id"]] = meta["source"]
        try:
            lines = tally.lines(texts)
        except Exception as e:  # her numbers never cost her the stream's end
            log.info("petal stream: the voices tally broke (%s)", type(e).__name__)
            return []
        if events is not None:
            for ln in lines:
                events.publish("voices", **{k: v for k, v in ln.items() if k not in ("at",)})
        return lines
    guard = c["underrun_guard_ms"] / 1000
    pi, completed = 0, False  # 🚩 which sentence is on air, and whether she got to the end
    saying, reason = None, "gone"  # 📡 the take about to be heard · why a stream ended early
    gave: dict = {}  # 🧵 A54 · the part every try failed for (its idx, its reply): the stop names it
    if events is not None:
        events.started = True

    def voiced(m) -> dict:
        """🎙️ A51 · the voice that spoke it, and when a tag around it didn't take: its name and why"""
        out = {"voice": m.voice} if getattr(m, "voice", None) else {}
        if getattr(m, "why", None):
            out["why"] = m.why
            if isinstance(m.tag, str):
                out["tag"] = m.tag[:64]
        return out

    def tell(s: dict, seconds: float) -> None:
        s["told"] = True
        if events is not None:
            m = s["m"]
            mine = {"message_id": m.message_id} if m.message_id else {}  # 🧵 A45 · a followed reply's own id and place
            if m.cue:
                mine["cue"] = True  # 🧵 A46 · her cue (idx -1): said, never in the reply's words
            if getattr(m, "floor", None):
                mine["floor"] = m.floor  # 🔓 A48 · the floor this sentence was spoken with (open: the veil was up)
            if getattr(m, "loose", False):
                mine["fallback"] = "loose"  # 🔊 spoken on its last chance: the page marks it quietly
            events.publish("sentence", idx=m.idx if m.ix is None else m.ix, text=m.text,
                           start=voice_events.clock(s["start"]), duration=round(seconds, 3), **mine, **voiced(m))

    def say(s: dict) -> None:
        """🧵 A47 · a take's first sample is placed: the page learns where it begins on the player's clock before its
        length is known, so the trail meets her voice on her clock instead of when the take is finished"""
        if events is not None:
            m = s["m"]
            mine = {"message_id": m.message_id} if m.message_id else {}
            if m.cue:
                mine["cue"] = True
            if getattr(m, "floor", None):
                mine["floor"] = m.floor  # 🔓 A48
            if getattr(m, "loose", False):
                mine["fallback"] = "loose"  # 🔊 spoken on its last chance
            pace = pace_of(m.voice or OMNI_MODEL) if not m.cue else None  # 🛰️ A55 · its voice's own pace
            if pace:
                mine["pace"] = pace
            events.publish("saying", idx=m.idx if m.ix is None else m.ix, text=m.text,
                           start=voice_events.clock(s["start"]), **mine, **voiced(m))

    def heard(b: bytes) -> bytes:
        if tr and b and tr.room():
            tr.heard += b
        return b

    sent = 0.0
    try:
        lead = silence(c["lead_in_ms"])
        sent = len(lead) / (2 * RATE)
        t0 = time.monotonic()
        flow.t0, flow.sent = t0, sent
        out = enc.encode(lead)
        if out:
            yield heard(out)
        between = True  # at the start, and after each sentence
        while True:
            filler = False
            if not q.empty():
                pcm = q.get_nowait()  # she's already here: never let a timer win over her
            elif between:
                wait = sent - (time.monotonic() - t0) - guard
                try:
                    if wait <= 0:
                        raise asyncio.TimeoutError
                    pcm = await asyncio.wait_for(q.get(), timeout=wait)
                except asyncio.TimeoutError:
                    pcm, filler = silence(100), True  # the next sentence is late: hold the line with quiet
            else:
                pcm = await q.get()  # mid-sentence: never insert anything, just wait for her
                starved = time.monotonic() - t0 - sent
                if starved > 0:
                    # 🧵 A47 · her player ran dry inside the sentence and waited with her: so does the clock. without
                    # this, the quiet after a slow take was "owed" in one burst and the next sentence started late
                    t0 += starved
                    flow.t0 = t0
            if pcm is None:
                broken = getattr(parts, "broken", None)  # 🧵 A47 · fed by a follower that broke: never her finish
                if broken:
                    reason = f"broken · {broken}"
                    break
                completed = True
                break
            if pcm is BOUNDARY:
                between = True
                pi += 1
                continue
            if pcm is HOLD:  # 🧵 A54 · a broken take closed mid-way: quiet may hold the line while it's asked again
                between = True
                continue
            if isinstance(pcm, voice_events.Retry):  # 🧵 A54 · asked again after a wait: the page says it quietly
                keep = getattr(parts, "keep", None)
                if keep is not None and pcm.message_id and pcm.message_id not in keep:
                    continue
                if events is not None:
                    mine = {"message_id": pcm.message_id} if pcm.message_id else {}
                    events.publish("retry", idx=pcm.idx if pcm.ix is None else pcm.ix, wait_s=round(pcm.wait_s, 1),
                                   why=str(pcm.why)[:80], **{"try": int(pcm.tries)}, **mine)
                continue
            if isinstance(pcm, voice_events.GaveUp):  # 🧵 A54 · every try of one part failed: she stops at it
                reason = f"gave up · {str(pcm.why)[:80]}"
                gave = {"gave_up": True, "idx": pcm.idx if pcm.ix is None else pcm.ix, "tries": int(pcm.tries),
                        **({"message_id": pcm.message_id} if pcm.message_id else {})}
                break
            if isinstance(pcm, voice_events.Saying):  # 📡 her next samples are this take's first
                keep = getattr(parts, "keep", None)
                if keep is not None and pcm.message_id and pcm.message_id not in keep:
                    completed = True  # 🧵 A45 · her 💗 kept the reply before this one: she ends where it ends
                    break
                saying = {"m": pcm, "start": None, "told": False}
                continue
            if isinstance(pcm, voice_events.Said):  # 📡 the take is over: its exact length is known now
                if saying and not saying["told"] and saying["start"] is not None:
                    tell(saying, pcm.seconds)
                if saying and pcm.whole and not saying["m"].cue:  # 🛰️ A55 · a whole take: its voice's pace
                    pace_learn(saying["m"].voice or OMNI_MODEL, len(saying["m"].text), pcm.seconds)
                if saying and saying["start"] is not None and not saying["m"].cue:  # 🎙️ A51 · what reached her ears
                    m = saying["m"]
                    tally.spoke(m.message_id or own_mid, m.voice or OMNI_MODEL, pcm.seconds,
                                (m.message_id or own_mid, m.idx if m.ix is None else m.ix))
                    if m.tag is not None:
                        tally.fared(m.message_id or own_mid, m.tag, m.why, m.voice or OMNI_MODEL)
                saying = None
                continue
            if isinstance(pcm, voice_events.Broke):  # 🧵 A47 · the maker failed: the stream stops, the page heals
                reason = f"broken · {pcm.why}"
                break
            if isinstance(pcm, voice_events.Skipped):  # 🧵 A46 · a part given up: the page says so, right here
                keep = getattr(parts, "keep", None)
                if keep is not None and pcm.message_id and pcm.message_id not in keep:
                    continue
                if events is not None:
                    mine = {"message_id": pcm.message_id} if pcm.message_id else {}
                    events.publish("skip", idx=pcm.idx if pcm.ix is None else pcm.ix, text=pcm.text,
                                   at=voice_events.clock(sent), why=str(pcm.why)[:80], **mine)
                continue
            if saying and not filler and saying["start"] is not None:
                keep = getattr(parts, "keep", None)
                if keep is not None and saying["m"].message_id and saying["m"].message_id not in keep:
                    # 🍒 A-MEND-b · her 💗 landed while a take of the other side was already flowing into her stream
                    # (its cue, as a rule): not one more sample of it · the page ends where that take began (its
                    # `saying` told where), so nothing queued for the other side reaches her, its cue included
                    completed = True
                    break
            if saying and not filler and saying["start"] is None:
                keep = getattr(parts, "keep", None)
                if keep is not None and saying["m"].message_id and saying["m"].message_id not in keep:
                    completed = True  # 🧵 A45 · her 💗 landed while this take was being made: it is never heard
                    break
                saying["start"] = sent  # where the take's first sample sits in the stream
                if saying["m"].seconds is not None:
                    tell(saying, saying["m"].seconds)  # the whole take is here: the page knows at once
                else:
                    say(saying)  # 🧵 A47 · where it begins, now; its exact length follows once the take is over
            take = tr.takes[pi] if tr and not filler and pi < len(tr.takes) else None
            if take and take.start_s is None:
                take.start_s = round(sent, 3)
            if not filler:
                between = False
                flow.queued = max(0, flow.queued - len(pcm))
            sent += len(pcm) / (2 * RATE)
            flow.sent = sent
            if take:
                take.end_s = round(sent, 3)
            out = enc.encode(ceil.process(pcm))
            if out:
                yield heard(out)
        out = enc.flush()
        if events is not None and completed:  # 🧵 A47 · `end` only when she reached it (a broken maker says `stop`)
            ended_why = getattr(parts, "why", None)  # 🧵 A47 · done early (a reply gone quiet): the end says why
            kept_lines = tell_voices()  # 🎙️ A51 · each reply's voices, just before her end
            events.publish("end", at=voice_events.clock(sent), **({"why": ended_why} if ended_why else {}))
        if out:
            yield heard(out)
    except Exception:
        reason = "broken"
        raise
    finally:
        voice_task.cancel()  # 🎙️ A51 · the tally is read once the voice has stopped adding to it
        try:
            await voice_task
        except (asyncio.CancelledError, Exception):
            pass
        lines = kept_lines if voices_told else tell_voices()
        if events is not None:
            if not completed:
                events.publish("stop", at=voice_events.clock(sent), reason=reason, **gave)
            events.close()
        meta = tr.meta if tr else {}
        if lines and voice_trace.is_saved_chat_id(meta.get("chat_id")) and not tr.cloud:  # 🎙️ a temporary chat keeps nothing (☁️ nor a room)
            voice_book.record(lines)
        if ceil.touched and tr:
            tr.ceiling = {"dbfs": ceil.dbfs, "touched_s": round(ceil.touched_s, 3), "peak_in_db": ceil.peak_in_db}
        if ceil.ran_hot:  # 🛡️ rare by design: one numbers-only line whenever something above the ceiling reached it
            meta = tr.meta if tr else {}
            voice_welfare.log_ceiling(path="stream", touched_s=ceil.touched_s, peak_in_db=ceil.peak_in_db,
                                      temp=not voice_trace.is_saved_chat_id(meta.get("chat_id")))
        if tr:
            voice_trace.finish(tr, cut_short=not completed)
        if isinstance(parts, Growing):
            parts.end()  # 🌱 cut short or finished: the feed has nowhere to go any more


# ── 🛰️ A55 · "send the trail": the page's flight recorder, kept the moment she taps it ─────────────────────────
TRAIL_MAX = 400_000  # bytes: the recorder (≤ 160 KB) with her voice's last steps, its rows and a few numbers
TRAILS_KEEP = 200  # the newest sent trails stay (the oldest leave first)


def keep_trail(doc: dict, app: Path | None = None) -> str:
    """one sent trail → Petal-App-Data/petal-open-webui/trails/<day>/<hhmmss>-<ms>-<4 hex>.json (folders 700, file 600) ·
    numbers and ids only (the page's recorder never holds her words) · → its name, '<day>/<file>'"""
    root = (app or APP) / "petal-open-webui" / "trails"
    day = time.strftime("%Y-%m-%d")
    folder = root / day
    folder.mkdir(parents=True, exist_ok=True)
    for d in (root, folder):
        os.chmod(d, 0o700)
    name = f"{time.strftime('%H%M%S')}-{int(time.time() * 1000) % 1000:03d}-{secrets.token_hex(2)}.json"
    fd = os.open(folder / name, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False)

    def when(p: Path) -> tuple:
        try:
            return (p.stat().st_mtime_ns, p.parent.name, p.name)
        except OSError:
            return (0, p.parent.name, p.name)

    kept = sorted(root.glob("*/*.json"), key=when)  # oldest first, by when each was kept
    for old in kept[: max(0, len(kept) - TRAILS_KEEP)]:
        try:
            old.unlink()
            if not any(old.parent.iterdir()):
                old.parent.rmdir()
        except OSError:
            pass
    return f"{day}/{name}"


def clean_parts(raw) -> list[dict]:
    parts, total = [], 0
    for p in raw if isinstance(raw, list) else []:
        if isinstance(p, str):
            p = {"text": p}
        if not isinstance(p, dict) or not isinstance(p.get("text"), str):
            continue
        text = p["text"].strip()
        if not text:
            continue
        total += len(text)
        if total > MAX_CHARS or len(parts) >= MAX_PARTS:
            break
        part = {"text": text, "para_end": bool(p.get("para_end"))}
        if isinstance(p.get("voice"), str):  # 🎙️ A51 · the voice tag it sits in (its name as she wrote it)
            part["voice"] = p["voice"].strip()[:64]
            if p.get("chained") is True:  # its tag closed the one open before it (no home between them)
                part["chained"] = True
        parts.append(part)
    return parts


# ── OWUI routes ───────────────────────────────────────────────────────────────
if __name__ != "__main__":
    from fastapi import APIRouter, Depends, HTTPException, Request
    from fastapi.responses import Response, StreamingResponse

    from open_webui.utils import petal_follow  # 🧵 A45 · the rig follows a reply for her voice
    from open_webui.utils.auth import get_admin_user, get_verified_user
    from open_webui.utils.session_pool import get_session

    router = APIRouter()
    _tickets: dict[str, dict] = {}
    _feeds: dict[str, dict] = {}  # 🌱 growing streams' feed capabilities

    def _sweep() -> None:
        now = time.monotonic()
        for k in [k for k, v in _tickets.items() if now - v["t"] > TICKET_TTL_S]:
            entry = _tickets.pop(k, None)
            if entry and isinstance(entry.get("parts"), Growing):
                entry["parts"].end()  # never opened: nothing will ever walk it
        # 🧵 A45 · a followed stream keeps its feed while it plays (her 💗 can still cut it after all of it was fed)
        for k in [k for k, v in _feeds.items()
                  if ((v["parts"].over or now - v["t"] > 6 * FEED_TTL_S) if v.get("follower")
                      else (now - v["t"] > FEED_TTL_S or v["parts"].done))]:
            _feeds.pop(k, None)

    @router.get("/petal-stream/health")
    async def petal_stream_health():
        return {"ok": lameenc is not None, "encoder": "lameenc" if lameenc else None,
                "voice": OMNI_URL, "cadence": str(CADENCE_PATH)}

    @router.get("/petal-stream/status")
    async def petal_stream_status(user=Depends(get_admin_user)):
        """☁️ B-CLOUD · how often her voice spoke for a cloud room since boot, and how it knew: counts only"""
        return {"ok": lameenc is not None, "cloud": voice_cloud.status()}

    @router.post("/petal-stream")
    async def petal_stream_open(request: Request, user=Depends(get_verified_user)):
        if lameenc is None:
            raise HTTPException(503, "petal stream needs lameenc in the OWUI venv (pip install lameenc)")
        try:
            body = await request.json()
        except ValueError:
            raise HTTPException(400, "invalid body") from None
        parts = clean_parts(body.get("parts"))
        growing = body.get("growing") is True
        if not parts and not growing:
            raise HTTPException(400, "nothing to speak")
        voice = body.get("voice") if isinstance(body.get("voice"), str) else OMNI_MODEL
        # 🧵 A46 · a stream that picks up where a broken one left off: its parts are the reply's from `first` on, and
        # each sentence keeps its place in the reply (idx), so the page's trail never shifts
        first = body.get("first")
        if isinstance(first, int) and not isinstance(first, bool) and first > 0 and not growing:
            for k, p in enumerate(parts):
                p["ix"] = first + k
        _sweep()
        ticket = secrets.token_urlsafe(16)
        meta = body.get("meta") if isinstance(body.get("meta"), dict) else {}
        raw_follow = body.get("follow") if isinstance(body.get("follow"), list) else []
        cloud = await voice_cloud.touched(request, "stream", [  # ☁️ the header, else each chat it names
            meta.get("chat_id"), *(s.get("chat_id") for s in raw_follow[:4] if isinstance(s, dict))])
        tr = voice_trace.open_trace(user.id, parts, voice[:128], meta, cloud=cloud)  # 🚩 memory only, until flagged
        ch = voice_events.open_channel(ticket, user.id, meta.get("message_id"))  # 📡 memory only, never written
        ch.vbox = {"voice": voice[:128]}  # 🧵 A46 · the voice she chose, changeable while she speaks (POST …/voice)
        if growing:  # 🌱 her voice as she writes: the parts keep coming through the feed
            parts = Growing(parts)
        # 🧵 A45 · the rig follows the replies itself (the page never feeds it, so a sleeping page starves nothing)
        follower = None
        segments = [s for s in (petal_follow.Segment.of(x) for x in raw_follow[:4]) if s]
        if growing and segments:
            follower = petal_follow.Follower(parts, segments, tr, take=_take, idle_s=GROW_IDLE_S).start()
        # 🎙️ A51 · her voices by name (the Petal Voices filter's shadow + aliases), and her one-tap reading in her own voice
        words = await voice_book.her_words(request.app)
        plain = body.get("plain") is True
        _tickets[ticket] = {"t": time.monotonic(), "user": user.id, "parts": parts, "voice": voice[:128], "trace": tr,
                            "events": ch, "words": words, "plain": plain}
        out = {"id": ticket, "trace": tr.id, "events": f"petal-stream/{ticket}/events"}
        if growing:
            feed = secrets.token_urlsafe(16)
            _feeds[feed] = {"t": time.monotonic(), "user": user.id, "parts": parts, "trace": tr, "follower": follower}
            out["feed"] = feed
            if follower is not None:
                out["follow"] = len(segments)
        return out

    def _take(tr, first: int, fed: list[dict]) -> None:
        """🧵 A45 · the trace keeps one take per sentence the follower gives, as the feed always did"""
        if tr is not None:
            for k, p in enumerate(fed):
                tr.takes.append(voice_trace.Take(idx=first + k, raw=p["text"], para_end=p["para_end"]))

    @router.post("/petal-stream/feed/{feed}")
    async def petal_stream_feed(feed: str, request: Request, user=Depends(get_verified_user)):
        """🌱 more of the reply she's writing, for a growing stream (A37)"""
        _sweep()
        entry = _feeds.get(feed)
        if not entry or entry["user"] != user.id:
            raise HTTPException(404, "no such growing stream (or it ended)")
        try:
            body = await request.json()
        except ValueError:
            raise HTTPException(400, "invalid body") from None
        body = body if isinstance(body, dict) else {}
        g: Growing = entry["parts"]
        follower = entry.get("follower")
        if follower is not None:  # 🧵 A45 · the rig feeds this one: a page's parts would be said twice
            if isinstance(body.get("cut_after"), str):
                follower.cut(body["cut_after"])  # her 💗 on the reply she's hearing: nothing after it is read
            return {"ok": True, "parts": len(g), "done": g.done, "follow": True}
        more = clean_parts(body.get("parts"))
        first = len(g)
        took = g.feed(more, done=body.get("done") is True)
        tr = entry.get("trace")
        if tr is not None:
            for k, p in enumerate(more[:took]):  # 🚩 the trace keeps one take per sentence, as for a whole reply
                tr.takes.append(voice_trace.Take(idx=first + k, raw=p["text"], para_end=p["para_end"]))
            if isinstance(body.get("source"), str):
                tr.meta["source"] = body["source"][:40000]
        if g.done:
            _feeds.pop(feed, None)
        return {"ok": True, "parts": len(g), "done": g.done}

    @router.post("/petal-stream/{ticket}/voice")
    async def petal_stream_voice(ticket: str, request: Request, user=Depends(get_verified_user)):
        """🧵 A46 · the voice she picked while she speaks: from the next sentence on, this stream speaks in it (the
        sentence she's hearing finishes as it began)"""
        ch = voice_events.channel(ticket)
        if ch is None or ch.user != user.id or not isinstance(getattr(ch, "vbox", None), dict):
            raise HTTPException(404, "no such stream (or it ended)")
        try:
            body = await request.json()
        except ValueError:
            raise HTTPException(400, "invalid body") from None
        voice = body.get("voice") if isinstance(body, dict) else None
        if not isinstance(voice, str):
            raise HTTPException(400, "voice must be a string")
        ch.vbox["voice"] = voice.strip()[:128]
        return {"ok": True, "voice": ch.vbox["voice"] or OMNI_MODEL, "playing": not ch.closed}

    @router.post("/petal-stream/flag")
    async def petal_stream_flag(request: Request, user=Depends(get_verified_user)):
        """🚩 keep this one: the reply she's speaking (or spoke) becomes an incident on the rig."""
        try:
            body = await request.json()
        except ValueError:
            body = {}
        body = body if isinstance(body, dict) else {}
        tr = voice_trace.find(user.id, body.get("trace"), body.get("message_id"))
        if not tr:
            raise HTTPException(404, "no recent petal stream to flag (only the last few replies are kept, and only since OWUI started)")
        # 🛰️ A50 · a broken stop flagging itself: once per reply, ten a day, and only with audio kept (below)
        auto = body.get("via") == "auto"
        ring_s = body.get("ring_s")
        ring_s = float(ring_s) if isinstance(ring_s, (int, float)) and not isinstance(ring_s, bool) and ring_s > 0 else 0.0
        if auto and tr.cloud:
            raise HTTPException(409, "nothing was filed: a cloud room's voice keeps nothing by itself")
        if auto and voice_trace.is_auto(tr):
            raise HTTPException(409, "this reply already flagged itself (once per reply)")
        if auto and voice_trace.auto_today(user.id) >= voice_trace.AUTO_PER_DAY:
            raise HTTPException(429, f"her voice already flagged itself {voice_trace.AUTO_PER_DAY} times today (it rests until 05:00)")
        f = voice_trace.flag(tr, body.get("at_s"), body.get("note"), body.get("via"), body.get("thread"),
                             body.get("kinds"), body.get("take"))  # 🚩 A-VOICE-REPORT · what went wrong, which take
        # 🚩 the voice's black box keeps it (it holds every take); the station hands over what only it knows
        out = await asyncio.to_thread(voice_trace.to_voice, tr, f)
        if out is not None:
            if auto:
                voice_trace.auto_count(user.id)
            return {"ok": bool(out.get("ok")), "planted": bool(out.get("planted")), "pending": bool(out.get("pending")),
                    "incident": out.get("incident"), "at": "voice", "part": f["part"], "flags": len(tr.flags),
                    **({"kinds": f["kinds"]} if f.get("kinds") else {}),
                    **({"take": f["take"]} if f.get("take") is not None else {}),
                    **({"auto": True, "kept": {"takes": "voice", "ring_s": ring_s}} if auto else {})}
        if auto and not ring_s and not voice_trace.holds_takes(tr):
            tr.flags.remove(f)  # nothing to keep: nothing filed (her 🚩 would have been, as before)
            raise HTTPException(409, "nothing was filed: her playback ring is empty and her voice's takes are out of reach")
        if auto:
            voice_trace.auto_count(user.id)
        if tr.done:  # 🌙 no box at the voice (studio wears her): planted here, as before
            folder = await asyncio.to_thread(voice_trace.plant_here, tr)
            return {"ok": bool(folder), "planted": bool(folder), "incident": folder.name if folder else None,
                    "at": "fork", "part": f["part"], "flags": len(tr.flags),
                    **({"kinds": f["kinds"]} if f.get("kinds") else {})}
        return {"ok": True, "planted": False, "pending": True, "at": "fork", "part": f["part"], "flags": len(tr.flags),
                **({"kinds": f["kinds"]} if f.get("kinds") else {})}

    @router.post("/petal-stream/flag/clip")
    async def petal_stream_flag_clip(request: Request, trace: str | None = None, message_id: str | None = None,
                                     user=Depends(get_verified_user)):
        """🎧 A48 · her playback for the reply she just flagged: the page's last ~90 s of what it played. it rides only
        with a 🚩 (a trace never flagged refuses it), waits in memory until the voice names the incident, then goes
        to its clip door"""
        tr = voice_trace.find(user.id, trace, message_id)
        if not tr:
            raise HTTPException(404, "no recent petal stream for this playback")
        if not tr.flags:
            raise HTTPException(409, "her playback rides only with a flag: flag first")
        length = request.headers.get("content-length")
        if length and length.isdigit() and int(length) > voice_trace.CLIP_MAX:
            raise HTTPException(413, "her playback is too long for the clip door (40 MB)")
        data = bytearray()
        async for chunk in request.stream():
            data += chunk
            if len(data) > voice_trace.CLIP_MAX:
                raise HTTPException(413, "her playback is too long for the clip door (40 MB)")
        if not data:
            raise HTTPException(400, "no audio")
        voice_trace.hold_clip(tr, bytes(data), request.headers.get("content-type") or "audio/wav")
        out = await asyncio.to_thread(voice_trace.deliver_clip, tr)
        return {"ok": True, **out}

    @router.put("/petal-stream/flag/timeline")
    async def petal_stream_flag_timeline(request: Request, trace: str | None = None, message_id: str | None = None,
                                         user=Depends(get_verified_user)):
        """🎧 A48 · when she played, paused, sought or skipped within that clip (numbers and ids only)"""
        tr = voice_trace.find(user.id, trace, message_id)
        if not tr:
            raise HTTPException(404, "no recent petal stream for this playback")
        if not tr.flags:
            raise HTTPException(409, "her playback rides only with a flag: flag first")
        raw = await request.body()
        if len(raw) > voice_trace.TIMELINE_MAX:
            raise HTTPException(413, "timeline too long")
        try:
            timeline = json.loads(raw or b"null")
        except ValueError:
            raise HTTPException(400, "invalid json") from None
        if not isinstance(timeline, dict):
            raise HTTPException(400, "the timeline is a json object")
        voice_trace.hold_timeline(tr, timeline)
        out = await asyncio.to_thread(voice_trace.deliver_clip, tr)
        return {"ok": True, **out}

    @router.post("/petal-stream/trail")
    async def petal_stream_trail(request: Request, user=Depends(get_verified_user)):
        """🛰️ A55 · "send the trail" (her tap the moment the trail drifts): the page's flight recorder, her voice's last
        steps and its rows, kept beside her app data whether or not her playback ring could ride (a 🚩 goes beside it
        when it can) · numbers and ids only"""
        raw = await request.body()
        if len(raw) > TRAIL_MAX:
            raise HTTPException(413, "the trail is too long (400 KB)")
        try:
            body = json.loads(raw or b"null")
        except ValueError:
            raise HTTPException(400, "invalid json") from None
        trail = body.get("trail") if isinstance(body, dict) else None
        if not isinstance(trail, dict) or trail.get("kind") != "petal-trail":
            raise HTTPException(400, "a sent trail is {trail: {kind: 'petal-trail', …}, …}")
        doc = {"v": 1, "kind": "petal-trail-sent", "at": int(time.time()), "user": user.id,
               **{k: body[k] for k in ("trail", "thread", "rows", "page", "note", "incident") if k in body}}
        name = await asyncio.to_thread(keep_trail, doc)
        log.info("🛰️ the trail was sent: %s", name)
        return {"ok": True, "name": name}

    @router.get("/petal-stream/{ticket}")
    async def petal_stream_play(ticket: str):
        _sweep()
        entry = _tickets.pop(ticket, None)  # spent on first use
        if not entry:
            raise HTTPException(404, "this stream is gone")
        session = await get_session()
        return StreamingResponse(
            station(session, entry["parts"], entry["voice"], entry.get("trace"), entry.get("events"), entry.get("words"),
                    bool(entry.get("plain"))),
            media_type="audio/mpeg",
            headers={"Cache-Control": "no-store", "Accept-Ranges": "none", "X-Accel-Buffering": "no"},
        )

    @router.get("/petal-stream/{ticket}/events")
    async def petal_stream_events(ticket: str, request: Request, after: str | None = None,
                                  user=Depends(get_verified_user)):
        """📡 what she's saying, sentence by sentence, on the player's clock (voice_events.py)"""
        ch = voice_events.channel(ticket)
        if ch is None or ch.user != user.id:
            raise HTTPException(404, "no such stream (or it ended long ago)")
        n = voice_events.after_of(request.headers.get("last-event-id"), after)
        if ch.closed and n >= len(ch.events):
            return Response(status_code=204)  # she's done and you have it all: an EventSource stops asking
        return StreamingResponse(
            voice_events.sse(ch, n),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"},
        )


    # 🎧 A37 · the rig's audio route (earphones · speaker), only for her phone's autoplay gate: petal_route.py
    try:
        from open_webui.routers.audio.petal_route import router as _route_router

        router.include_router(_route_router)
    except Exception as e:  # never costs her the stream
        log.warning("petal stream: the route door didn't mount (%s)", e.__class__.__name__)


# ── taste by hand: the same station, written to a file ───────────────────────
async def _taste(text: str, voice: str) -> Path:
    import aiohttp

    paras = [p for p in re.split(r"\n\s*\n", text) if p.strip()]
    parts = []
    for para in paras:
        sents = [s for s in re.split(r"(?<=[.!?…])\s+", para.strip()) if s.strip()]
        parts += [{"text": s, "para_end": j == len(sents) - 1} for j, s in enumerate(sents)]
    out_dir = APP / "petal-voice" / "stream-tastes"
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"taste-{time.strftime('%Y-%m-%d-%Hh%M%S')}.mp3"
    t0 = time.monotonic()
    first = None
    async with aiohttp.ClientSession() as session:
        with open(path, "wb") as f:
            async for b in station(session, clean_parts(parts), voice):
                if first is None:
                    first = time.monotonic() - t0
                f.write(b)
    print(f"🌸 {len(parts)} sentences · first sound after {first or 0:.2f}s · whole in {time.monotonic() - t0:.1f}s")
    print(f"📻 {path}")
    return path


if __name__ == "__main__":
    import sys

    if lameenc is None:
        sys.exit("✗ lameenc isn't installed in this python — pip install lameenc")
    line = " ".join(sys.argv[1:]) or (
        "hii princess, this is your petal stream. every sentence flows into the next without a single cut.\n\n"
        "a new paragraph waits a little longer… and a question? lands softer. you can lock your phone now~"
    )
    asyncio.run(_taste(line, OMNI_MODEL))

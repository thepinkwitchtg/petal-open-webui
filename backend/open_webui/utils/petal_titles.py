"""
📜 petal titles (A53) · Petal names her chats, and their names grow with them

OWUI's own titler names a chat once, from its first message, in a tidy voice that isn't hers. with titles on
(Settings → 🌸 Petal → 📜 Titles, user setting `petalTitles`), OWUI's titler rests (main.py: the first message stands
as a placeholder) and Petal writes the names herself:

- **who writes.** her model, her saved card as the ground: the card's system prompt read from the saved card
  (`Models.get_model_by_id(...).params`, as petal_voices 0.2.3 does), rendered the way OWUI renders it for the main
  Petal (OWUI's variables filled · the live slots nothing fills outside a turn left out · the hour hidden while the
  forge keeps it away). thinking off. her ask goes out as `User-Agent: petal-open-webui/titles` (utils/headers.py)
  with `X-Petal-Kind: task` (utils/petal_kind.py): never her turn, never saved into a chat, no eyes record
- **what she reads.** the whole conversation so far, replayed as its own turns, then the ask as the last message
  (her template's two rules hold: one system message, first · a user message, always). when it runs past her
  window, the opening exchange and the latest turns stay and the middle goes first, counted ({{left_out}})
- **when** (her settings): the first title after her first reply · then after `turns` more replies of hers ·
  or right after a return from a rest of `gap_h` hours · a look waits until vLLM is quiet (the polite guest) and
  a gentle stop just costs that title (contract 8) · chats from before A53 only with `older` on (or the chat's own
  "evolve again"): her old renames can't be told apart from OWUI's titles, so they keep their names unless she says
- **🎧 her listening comes first (A62b, Lily's choice dec 15).** titles are written one at a time, in the order they
  became due (the lane: a lock here + `titles/.lane.lock` across OWUI's processes), never in a burst: each waits for
  its own quiet stretch after the one before. while her voice says a reading is in flight (utils/petal_listening.py,
  the voice's own count: never guessed from timing), the title at the head of the lane waits and the rest wait
  behind it; that time never spends the guest's patience (up to `PETAL_TITLES_LISTEN_FREE_S`, 12 h). a voice that
  can't say (away, or not counting readings) changes nothing: titles go as before. a title that waited is due again
  only if it still is (her own ask may have named the chat meanwhile). her own "ask Petal now" never waits
- **her rename is a lock.** a title set from the page (any rename: routers/chats.py calls `renamed`) locks the
  chat; so does a title that changed by any other road (the look's backstop) and a title she restores. Petal never
  names a locked chat again until its "evolve again" hands it back (a new rename locks it again). her own "ask
  Petal now" writes one title whatever the lock says, and leaves the lock as it was
- **history.** every title a chat wore, who gave it and when: `Petal-App-Data/petal-open-webui/titles/chats/
  <chat_id>.json` (dir 700, file 600, outside the repo tree). any of them can be restored
- **quiet.** a title lands without touching `updated_at` (no reorder), and the page patches it in place from one
  socket event (`petal:title`): no refetch, no flash, no toast
- **temporary chats are never touched** (contract 0)

the ask lives in md (§11.10 · ANA-TONE): `utils/petal_titles.md` ships neutral words; her copy wins whole:
`Petal-App-Data/petal-open-webui/titles.md` (600). `""` means silent (an emptied ask writes no titles). saving a copy
records the shipped sha it came from (`titles.from.json`): a copy whose shipped twin moved since says so; a copy still
byte-identical to shipped is shown as such and can be let go (moved aside to `let-go/`, never deleted). facts come
only through slots (SLOTS); a line whose fact is empty stays unsaid, a line with an unknown slot is skipped and named.

logs carry numbers and short ids only, never a title or a word of a chat.
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import logging
import math
import os
import re
import tempfile
import time
from pathlib import Path

try:
    import fcntl  # one writer at a time across OWUI's processes (Linux, the rig)
except ImportError:  # pragma: no cover
    fcntl = None

from open_webui.utils import petal_hush_stream as H
from open_webui.utils.chat_id import is_saved_chat_id

log = logging.getLogger(__name__)

CALLER = 'petal-open-webui/titles'  # utils/headers.py: her worker's name at the wellspring
TASK = 'petal_titles'  # utils/petal_kind.py: X-Petal-Kind task
SHIPPED = Path(__file__).with_name('petal_titles.md')
SETTING = 'petalTitles'  # her user setting (Settings → 🌸 Petal → 📜 Titles)
DEFAULTS = {'on': True, 'turns': 8, 'gap_h': 6.0, 'older': False}
TURNS_RANGE = (1, 500)
GAP_RANGE = (0.25, 24 * 60.0)  # hours: a quarter hour to two months
MAX_CHARS = 60  # told to her ({{max_chars}})
HARD_CHARS = 80  # a longer answer is cut at a word, never shown whole
MAX_TOKENS = 96
MARGIN = 256  # tokens kept free beside her answer when the conversation is fitted to her window
WINDOW_GUESS = 32768  # her window when neither the model list nor $PETAL_STREAM_WINDOW says
HISTORY_MAX = 200  # titles kept per chat (the first one always stays)
EARLIER_MAX = 6  # earlier titles told to her
BACKOFF_S = 600  # after a failed ask (the model erred, vLLM never went quiet), the next look waits this long
ASK_MAX_BYTES = 64 * 1024
SLOTS = ('user', 'title', 'earlier', 'turns', 'gap', 'left_out', 'max_chars', 'conversation')
BY = ('before', 'petal', 'renamed', 'restored', 'changed')

_CHAT_ID = re.compile(r'^[A-Za-z0-9-]{8,80}$')
_COMMENTS = re.compile(r'<!--.*?-->', re.S)
_CONVERSATION = re.compile(r'\{\{\s*conversation\s*\}\}')
# the live slots nothing fills outside a turn (the forge's · Petal Voices'), and the space before them
_LIVE_SLOTS = re.compile(r'[ \t]?\{\{\s*(?:states|readout|slot:[^{}]*|petal_[a-z0-9_]+)\s*\}\}')
_STRIP = re.compile(r'<details\b[^<>]*>(?:(?!<details\b).)*?<\/details>|!\[[^\[\]]*\]\([^()]*\)', re.S | re.I)
_VOICE_TAG = re.compile(r'</?voice\b[^>]*>', re.I)
_LABEL = re.compile(r'^(?:(?:chat|new|a)\s+)?(?:title|name)\s*(?:[:：–—]|-(?!\w))\s*', re.I)  # ("Name-calling" is a title)
_INTRO = re.compile('^' + H.intro('titles?|names?').pattern, re.I)  # 🤫 A-SKIN-b · "Here's a title for this chat: …"
_MARK = re.compile(r'^(?:#{1,6}\s+|>\s*|[-*•]\s+)')

LISTEN_FREE_S = float(os.getenv('PETAL_TITLES_LISTEN_FREE_S') or 12 * 3600)  # 🎧 her listening never spends patience
LANE_POLL_S = 0.2  # how often a title waiting on another OWUI process's lane looks again

_INFLIGHT: set = set()  # chats with a quiet look underway (in the lane or waiting for it): one look per chat
_ASKING: set = set()  # chats with her own ask underway
_WRITING: set = set()  # chats whose title is being written right now (her ask answers 409 only then)
_TASKS: set = set()  # strong refs: a look in the background is never collected mid-way
_STATS: dict = {'looks': 0, 'written': 0, 'kept': 0, 'failed': 0, 'last': None}
_LANE: dict = {'lock': None, 'loop': None, 'queued': 0, 'chat': None, 'waits': None, 'since': None, 'through': 0,
               'held': 0}


# ── where her titles live ───────────────────────────────────────────────────────────────────────────────────────────
def home() -> Path:
    root = Path(os.environ.get('PETAL_APP_DATA') or '~/Gardens/Documents/Petal-App-Data').expanduser()
    return root / 'petal-open-webui'


def ask_path() -> Path:
    return home() / 'titles.md'


def from_path() -> Path:
    return home() / 'titles.from.json'


def store() -> Path:
    return home() / 'titles'


def _ready(d: Path) -> Path:
    d.mkdir(parents=True, exist_ok=True)
    try:
        os.chmod(d, 0o700)
    except OSError:
        pass
    return d


def _write_private(p: Path, text: str) -> None:
    """atomic, 600, in a 700 folder"""
    _ready(p.parent)
    fd, tmp = tempfile.mkstemp(prefix=f'.{p.name}.', suffix='.tmp', dir=p.parent)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as f:
            f.write(text)
        os.chmod(tmp, 0o600)
        os.replace(tmp, p)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


# ── the ask (§11.10: her md wins) ───────────────────────────────────────────────────────────────────────────────────
def shipped_text() -> str:
    try:
        return SHIPPED.read_text(encoding='utf-8')
    except OSError:
        return ''


def shipped_sha() -> str:
    return hashlib.sha256(shipped_text().encode('utf-8')).hexdigest()[:12]


def _words(text: str) -> str:
    return _COMMENTS.sub('', text or '').strip()


def _read_from() -> dict:
    try:
        doc = json.loads(from_path().read_text(encoding='utf-8'))
        return doc if isinstance(doc, dict) else {}
    except Exception:
        return {}


def ask_state() -> dict:
    """{by: yours | shipped, text, shipped, words_empty, identical, stale, from_sha, shipped_sha, path} · `text` is the
    file she edits (comments included); `stale` = her copy came from shipped words that have moved since"""
    shipped = shipped_text()
    try:
        mine = ask_path().read_text(encoding='utf-8')
    except FileNotFoundError:
        mine = None
    except OSError:
        mine = None
    now_sha = shipped_sha()
    if mine is None:
        return {'by': 'shipped', 'text': shipped, 'shipped': shipped, 'words_empty': not _words(shipped),
                'identical': False, 'stale': False, 'from_sha': None, 'shipped_sha': now_sha,
                'path': 'petal-open-webui/titles.md'}
    came = _read_from().get('sha')
    identical = mine == shipped
    return {'by': 'yours', 'text': mine, 'shipped': shipped, 'words_empty': not _words(mine), 'identical': identical,
            'stale': bool(came) and came != now_sha and not identical, 'from_sha': came if isinstance(came, str) else None,
            'shipped_sha': now_sha, 'path': 'petal-open-webui/titles.md'}


def ask_words() -> str | None:
    """the words she reads, comments left out · None when her copy is emptied (silent: no titles at all)"""
    st = ask_state()
    words = _words(st['text'])
    if st['by'] == 'yours' and not words:
        return None
    return words or None


def save_ask(text: str) -> dict:
    """her copy, written whole (600) · the first save records the shipped sha her words came from"""
    if not isinstance(text, str):
        raise ValueError('the ask is text')
    if len(text.encode('utf-8')) > ASK_MAX_BYTES:
        raise ValueError(f'the ask is longer than {ASK_MAX_BYTES // 1024} KB')
    had = ask_path().exists()
    _write_private(ask_path(), text)
    if not had or not _read_from().get('sha'):
        _write_private(from_path(), json.dumps({'v': 1, 'sha': shipped_sha(), 'at': int(time.time())}) + '\n')
    return ask_state()


def let_go() -> dict:
    """her copy moved aside (never deleted): let-go/<stamp>-titles.md, its sha note beside it · the shipped words speak"""
    p = ask_path()
    if not p.exists():
        return {**ask_state(), 'moved': None}
    d = _ready(home() / 'let-go')
    stamp = time.strftime('%Y-%m-%d-%H%M%S')
    dest = d / f'{stamp}-titles.md'
    n = 2
    while dest.exists():
        dest, n = d / f'{stamp}-{n}-titles.md', n + 1
    os.replace(p, dest)
    try:
        os.chmod(dest, 0o600)
    except OSError:
        pass
    if from_path().exists():
        os.replace(from_path(), dest.with_name(dest.name.replace('-titles.md', '-titles.from.json')))
    return {**ask_state(), 'moved': f'let-go/{dest.name}'}


# ── her settings ────────────────────────────────────────────────────────────────────────────────────────────────────
def _num(v) -> float | None:
    if isinstance(v, bool) or not isinstance(v, (int, float, str)):
        return None
    try:
        f = float(v)
    except ValueError:
        return None
    return f if math.isfinite(f) else None


def prefs_of(user) -> dict:
    """her `petalTitles` setting over the defaults · anything unreadable keeps its default"""
    try:
        ui = (user.settings.ui if getattr(user, 'settings', None) else None) or {}
    except Exception:
        ui = {}
    raw = ui.get(SETTING) if isinstance(ui, dict) else None
    out = dict(DEFAULTS)
    if isinstance(raw, dict):
        for key in ('on', 'older'):
            if isinstance(raw.get(key), bool):
                out[key] = raw[key]
        t = _num(raw.get('turns'))
        if t is not None:
            out['turns'] = int(min(max(round(t), TURNS_RANGE[0]), TURNS_RANGE[1]))
        g = _num(raw.get('gap_h'))
        if g is not None:
            out['gap_h'] = float(min(max(g, GAP_RANGE[0]), GAP_RANGE[1]))
    return out


def takes_over(user) -> bool:
    """main.py: with Petal's titles on, OWUI's titler rests (its first-message title stands as a placeholder)"""
    try:
        return bool(prefs_of(user)['on'])
    except Exception:
        return False


# ── the records ─────────────────────────────────────────────────────────────────────────────────────────────────────
def _state_path() -> Path:
    return store() / 'state.json'


def since() -> float:
    """when titles began growing on this rig (A53's first boot): older chats are 'older'"""
    p = _state_path()
    try:
        doc = json.loads(p.read_text(encoding='utf-8'))
        v = _num(doc.get('since')) if isinstance(doc, dict) else None
        if v:
            return v
    except FileNotFoundError:
        pass
    except Exception:
        return time.time()  # unreadable: nothing counts as older until it's fixed (the file is left as it is)
    now = float(int(time.time()))
    try:
        _write_private(p, json.dumps({'v': 1, 'since': now}) + '\n')
    except OSError:
        pass
    return now


def at_boot() -> None:
    """main.py: the store exists and `since` is set before the first chat could be called older"""
    try:
        _ready(store() / 'chats')
        since()
    except Exception as e:  # a store that can't be made says so once; titles then simply don't grow
        log.warning('📜 petal titles: no store (%s)', type(e).__name__)


def _rec_path(chat_id: str) -> Path | None:
    if not isinstance(chat_id, str) or not _CHAT_ID.match(chat_id):
        return None
    return store() / 'chats' / f'{chat_id}.json'


def _fresh(chat_id: str) -> dict:
    return {'v': 1, 'chat_id': chat_id, 'locked': None, 'evolve': False, 'last': None, 'tried': None,
            'failed': None, 'history': []}


def load(chat_id: str) -> dict:
    p = _rec_path(chat_id)
    rec = _fresh(chat_id)
    if p is None:
        return rec
    try:
        doc = json.loads(p.read_text(encoding='utf-8'))
    except FileNotFoundError:
        return rec
    except Exception:
        aside = p.with_name(f'{p.name}.broken-{int(time.time())}')
        try:
            p.rename(aside)  # set aside, never deleted
            log.warning('📜 petal titles: a record was unreadable, set aside (chat %s)', chat_id[:8])
        except OSError:
            pass
        return rec
    if isinstance(doc, dict):
        for key in ('locked', 'last', 'tried', 'failed'):
            rec[key] = doc.get(key) if isinstance(doc.get(key), dict) else None
        rec['evolve'] = doc.get('evolve') is True
        rec['history'] = [h for h in (doc.get('history') or []) if isinstance(h, dict) and isinstance(h.get('title'), str)]
    return rec


def _mutate(chat_id: str, fn):
    """fn(rec) → result, under the store's lock; the record is written back whole"""
    p = _rec_path(chat_id)
    if p is None:
        raise ValueError('not a chat id')
    d = _ready(store())
    _ready(d / 'chats')
    with open(d / '.lock', 'a+') as lock:
        try:
            os.chmod(lock.name, 0o600)
        except OSError:
            pass
        if fcntl:
            fcntl.flock(lock, fcntl.LOCK_EX)
        try:
            rec = load(chat_id)
            result = fn(rec)
            _write_private(p, json.dumps(rec, ensure_ascii=False, indent=1) + '\n')
            return result
        finally:
            if fcntl:
                fcntl.flock(lock, fcntl.LOCK_UN)


def remember(rec: dict, title: str, by: str, at: float | None = None, **extra) -> bool:
    """a title the chat wore, appended unless it's the one it wears already · → appended"""
    if not isinstance(title, str) or not title.strip():
        return False
    hist = rec.setdefault('history', [])
    if hist and hist[-1].get('title') == title:
        return False
    row = {'title': title, 'at': int(at if at is not None else time.time()), 'by': by}
    row.update({k: v for k, v in extra.items() if v is not None})
    hist.append(row)
    if len(hist) > HISTORY_MAX:
        rec['history'] = hist[:1] + hist[-(HISTORY_MAX - 1):]
    return True


# ── reading a chat ──────────────────────────────────────────────────────────────────────────────────────────────────
def text_of(message: dict) -> str:
    """a message as words: text parts only, folded details and pictures left out (as OWUI's own titler reads it)"""
    content = message.get('content')
    if isinstance(content, list):
        content = '\n'.join(
            p['text'] for p in content if isinstance(p, dict) and p.get('type') == 'text' and isinstance(p.get('text'), str)
        )
    if not isinstance(content, str) or not content.strip():
        try:
            from open_webui.utils.misc import get_output_text

            content = get_output_text(message.get('output'))
        except Exception:
            content = ''
    return _STRIP.sub('', content or '').strip()


def turns_of(path: list) -> int:
    """her replies on the branch (each finished turn of the conversation)"""
    return sum(1 for m in path if isinstance(m, dict) and m.get('role') == 'assistant')


def _ts(m: dict | None) -> float | None:
    v = _num((m or {}).get('timestamp'))
    if v is None:
        return None
    return v / 1000.0 if v > 1e11 else v


def first_text(path: list) -> str:
    for m in path:
        if isinstance(m, dict) and m.get('role') == 'user':
            c = m.get('content')
            return c.strip() if isinstance(c, str) else text_of(m)
    return ''


def placeholder(title: str, first: str) -> bool:
    """a title that isn't a name yet: 'New Chat', or her first message standing in (OWUI's placeholder)"""
    t = (title or '').strip()
    if not t or t == 'New Chat':
        return True
    f = (first or '').strip()
    return bool(f) and (t == f or (len(t) >= 12 and f.startswith(t)))


def return_of(path: list) -> tuple[float | None, float | None]:
    """(gap seconds, when she came back) for her latest message on the branch: the rest before it"""
    for i in range(len(path) - 1, -1, -1):
        m = path[i]
        if isinstance(m, dict) and m.get('role') == 'user':
            back = _ts(m)
            before = _ts(path[i - 1]) if i > 0 else None
            if back is None or before is None:
                return None, back
            return max(0.0, back - before), back
    return None, None


def due(rec: dict, *, prefs: dict, path: list, legacy: bool, now: float) -> tuple[str | None, str]:
    """(why, note) · why is first · turns · return when a title of hers is due, else None with the note why not"""
    if not prefs.get('on'):
        return None, 'titles are off'
    if rec.get('locked') and not rec.get('evolve'):
        return None, 'locked'
    if legacy and not prefs.get('older') and not rec.get('evolve'):
        return None, 'older chat'
    n = turns_of(path)
    if n < 1:
        return None, 'no reply yet'
    failed = rec.get('failed') or {}
    if _num(failed.get('at')) and now - float(failed['at']) < BACKOFF_S:
        return None, 'resting after a failed ask'
    tried = rec.get('tried')
    if not tried:
        return 'first', ''
    gap, back = return_of(path)
    if gap is not None and back is not None and gap >= prefs['gap_h'] * 3600 and (_num(tried.get('at')) or 0) < back:
        return 'return', ''
    base = int(_num(tried.get('turns')) or 0)
    if n - base >= prefs['turns']:
        return 'turns', ''
    return None, f'{prefs["turns"] - max(0, n - base)} more replies'


def fit(messages: list, budget: int | None) -> tuple[list, int]:
    """the conversation fitted to `budget` tokens: the opening exchange and the latest turns stay, the middle goes
    first (its oldest first) · the newest message always stays (its start goes when it alone runs past) · → (kept, n
    left out)"""
    from open_webui.utils.petal_lounge import CHARS_PER_TOKEN, tokens_of

    if not budget or not messages:
        return list(messages), 0
    cost = [tokens_of(m) for m in messages]
    total = sum(cost)
    if total <= budget:
        return list(messages), 0
    n = len(messages)
    keep = [True] * n
    head = min(2, n - 1)
    for i in range(head, n - 1):  # the middle, oldest first
        if total <= budget:
            break
        keep[i], total = False, total - cost[i]
    for i in range(head):  # still too long: the opening goes too
        if total <= budget:
            break
        keep[i], total = False, total - cost[i]
    out = [m for m, k in zip(messages, keep) if k]
    if total > budget and out:
        last = dict(out[-1])
        room = max(0, int((budget - 8) * CHARS_PER_TOKEN))
        text = last.get('content') if isinstance(last.get('content'), str) else ''
        last['content'] = ('…' + text[-room:]) if room and len(text) > room else text[-room:] if room else ''
        out[-1] = last
    return out, n - len(out)


# ── her answer, as a title ──────────────────────────────────────────────────────────────────────────────────────────
def _title_line(raw: str, done: bool = True) -> tuple[str, list, bool, str | None]:
    """one line of her answer, read as a title: (title, marks, quote, kind) · without its markdown mark, a 'title:' label
    (or an intro that names it: "Here's a title for this chat: …"), its wrapping quotes; emoji in porcelain tone ·
    🤫 A-SKIN-b · kind None: it counts, by hush's own eyes (read_line), a title from two characters on (花火) · a lone
    "Whisper" or "Line" is a name here: only a colon makes it a label · 🍄 A-DIARY · a label in her marks or her quotes
    ("**Title:** The garden", "**Title: The garden**") leaves too, and its marks with it"""
    from open_webui.utils import petal_thanks as T

    line = _LABEL.sub('', _MARK.sub('', raw).strip()).strip()
    line = _INTRO.sub('', line, count=1).strip()

    def bare(text: str) -> str:
        for _ in range(2):  # **"…"** comes off in two steps
            text = T._unquote(text).strip()
        return text

    title = bare(line)
    plain = H.markdown(title)[0].strip()
    named = _LABEL.match(plain) or _INTRO.match(plain)
    if named:
        line = plain[named.end():].strip()
        title = bare(line)
    title = re.sub(r'\s+', ' ', title).strip()
    if not line:
        kind = H.read_line(raw)[3] or 'label'  # a mark or a label ("**Title:**"), and nothing after it
    else:
        kind = H.read_line(line, least=2)[3]
        if kind == 'label' and not title.endswith(':'):
            kind = None
    return T.porcelain(title).strip(), [], False, kind  # 🎨🏻 A-SMALL 3 · a tone with no skin under it leaves


def clean_title(raw) -> tuple[str | None, str | None]:
    """(title, None) or (None, why) · the first line of hers that counts, without wrapping quotes, markdown marks or a
    'title:' label; emoji in porcelain tone; cut at a word past HARD_CHARS · 🤫 A-SKIN-b · a first line that looks empty (a
    divider, a lone mark, a label, empty quotes, one emoji) is passed over as a whisper's is, by the same walker
    (petal_hush_stream.her_line: four at most · emojis alone still a title when no words come)"""
    from open_webui.utils import petal_thanks as T

    if not isinstance(raw, str) or not raw.strip():
        return None, 'empty answer'
    if '<think>' in raw and '</think>' not in raw:
        return None, 'still thinking when she stopped'
    text = T._DETAILS.sub('', T._THINK.sub('', raw)).split('</think>')[-1]
    text = _VOICE_TAG.sub('', text)
    if not text.strip():
        return None, 'no line'
    got = H.her_line(text, read=_title_line, least=2)
    line = got.line
    if not line:
        return None, 'too short' if set(got.passed) == {'short'} else 'no words'
    if T.visible_len(line) > HARD_CHARS:
        words, out = line.split(' '), ''
        for w in words:
            nxt = f'{out} {w}' if out else w
            if T.visible_len(nxt) > HARD_CHARS:
                break
            out = nxt
        line = out or line[:HARD_CHARS]
    if T.visible_len(line) < 2:
        return None, 'too short'
    return line, None


# ── the look (the end of a reply) ───────────────────────────────────────────────────────────────────────────────────
# ── 🎧 the lane: one title at a time, her listening first (A62b) ─────────────────────────────────────────────────
def _lane_lock() -> asyncio.Lock:
    loop = asyncio.get_running_loop()
    if _LANE['lock'] is None or _LANE['loop'] is not loop:
        _LANE['lock'], _LANE['loop'] = asyncio.Lock(), loop
    return _LANE['lock']


class _Lane:
    """one title at a time, in the order they became due: a lock in this process (fair: first come, first written)
    and `titles/.lane.lock` across OWUI's processes (a title waiting on another process looks again every
    LANE_POLL_S)"""

    def __init__(self, chat_id: str):
        self.chat_id, self.lock, self.f = chat_id, None, None

    async def __aenter__(self):
        lock = _lane_lock()
        _LANE['queued'] += 1
        try:
            await lock.acquire()
        finally:
            _LANE['queued'] -= 1
        self.lock = lock
        try:
            if fcntl is not None:
                path = _ready(store()) / '.lane.lock'
                self.f = open(path, 'a+')
                try:
                    os.chmod(path, 0o600)
                except OSError:
                    pass
                while True:
                    try:
                        fcntl.flock(self.f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                        break
                    except BlockingIOError:
                        await asyncio.sleep(LANE_POLL_S)
        except BaseException:
            self._let_go()
            raise
        _LANE.update({'chat': self.chat_id[:8], 'waits': 'quiet', 'since': int(time.time())})
        return self

    async def __aexit__(self, *exc):
        self._let_go()
        return False

    def _let_go(self) -> None:
        if self.f is not None:
            try:
                if fcntl is not None:
                    fcntl.flock(self.f.fileno(), fcntl.LOCK_UN)
            finally:
                self.f.close()
                self.f = None
        if self.lock is not None:
            _LANE.update({'chat': None, 'waits': None, 'since': None})
            _LANE['through'] += 1
            self.lock.release()
            self.lock = None


def _her_listening(chat_id: str):
    """the held check the lane's head gives the polite guest: True while her voice says it's reading"""
    from open_webui.utils import petal_listening

    said = {'once': False}

    async def held(session) -> bool:
        now = await petal_listening.reading(session)
        _LANE['waits'] = 'her voice' if now else 'quiet'
        if now and not said['once']:
            said['once'] = True
            _LANE['held'] += 1
            log.info('📜 petal titles: her voice is reading · this title waits (chat %s · %d more in line)',
                     chat_id[:8], _LANE['queued'])
        return now is True

    return held


def after_reply(ctx) -> None:
    """middleware, after OWUI's own background tasks: a look whether this chat's title is due, in the background
    (it never holds the reply) · never for a temporary chat · never raises"""
    try:
        metadata = ctx.get('metadata') or {}
        chat_id = metadata.get('chat_id')
        user = ctx.get('user')
        request = ctx.get('request')
        if user is None or request is None or not is_saved_chat_id(chat_id) or not _rec_path(chat_id):
            return
        if not prefs_of(user)['on']:
            return
        wanted = (ctx.get('form_data') or {}).get('model')
        spawn(_look(request.app, user, chat_id, metadata.get('message_id'), wanted if isinstance(wanted, str) else None))
    except Exception as e:
        log.warning('📜 petal titles: no look (%s)', type(e).__name__)


def spawn(coro) -> asyncio.Task:
    task = asyncio.create_task(coro)
    _TASKS.add(task)
    task.add_done_callback(_TASKS.discard)
    return task


def writing(chat_id: str) -> bool:
    """a title being written for this chat right now (a quiet look still waiting in the lane isn't writing yet)"""
    return chat_id in _WRITING


async def _look(app, user, chat_id: str, leaf: str | None, wanted: str | None, *, asked: bool = False) -> dict:
    marks = _ASKING if asked else _INFLIGHT  # 🎧 A62b · her ask never waits behind a quiet look of the same chat
    if chat_id in marks or chat_id in _WRITING:
        return {'state': 'busy'}
    marks.add(chat_id)
    try:
        out = await _look_once(app, user, chat_id, leaf, wanted, asked=asked)
    except Exception as e:
        out = {'state': 'failed', 'why': type(e).__name__}
        log.warning('📜 petal titles: a look failed (chat %s · %s)', chat_id[:8], type(e).__name__)
    finally:
        marks.discard(chat_id)
    _STATS['looks'] += 1
    _STATS['last'] = {'at': int(time.time()), 'state': out.get('state'), 'why': out.get('why')}
    if out.get('state') in ('written', 'kept', 'failed'):
        _STATS[out['state']] += 1
    if asked and out.get('state') != 'written':  # her ask gets its answer; a quiet look stays quiet
        await _emit(user.id, chat_id, {'state': out.get('state'), 'why': out.get('why')})
    return out


async def _read(chat_id: str, leaf: str | None):
    from open_webui.models.chats import Chats
    from open_webui.utils.misc import get_message_list

    chat = await Chats.get_chat_by_id(chat_id)
    if chat is None:
        return None, []
    mm = await Chats.get_messages_map_by_chat_id(chat_id) or {}
    path = get_message_list(mm, chat.current_message_id) if chat.current_message_id else []
    if not path and leaf:
        path = get_message_list(mm, leaf)
    return chat, path


def _backstop(chat_id: str, rec: dict, title: str, first: str) -> bool:
    """a title that changed by a road no rename went through (and isn't OWUI's placeholder): locked, never overwritten"""
    hist = rec.get('history') or []
    if not hist or hist[-1].get('title') == title or placeholder(title, first):
        return False

    def put(r):
        remember(r, title, 'changed')
        r['locked'] = {'at': int(time.time()), 'why': 'changed'}
        r['evolve'] = False

    _mutate(chat_id, put)
    return True


async def _look_once(app, user, chat_id: str, leaf: str | None, wanted: str | None, *, asked: bool) -> dict:
    prefs = prefs_of(user)
    chat, path = await _read(chat_id, leaf)
    if chat is None:
        return {'state': 'gone'}
    if chat.user_id != getattr(user, 'id', None):
        return {'state': 'not hers'}
    rec = await asyncio.to_thread(load, chat_id)
    first = first_text(path)
    if not asked:
        if await asyncio.to_thread(_backstop, chat_id, rec, chat.title, first):
            return {'state': 'locked', 'why': 'changed'}
        why, note = due(rec, prefs=prefs, path=path, legacy=chat.created_at < since(), now=time.time())
        if not why:
            return {'state': 'not due', 'why': note}
    else:
        why = 'asked'
        if not path:
            return {'state': 'empty', 'why': 'no conversation yet'}
    if ask_words() is None:
        return {'state': 'silent', 'why': 'your ask is empty'}
    return await _write(app, user, chat_id, leaf, wanted, why, asked=asked)


async def _write(app, user, chat_id: str, leaf: str | None, wanted: str | None, why: str, *, asked: bool) -> dict:
    """her ask writes at once · a quiet look takes its turn in the lane (🎧 A62b: one title at a time, her listening
    first)"""
    mark = {'writing': asked}
    if asked:
        _WRITING.add(chat_id)
    try:
        if asked:
            return await _write_now(app, user, chat_id, leaf, wanted, why, asked=True, mark=mark)
        async with _Lane(chat_id):
            return await _write_now(app, user, chat_id, leaf, wanted, why, asked=False, mark=mark)
    finally:
        if mark['writing']:
            _WRITING.discard(chat_id)


async def _write_now(app, user, chat_id: str, leaf: str | None, wanted: str | None, why: str, *, asked: bool,
                     mark: dict) -> dict:
    import aiohttp

    from open_webui.models.chats import Chats
    from open_webui.utils import petal_thanks as T
    from open_webui.utils.chat import generate_chat_completion

    request = T._worker_request(app)
    request.state.petal_caller = CALLER  # utils/headers.py: User-Agent petal-open-webui/titles
    models = await T._models(request, user)
    model_id = await T._pick(request, models, wanted, user)
    if not model_id:
        return await _failed(chat_id, 'no model to ask', count=not asked)
    async with aiohttp.ClientSession() as session:
        if await T._live_stop(session):
            return {'state': 'resting', 'why': 'gentle stop: Petal is resting'}  # contract 8: it costs this title
    if not asked and not await T._wait_quiet(app, request, user, model_id, held=_her_listening(chat_id),
                                             held_free_s=LISTEN_FREE_S):
        return await _failed(chat_id, 'vLLM never went quiet', count=True)

    # what she reads is the chat as it stands now (it may have grown while she waited, or been renamed)
    chat, path = await _read(chat_id, leaf)
    if chat is None:
        return {'state': 'gone'}
    rec = await asyncio.to_thread(load, chat_id)
    first = first_text(path)
    if not asked:
        if await asyncio.to_thread(_backstop, chat_id, rec, chat.title, first):
            return {'state': 'locked', 'why': 'changed'}
        if rec.get('locked') and not rec.get('evolve'):
            return {'state': 'locked', 'why': 'renamed'}
        # 🎧 A62b · a title that waited is written only if it's still due (her own ask may have named it meanwhile)
        if chat_id in _WRITING:
            return {'state': 'not due', 'why': 'her own ask is writing it'}
        still, note = due(rec, prefs=prefs_of(user), path=path, legacy=chat.created_at < since(), now=time.time())
        if not still:
            return {'state': 'not due', 'why': note}
        why = still
        _WRITING.add(chat_id)
        mark['writing'] = True
        _LANE['waits'] = 'writing'
    leaf_msg = path[-1] if path else {}
    if leaf_msg.get('role') == 'assistant' and isinstance(leaf_msg.get('model'), str) and leaf_msg['model'] in models:
        model_id = leaf_msg['model']  # the model that answered last (her voice there)
    async with aiohttp.ClientSession() as session:
        if await T._live_stop(session):
            return {'state': 'resting', 'why': 'gentle stop: Petal is resting'}

    messages, info = await _messages(request, user, model_id, models, chat.title, path, rec, why)
    if messages is None:
        return {'state': 'silent', 'why': info.get('why') or 'nothing to ask'}
    payload = {
        'model': model_id,
        'messages': messages,
        'stream': False,
        'max_tokens': MAX_TOKENS,
        'chat_template_kwargs': {'enable_thinking': False},  # ch11: thinking is off, everywhere
        'metadata': {'task': TASK, 'task_body': {}, 'chat_id': None},  # never saved into any chat
    }
    try:
        res = await generate_chat_completion(request, form_data=payload, user=user, bypass_system_prompt=True)
    except Exception as e:
        return await _failed(chat_id, type(e).__name__, count=not asked)
    code, body = T._unwrap(res)
    if code >= 400:
        return await _failed(chat_id, f'the model answered {code}', count=not asked)
    try:
        raw = (body['choices'][0].get('message') or {}).get('content')
    except (KeyError, IndexError, TypeError, AttributeError):
        raw = None
    title, bad = clean_title(raw)
    n = turns_of(path)
    now = int(time.time())
    tried = {'at': now, 'turns': n, 'why': why}

    if not title:
        def put_empty(r):
            r['tried'] = {**tried, 'outcome': 'empty'}
            r['failed'] = None

        await asyncio.to_thread(_mutate, chat_id, put_empty)
        log.info('📜 petal titles: no title (chat %s · %s · %s)', chat_id[:8], why, bad)
        return {'state': 'empty', 'why': bad}
    current = chat.title
    if title == current:
        def put_kept(r):
            r['tried'] = {**tried, 'outcome': 'kept'}
            r['failed'] = None
            remember(r, current, 'before', at=chat.created_at)

        await asyncio.to_thread(_mutate, chat_id, put_kept)
        return {'state': 'kept', 'title': title}
    updated = await Chats.update_chat_title_by_id(chat_id, title, expected_title=current)
    if updated is None:
        return {'state': 'moved', 'why': 'the title changed while she wrote'}

    def put(r):
        remember(r, current, 'before', at=chat.created_at)
        remember(r, title, 'petal', at=now, why=why, turns=n, model=model_id)
        r['last'] = {'title': title, 'at': now, 'turns': n, 'why': why}
        r['tried'] = {**tried, 'outcome': 'titled'}
        r['failed'] = None

    await asyncio.to_thread(_mutate, chat_id, put)
    log.info('📜 petal titles: titled (chat %s · %s · %d turns · %d left out)', chat_id[:8], why, n, info.get('left_out', 0))
    await _emit(user.id, chat_id, {'state': 'written', 'title': title, 'by': 'petal', 'why': why})
    return {'state': 'written', 'title': title, 'why': why}


async def _failed(chat_id: str, why: str, *, count: bool) -> dict:
    """a failed ask: said once in the log; a quiet look rests BACKOFF_S before the next try (her ask never waits)"""
    log.info('📜 petal titles: no title (chat %s · %s)', chat_id[:8], why)
    if count:
        def put(r):
            r['failed'] = {'at': int(time.time()), 'why': why}

        try:
            await asyncio.to_thread(_mutate, chat_id, put)
        except Exception:
            pass
    return {'state': 'failed', 'why': why}


async def _card(user, model_id: str, hidden: bool) -> tuple[str, str]:
    """(her card's system prompt as OWUI renders it outside a turn, the card's name)"""
    from open_webui.models.models import Models
    from open_webui.utils import petal_thanks as T
    from open_webui.utils.payload import resolve_system_prompt

    card = await Models.get_model_by_id(model_id)
    params = card.params.model_dump() if card and card.params else {}
    template = params.get('system') if isinstance(params.get('system'), str) else ''
    system = ''
    if template:
        template = _LIVE_SLOTS.sub('', template)
        if hidden:
            template = T._hide_hour(template)
        system = await resolve_system_prompt(template, {'variables': {}, 'chat_variables': {}}, user)
    name = (card.name if card and isinstance(card.name, str) else '') or model_id
    return system.strip(), name


def facts_of(*, user_name: str, title: str, first: str, rec: dict, path: list, why: str) -> dict:
    """the facts her ask may place, by slot (code says no sentence of instruction)"""
    from open_webui.utils.petal_lounge import since as since_words

    earlier, seen = [], {title}
    for h in reversed(rec.get('history') or []):
        t = h.get('title')
        if isinstance(t, str) and t not in seen and not placeholder(t, first):
            earlier.append(t)
            seen.add(t)
        if len(earlier) >= EARLIER_MAX:
            break
    gap, _back = return_of(path)
    return {
        'user': user_name,
        'title': '' if placeholder(title, first) else title,
        'earlier': ' · '.join(earlier),
        'turns': str(turns_of(path)),
        'gap': since_words(gap) if why == 'return' and gap else '',
        'left_out': '',
        'max_chars': str(MAX_CHARS),
        'conversation': '',
    }


async def _messages(request, user, model_id: str, models: dict, title: str, path: list, rec: dict, why: str):
    """(messages, info) · her card first, the conversation as its turns (or written out where her ask places
    {{conversation}}), the ask last · (None, {why}) when her ask renders to nothing"""
    from open_webui.routers.petal_lounge import _window
    from open_webui.utils import petal_lounge as L
    from open_webui.utils import petal_thanks as T

    words = ask_words()
    if words is None:
        return None, {'why': 'your ask is empty'}
    hidden = await asyncio.to_thread(T._hour_hidden)
    system, card_name = await _card(user, model_id, hidden)
    first = first_text(path)
    user_name = L.today_name()
    facts = facts_of(user_name=user_name, title=title, first=first, rec=rec, path=path, why=why)
    turns = []
    for m in path:
        if not isinstance(m, dict) or m.get('role') not in ('user', 'assistant'):
            continue
        t = text_of(m)
        if t:
            turns.append({'role': m['role'], 'content': t})
    inline = bool(_CONVERSATION.search(words))
    window = _window(models, model_id) or WINDOW_GUESS
    probe, _ = L.render(words, {**facts, 'left_out': '0', 'conversation': '…'}, SLOTS)
    head = [{'role': 'system', 'content': system}] if system else []
    budget = window - MAX_TOKENS - MARGIN - sum(L.tokens_of(m) for m in head) - L.tokens_of({'content': probe})
    budget = max(budget, 64)
    if inline:
        labels = {'user': user_name, 'assistant': card_name}
        lines = [{'role': 'user', 'content': f"{labels[m['role']]}: {m['content']}"} for m in turns]
        kept, left = fit(lines, budget)
        facts.update(left_out=str(left) if left else '', conversation='\n\n'.join(m['content'] for m in kept))
        ask, debug = L.render(words, facts, SLOTS)
        body = []
    else:
        kept, left = fit(turns, budget)
        facts['left_out'] = str(left) if left else ''
        ask, debug = L.render(words, facts, SLOTS)
        body = kept
    if not ask.strip():
        return None, {'why': 'your ask has nothing to say right now', 'debug': debug}
    return head + body + [{'role': 'user', 'content': ask}], {'left_out': left, 'debug': debug, 'window': window}


async def _emit(user_id: str, chat_id: str, data: dict) -> None:
    """one quiet socket event to her pages: the page patches the title where it shows (no refetch, no toast)"""
    try:
        from open_webui.socket.main import sio

        await sio.emit(
            'events',
            {'chat_id': chat_id, 'message_id': None, 'data': {'type': 'petal:title', 'data': data}},
            room=f'user:{user_id}',
        )
    except Exception as e:
        log.info('📜 petal titles: the page was not told (%s)', type(e).__name__)


# ── her hands: rename, restore, evolve, ask now ─────────────────────────────────────────────────────────────────────
async def renamed(chat_id: str, old: str | None, new: str | None) -> None:
    """routers/chats.py: a title set from the page is hers: the chat is locked (Petal never names it again until its
    "evolve again" hands it back) · never raises"""
    try:
        if not is_saved_chat_id(chat_id) or not _rec_path(chat_id) or not isinstance(new, str) or new == old:
            return

        def put(r):
            if isinstance(old, str):
                remember(r, old, 'before')
            remember(r, new, 'renamed')
            r['locked'] = {'at': int(time.time()), 'why': 'renamed'}
            r['evolve'] = False

        await asyncio.to_thread(_mutate, chat_id, put)
    except Exception as e:
        log.warning('📜 petal titles: a rename was not noted (chat %s · %s)', str(chat_id)[:8], type(e).__name__)


async def state_of(chat, user) -> dict:
    """what the 📜 sheet shows for one chat: its titles (newest first), the lock, evolve, and when Petal looks next"""
    from open_webui.models.chats import Chats
    from open_webui.utils.misc import get_message_list

    rec = await asyncio.to_thread(load, chat.id)
    prefs = prefs_of(user)
    mm = await Chats.get_messages_map_by_chat_id(chat.id) or {}
    path = get_message_list(mm, chat.current_message_id) if chat.current_message_id else []
    legacy = chat.created_at < since()
    why, note = due(rec, prefs={**prefs, 'on': True}, path=path, legacy=legacy, now=time.time())
    grows = bool(prefs['on'] and (not rec.get('locked') or rec.get('evolve')) and (not legacy or prefs['older'] or rec.get('evolve')))
    hist = rec.get('history') or []
    rows = [{**h, 'index': i, 'current': h.get('title') == chat.title and i == len(hist) - 1} for i, h in enumerate(hist)]
    return {
        'chat_id': chat.id,
        'title': chat.title,
        'temporary': not is_saved_chat_id(chat.id),
        'on': prefs['on'],
        'turns_every': prefs['turns'],
        'gap_h': prefs['gap_h'],
        'older': prefs['older'],
        'legacy': legacy,
        'locked': rec.get('locked'),
        'evolve': bool(rec.get('evolve')),
        'grows': grows,
        'next': ('now' if why else note) if grows else None,
        'turns': turns_of(path),
        'writing': writing(chat.id),
        'last': rec.get('last'),
        'failed': rec.get('failed'),
        'history': list(reversed(rows)),
        'ask': {'by': ask_state()['by'], 'silent': ask_words() is None},
    }


async def restore(chat, user, index: int) -> dict:
    """an older title worn again, chosen by her: it locks the chat (as a rename does)"""
    from open_webui.models.chats import Chats

    rec = await asyncio.to_thread(load, chat.id)
    hist = rec.get('history') or []
    if not isinstance(index, int) or not 0 <= index < len(hist):
        raise LookupError('no such title')
    title = hist[index]['title']
    if chat.title != title:
        updated = await Chats.update_chat_title_by_id(chat.id, title)
        if updated is None:
            raise LookupError('the chat is gone')
    current = chat.title

    def put(r):
        remember(r, current, 'changed' if (r.get('history') or [{}])[-1].get('title') != current else 'before')
        remember(r, title, 'restored', of=index)
        r['locked'] = {'at': int(time.time()), 'why': 'restored'}
        r['evolve'] = False

    await asyncio.to_thread(_mutate, chat.id, put)
    if current != title:
        await _emit(user.id, chat.id, {'state': 'written', 'title': title, 'by': 'restored'})
    return {'title': title}


async def set_evolve(chat, on: bool) -> dict:
    """her "evolve again": a locked (or older) chat grows with Petal's titles again · off: as it was"""

    def put(r):
        r['evolve'] = bool(on)
        if on:
            r['failed'] = None

    await asyncio.to_thread(_mutate, chat.id, put)
    return {'evolve': bool(on)}


async def ask_now(app, user, chat) -> dict:
    """her own ask: Petal writes one title now (no quiet wait, the lock as it was) · the answer comes by socket"""
    if writing(chat.id):
        return {'state': 'busy'}
    if not is_saved_chat_id(chat.id):
        return {'state': 'temporary'}
    spawn(_look(app, user, chat.id, None, None, asked=True))
    return {'state': 'writing'}


def status() -> dict:
    """numbers only · 🎧 A62b: the lane (who's in it, what it waits for, how many wait behind) and what her voice
    said last"""
    from open_webui.utils import petal_listening

    lane = {'queued': _LANE['queued'], 'chat': _LANE['chat'], 'waits': _LANE['waits'], 'since': _LANE['since'],
            'through': _LANE['through'], 'held': _LANE['held']}
    return {**_STATS, 'writing': len(_WRITING), 'looking': len(_INFLIGHT), 'lane': lane,
            'listening': petal_listening.status(), 'ask': ask_state()['by'], 'silent': ask_words() is None}

"""petal_strains 🍄 (A-DIARY) · one strain in her own table, written as carefully as her own hand would

her table is hers: `trip-markers/substances.json`, planted once, tuned by hand, never rewritten (petal_markers_core).
she added her strains there by hand. now the page may add one to a substance of hers, or change one she opened:

  · only that strain's own letters change in her file. every other byte stays as she left it: her order, her spacing,
    her line ends, keys nothing here knows. a new strain is written in the style of the one before it
  · a copy of the file as it was is kept first: `trip-markers/backups/substances.<when>.json` (600), one per write,
    never cleaned up
  · the new file is written whole beside it, then takes its place in one step, with the permissions it had
  · refused, and her file untouched: a table that doesn't parse, a strain that changed since she opened it, a name
    already there, a number that can't be one (a potency of 0, a word). said in words, never bent into something else
  · the markers' own lock is held, and the file is read once more right before it's replaced: an edit she saves by hand
    at that very moment wins

`preview` walks the same path and writes nothing, so what the sheet shows can't disagree with what is written.
"""

from __future__ import annotations

import copy
import hashlib
import json
import math
import os
import re
import stat
import tempfile
import time
import unicodedata
from pathlib import Path
from typing import Any, NamedTuple, Optional

from open_webui.utils import petal_markers_core as core

FIELDS = ('label', 'potency', 'duration_x', 'note')
LABEL_MAX, NOTE_MAX = 60, 500
TIMES_MAX = 100  # an extract sold as "80x" is real; past this the number was a percentage
BACKUPS = 'backups'
_BACKUP = re.compile(r'substances\.\d{4}-\d{2}-\d{2}T\d{6}(?:-\d+)?\.json')


class Moved(core.MarkerError):
    """what she has in the page is no longer what her file says · code: changed (it reads differently now) · gone ·
    exists (a new strain whose name is there already) · key and strain: what stands in her file"""

    def __init__(self, message: str, code: str, key: Optional[str] = None, strain: Optional[dict] = None):
        super().__init__(message)
        self.code, self.key, self.strain = code, key, strain


# ── what she typed ──────────────────────────────────────────────────────────────────────────────────────────────────
def _text(v: Any, what: str, most: int) -> Optional[str]:
    if v is None:
        return None
    if not isinstance(v, str):
        raise core.MarkerError(f'{what} should be words')
    v = v.strip()
    if len(v) > most:
        raise core.MarkerError(f'{what} is {len(v)} characters long, it holds {most}')
    if any(unicodedata.category(c) in ('Cc', 'Cs') and c not in '\n\t' for c in v):
        raise core.MarkerError(f'{what} holds a character that can’t be written')
    return v or None


def _times(v: Any, what: str) -> Optional[float]:
    """a "× something": None when it's empty (not tuned yet, so it changes nothing) · 1.5, "1.5", "1,5"."""
    if isinstance(v, str):
        v = v.strip().replace(',', '.')
        if not v:
            return None
        try:
            v = float(v)
        except ValueError:
            raise core.MarkerError(f'{what} should be a number, like 1.5 (or empty: not tuned yet)') from None
    if v is None:
        return None
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
        raise core.MarkerError(f'{what} should be a number, like 1.5 (or empty: not tuned yet)')
    if v <= 0:
        raise core.MarkerError(f'{what} should be above 0 (1 is the same as your usual, empty is not tuned yet)')
    if v > TIMES_MAX:
        raise core.MarkerError(f'{what} × {v:g} is past anything real · {v:g} % is × {v / 100:g}')
    return v


def _asked(body: dict, unnamed: str = '') -> dict:
    """the four fields as they will stand · `unnamed`: what an empty name reads as (a preview, before she names it)"""
    label = _text(body.get('label'), 'its name', LABEL_MAX)
    label = ' '.join(label.split()) if label else unnamed
    if not label:
        raise core.MarkerError('it needs a name')
    return {'label': label, 'potency': _times(body.get('potency'), 'potency'),
            'duration_x': _times(body.get('duration_x'), 'how long it lasts'),
            'note': _text(body.get('note'), 'the note', NOTE_MAX)}


def shown(key: str, row: dict) -> dict:
    """a strain as the page reads it (petal_markers_core.strain_of), so what she opened can be told from what stands"""
    s = core.strain_of({'strains': {key: row}}, key) or {}
    note = s.get('note')
    return {'label': str(s.get('label') or key), 'potency': s.get('potency'), 'duration_x': s.get('duration_x'),
            'note': (note.strip() or None) if isinstance(note, str) else None}


def key_for(label: str, taken) -> str:
    """the name her file calls it by: its letters, numbers and + signs (`golden-teacher`, `b+`), never one that's taken"""
    base = re.sub(r'[^\w+]+', '-', unicodedata.normalize('NFKC', label).casefold()).strip('-_') or 'strain'
    key, n = base, 2
    while key in taken:
        key, n = f'{base}-{n}', n + 1
    return key


# ── her file, letter by letter ──────────────────────────────────────────────────────────────────────────────────────
_DEC = json.JSONDecoder()
_SPACE = re.compile(r'[ \t\n\r]*')


class Member(NamedTuple):
    """`"key": value` in an object of her file: where the key starts and ends, where its value does"""

    key: str
    at: int
    key_end: int
    value: int
    end: int


def _skip(s: str, i: int) -> int:
    return _SPACE.match(s, i).end()


def _members(s: str, at: int) -> list[Member]:
    """the members of the object that opens at s[at] · (json has read the whole text already: it's sound)"""
    out, i = [], _skip(s, at + 1)
    while s[i] != '}':
        key, key_end = _DEC.raw_decode(s, i)
        value = _skip(s, _skip(s, key_end) + 1)
        end = _DEC.raw_decode(s, value)[1]
        out.append(Member(key, i, key_end, value, end))
        i = _skip(s, end)
        if s[i] == ',':
            i = _skip(s, i + 1)
    return out


def _find(members: list[Member], key: str) -> Optional[Member]:
    """json reads the last of two members with one name, so that's the one"""
    return next((m for m in reversed(members) if m.key == key), None)


def _lead(s: str, at: int, members: list[Member]) -> str:
    """the space a new last member stands on: the last one's own (its comma's, or the brace's when it's alone)"""
    last = members[-1]
    if len(members) > 1:
        return s[s.index(',', members[-2].end) + 1: last.at]
    lead = s[at + 1: last.at]
    return lead if '\n' in lead else ' ' if s[last.key_end: last.value].endswith(' ') else ''


class _Raw(str):
    """json already"""


def _json(v: Any) -> str:
    return v if isinstance(v, _Raw) else json.dumps(v, ensure_ascii=False)


class Style(NamedTuple):
    """how an object of hers is spaced: after its {, around its :, after its commas, before its }"""

    first: str
    colon: str
    comma: str
    last: str

    def write(self, fields: dict) -> _Raw:
        rows = [f'{_json(k)}{self.colon}{_json(v)}' for k, v in fields.items()]
        return _Raw('{' + self.first + (',' + self.comma).join(rows) + self.last + '}')


INLINE = Style('', ': ', ' ', '')


def _style_of(s: str, m: Member) -> Optional[Style]:
    """the spacing of the object this member holds, or None (it holds no object, or an empty one)"""
    inner = _members(s, m.value) if s[m.value] == '{' else []
    if not inner:
        return None
    first = s[m.value + 1: inner[0].at]
    comma = s[s.index(',', inner[0].end) + 1: inner[1].at] if len(inner) > 1 else _lead(s, m.value, inner)
    return Style(first, s[inner[0].key_end: inner[0].value], comma, s[inner[-1].end: m.end - 1])


def _steps(s: str, at: int, members: list[Member], outer: str) -> tuple[Style, Style]:
    """→ (a set of strains, a strain), spaced as an object of hers indented one step deeper than the substance's own
    members: for a substance that has none yet · `outer`: the space its own name stands on"""
    lead = _lead(s, at, members)
    if '\n' not in lead:
        return INLINE, INLINE
    line, base = lead[: lead.rindex('\n') + 1].lstrip(' \t'), lead[lead.rindex('\n') + 1:]
    line = '\r\n' if line.endswith('\r\n') else '\n'
    out = outer[outer.rindex('\n') + 1:] if '\n' in outer else ''
    step = base[len(out):] if base.startswith(out) and len(base) > len(out) else '\t' if '\t' in base else '  '
    colon = s[members[-1].key_end: members[-1].value]
    ends = [line + base + step * n for n in range(3)]
    return Style(ends[1], colon, ends[1], ends[0]), Style(ends[2], colon, ends[2], ends[1])


Edit = tuple[int, int, str]


def _append(s: str, at: int, members: list[Member], fields: dict) -> Edit:
    """members added after the last one of an object that holds some, spaced as that one is"""
    lead, last = _lead(s, at, members), members[-1]
    colon = s[last.key_end: last.value]
    return last.end, last.end, ''.join(f',{lead}{_json(k)}{colon}{_json(v)}' for k, v in fields.items())


def _apply(s: str, edits: list[Edit]) -> str:
    for a, b, text in sorted(edits, reverse=True):
        s = s[:a] + text + s[b:]
    return s


def _add(s: str, substance: str, key: str, fields: dict) -> str:
    """her text with one strain more, after the last one of its substance"""
    at = _skip(s, 0)
    table = _members(s, at)
    row = _find(table, substance)
    entry = _members(s, row.value)
    strains = _find(entry, 'strains')
    inside = _members(s, strains.value) if strains and s[strains.value] == '{' else []
    if inside:
        style = next(filter(None, (_style_of(s, m) for m in reversed(inside))), None)
        if style is None:  # none of them is written as a strain: spaced as a first one would be
            style = _steps(s, row.value, entry, _lead(s, at, table))[1]
        return _apply(s, [_append(s, strains.value, inside, {key: style.write(fields)})])
    if not entry:  # a substance written as {}
        inline = INLINE.write({'strains': INLINE.write({key: INLINE.write(fields)})})
        return _apply(s, [(row.value, row.end, inline)])
    n = table.index(row)
    outer = s[(s.index(',', table[n - 1].end) if n else at) + 1: row.at]
    several, one = _steps(s, row.value, entry, outer)
    first = several.write({key: one.write(fields)})
    if strains:  # {} or null, there already
        return _apply(s, [(strains.value, strains.end, first)])
    return _apply(s, [_append(s, row.value, entry, {'strains': first})])


def _change(s: str, substance: str, key: str, fields: dict) -> str:
    """her text with these fields of one strain changed: only the value of one that stands there, a new one joins the end"""
    entry = _members(s, _find(_members(s, _skip(s, 0)), substance).value)
    strains = _find(entry, 'strains')
    inside = _members(s, strains.value)
    row = _find(inside, key)
    have = _members(s, row.value)
    if not have:  # a strain written as {}
        style = next(filter(None, (_style_of(s, m) for m in reversed(inside))), INLINE)
        return _apply(s, [(row.value, row.end, style.write(fields))])
    edits, new = [], {}
    for name, value in fields.items():
        m = _find(have, name)
        if m:
            edits.append((m.value, m.end, _json(value)))
        else:
            new[name] = value
    return _apply(s, edits + ([_append(s, row.value, have, new)] if new else []))


# ── the change she asked for ────────────────────────────────────────────────────────────────────────────────────────
class Plan(NamedTuple):
    """what one save would do · text None: it already reads so, there's nothing to write"""

    substance: str
    key: str
    added: bool
    table: dict
    text: Optional[str]


def _read(garden: core.Garden) -> tuple[bytes, str, dict]:
    try:
        raw = garden.substances_path.read_bytes()
    except FileNotFoundError:
        raise core.MarkerError('substances.json is missing (it is planted on first run)') from None
    try:
        text = raw.decode('utf-8')
        table = json.loads(text)
    except UnicodeDecodeError:
        raise core.MarkerError('substances.json is not plain utf-8 text — left untouched') from None
    except json.JSONDecodeError as e:
        raise core.MarkerError(f'substances.json does not parse (line {e.lineno}) — left untouched') from None
    if not isinstance(table, dict):
        raise core.MarkerError('substances.json should be an object of substances — left untouched')
    return raw, text, table


def _same_name(a: str, b: str) -> bool:
    return ' '.join(a.split()).casefold() == ' '.join(b.split()).casefold()


def _free(label: str, strains: dict) -> None:
    for k, row in strains.items():
        if isinstance(row, dict) and _same_name(shown(k, row)['label'], label):
            raise Moved(f'{label} is already in your table', 'exists', k, shown(k, row))


def plan(text: str, table: dict, body: dict, unnamed: str = '') -> Plan:
    """body: {substance, label, potency, duration_x, note} adds a strain · with {key, was} it changes that one, `was`
    being how it read when she opened it"""
    if not isinstance(body, dict):
        raise core.MarkerError('expected an object')
    substance = body.get('substance')
    entry = table.get(substance) if isinstance(substance, str) else None
    if not isinstance(entry, dict):
        raise core.MarkerError('that substance is not in substances.json')
    name = entry.get('label') or substance
    strains = entry.get('strains')
    if strains is not None and not isinstance(strains, dict):
        raise core.MarkerError(f'the strains of {name} are not written as an object in substances.json — left untouched')
    strains = strains or {}
    want = _asked(body, unnamed)
    after = copy.deepcopy(table)

    key = body.get('key')
    if key is None:
        _free(want['label'], strains)
        key = key_for(want['label'], strains)
        if not isinstance(after[substance].get('strains'), dict):
            after[substance]['strains'] = {}
        after[substance]['strains'][key] = want
        new = _add(text, substance, key, want)
        added = True
    else:
        row = strains.get(key) if isinstance(key, str) else None
        if not isinstance(row, dict):
            raise Moved('that strain is no longer in substances.json', 'gone')
        now = shown(key, row)
        was = body.get('was')
        if not isinstance(was, dict) or shown(key, {f: was.get(f) for f in FIELDS}) != now:
            raise Moved('it changed in your file since you opened it', 'changed', key, now)
        if not _same_name(now['label'], want['label']):  # a new name: never one another strain wears
            _free(want['label'], strains)
        fields = {f: want[f] for f in FIELDS if want[f] != now[f]}
        after[substance]['strains'][key].update(fields)
        new = _change(text, substance, key, fields) if fields else None
        added = False
    if new is not None and json.dumps(json.loads(new)) != json.dumps(after):  # (their order too)
        raise core.MarkerError('your table is written in a way this could not follow for sure — left untouched')
    return Plan(substance, key, added, after, new)


def preview(garden: core.Garden, body: dict) -> dict:
    """what a dose would mean with it, before anything is written → the dose's profile (petal_markers_core.profile), and
    the name her file would call it by (None until she names it)"""
    _, text, table = _read(garden)
    p = plan(text, table, body, unnamed='…')
    prof = core.profile(p.substance, body.get('dose'), p.table, garden.settings(), p.key)
    named = p.key if not p.added or (isinstance(body.get('label'), str) and body['label'].strip()) else None
    return {'key': named, 'changes': p.text is not None,
            'preview': {k: prof[k] for k in ('duration_h', 'tier', 'why_no_end', 'dose_unit', 'dose_value', 'dose_eff')}}


# ── her file, on disk ───────────────────────────────────────────────────────────────────────────────────────────────
def _keep_copy(garden: core.Garden, raw: bytes) -> str:
    """the file as it stands, kept → its name in backups/"""
    home = garden.dir / BACKUPS
    home.mkdir(mode=0o700, exist_ok=True)
    os.chmod(home, 0o700)
    stamp, n = time.strftime('%Y-%m-%dT%H%M%S'), 1
    while True:
        name = f'substances.{stamp}{f"-{n}" if n > 1 else ""}.json'
        try:
            fd = os.open(home / name, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        except FileExistsError:
            n += 1
            continue
        with os.fdopen(fd, 'wb') as f:
            f.write(raw)
            f.flush()
            os.fsync(f.fileno())
        return name


def _replace(garden: core.Garden, raw: bytes, new: bytes) -> str:
    """her table, `new` in the place of `raw`, a copy of `raw` kept first → the copy's name"""
    path = Path(os.path.realpath(garden.substances_path))  # a link of hers stays a link
    kept = _keep_copy(garden, raw)
    mode = stat.S_IMODE(path.stat().st_mode)
    fd, tmp = tempfile.mkstemp(prefix=f'.{path.name}.', suffix='.tmp', dir=path.parent)
    try:
        with os.fdopen(fd, 'wb') as f:
            f.write(new)
            f.flush()
            os.fsync(f.fileno())
        os.chmod(tmp, mode)
        if path.read_bytes() != raw:
            raise core.MarkerError('your table was saved by hand just now, so nothing was written over it — once more')
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise
    return kept


def _sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def save(garden: core.Garden, body: dict) -> dict:
    """a strain added, or changed → {substance, key, strain, added, written, backup, sha} · sha: her file as this write
    left it (what `undo` asks for)"""
    with garden.locked():
        raw, text, table = _read(garden)
        p = plan(text, table, body)
        new = raw if p.text is None else p.text.encode('utf-8')
        kept = None if p.text is None else _replace(garden, raw, new)
    return {'substance': p.substance, 'key': p.key, 'strain': core.strain_of(p.table[p.substance], p.key),
            'added': p.added, 'written': kept is not None, 'backup': kept, 'sha': _sha(new)}


def undo(garden: core.Garden, backup: Any, sha: Any) -> dict:
    """her table exactly as it was before that write, while it still reads as that write left it · a strain a trip wears
    already stays → {backup}"""
    if not isinstance(backup, str) or not _BACKUP.fullmatch(backup):
        raise core.MarkerError('no such copy of your table')
    path = garden.dir / BACKUPS / backup
    if path.is_symlink() or not path.is_file():
        raise core.MarkerError('no such copy of your table')
    with garden.locked():
        raw, _, now = _read(garden)
        if _sha(raw) != sha:
            raise Moved('your table changed since, so nothing was taken back', 'changed')
        old = path.read_bytes()
        before = json.loads(old)
        worn = {(e.get('substance'), e.get('strain')) for e in core.build(garden).of_kind('status.start')}
        for sub, entry in now.items():
            strains = entry.get('strains') if isinstance(entry, dict) else None
            was = (before.get(sub) or {}).get('strains') if isinstance(before.get(sub), dict) else None
            for key in strains if isinstance(strains, dict) else ():
                if key not in (was or {}) and (sub, key) in worn:
                    label = shown(key, strains[key])['label']
                    raise core.MarkerError(f'a trip of yours already wears {label}, so it stays')
        return {'backup': _replace(garden, raw, old)}

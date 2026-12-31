"""🧪 py · A-DIARY · a strain added to her own table, or one of hers changed, from the page (utils/petal_strains.py):

  her file          only that strain's own letters move: every other byte stays (her order, spacing, line ends, keys
                    nothing here knows, a name written twice), whatever way she wrote it, and it reads as the same table
                    with that one change · a new strain is written in the style of the one before it
  a copy first      the file as it stood, byte for byte, 600 in a 700 folder, one per write, never cleaned up
  in one step       written whole beside it, then swapped, its permissions and her link kept, nothing left behind · an
                    edit she saves by hand at that very moment wins
  said in words     a table that doesn't parse, a strain that moved since she opened it, a name already there, a number
                    that can't be one: refused, nothing written, nothing bent into something else
  undo              the very bytes from before, while nothing else moved in it · a strain a trip wears stays
  read at once      the core reads the new strain on its next look, and the preview is what the write gives"""

import json
import os
import random
import stat
import string
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from env import isolate  # noqa: E402

ROOT = isolate('units-strains')
from check import Suite, raises  # noqa: E402

S = Suite('py · units-strains')

from open_webui.utils import petal_markers_core as core  # noqa: E402
from open_webui.utils import petal_strains as PS  # noqa: E402

R = random.Random(20261231)
MOON = {'label': 'Moonpetal', 'potency': 1.4, 'duration_x': 1.2, 'note': 'slow to rise'}
KEPT = 0


def garden(text: str | bytes) -> core.Garden:
    """a garden of its own, her table written as given"""
    global KEPT
    KEPT += 1
    g = core.Garden(ROOT / 'gardens' / f'{KEPT:05d}')
    g.dir.mkdir(parents=True)
    g.substances_path.write_bytes(text if isinstance(text, bytes) else text.encode('utf-8'))
    return g


def ends(a: str, b: str) -> tuple[int, int]:
    """how much two texts share at their start, and at their end"""
    i = 0
    while i < min(len(a), len(b)) and a[i] == b[i]:
        i += 1
    j = 0
    while j < min(len(a), len(b)) - i and a[-1 - j] == b[-1 - j]:
        j += 1
    return i, j


def added(text: str, substance: str, body: dict) -> tuple[str, str]:
    """a strain added to `text`, held to the law → (her file after, what was written into it)"""
    table = json.loads(text)
    p = PS.plan(text, table, {'substance': substance, **body})
    strains = table[substance].get('strains')
    want = json.loads(text)
    want[substance].setdefault('strains', {})
    want[substance]['strains'] = {**(strains or {}), p.key: {f: body.get(f) for f in PS.FIELDS}}
    assert json.loads(p.text) == want and list(json.loads(p.text)[substance]) == list(want[substance]), 'it reads as her table with one strain more'
    i, j = ends(text, p.text)
    gone = text[i: len(text) - j]
    assert not gone or (not strains and 'strains' in table[substance]) or (not table[substance] and not gone.strip()), \
        f'letters of hers left with it: {gone!r}'  # (null, {} and an empty substance make room for it)
    return p.text, p.text[i: len(p.text) - j]


# ── the ways she may have written it ──
PLANTED = json.dumps(core.SUBSTANCES_DEFAULT, ensure_ascii=False, indent=2) + '\n'
HAND = '''{
  "mushrooms": {
    "label": "mushies", "emoji": "🍄", "dose_unit": "g",
    "curve": [ { "dose": 3.5, "duration_h": 6 }, { "dose": 5, "duration_h": 8 } ],
    "my_note":   "never on a full moon",
    "strain_default": "b+",
    "strains": {
      "b+":     { "label": "b+", "potency": 1.0 },
      "pe":     { "label": "penis envy", "potency": null, "duration_x": null, "note": "stronger · lasts longer" }
    },

    "mutation": { "duration_h": 12 }
  },
  "lsd": { "label": "lsd", "emoji": "🌈", "dose_unit": "µg", "curve": [ {"dose": 50, "duration_h": 12} ] }
}
'''
SMALL = '{"mushrooms":{"label":"mushies","strains":{"b+":{"label":"b+","potency":1}}},"lsd":{"label":"lsd"}}'
WAYS = {
    'as it was planted': PLANTED,
    'by hand, one strain a line': HAND,
    'without a space': SMALL,
    'tabs': json.dumps(core.SUBSTANCES_DEFAULT, ensure_ascii=False, indent='\t'),
    'four spaces': json.dumps(core.SUBSTANCES_DEFAULT, ensure_ascii=False, indent=4),
    'letters escaped': json.dumps(core.SUBSTANCES_DEFAULT, indent=2),
    'windows line ends': PLANTED.replace('\n', '\r\n'),
    'on one line': json.dumps(core.SUBSTANCES_DEFAULT, ensure_ascii=False),
    'an empty line between strains': HAND.replace('      "pe": ', '\n      "pe": '),
    'a note to herself among them': HAND.replace('"strains": {', '"strains": {\n      "_mine": "tuned in november",'),
    'a note to herself, last': HAND.replace('lasts longer" }\n', 'lasts longer" },\n      "_mine": "tuned in november"\n'),
}


def _ways(text: str):
    new, wrote = added(text, 'mushrooms', MOON)
    assert '"moonpetal"' in wrote and new.count('"moonpetal"') == 1, wrote
    if '\r\n' in text:
        assert '\n' not in wrote.replace('\r\n', ''), f'her line ends: {wrote!r}'
    again, _ = added(new, 'mushrooms', {'label': 'Golden Teacher', 'potency': None, 'duration_x': None, 'note': None})
    assert list(json.loads(again)['mushrooms']['strains'])[-2:] == ['moonpetal', 'golden-teacher'], 'the next one after it'
    first, _ = added(text, 'lsd', {'label': 'white gel', 'potency': 1.1, 'duration_x': None, 'note': None})
    assert json.loads(first)['lsd']['strains'] == {'white-gel': {'label': 'white gel', 'potency': 1.1, 'duration_x': None, 'note': None}}


for name, text in WAYS.items():
    S.check(f'her file · {name}: one strain more, every other letter where it was', _ways, text)

S.eq('her style · by hand, one strain a line: written the same', added(HAND, 'mushrooms', MOON)[1],
     ',\n      "moonpetal":     { "label": "Moonpetal", "potency": 1.4, "duration_x": 1.2, "note": "slow to rise" }')
S.eq('her style · as it was planted: opened over its lines', added(PLANTED, 'mushrooms', MOON)[1].strip(','),
     '\n      "moonpetal": {\n        "label": "Moonpetal",\n        "potency": 1.4,\n        "duration_x": 1.2,\n        "note": "slow to rise"\n      }')
S.eq('her style · without a space: none added', added(SMALL, 'mushrooms', MOON)[1].strip(','),
     '"moonpetal":{"label":"Moonpetal","potency":1.4,"duration_x":1.2,"note":"slow to rise"}')


def _first_strain():
    """a substance with none yet: its strains are written one step deeper than its own rows"""
    new, wrote = added(PLANTED, 'lsd', {**MOON, 'note': None})
    want = json.loads(PLANTED)
    want['lsd']['strains'] = {'moonpetal': {**MOON, 'note': None}}
    assert new == json.dumps(want, ensure_ascii=False, indent=2) + '\n', wrote
    for how in ('null', '{}', '{ }', '{\n\n    }'):
        text = '{\n  "lsd": {\n    "label": "lsd",\n    "strains": ' + how + ',\n    "emoji": "🌈"\n  }\n}\n'
        new, _ = added(text, 'lsd', MOON)
        assert new == json.dumps({'lsd': {'label': 'lsd', 'strains': {'moonpetal': MOON}, 'emoji': '🌈'}}, ensure_ascii=False, indent=2) + '\n', new
    assert added('{"lsd": {}}', 'lsd', MOON)[0] == '{"lsd": ' + json.dumps({'strains': {'moonpetal': MOON}}) + '}'


S.check('her style · the first strain of a substance: nothing there, null, {} · its own indentation, one step deeper', _first_strain)

# ── one of hers, changed ──
PE = {'label': 'penis envy', 'potency': None, 'duration_x': None, 'note': 'stronger · lasts longer'}


def changed(text: str, key: str, was: dict, **to) -> str:
    p = PS.plan(text, json.loads(text), {'substance': 'mushrooms', 'key': key, 'was': was, **{**was, **to}})
    assert p.text is not None and not p.added
    want = json.loads(text)
    want['mushrooms']['strains'][key].update({k: v for k, v in to.items()})
    assert json.loads(p.text) == want, 'it reads as her table with that one change'
    return p.text


def _change():
    row = '"pe":     { "label": "penis envy", "potency": null, "duration_x": null, "note": "stronger · lasts longer" }'
    assert row in HAND
    assert changed(HAND, 'pe', PE, potency=1.5) == HAND.replace(row, row.replace('"potency": null', '"potency": 1.5'))
    assert changed(HAND, 'pe', PE, label='Penis Envy', note=None) == HAND.replace(
        row, row.replace('"penis envy"', '"Penis Envy"').replace('"stronger · lasts longer"', 'null'))
    b = {'label': 'b+', 'potency': 1.0, 'duration_x': None, 'note': None}
    # a field that isn't there yet joins the end of its row; her 1.0 stays 1.0
    assert changed(HAND, 'b+', b, note='my usual') == HAND.replace('"potency": 1.0 }', '"potency": 1.0, "note": "my usual" }')
    assert changed(PLANTED, 'b+', b, duration_x=0.9, note='x') == PLANTED.replace('"potency": 1.0\n', '"potency": 1.0,\n        "duration_x": 0.9,\n        "note": "x"\n')
    assert changed(SMALL, 'b+', b, potency=1.25) == SMALL.replace('"potency":1}', '"potency":1.25}')
    same = PS.plan(HAND, json.loads(HAND), {'substance': 'mushrooms', 'key': 'pe', 'was': PE, **PE})
    assert same.text is None and same.key == 'pe', 'nothing changed: nothing to write'
    for text in WAYS.values():
        if '"pe"' in text:
            changed(text, 'pe', PE, potency=2, duration_x=1.3)


S.check('one of hers changed · only the values that moved, a field that was missing joins its row, her 1.0 stays 1.0', _change)


def _odd():
    """rows written in ways she might: a name twice (json reads the last), fields nobody here knows, a number as words"""
    twice = '{"mushrooms": {"strains": {"pe": {"label": "old"}, "b+": {"label": "b+"}, "pe": {"label": "new", "label": "pe", "mine": [1, {"x": 2}], "potency": "1.2"}}}}'
    was = {'label': 'pe', 'potency': None, 'duration_x': None, 'note': None}
    p = PS.plan(twice, json.loads(twice), {'substance': 'mushrooms', 'key': 'pe', 'was': was, **was, 'label': 'PE'})
    assert p.text == twice.replace('"label": "pe"', '"label": "PE"'), p.text
    p = PS.plan(twice, json.loads(twice), {'substance': 'mushrooms', 'key': 'pe', 'was': was, **was, 'potency': 1.2})
    assert p.text == twice.replace('"1.2"', '1.2'), p.text
    empty = '{"mushrooms": {"strains": {"b+": {"label": "b+"}, "pe": {}}}}'
    p = PS.plan(empty, json.loads(empty), {'substance': 'mushrooms', 'key': 'pe', 'was': was, **was, 'note': 'x'})
    assert p.text == empty.replace('"pe": {}', '"pe": {"note": "x"}'), p.text
    bare = '{"mushrooms": {"strains": {"_about": "mine", "pe": "stronger"}}}'  # a row that is only words
    p = PS.plan(bare, json.loads(bare), {'substance': 'mushrooms', **MOON})
    assert p.text == bare.replace('"stronger"', '"stronger", "moonpetal": ' + json.dumps(MOON)), p.text


S.check('her odd rows · a name written twice, fields nobody knows, a number in quotes, an empty row: only what she asked moves', _odd)


def _spaces() -> str:
    return R.choice(['', '', ' ', '  ', '\n', '\n  ', '\n\t', '\r\n    ', ' \n\n '])


def _word(v) -> str:
    return json.dumps(v, ensure_ascii=R.random() < 0.3)


class Row(dict):
    """a strain, and the very letters it was written with: each of its members, then the whole"""

    def __init__(self, fields: dict):
        super().__init__(fields)
        self.parts = {k: (_spaces() + _word(k) + _spaces() + ':' + _spaces(), _write(v), _spaces()) for k, v in fields.items()}
        self.text = '{' + _spaces() + ','.join(''.join(p) for p in self.parts.values()) + '}'


def _write(v) -> str:
    """json, spaced any way at all"""
    if isinstance(v, Row):
        return v.text
    if isinstance(v, dict):
        return '{' + _spaces() + ','.join(_spaces() + _word(k) + _spaces() + ':' + _spaces() + _write(x) + _spaces() for k, x in v.items()) + '}'
    if isinstance(v, list):
        return '[' + ','.join(_spaces() + _write(x) + _spaces() for x in v) + ']'
    return _word(v)


def _thing(deep: int = 0):
    k = R.random()
    if deep < 2 and k < 0.2:
        return {_name(): _thing(deep + 1) for _ in range(R.randint(0, 3))}
    if deep < 2 and k < 0.3:
        return [_thing(deep + 1) for _ in range(R.randint(0, 3))]
    return R.choice([None, True, 0, -1.5, 1.0, 12, 'x', '', 'a "quoted" \\ word', 'mushies 🍄', '{"not": 1}', 'a,b:c}', '\n', '"', ']'])


def _name() -> str:
    return R.choice(['label', 'emoji', 'note', 'mine', 'tiers', '_about', 'a "b"', 'é{', '🌸', ''.join(R.choice(string.ascii_lowercase) for _ in range(4))])


def _strain() -> Row:
    fields = {'label': R.choice(['b+', 'pe', 'x y']), 'potency': R.choice([None, 1.0, 2]), 'duration_x': R.choice([None, 1.1]), 'note': R.choice([None, 'n', '}']), 'odd': _thing(1)}
    names = R.sample(list(fields), len(fields))
    return Row({f: fields[f] for f in names if R.random() < 0.7})


def _one_changed(text: str, rows: dict) -> bool:
    """one of its strains changed · all that stands around that strain, and every member of it she didn't touch, is
    letter for letter as she wrote it"""
    key = R.choice([k for k, v in rows.items() if isinstance(v, Row)])
    row, now = rows[key], PS.shown(key, rows[key])
    to = {**now, R.choice(['potency', 'duration_x']): R.choice([0.7, 1.9]), 'note': R.choice([now['note'], 'new "words"'])}
    p = PS.plan(text, json.loads(text), {'substance': 'sub', 'key': key, 'was': now, **to})
    moved_ = {f: to[f] for f in PS.FIELDS if to[f] != now[f]}
    want = json.loads(text)
    want['sub']['strains'][key].update(moved_)
    assert moved_ and json.loads(p.text) == want, (text, p.text)
    if text.count(row.text) != 1:
        return False
    before, after = text.split(row.text)
    assert p.text.startswith(before) and p.text.endswith(after), f'around it: {text!r} → {p.text!r}'
    inside = p.text[len(before): len(p.text) - len(after)]
    for name, (head, value, tail) in row.parts.items():
        assert head + (json.dumps(moved_[name], ensure_ascii=False) if name in moved_ else value) in inside, f'{name}: {row.text!r} → {inside!r}'
    return True


def _fuzz():
    adds = edits = 0
    for _ in range(4000):
        table = {_name(): _thing() for _ in range(R.randint(0, 2))}
        rows = R.choice([None, {}, {k: (_strain() if R.random() < 0.85 else _thing(1)) for k in R.sample(['b+', 'pe', 'z', '_a', 'q"'], R.randint(1, 4))}])
        entry = {_name(): _thing() for _ in range(R.randint(0, 3))}
        if R.random() < 0.85:
            entry['strains'] = rows
        entry.update({_name(): _thing() for _ in range(R.randint(0, 2))})
        table['sub'] = entry
        table.update({_name() + '2': _thing() for _ in range(R.randint(0, 2))})
        text = _spaces() + _write(table) + _spaces()
        assert json.loads(text) == table
        added(text, 'sub', {'label': R.choice(['Moon', 'été 🌸', 'q"q', 'a\\b']), 'potency': R.choice([None, 0.8, 3]), 'duration_x': None, 'note': R.choice([None, 'x "y"\nz'])})
        adds += 1
        if any(isinstance(v, Row) for v in (entry.get('strains') or {}).values()):
            edits += _one_changed(text, entry['strains'])
    assert adds == 4000 and edits > 900, (adds, edits)
    return f'{adds} added · {edits} changed'


S.check('4,000 random tables, spaced any way at all · one strain more or one changed, every other letter where it was', _fuzz)

# ── the name her file calls it by ──
S.eq('its key · its letters, numbers and + signs, never one that is taken',
     [PS.key_for(*a) for a in (('Golden Teacher', {}), ('B+', {}), ('  Été ~ d’or ', {}), ('金色の先生', {}), ('🌸', {}), ('PE', {'pe': 1}), ('pe', {'pe': 1, 'pe-2': 1}))],
     ['golden-teacher', 'b+', 'été-d-or', '金色の先生', 'strain', 'pe-2', 'pe-3'])

# ── refused, in words ──
T = json.loads(HAND)
NEW = {'substance': 'mushrooms', **MOON}


def said(body: dict, text: str = HAND) -> str:
    try:
        PS.plan(text, json.loads(text), body)
    except core.MarkerError as e:
        return str(e)
    return 'accepted'


S.eq('refused · no name, a name too long, a broken letter, words that are no words',
     [said({**NEW, 'label': v}) for v in (None, '   ', 'x' * 61, 'a\x00b', '\ud83d', 7)],
     ['it needs a name', 'it needs a name', 'its name is 61 characters long, it holds 60', 'its name holds a character that can’t be written',
      'its name holds a character that can’t be written', 'its name should be words'])
S.eq('refused · a number that can’t be one: 0, below it, a word, true, not finite · a percentage says what it would be',
     [said({**NEW, 'potency': v})[:41] for v in (0, -1, 'strong', True, float('nan'), float('inf'), [1])] + [said({**NEW, 'duration_x': 150})],
     [x[:41] for x in ['potency should be above 0 (1 is the same as your usual'] * 2 + ['potency should be a number, like 1.5 (or empty'] * 5]
     + ['how long it lasts × 150 is past anything real · 150 % is × 1.5'])
S.eq('taken as she types it · a comma, a string, 80 for an extract, nothing at all',
     [PS.plan(HAND, T, {**NEW, 'potency': v}).table['mushrooms']['strains']['moonpetal']['potency'] for v in ('1,5', ' 2 ', 80, '', None)], [1.5, 2.0, 80, None, None])
S.eq('refused · a substance not in her table, strains written as something else',
     [said({**NEW, 'substance': 'salvia'}), said({**NEW, 'substance': None}), said(NEW, '{"mushrooms": {"label": "mushies", "strains": ["b+"]}}')],
     ['that substance is not in substances.json'] * 2 + ['the strains of mushies are not written as an object in substances.json — left untouched'])


def moved(body: dict, text: str = HAND) -> tuple:
    e = raises(PS.Moved, PS.plan, text, json.loads(text), body)
    return e.code, e.key, e.strain


S.eq('a name already there · said, with the strain that wears it (however it’s spaced or cased)',
     [moved({**NEW, 'label': v}) for v in ('B+', ' Penis   ENVY ')],
     [('exists', 'b+', {'label': 'b+', 'potency': 1.0, 'duration_x': None, 'note': None}), ('exists', 'pe', PE)])
S.eq('a new name for one of hers · never another strain’s; its own name cased anew is fine',
     (moved({'substance': 'mushrooms', 'key': 'pe', 'was': PE, **PE, 'label': 'B+'})[0],
      PS.plan(HAND, T, {'substance': 'mushrooms', 'key': 'pe', 'was': PE, **PE, 'label': 'PENIS ENVY'}).added), ('exists', False))
S.eq('one that moved since she opened it · said, with how it reads now; one that’s gone says so; never without what she saw',
     [moved({'substance': 'mushrooms', 'key': 'pe', 'was': w, **PE}) for w in ({**PE, 'potency': 1.5}, None)]
     + [moved({'substance': 'mushrooms', 'key': 'apex', 'was': PE, **PE})],
     [('changed', 'pe', PE)] * 2 + [('gone', None, None)])


# ── on disk ──
def mode(p: Path) -> int:
    return stat.S_IMODE(p.stat().st_mode)


def _disk():
    g = garden(HAND)
    os.chmod(g.substances_path, 0o640)
    r = PS.save(g, NEW)
    after = g.substances_path.read_bytes()
    assert (r['key'], r['added'], r['written'], r['strain']) == ('moonpetal', True, True, {'key': 'moonpetal', **MOON}), r
    assert after.decode() == added(HAND, 'mushrooms', MOON)[0] and mode(g.substances_path) == 0o640, 'her file, its permissions kept'
    home = g.dir / 'backups'
    assert (home / r['backup']).read_bytes() == HAND.encode() and mode(home / r['backup']) == 0o600 and mode(home) == 0o700, 'the copy first'
    r2 = PS.save(g, {'substance': 'mushrooms', 'key': 'moonpetal', 'was': MOON, **MOON, 'potency': 1.5})
    assert not r2['added'] and r2['written'] and (home / r2['backup']).read_bytes() == after and r2['backup'] != r['backup'], r2
    r3 = PS.save(g, {'substance': 'mushrooms', 'key': 'moonpetal', 'was': {**MOON, 'potency': 1.5}, **MOON, 'potency': 1.5})
    assert not r3['written'] and r3['backup'] is None and r3['sha'] == r2['sha'], 'nothing changed: nothing written, no copy'
    assert sorted(p.name for p in home.iterdir()) == sorted([r['backup'], r2['backup']]), 'one copy for each write'
    assert sorted(p.name for p in g.dir.iterdir()) == ['.markers.lock', 'backups', 'substances.json'], 'nothing left behind'


S.check('on disk · a copy first (600 in 700, byte for byte), then her file in one step, its permissions kept, nothing left behind', _disk)


def _link():
    g = garden(HAND)
    far = g.dir.parent / 'her-own-place.json'
    far.write_text(HAND, encoding='utf-8')
    g.substances_path.unlink()
    g.substances_path.symlink_to(far)
    PS.save(g, NEW)
    assert g.substances_path.is_symlink() and 'moonpetal' in json.loads(far.read_text(encoding='utf-8'))['mushrooms']['strains']


S.check('on disk · a table she keeps behind a link: the link stays, the file it leads to is written', _link)


def _untouched():
    for text, words in [(HAND.replace('"b+":', '"b+"'), 'substances.json does not parse (line 8) — left untouched'), (b'\xff\xfe{}', 'substances.json is not plain utf-8 text — left untouched'),
                        ('[]', 'substances.json should be an object of substances — left untouched'), ('\ufeff' + HAND, 'substances.json does not parse (line 1) — left untouched')]:
        g = garden(text)
        stood = g.substances_path.read_bytes()
        assert str(raises(core.MarkerError, PS.save, g, NEW)) == words, words
        assert g.substances_path.read_bytes() == stood and not (g.dir / 'backups').exists(), 'untouched, not even a copy'
    g = garden(HAND)
    raises(core.MarkerError, PS.save, g, {**NEW, 'potency': 0})
    raises(PS.Moved, PS.save, g, {**NEW, 'label': 'b+'})
    assert g.substances_path.read_text(encoding='utf-8') == HAND and not (g.dir / 'backups').exists()


S.check('refused · a table that doesn’t parse, isn’t utf-8, isn’t an object, a strain that can’t be: her file as it stood, no copy made', _untouched)


def _by_hand():
    """she saves the file by hand between our look and our write: hers wins, ours says so"""
    g = garden(HAND)
    real, hers = PS._keep_copy, HAND.replace('never on a full moon', 'only on a full moon')

    def keep_then_she_saves(garden_, raw):
        name = real(garden_, raw)
        g.substances_path.write_text(hers, encoding='utf-8')
        return name

    PS._keep_copy = keep_then_she_saves
    try:
        e = raises(core.MarkerError, PS.save, g, NEW)
    finally:
        PS._keep_copy = real
    assert 'saved by hand just now' in str(e) and g.substances_path.read_text(encoding='utf-8') == hers, str(e)
    assert sorted(p.name for p in g.dir.iterdir()) == ['.markers.lock', 'backups', 'substances.json'], 'nothing left behind'
    PS.save(g, NEW)
    assert g.substances_path.read_text(encoding='utf-8') == added(hers, 'mushrooms', MOON)[0], 'asked again: hers, and the strain'


S.check('on disk · she saves it by hand at that very moment: hers wins, and asking again keeps both', _by_hand)


# ── taken back ──
def _undo():
    g = garden(HAND)
    r = PS.save(g, NEW)
    PS.undo(g, r['backup'], r['sha'])
    assert g.substances_path.read_bytes() == HAND.encode(), 'the very bytes from before'
    assert len(list((g.dir / 'backups').iterdir())) == 2, 'what stood there was kept first too'
    r = PS.save(g, {'substance': 'mushrooms', 'key': 'pe', 'was': PE, **PE, 'potency': 1.5})
    PS.undo(g, r['backup'], r['sha'])
    assert g.substances_path.read_bytes() == HAND.encode(), 'a change as well'
    r = PS.save(g, NEW)
    g.substances_path.write_text(g.substances_path.read_text(encoding='utf-8') + '\n', encoding='utf-8')
    stood = g.substances_path.read_bytes()
    assert raises(PS.Moved, PS.undo, g, r['backup'], r['sha']).code == 'changed' and g.substances_path.read_bytes() == stood, 'it moved since: nothing taken back'
    for name in ('../settings.json', 'substances.json', '/etc/passwd', 'substances.2026-01-01T000000.json', None, 3):
        assert str(raises(core.MarkerError, PS.undo, g, name, r['sha'])) == 'no such copy of your table', name


S.check('undo · the very bytes from before, a copy kept of what stood there · refused once the file moved, or for a copy that isn’t one', _undo)


def _worn():
    g = garden(HAND)
    r = PS.save(g, NEW)
    core.write(g, {'kind': 'status.start', 'via': 'owui', 'substance': 'mushrooms', 'dose': '3.5', 'strain': 'moonpetal'})
    assert str(raises(core.MarkerError, PS.undo, g, r['backup'], r['sha'])) == 'a trip of yours already wears Moonpetal, so it stays'
    assert 'moonpetal' in g.table()['mushrooms']['strains']


S.check('undo · a strain a trip of hers wears already stays', _worn)


# ── read at once ──
def _at_once():
    g = garden(PLANTED)
    look = PS.preview(g, {**NEW, 'dose': '3.5'})
    assert not (g.dir / 'backups').exists() and g.substances_path.read_text(encoding='utf-8') == PLANTED, 'a preview writes nothing'
    assert look['key'] == 'moonpetal' and look['changes'] and abs(look['preview']['dose_eff'] - 4.9) < 1e-9, look
    r = PS.save(g, NEW)
    p = core.profile('mushrooms', '3.5', g.table(), g.settings(), r['key'])
    assert {k: p[k] for k in look['preview']} == look['preview'], 'the preview is what the write gives'
    e = core.write(g, {'kind': 'status.start', 'via': 'owui', 'substance': 'mushrooms', 'dose': '3.5', 'strain': r['key'], 'taken_at': 1_800_000_000, 'at': 1_800_000_000}, now=1_800_000_000)
    tl = core.build(g).status_timeline(core.build(g).events[e['id']])
    assert tl['strain'] == {'key': 'moonpetal', **MOON} and tl['end'] == round(1_800_000_000 + p['duration_h'] * 3600), tl
    unnamed = PS.preview(g, {**NEW, 'label': '', 'dose': '5'})
    assert unnamed['key'] is None and unnamed['preview']['dose_eff'] == 7.0, unnamed
    assert not PS.preview(g, {'substance': 'mushrooms', 'key': 'moonpetal', 'was': MOON, **MOON})['changes']


S.check('read at once · the core reads it on its next look, a trip can wear it, and the preview was what the write gave', _at_once)

sys.exit(S.done())

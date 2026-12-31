"""🧪 api · A-DIARY · the strain's doors: added to her own table (or one of hers changed) through /markers/strain, read by
/now, /preview and a trip on the very next ask (no restart), a preview that writes nothing, her file moved under the page
said with what stands there (409), nonsense refused in words (400), undo, and never open to anyone but her · her table is
the replica's own stand-in, put back as it stood"""

import json
import stat
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from api import Api  # noqa: E402
from check import Suite  # noqa: E402

S = Suite('api · her strains')
A = Api()
M = '/api/v1/petal/markers'
A.get(f'{M}/now')  # (her garden is planted on the first look)
HOME = A.app() / 'trip-markers'
TABLE = HOME / 'substances.json'
STOOD = TABLE.read_bytes()
HAND = '''{
  "mushrooms": {
    "label": "mushies", "emoji": "🍄", "dose_unit": "g",
    "curve": [ { "dose": 3.5, "duration_h": 6 }, { "dose": 5, "duration_h": 8 } ],
    "tiers": [ { "from": 3.5, "label": "the first gate" }, { "from": 5, "label": "the deep garden" } ],
    "mine":  "a line only she reads",
    "strain_default": "b+",
    "strains": {
      "b+":  { "label": "b+", "potency": 1.0 },
      "pe":  { "label": "penis envy", "potency": null, "duration_x": null, "note": "stronger · lasts longer" }
    }
  },
  "lsd": { "label": "lsd", "emoji": "🌈", "dose_unit": "µg", "curve": [ { "dose": 50, "duration_h": 12 } ] }
}
'''
MOON = {'label': 'Moonpetal', 'potency': 1.5, 'duration_x': 1.1, 'note': 'slow to rise'}
NEW = {'substance': 'mushrooms', **MOON}
PE = {'label': 'penis envy', 'potency': None, 'duration_x': None, 'note': 'stronger · lasts longer'}


def strains(sub: str = 'mushrooms') -> dict:
    """her strains as the page is told them"""
    row = next(x for x in A.get(f'{M}/now').json['table'] if x['key'] == sub)
    return {s.pop('key'): s for s in row['strains']}


def mode(p: Path) -> int:
    return stat.S_IMODE(p.stat().st_mode)


try:
    TABLE.write_text(HAND, encoding='utf-8')
    copies = len(list((HOME / 'backups').iterdir())) if (HOME / 'backups').exists() else 0

    # ── only hers ──
    other = A.second_user()
    S.eq('only hers · refused to anyone else, and to no one at all (the write, the preview, the undo)',
         [A.post(f'{M}/{d}', NEW, token=t).status in (401, 403) for t in (other, None) for d in ('strain', 'strain/undo')], [True] * 4)
    S.eq('only hers · her file as it stood', TABLE.read_text(encoding='utf-8'), HAND)

    # ── a preview writes nothing ──
    look = A.post(f'{M}/strain', {**NEW, 'dose': '3.5', 'dry_run': True})
    S.eq('preview · what 3.5 g would mean with it, and the name her file would call it by',
         (look.status, look.json), (200, {'key': 'moonpetal', 'changes': True, 'preview': {
             'duration_h': 8.8, 'tier': {'label': 'the deep garden', 'from': 5, 'has_note': False}, 'why_no_end': None, 'dose_unit': 'g',
             'dose_value': 3.5, 'dose_eff': 5.25}}))
    S.eq('preview · nothing written, no copy made', (TABLE.read_text(encoding='utf-8') == HAND, (HOME / 'backups').exists() and
         len(list((HOME / 'backups').iterdir())) != copies), (True, False))

    # ── added ──
    r = A.post(f'{M}/strain', NEW)
    line = ',\n      "moonpetal":  { "label": "Moonpetal", "potency": 1.5, "duration_x": 1.1, "note": "slow to rise" }'
    S.eq('added · answered with its key and its row', (r.status, r.json['key'], r.json['added'], r.json['strain']), (200, 'moonpetal', True, {'key': 'moonpetal', **MOON}))
    S.eq('added · her file: that line, in her own style, after her last strain, and every other letter where it was',
         TABLE.read_text(encoding='utf-8'), HAND.replace('lasts longer" }\n', f'lasts longer" }}{line}\n'))
    copy = HOME / 'backups' / r.json['backup']
    S.eq('added · a copy first: byte for byte, 600 in a 700 folder', (copy.read_bytes(), mode(copy), mode(copy.parent)), (HAND.encode(), 0o600, 0o700))
    S.eq('at once · the very next /now holds it, last', list(strains())[-1], 'moonpetal')
    S.eq('at once · /preview reads its potency and its length', [(A.get(f'{M}/preview?substance=mushrooms&dose=3.5&strain=moonpetal').json or {}).get(k)
                                                                 for k in ('dose_eff', 'duration_h')], [5.25, 8.8])
    t0 = int(time.time()) - 60
    trip = A.post(f'{M}/trip', {'substance': 'mushrooms', 'dose': '3.5', 'strain': 'moonpetal', 'taken_at': t0, 'via': 'owui'})
    S.eq('at once · a trip wears it: its end reads her new length', (trip.status, trip.json['timeline']['strain']['label'], trip.json['timeline']['ends_at']),
         (200, 'Moonpetal', t0 + round(8.8 * 3600)))
    no = A.post(f'{M}/strain/undo', {'backup': r.json['backup'], 'sha': r.json['sha']})
    S.eq('undo · a strain a trip of hers wears stays, said in words', (no.status, no.json['detail'], 'moonpetal' in strains()), (400, 'a trip of yours already wears Moonpetal, so it stays', True))
    A.post(M, {'kind': 'void', 'ref': trip.json['id'], 'reason': 'never happened', 'via': 'owui'})
    back = A.post(f'{M}/strain/undo', {'backup': r.json['backup'], 'sha': r.json['sha']})
    S.eq('undo · the trip voided: her file is the very bytes it was', (back.status, TABLE.read_text(encoding='utf-8') == HAND, 'moonpetal' in strains()), (200, True, False))
    S.eq('undo · only once: the file reads differently now', A.post(f'{M}/strain/undo', {'backup': r.json['backup'], 'sha': r.json['sha']}).status, 409)

    # ── one of hers, changed ──
    r = A.post(f'{M}/strain', {'substance': 'mushrooms', 'key': 'pe', 'was': PE, **PE, 'potency': 1.6})
    S.eq('changed · only that number moved in her file', (r.status, r.json['added'], TABLE.read_text(encoding='utf-8')),
         (200, False, HAND.replace('"penis envy", "potency": null', '"penis envy", "potency": 1.6')))
    late = A.post(f'{M}/strain', {'substance': 'mushrooms', 'key': 'pe', 'was': PE, **PE, 'potency': 2})
    S.eq('changed since she opened it · 409, with how it reads now', (late.status, late.json['detail']),
         (409, {'code': 'changed', 'message': 'it changed in your file since you opened it', 'key': 'pe', 'strain': {**PE, 'potency': 1.6}}))
    same = A.post(f'{M}/strain', {'substance': 'mushrooms', 'key': 'pe', 'was': {**PE, 'potency': 1.6}, **PE, 'potency': 1.6})
    S.eq('kept as it was · nothing written, no copy', (same.status, same.json['written'], same.json['backup']), (200, False, None))
    first = A.post(f'{M}/strain', {'substance': 'lsd', 'label': 'white gel', 'potency': '1,1', 'duration_x': None, 'note': None})
    S.eq('a substance with none yet · its first strain, a comma read as she typed it', (first.status, strains('lsd')),
         (200, {'white-gel': {'label': 'white gel', 'potency': 1.1, 'duration_x': None, 'note': None}}))

    # ── refused, her file as it stood ──
    stood = TABLE.read_bytes()
    S.eq('refused · nonsense, in words', [(x.status, x.json['detail']) for x in (A.post(f'{M}/strain', {**NEW, **b}) for b in (
        {'potency': 0}, {'duration_x': 'long'}, {'label': '  '}, {'substance': 'salvia'}))],
         [(400, 'potency should be above 0 (1 is the same as your usual, empty is not tuned yet)'), (400, 'how long it lasts should be a number, like 1.5 (or empty: not tuned yet)'),
          (400, 'it needs a name'), (400, 'that substance is not in substances.json')])
    dup = A.post(f'{M}/strain', {**NEW, 'label': 'B+'})
    S.eq('refused · a name already there: 409, with the strain that wears it', (dup.status, dup.json['detail']['code'], dup.json['detail']['key']), (409, 'exists', 'b+'))
    S.eq('refused · a copy that isn’t one of hers', [A.post(f'{M}/strain/undo', {'backup': b, 'sha': 'x'}).status for b in ('../settings.json', None)], [400, 400])
    S.eq('refused · her file as it stood', TABLE.read_bytes(), stood)
    broken = HAND.replace('"b+":', '"b+"')
    TABLE.write_text(broken, encoding='utf-8')
    bad = A.post(f'{M}/strain', NEW)
    S.eq('a table that doesn’t parse · refused with its line, left untouched', (bad.status, bad.json['detail'], TABLE.read_text(encoding='utf-8')),
         (400, 'substances.json does not parse (line 9) — left untouched', broken))
    S.eq('her markers’ folder · nothing left behind by a write', [p.name for p in HOME.iterdir() if p.suffix == '.tmp'], [])
finally:
    TABLE.write_bytes(STOOD)
S.true('her table · put back as it stood', TABLE.read_bytes() == STOOD and json.loads(STOOD))
sys.exit(S.done())

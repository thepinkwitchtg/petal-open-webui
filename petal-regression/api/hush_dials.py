"""🧪 api · A-HUSH-b · her dials are hers, and her listening comes first

her hush.json, planted in the replica's own lenses folder (never the fork's petal-lenses/): every dial she sets reaches
the page as she set it (linger_max 25, linger_growth 1, a floor, her phone's own presence, rows and characters past
the old caps), nonsense refused and said (the pool's `dials`, GET /petal_hush/dials: what she wrote, what is used, why),
a key the rig doesn't know named · and while her voice says a reading is in flight (the stand-in voice holding one by
hand), no whisper is asked in any mode (open · linger · reply · thumb): the answer says `listening` and a retry, the
stand-in model receives nothing · once the reading is over, the same asks are answered"""

import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from api import Api  # noqa: E402
from check import Suite  # noqa: E402
from turns import chat_for, turn_full  # noqa: E402

S = Suite('api · her hush dials')
A = Api()
A.voice_clear()  # 🤫 A-HUSH-b · readings left by suites before let go: hush holds every whisper while her voice reads
ROOT = Path(A.state['root']).resolve()
LENSES = ROOT / 'lenses'
DOOR = '/api/v1/tasks/petal_hush/completions'
CARD = 'stub'
HERS = {'linger_max': 25, 'linger_growth': 1, 'linger_after': 8, 'linger_floor_s': 12, 'presence_min': 0.7, 'presence_min_phone': 0.2,
        'presence_fade_phone': 45, 'max_chars': 300, 'grow_rows': 20, 'keep_rows': 80, 'speak_offset_s': 4,
        'presence_fade': 'soon', 'queue': -2, 'linger_maxx': 9, '_note': 'her own words to herself', 'mine': ['a planted pool line']}


def whispers(mark: int) -> list:
    return [x for x in A.model_log(mark) if (x.get('headers') or {}).get('X-Petal-Kind') == 'whisper']


made = not LENSES.exists()
LENSES.mkdir(parents=True, exist_ok=True)
had = (LENSES / 'hush.json').read_text(encoding='utf-8') if (LENSES / 'hush.json').exists() else None
try:
    (LENSES / 'hush.json').write_text(json.dumps(HERS), encoding='utf-8')
    pool = A.get('/api/v1/tasks/petal_hush/pool').json or {}
    S.eq('pool · her dials as she set them (no cap of 10 on linger_max, growth from 1, a wait of hers)',
         {k: pool.get(k) for k in ('linger_max', 'linger_growth', 'linger_after')}, {'linger_max': 25, 'linger_growth': 1, 'linger_after': 8})
    S.eq('pool · the new dials: her floor, her phone her own', {k: pool.get(k) for k in ('linger_floor_s', 'presence_min', 'presence_min_phone',
                                                                                         'presence_fade_phone')},
         {'linger_floor_s': 12, 'presence_min': 0.7, 'presence_min_phone': 0.2, 'presence_fade_phone': 45})
    S.eq('pool · rows, characters and her offset past the old caps',
         (pool.get('max_chars'), pool.get('grow_rows'), pool.get('keep_rows'), (pool.get('speak') or {}).get('offset_s')), (300, 20, 80, 4))
    S.eq('pool · nonsense refused: her default stands (a word for a fade, a queue below zero)', (pool.get('presence_fade'), pool.get('queue')), (60, 2))
    dials = pool.get('dials') or {}
    S.eq('pool · each dial says whose it is', (dials.get('linger_max', {}).get('by'), dials.get('linger_after', {}).get('by'),
                                               dials.get('reply_read_cps', {}).get('by')), ('yours', 'yours', 'default'))
    S.eq('pool · …and what was refused, and why', (dials.get('presence_fade', {}).get('refused'), dials.get('queue', {}).get('refused')),
         ({'asked': 'soon', 'why': 'not a number'}, {'asked': -2, 'why': 'below zero'}))
    card = A.get('/api/v1/tasks/petal_hush/dials')
    got = card.json or {}
    S.eq('the hush card · answers, from her hush.json', (card.status, got.get('source'), got.get('block')), (200, 'petal-lenses/hush.json', 'v0.31'))
    S.eq('the hush card · names what was refused or adjusted', sorted(got.get('changed') or []), ['presence_fade', 'queue'])
    S.eq('the hush card · a key the rig does not know is named (her notes to herself are hers)', got.get('unknown'), ['linger_maxx'])
    S.true('the hush card · numbers and dial names only: no line of hers', 'a planted pool line' not in json.dumps(got), got)
    S.eq('the hush card · locked to her', A.get('/api/v1/tasks/petal_hush/dials', token=None).status in (401, 403), True)
    (LENSES / 'hush.json').write_text(json.dumps({'linger_after': 0.5, 'linger_growth': 0.5, 'linger_max': 3.6, 'presence_min': 1.4,
                                                  'linger_max_phone': 1}), encoding='utf-8')
    got = A.get('/api/v1/tasks/petal_hush/dials').json or {}
    d = got.get('dials') or {}
    S.eq('adjusted · a wait under 2 s, growth below 1, a half, a share past 1: kept close to hers, each said',
         {k: (d.get(k, {}).get('value'), bool(d.get(k, {}).get('adjusted'))) for k in ('linger_after', 'linger_growth', 'linger_max', 'presence_min')},
         {'linger_after': (2.0, True), 'linger_growth': (1, True), 'linger_max': (4, True), 'presence_min': (1, True)})
    S.true('adjusted · the why in plain words', 'again and again' in d.get('linger_after', {}).get('adjusted', {}).get('why', ''), d.get('linger_after'))
    # as long as she's here: Infinity (her hush.json can say it) and a very large number, both kept, and the pool still JSON
    (LENSES / 'hush.json').write_text(json.dumps({'linger_max': float('inf'), 'linger_after': 86400 * 365, 'linger_growth': 1e6,
                                                  'presence_min': 0}), encoding='utf-8')
    big = A.get('/api/v1/tasks/petal_hush/pool')
    b = big.json or {}
    S.eq('as long as she is here · Infinity kept (JSON-safe), a year of quiet and a growth of a million honoured, presence 0',
         (big.status, b.get('linger_max'), b.get('linger_after'), b.get('linger_growth'), b.get('presence_min')),
         (200, 10**9, 86400 * 365, 1e6, 0))
    note = ((b.get('dials') or {}).get('linger_max') or {}).get('adjusted') or {}
    S.eq('as long as she is here · the card says what she wrote and what is kept', (note.get('asked'), '1,000,000,000' in note.get('why', '')),
         ('Infinity', True))
finally:
    if had is not None:
        (LENSES / 'hush.json').write_text(had, encoding='utf-8')
    else:
        (LENSES / 'hush.json').unlink(missing_ok=True)
        if made:
            shutil.rmtree(LENSES, ignore_errors=True)
S.eq('no hush.json: every dial its default again', (A.get('/api/v1/tasks/petal_hush/dials').json or {}).get('changed'), [])

# ── never mid listening: while her voice reads to her, nothing is asked ──
A.model_knobs()
cid = chat_for(A, CARD, 'hush · her listening first')
t1 = turn_full(A, CARD, cid, None, '[[single]] a story she listens to')
rid = t1['reply']
ASKS = {
    'open': {'mode': 'open'},
    'open-linger': {'mode': 'linger', 'quiet_seconds': 30, 'linger_count': 1},
    'linger': {'mode': 'linger', 'chat_id': cid, 'quiet_seconds': 30, 'linger_count': 1},
    'reply': {'mode': 'reply', 'chat_id': cid, 'message_id': t1['user']},
    'thumb': {'mode': 'thumb', 'chat_id': cid, 'message_id': rid},
}
A.knobs(reading_now=1)  # her voice holds a reading in flight (another tab, her phone, an app reading in her voice)
try:
    mark = A.model_mark()
    held = {k: (A.post(DOOR, body).json or {}) for k, body in ASKS.items()}
    S.eq('listening · every mode answers without a whisper, saying she listens',
         {k: (v.get('whisper'), v.get('listening')) for k, v in held.items()}, {k: (None, True) for k in ASKS})
    S.true('listening · each with a retry for the page', all((v.get('retry_s') or 0) > 0 for v in held.values()), held)
    S.eq('listening · …in its own mode', [held[k].get('mode') for k in ASKS], ['open', 'open-linger', 'linger', 'reply', 'thumb'])
    S.eq('listening · the stand-in model was asked nothing', len(whispers(mark)), 0)
    st, lines, _h = A.lines('POST', DOOR, {'mode': 'open', 'stream': True})
    S.eq('listening · a live ask answers whole and waits too (no line streamed)', (st, (lines[-1] if lines else {}).get('listening') if lines else None,
                                                                                  len(whispers(mark))), (200, True, 0))
    held_before = ((A.get('/api/v1/tasks/petal_hush/pool').json or {}).get('sources') or {}).get('held', {}).get('listening', 0)
    door = A.get('/api/v1/tasks/petal_hush/listening')
    S.eq('the listening door · says she listens, with a retry (nothing asked, nothing held)',
         (door.status, (door.json or {}).get('listening'), (door.json or {}).get('retry_s'), len(whispers(mark)),
          ((A.get('/api/v1/tasks/petal_hush/pool').json or {}).get('sources') or {}).get('held', {}).get('listening', 0) == held_before),
         (200, True, 3, 0, True))
    S.eq('the listening door · locked to her', A.get('/api/v1/tasks/petal_hush/listening', token=None).status in (401, 403), True)
finally:
    A.knobs()
S.eq('the listening door · her voice quiet: false', (A.get('/api/v1/tasks/petal_hush/listening').json or {}).get('listening'), False)
A.knobs(reading='absent')
try:
    S.eq("the listening door · her voice can't say: null (the page asks, as before)",
         (A.get('/api/v1/tasks/petal_hush/listening').json or {}).get('listening', 'missing'), None)
finally:
    A.knobs()
mark = A.model_mark()
free = {k: (A.post(DOOR, body).json or {}) for k, body in ASKS.items()}
S.eq('her voice quiet · every mode asks her model again', {k: bool(v.get('whisper')) for k, v in free.items()}, {k: True for k in ASKS})
S.true('her voice quiet · …nothing says she listens', not any(v.get('listening') for v in free.values()), free)
S.eq('her voice quiet · one whisper asked per mode', len(whispers(mark)), len(ASKS))
pool = A.get('/api/v1/tasks/petal_hush/pool').json or {}
S.true('the pool counts the asks held while she listened (numbers only)', ((pool.get('sources') or {}).get('held') or {}).get('listening', 0) >= 6,
       (pool.get('sources') or {}).get('held'))
sys.exit(S.done())

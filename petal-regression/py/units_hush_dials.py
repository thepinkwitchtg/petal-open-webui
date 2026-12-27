"""🧪 py · A-HUSH-b · her hush dials are hers: every hush.json dial honoured as she set it, whatever its size (linger_max
any whole number: 0 = off, a very large one = as long as she's here · linger_growth from 1 up · the rest likewise) ·
only nonsense refused (not a number, below zero, 0 where it divides) or adjusted (a half where a whole number belongs,
a linger wait under 2 s, a share past 1, Infinity kept JSON-safe), each said with its why · the rows kept never fewer
than the rows her field grows to (said) · the new dials (linger_floor_s · presence_min_phone · presence_fade_phone) ·
never mid listening: while her voice says a reading is in flight, no whisper is asked (the answer the page waits on) ·
a throwaway home, her hush.json a stand-in"""

import asyncio
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from env import isolate  # noqa: E402

ROOT = isolate('units-hush-dials')
from check import Suite  # noqa: E402

S = Suite('py · units-hush-dials')

from open_webui.routers import tasks as TK  # noqa: E402

cfg: dict = {'v': {}}
TK._petal_hush_config = lambda: (cfg['v'], 'stand-in hush.json')


def dial(name, raw):
    return TK._petal_hush_dial({name: raw}, name)


# ── as she set them ──
S.eq('linger_max · any whole number, as she set it (no cap of 10)', [dial('linger_max', n)[0] for n in (25, 100, 1000)], [25, 100, 1000])
S.eq('linger_max · 0 = off, honoured', dial('linger_max', 0), (0, {'value': 0, 'by': 'yours'}))
S.eq('linger_max · Infinity: as long as she is here, kept JSON-safe', dial('linger_max', float('inf'))[0], TK._PETAL_HUSH_MANY)
S.true('linger_max · …and said', 'as long as you are here' in dial('linger_max', float('inf'))[1]['adjusted']['why'], dial('linger_max', float('inf')))
S.eq('linger_growth · from 1 up, as she set it', [dial('linger_growth', g)[0] for g in (1, 1.5, 3, 40)], [1, 1.5, 3, 40])
S.eq('linger_after · long waits as she set them', [dial('linger_after', w)[0] for w in (2, 7, 3600, 86400)], [2, 7, 3600, 86400])
S.eq('linger_floor_s · a floor of her own, 0 lets it go', [dial('linger_floor_s', f)[0] for f in (0, 12, 90)], [0, 12, 90])
S.eq('presence · her phone her own (0 = never blocks), a fade of her own',
     [dial('presence_min_phone', 0)[0], dial('presence_min_phone', 0.4)[0], dial('presence_fade_phone', 15)[0], dial('presence_fade', 900)[0]],
     [0, 0.4, 15, 900])
S.eq('the rest likewise: rows, characters, reading, the pulse, her offset as she set them',
     [dial('grow_rows', 30)[0], dial('keep_rows', 200)[0], dial('max_chars', 500)[0], dial('max_words', 1)[0], dial('reply_read_max', 3600)[0],
      dial('reply_read_cps', 0.5)[0], dial('pulse_pause', 0.3)[0], dial('speak_offset_s', 45)[0], dial('queue', 40)[0]],
     [30, 200, 500, 1, 3600, 0.5, 0.3, 45, 40])
S.eq('unset: her default, said as the default', TK._petal_hush_dial({}, 'linger_after'), (20, {'value': 20, 'by': 'default'}))
S.eq('the new dials: their defaults', [TK._petal_hush_dial({}, n)[0] for n in ('linger_floor_s', 'presence_min_phone', 'presence_fade_phone')],
     [30, 0, 120])

# ── nonsense refused, said with its why (her default stands) ──
for name, raw, why in [('linger_max', -1, 'below zero'), ('linger_max', 'lots', 'not a number'), ('linger_max', True, 'not a number'),
                       ('linger_after', [], 'not a number'), ('linger_floor_s', float('nan'), 'not a number (NaN)'),
                       ('presence_fade', 0, '0 cannot be a pace or a fade (it divides)'), ('max_chars', 0, 'it needs at least 1'),
                       ('presence_min', -0.2, 'below zero')]:
    v, note = dial(name, raw)
    S.eq(f'refused · {name} {raw!r}: {why}', (v, note['by'], note['refused']['why']), (TK._PETAL_HUSH_DIALS[name][0], 'default', why))

# ── adjusted, said with its why ──
v, note = dial('linger_after', 0.5)
S.eq('adjusted · a linger wait under 2 s would ask her model again and again: kept at 2 s', (v, 'again and again' in note['adjusted']['why']), (2.0, True))
v, note = dial('linger_growth', 0.5)
S.eq('adjusted · growth below 1 (each linger sooner than the last): kept at 1', (v, note['adjusted']['asked']), (1, 0.5))
v, note = dial('linger_max', 3.6)
S.eq('adjusted · a whole number: 3.6 kept as 4', (v, note['adjusted']['why']), (4, 'a whole number: 3.6 kept as 4'))
v, note = dial('presence_min', 1.4)
S.eq('adjusted · a share past 1: kept at 1', (v, note['by']), (1, 'yours'))
v, note = dial('linger_max', '25')
S.eq('adjusted · a number written in quotes is still hers (and said)', (v, note['adjusted']['why']), (25, 'a number written in quotes, read as 25'))
v, note = dial('fit_px', '17.5')
S.eq('adjusted · …a half in quotes too', v, 17.5)
cfg['v'] = {'keep_rows': 2, 'grow_rows': 9}
values, notes = TK._petal_hush_dials()
S.eq('the rows kept never fewer than the rows her field grows to (said)', (values['keep_rows'], 'grow_rows (9)' in notes['keep_rows']['adjusted']['why']), (9, True))
S.true('every answer is JSON-safe (Infinity and NaN never cross the wire)',
       json.dumps(TK._petal_hush_dials({'linger_max': float('inf'), 'linger_floor_s': float('nan'), 'presence_min': float('inf')})[1], allow_nan=False) != '')

# ── what the server reads now honours her (the limits, the rows, the size, the offset) ──
cfg['v'] = {'max_chars': 300, 'max_words': 60, 'max_chars_phone': 120, 'grow_rows': 20, 'keep_rows': 80, 'fit_px': 50, 'speak_offset_s': 4}
S.eq('limits · as she set them (the old 200 / 40 caps gone)', (TK._petal_hush_limits({})[1:], TK._petal_hush_limits({'device': 'phone'})[1]),
     ((300, 60), 120))
S.eq('rows · grows to 20, keeps 80 (the old 12 / 64 caps gone)', (TK._petal_hush_rows({}), TK._petal_hush_keep_rows({})), (20, 80))
S.eq('fit_px · 50 (the old 40 cap gone)', TK._petal_hush_fit_px(), 50)
S.eq('speak offset · 4 s', asyncio.run(TK._petal_hush_speak(cfg['v']))['offset_s'], 4)

# ── never mid listening ──
from open_webui.utils import petal_listening as PL  # noqa: E402

real = PL.reading
for said, want in [(True, True), (False, None), (None, None)]:
    async def fake(session=None, said=said):
        return said
    PL.reading = fake
    got = asyncio.run(TK._petal_hush_listening('linger'))
    S.eq(f'listening · her voice says {said}: ' + ('nothing asked, the page waits' if want else 'asked as before'),
         (got or {}).get('listening'), want)
PL.reading = real
async def fake(session=None):
    return True
PL.reading = fake
got = asyncio.run(TK._petal_hush_listening('reply'))
S.eq('listening · the answer: no whisper, its mode, a retry, a reason', (got['whisper'], got['mode'], got['retry_s'] > 0, bool(got['reason'])),
     (None, 'reply', True, True))
PL.reading = real
S.true('listening · counted (numbers only)', TK._PETAL_HUSH_HELD['listening'] >= 2, TK._PETAL_HUSH_HELD)
sys.exit(S.done())

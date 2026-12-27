"""🧪 py · A-VIBES-c · the size her one-row dials were fitted at: the pool's fit_px (hush.json fit_px, 15 by default, her
field before A-VIBES-b · A-HUSH-b: honoured as she set it, only nonsense refused) · the page fits max_chars / max_chars_phone to her field with
it · the dials themselves never move for it: her prompts, the guard and the rows kept of a live line read them as she
set them, so a live whisper is never cut any sooner · a throwaway home, her hush.json a stand-in"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from env import isolate  # noqa: E402

ROOT = isolate('units-hush-fit')
from check import Suite  # noqa: E402

S = Suite('py · units-hush-fit')

from open_webui.routers import tasks as TK  # noqa: E402

cfg: dict = {'v': {}}
TK._petal_hush_config = lambda: (cfg['v'], 'stand-in hush.json')


def fit(v: dict):
    cfg['v'] = v
    return TK._petal_hush_fit_px()


S.eq('fit_px · none set: 15 (her field before A-VIBES-b)', fit({}), 15)
S.eq('fit_px · hers, whole or a half', [fit({'fit_px': 18}), fit({'fit_px': 17.5}), fit({'fit_px': '20'})], [18, 17.5, 20])
S.eq('fit_px · honoured as she set it, small or large (A-HUSH-b: no hidden clamp)', [fit({'fit_px': 2}), fit({'fit_px': 99})], [2, 99])
S.eq('fit_px · nonsense refused: below zero, or 0 (it divides)', [fit({'fit_px': -3}), fit({'fit_px': 0})], [15, 15])
S.eq('fit_px · not a number: 15', [fit({'fit_px': 'big'}), fit({'fit_px': None}), fit({'fit_px': float('nan')}), fit({'fit_px': []})],
     [15, 15, 15, 15])

# the dials as she set them, whatever fit_px says: nothing of a live line moves
for v in ({}, {'fit_px': 18}, {'fit_px': 24}):
    cfg['v'] = v
    S.eq(f"dials · a computer's max_chars / max_words as she set them ({v or 'nothing set'})", TK._petal_hush_limits({})[1:], (72, 14))
    S.eq(f"dials · a phone's ({v or 'nothing set'})", TK._petal_hush_limits({'device': 'phone'})[1:], (44, 9))
    S.eq(f"the rows kept of a live line · never fewer ({v or 'nothing set'})", (TK._petal_hush_cap({}), TK._petal_hush_cap({'device': 'phone'})),
         ((72 * 24, 14 * 24), (44 * 40, 9 * 40)))
    S.eq(f"her prompts' {{{{MAX_CHARS}}}} as she set it ({v or 'nothing set'})", TK._petal_hush_limit_values({'device': 'phone'}),
         {'MAX_CHARS': 44, 'MAX_WORDS': 9})
cfg['v'] = {'max_chars': 60, 'max_chars_phone': 33, 'fit_px': 18}
S.eq('her own dials, fitted at her own size: both read back as she wrote them',
     (TK._petal_hush_limits({})[1], TK._petal_hush_limits({'device': 'phone'})[1], TK._petal_hush_fit_px()), (60, 33, 18))

sys.exit(S.done())

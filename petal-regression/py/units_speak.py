"""🧪 py · A-BLOOM 2 · a whisper stays as long as she'd take to say it: the pool's `speak` reads her voice's pace from
its tail.json (merged over the voice's defaults, as the voice merges it), else the gate's GET /v1/petal/tail, else the
defaults (0.065 s a character, a hangul block ×3, never under 0.8 s) · every number kept in range · the offset from
hush.json (1.5 s) · read at most once a minute · a throwaway home, a stand-in gate"""

import asyncio
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from env import isolate  # noqa: E402

ROOT = isolate('units-speak')
from check import Suite  # noqa: E402

S = Suite('py · units-speak')

from open_webui.routers import petal_voice as PV  # noqa: E402
from open_webui.routers import tasks as TK  # noqa: E402

D = {'s_per_char': 0.065, 'hangul_pace_x': 3.0, 'min_expected_s': 0.8}
TAIL = ROOT / 'app' / 'petal-voice' / 'tail.json'
asked: list = []
gate = {'answer': None}


async def stand_in_call(method, path, **kw):
    asked.append((method, path))
    return gate['answer']


PV._call = stand_in_call


def speak(cfg=None):
    TK._PETAL_SPEAK_CACHE.update(at=None, got=None)
    return asyncio.run(TK._petal_hush_speak(cfg or {}))


# ── the numbers ──
S.eq('numbers · her tail.json merged over the voice’s defaults', TK._petal_speak_numbers({'s_per_char': 0.072, 'fit_x': 1.6}, nested=False),
     {**D, 's_per_char': 0.072})
S.eq('numbers · a tail.json without a pace reads the default pace (as the voice does)', TK._petal_speak_numbers({'fit_x': 1.6}, nested=False), D)
S.eq('numbers · out of range, or not a number: kept in range, or the default',
     TK._petal_speak_numbers({'s_per_char': 9, 'hangul_pace_x': True, 'min_expected_s': -3}, nested=False),
     {'s_per_char': 1.0, 'hangul_pace_x': 3.0, 'min_expected_s': 0.0})
S.eq('numbers · the gate’s answer: under knobs, settings or tail too', [TK._petal_speak_numbers(x) for x in (
    {'knobs': {'s_per_char': 0.07}}, {'settings': {'s_per_char': 0.06, 'hangul_pace_x': 2}}, {'tail': {'s_per_char': 0.05}}, {'counts': {}})],
     [{**D, 's_per_char': 0.07}, {**D, 's_per_char': 0.06, 'hangul_pace_x': 2.0}, {**D, 's_per_char': 0.05}, None])

# ── where the pace comes from ──
gate['answer'] = None
got = speak()
S.eq('pace · no tail.json, no gate: the defaults, and 1.5 s after her last word', got, {**D, 'from': 'default', 'offset_s': 1.5})
gate['answer'] = (200, json.dumps({'knobs': {'s_per_char': 0.07, 'hangul_pace_x': 2.5}, 'counts': {'cut': 3}}).encode(), {})
got = speak({'speak_offset_s': 2})
S.eq('pace · no tail.json: the gate’s GET /v1/petal/tail, her offset from hush.json',
     (got, asked[-1]), ({'s_per_char': 0.07, 'hangul_pace_x': 2.5, 'min_expected_s': 0.8, 'from': 'voice', 'offset_s': 2.0},
                        ('GET', '/v1/petal/tail')))
gate['answer'] = (404, b'{"detail": "Not Found"}', {})
S.eq('pace · an older gate (no tail door): the defaults', speak()['from'], 'default')
TAIL.parent.mkdir(parents=True, exist_ok=True)
TAIL.write_text(json.dumps({'s_per_char': 0.059, 'fit_x': 1.6, 'pairs': {'quiet_regen': False}}))
n = len(asked)
got = speak({'speak_offset_s': 'soon'})
S.eq('pace · her tail.json first (the gate never asked), a broken offset is 1.5 s',
     (got, len(asked) - n), ({**D, 's_per_char': 0.059, 'from': 'tail.json', 'offset_s': 1.5}, 0))
S.eq('pace · her offset as she set it, however long (A-HUSH-b), below zero refused (1.5 s)',
     (speak({'speak_offset_s': -4})['offset_s'], speak({'speak_offset_s': 99})['offset_s'], speak({'speak_offset_s': 0})['offset_s']), (1.5, 99, 0))

# read at most once a minute
TK._PETAL_SPEAK_CACHE.update(at=None, got=None)
first = asyncio.run(TK._petal_hush_speak({}))
TAIL.write_text(json.dumps({'s_per_char': 0.08}))
again = asyncio.run(TK._petal_hush_speak({}))
S.eq('pace · read once a minute (a new pace waits its minute)', (first['s_per_char'], again['s_per_char']), (0.059, 0.059))
TK._PETAL_SPEAK_CACHE['at'] -= 61
S.eq('pace · a minute later her new pace is read', asyncio.run(TK._petal_hush_speak({}))['s_per_char'], 0.08)
TAIL.write_text('{not json')
S.eq('pace · a half-written tail.json: the gate, then the defaults', speak()['from'], 'default')

sys.exit(S.done())

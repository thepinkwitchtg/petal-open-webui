"""🧪 api · A-BLOOM 2 · the hush pool hands the page her voice's pace (`speak`): her voice's tail.json first, else its
gate's GET /v1/petal/tail, else the defaults (0.065 s a character) · the replica reads it at every ask (her rig: once a
minute) · numbers only"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from api import Api  # noqa: E402
from check import Suite  # noqa: E402

S = Suite('api · hush speak')
A = Api()
A.voice_clear()  # 🤫 A-HUSH-b · readings left by suites before let go: hush holds every whisper while her voice reads
KNOBS = Path(A.state['voice_knobs'])
TAIL = Path(A.state['app']) / 'petal-voice' / 'tail.json'


def speak() -> dict:
    return (A.get('/api/v1/tasks/petal_hush/pool').json or {}).get('speak') or {}


def voice_knobs(**k) -> None:
    KNOBS.parent.mkdir(parents=True, exist_ok=True)
    KNOBS.write_text(json.dumps(k))


try:
    voice_knobs()
    TAIL.unlink(missing_ok=True)
    S.eq('speak · no tail.json, an older gate: the defaults, 1.5 s after her last word', speak(),
         {'s_per_char': 0.065, 'hangul_pace_x': 3.0, 'min_expected_s': 0.8, 'from': 'default', 'offset_s': 1.5})
    voice_knobs(tail={'knobs': {'s_per_char': 0.07, 'hangul_pace_x': 2.0}, 'counts': {'cut': 1}})
    got = speak()
    S.eq('speak · the gate’s tail door when no tail.json is here', (got.get('from'), got.get('s_per_char'), got.get('hangul_pace_x')),
         ('voice', 0.07, 2.0))
    TAIL.parent.mkdir(parents=True, exist_ok=True)
    TAIL.write_text(json.dumps({'s_per_char': 0.059, 'fit_x': 1.6}))
    got = speak()
    S.eq('speak · her tail.json first', (got.get('from'), got.get('s_per_char'), got.get('hangul_pace_x')), ('tail.json', 0.059, 3.0))
    S.true('speak · numbers and a source name only', all(isinstance(v, (int, float)) for k, v in got.items() if k != 'from'), got)
finally:
    TAIL.unlink(missing_ok=True)
    voice_knobs()

sys.exit(S.done())

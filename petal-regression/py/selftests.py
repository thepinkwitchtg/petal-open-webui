"""🧪 py · the fork's own self-tests (they count their checks: `… N checks bloomed, none wilted`), each run alone on
stand-ins: the markers core (§11.3 · A37), the diary (A39)"""

import os
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from env import FORK, isolate  # noqa: E402

ROOT = isolate('selftests')
from check import Suite  # noqa: E402

S = Suite('py · fork self-tests')
BLOOM = re.compile(r'(\d+) checks bloomed, none wilted')

for label, rel in [('markers core', 'backend/open_webui/utils/petal_markers_core.py'),
                   ('diary', 'backend/open_webui/utils/petal_diary.py')]:
    p = subprocess.run([sys.executable, str(FORK / rel)], cwd=str(ROOT), env=dict(os.environ), capture_output=True,
                       text=True, timeout=600)
    m = BLOOM.search(p.stdout)
    if p.returncode == 0 and m:
        S.tally(f'self-test · {label}', int(m.group(1)))
    else:
        tail = (p.stdout + p.stderr).strip().splitlines()[-6:]
        S.tally(f'self-test · {label}', 0, 1, ' | '.join(tail) or f'exit {p.returncode}')

sys.exit(S.done())

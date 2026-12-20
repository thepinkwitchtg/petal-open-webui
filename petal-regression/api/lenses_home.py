"""🧪 api · her lenses stay home (A-SMALL): hush's lenses (her words and dials, petal-lenses/ at the fork's root on her
rig) are never read by a test. the replica was started with its lenses folder inside its own throwaway root, and that
folder is the one it reads: a stand-in lens planted there is what the pool answers with, and once it's taken away the
pool goes back to the fork's own words and defaults. the fork's own petal-lenses/ is never opened, not even to look"""

import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from api import Api  # noqa: E402
from check import Suite  # noqa: E402
from env import FORK  # noqa: E402

S = Suite('api · her lenses stay home')
A = Api()
ROOT = Path(A.state['root']).resolve()
LENSES = ROOT / 'lenses'
LINE = 'a stand-in lens line, planted by the test'
OPEN = 'a stand-in open lens, planted by the test: one soft line for an empty field'


def replica_env() -> dict:
    """the environment the replica's OWUI was started with (read from the running process itself)"""
    raw = Path(f"/proc/{A.state['pids']['owui']}/environ").read_bytes()
    return dict(x.split('=', 1) for x in raw.decode('utf-8', 'replace').split('\0') if '=' in x)


def sources() -> dict:
    r = A.get('/api/v1/tasks/petal_hush/pool')
    return {'status': r.status, **((r.json or {}).get('sources') or {}), 'mine': (r.json or {}).get('mine'),
            'linger_after': (r.json or {}).get('linger_after')}


try:
    env = replica_env()
    where = Path(env['PETAL_LENSES_DIR']).resolve() if env.get('PETAL_LENSES_DIR') else None
except OSError as e:
    env, where = {}, None
    S.true('the replica’s environment can be read', False, repr(e))
S.true('the replica’s lenses folder lies inside the test root', where is not None and where.is_relative_to(ROOT), where)
S.true('never the fork’s own petal-lenses/', where is not None and not where.is_relative_to(FORK), where)

was = sources()
S.eq('the pool answers', was['status'], 200)
S.true('with nothing planted, no lens is read', was.get('pool') != 'petal-lenses/hush.json'
       and not str(was.get('open_lens') or '').startswith('petal-lenses/'), was)

made = not LENSES.exists()
try:
    LENSES.mkdir(parents=True, exist_ok=True)
    (LENSES / 'hush.json').write_text(json.dumps({'mine': [LINE], 'linger_after': 37}), encoding='utf-8')
    (LENSES / 'hush-open.txt').write_text(OPEN, encoding='utf-8')
    got = sources()
    S.eq('a stand-in hush.json in the test root’s lenses is the one read', got.get('pool'), 'petal-lenses/hush.json')
    S.true('its dials reach the page', LINE in (got.get('mine') or []) and got.get('linger_after') == 37, got)
    S.eq('a stand-in lens of words there is the one read', got.get('open_lens'), 'petal-lenses/hush-open.txt')
finally:
    for name in ('hush.json', 'hush-open.txt'):
        (LENSES / name).unlink(missing_ok=True)
    if made:
        shutil.rmtree(LENSES, ignore_errors=True)

after = sources()
S.true('taken away, the pool goes back to the fork’s own words and defaults',
       after.get('pool') != 'petal-lenses/hush.json' and after.get('open_lens') == was.get('open_lens')
       and LINE not in (after.get('mine') or []), after)

sys.exit(S.done())

"""🧪 api · every Petal door is locked: read from the routers themselves (a new route is covered the day it lands)

for each route under /api/v1/petal, the hush routes in tasks.py and the petal-stream routes in audio:
  no key            → refused (401/403), never answered, never a 500
  a plain user      → refused at every door that asks for her (get_admin_user)
  her key, a GET    → answered without a 500 (whatever it says)
the two open doors are named: petal-stream/health (a health line) and petal-stream/{ticket} (an unguessable ticket,
spent on first use)."""

import ast
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from api import Api  # noqa: E402
from check import Suite  # noqa: E402
from env import FORK  # noqa: E402

S = Suite('api · doors')
A = Api()
BACK = FORK / 'backend' / 'open_webui'
OPEN = {('GET', '/api/v1/audio/petal-stream/health'), ('GET', '/api/v1/audio/petal-stream/{ticket}')}
FILL = {'chat_id': 'no-such-chat', 'iid': 'no-such-incident', 'name': 'no-such-name', 'name:path': 'no-such-name',
        'ticket': 'no-such-ticket', 'feed': 'no-such-feed'}


def routes() -> list[dict]:
    out = []
    files = [(p, '/api/v1/petal') for p in sorted((BACK / 'routers').glob('petal_*.py'))]
    files += [(BACK / 'routers' / 'tasks.py', '/api/v1/tasks'), (BACK / 'routers' / 'audio' / 'petal_stream.py', '/api/v1/audio')]
    for f, prefix in files:
        tree = ast.parse(f.read_text())
        for node in ast.walk(tree):
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            for d in node.decorator_list:
                if not (isinstance(d, ast.Call) and isinstance(d.func, ast.Attribute) and isinstance(d.func.value, ast.Name)
                        and d.func.value.id == 'router' and d.func.attr in ('get', 'post', 'put', 'delete', 'patch')
                        and d.args and isinstance(d.args[0], ast.Constant)):
                    continue
                path = d.args[0].value
                if f.name == 'tasks.py' and 'petal' not in path:
                    continue
                src = ast.unparse(node.args)
                dep = 'admin' if 'get_admin_user' in src else 'verified' if 'get_verified_user' in src else 'none'
                out.append({'method': d.func.attr.upper(), 'path': prefix + path, 'dep': dep, 'file': f.name, 'fn': node.name})
    return out


def concrete(path: str) -> str:
    for k, v in FILL.items():
        path = path.replace('{' + k + '}', v)
    return path


RS = routes()
S.true(f'doors · the routers were read ({len(RS)} doors, every Petal router among them)', len(RS) >= 70 and len({r['file'] for r in RS}) >= 14, len(RS))
plain = A.second_user()
for r in RS:
    key = (r['method'], r['path'])
    label = f"{r['method']} {r['path'].replace('/api/v1/', '')}"
    url = concrete(r['path'])
    body = {} if r['method'] in ('POST', 'PUT', 'PATCH') else None
    if key in OPEN:
        def _open(url=url, r=r):
            got = A.req(r['method'], url, body, token=None)
            assert got.status in (200, 404), got  # health answers · an unknown ticket is gone
        S.check(f'doors · {label} is open by design (named)', _open)
        continue

    def _locked(url=url, r=r):
        got = A.req(r['method'], url, body, token=None)
        shut = got.status == 503 and (got.json or {}).get('code') == 'door-shut'  # a door with no key yet: shut
        assert got.status in (401, 403) or shut, f"{got.status} {got.text[:160]} ({r['fn']} · {r['dep']})"
    S.check(f'doors · {label} refuses no key', _locked)

    if r['dep'] == 'admin':
        def _hers(url=url, r=r):
            got = A.req(r['method'], url, body, token=plain)
            assert got.status in (401, 403), f'{got.status} {got.text[:160]}'
        S.check(f'doors · {label} refuses a plain user', _hers)
    if r['method'] == 'GET' and r['path'].endswith('}') is False and '{' not in r['path']:
        def _answers(url=url):
            got = A.req('GET', url, timeout=60)
            assert got.status < 500, f'{got.status} {got.text[:200]}'
        S.check(f'doors · {label} answers her without a 500', _answers)

sys.exit(S.done())

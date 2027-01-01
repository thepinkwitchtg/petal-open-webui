"""🧪 petal-regression · the replica: OWUI (this fork's backend, its built page), a stand-in model, a stand-in voice

    python3 petal-regression/replica/up.py up    [--py PATH] [--root DIR]   → starts all three, seeds a stand-in admin
    python3 petal-regression/replica/up.py down                             → stops what it started (by its own pids)
    python3 petal-regression/replica/up.py state                            → the running replica's state (json)

everything lives in a throwaway root (her data is never read: HOME, DATA_DIR and Petal-App-Data are the root's own),
on high ports (OWUI 18080 · voice 18100 · model 18200 · the arms' decision service 18300, A60 · the sleep watcher
18400, A61b · the ledger's review door 18500, A61c). the admin is a stand-in
with a random password.
"""

from __future__ import annotations

import argparse
import json
import os
import secrets
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from env import FORK, HERE, PORTS, isolation  # noqa: E402

STATE = HERE / 'out' / 'replica.json'


def find_python(given: str | None = None) -> str:
    """the python that runs this fork's backend: --py · $PETAL_REGRESSION_PY · ~/.venvs/openwebui · backend/.venv"""
    for p in (given, os.environ.get('PETAL_REGRESSION_PY'), str(Path.home() / '.venvs/openwebui/bin/python'),
              str(FORK / 'backend/.venv/bin/python')):
        if p and Path(p).exists():
            return p
    return sys.executable


def _get(url: str, timeout: float = 3) -> int:
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code
    except Exception:
        return 0


def _call(base: str, method: str, path: str, body=None, token: str | None = None) -> dict:
    req = urllib.request.Request(base + path, method=method, data=json.dumps(body).encode() if body is not None else None,
                                 headers={'Content-Type': 'application/json',
                                          **({'Authorization': f'Bearer {token}'} if token else {})})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read() or b'null')


def up(py: str | None = None, root: str | None = None) -> dict:
    if STATE.exists():
        st = json.loads(STATE.read_text())
        if _get(f"http://127.0.0.1:{st['ports']['owui']}/health") == 200:
            return st
    py = find_python(py)
    made = not root
    base_root = Path(root) if root else Path(tempfile.mkdtemp(prefix='petal-regression-replica-'))
    for d in ('home', 'data', 'static', 'app', 'voice', 'forge', 'logs'):
        (base_root / d).mkdir(parents=True, exist_ok=True)
    voice = f"http://127.0.0.1:{PORTS['voice']}/v1"
    env = dict(os.environ)
    for k, v in isolation(base_root, voice).items():
        if v == '':
            env.pop(k, None)  # never followed to her real key or service
        else:
            env[k] = v
    env.update({
        'FAKE_VOICE_HOME': str(base_root / 'voice-standin'),
        'FAKE_VOICE_KNOBS': str(base_root / 'voice-standin' / 'knobs.json'),
        'FAKE_VOICE_LOG': str(base_root / 'voice-standin' / 'speech.jsonl'),
        'STUB_MODEL_LOG': str(base_root / 'model-requests.jsonl'),
        'STUB_MODEL_KNOBS': str(base_root / 'model-standin' / 'knobs.json'),
        # 🍒 A60 · the arms ask a stand-in decision service (away until a suite sets its knobs)
        'PETAL_DECIDE_URL': f"http://127.0.0.1:{PORTS['decide']}",
        'STAND_DECIDE_KNOBS': str(base_root / 'decide-standin' / 'knobs.json'),
        'STAND_DECIDE_LOG': str(base_root / 'decide-standin' / 'asks.jsonl'),
        # 😴 A61b · the sleep check reads a stand-in watcher (no guess until a suite sets its knobs)
        'PETAL_SLEEP_URL': f"http://127.0.0.1:{PORTS['sleep']}",
        'STAND_SLEEP_KNOBS': str(base_root / 'sleep-standin' / 'knobs.json'),
        'STAND_SLEEP_LOG': str(base_root / 'sleep-standin' / 'requests.jsonl'),
        # 🌿 A61c · her picks in the path review reach a stand-in ledger door, with a stand-in admin key
        'PETAL_LEDGER_URL': f"http://127.0.0.1:{PORTS['ledger']}",
        'PETAL_LEDGER_ADMIN_KEY': 'stand-in-ledger-key',
        'STAND_LEDGER_KNOBS': str(base_root / 'ledger-standin' / 'knobs.json'),
        'STAND_LEDGER_LOG': str(base_root / 'ledger-standin' / 'reviews.jsonl'),
        # item 3 · its own record of her word lands where the real ledger keeps it (the fork reads it back from there)
        'STAND_LEDGER_OUT': str(base_root / 'app' / 'petal-ledger'),
        # 🔁 A62 · a replay waits for a shorter quiet here (her rig: 3 s), polled more often
        'PETAL_REPLAY_QUIET_S': '0.6',
        'PETAL_REPLAY_POLL_S': '0.2',
        'PETAL_REPLAY_GATE_POLL_S': '0.3',  # A62c · the gate's early opening noticed quickly
        'PETAL_HUSH_THUMB_RETRY_S': '2',  # HUSH-THUMB · her model away: the page asks again soon
        'PETAL_HUSH_SPEAK_TTL_S': '0',  # A-BLOOM · her voice's pace read at every pool ask (her rig: once a minute)
        'ENABLE_OPENAI_API': 'true',
        'OPENAI_API_BASE_URL': f"http://127.0.0.1:{PORTS['model']}/v1",
        'OPENAI_API_KEY': 'stand-in',
        'AUDIO_TTS_ENGINE': 'openai',
        'AUDIO_TTS_OPENAI_API_BASE_URL': voice,
        'AUDIO_TTS_OPENAI_API_KEY': 'stand-in',
        'AUDIO_TTS_MODEL': 'petal',
        'AUDIO_TTS_VOICE': 'petal',
        'WEBUI_NAME': 'Petal',
        'PORT': str(PORTS['owui']),
        # 0.14 · a session token lives 15 minutes by default (a client is meant to turn it over): the stand-in admin's
        # token is the run's one key, as a long-lived key is on her rig, so here it outlives the longest run
        'ACCESS_TOKEN_MAX_AGE': '12h',
    })
    if (FORK / 'build' / 'index.html').exists():
        env['FRONTEND_BUILD_DIR'] = str(FORK / 'build')
    pids = {}
    logs = base_root / 'logs'
    pids['voice'] = subprocess.Popen([py, str(HERE / 'replica' / 'fake_voice.py'), str(PORTS['voice'])], env=env,
                                     stdout=open(logs / 'voice.log', 'w'), stderr=subprocess.STDOUT,
                                     start_new_session=True).pid
    pids['model'] = subprocess.Popen([py, str(HERE / 'replica' / 'stub_model.py'), str(PORTS['model'])], env=env,
                                     stdout=open(logs / 'model.log', 'w'), stderr=subprocess.STDOUT,
                                     start_new_session=True).pid
    # ☁️ A-CLOUD · the same stand-in as a cloud: its own names, log and knobs · a suite connects it at
    # http://0.0.0.0:<port>/v1 (it reaches this machine, yet its URL is never loopback) and takes it away again
    (base_root / 'cloud-standin').mkdir(parents=True, exist_ok=True)
    cloud_env = {**env, 'STUB_MODEL_IDS': 'cloud-stub,cloud-stub-b', 'STUB_LOG_ALL_HEADERS': '1',
                 'STUB_MODEL_LOG': str(base_root / 'cloud-standin' / 'requests.jsonl'),
                 'STUB_MODEL_KNOBS': str(base_root / 'cloud-standin' / 'knobs.json')}
    pids['cloud'] = subprocess.Popen([py, str(HERE / 'replica' / 'stub_model.py'), str(PORTS['cloud'])], env=cloud_env,
                                     stdout=open(logs / 'cloud.log', 'w'), stderr=subprocess.STDOUT,
                                     start_new_session=True).pid
    (base_root / 'decide-standin').mkdir(parents=True, exist_ok=True)
    pids['decide'] = subprocess.Popen([py, str(HERE / 'replica' / 'stand_decide.py'), str(PORTS['decide'])], env=env,
                                      stdout=open(logs / 'decide.log', 'w'), stderr=subprocess.STDOUT,
                                      start_new_session=True).pid
    for name, script in (('sleep', 'stand_sleep.py'), ('ledger', 'stand_ledger.py')):
        (base_root / f'{name}-standin').mkdir(parents=True, exist_ok=True)
        pids[name] = subprocess.Popen([py, str(HERE / 'replica' / script), str(PORTS[name])], env=env,
                                      stdout=open(logs / f'{name}.log', 'w'), stderr=subprocess.STDOUT,
                                      start_new_session=True).pid
    pids['owui'] = subprocess.Popen([py, '-m', 'uvicorn', 'open_webui.main:app', '--host', '127.0.0.1', '--port',
                                     str(PORTS['owui']), '--forwarded-allow-ips', '*'], cwd=str(FORK / 'backend'), env=env,
                                    stdout=open(logs / 'owui.log', 'w'), stderr=subprocess.STDOUT,
                                    start_new_session=True).pid
    base = f"http://127.0.0.1:{PORTS['owui']}"
    for _ in range(240):
        if _get(base + '/health') == 200:
            break
        time.sleep(1)
    else:
        raise SystemExit(f'the replica did not wake (see {logs}/owui.log)')
    cred = {'email': 'rose@example.test', 'password': secrets.token_urlsafe(18), 'name': 'Rose Stand-in'}
    token = _call(base, 'POST', '/api/v1/auths/signup', cred)['token']
    version = _call(base, 'GET', '/api/version').get('version')
    ui = {'version': version, 'models': ['stub'], 'petalPick': {'on': False, 'rhythm': 'every', 'every': 1}}
    _call(base, 'POST', '/api/v1/users/user/settings/update', {'ui': ui}, token)
    st = {'root': str(base_root), 'ports': PORTS, 'pids': pids, 'token': token, 'email': cred['email'],
          'password': cred['password'], 'base': base, 'python': py, 'version': version,
          'model_log': env['STUB_MODEL_LOG'], 'voice_log': env['FAKE_VOICE_LOG'], 'voice_knobs': env['FAKE_VOICE_KNOBS'],
          'model_knobs': env['STUB_MODEL_KNOBS'],
          'model_clock': str(Path(env['STUB_MODEL_LOG']).with_name('model-clock.jsonl')),  # 🌀 A-LOOP · [[clock]]
          'decide_knobs': env['STAND_DECIDE_KNOBS'], 'decide_log': env['STAND_DECIDE_LOG'],
          'sleep_knobs': env['STAND_SLEEP_KNOBS'], 'sleep_log': env['STAND_SLEEP_LOG'],
          'ledger_knobs': env['STAND_LEDGER_KNOBS'], 'ledger_log': env['STAND_LEDGER_LOG'],
          'cloud_log': cloud_env['STUB_MODEL_LOG'], 'cloud_knobs': cloud_env['STUB_MODEL_KNOBS'],
          'cloud_url': f"http://0.0.0.0:{PORTS['cloud']}/v1",
          'app': str(base_root / 'app'), 'build': env.get('FRONTEND_BUILD_DIR'), 'made_root': made}
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(st, indent=1))
    os.chmod(STATE, 0o600)
    return st


def down() -> None:
    if not STATE.exists():
        return
    st = json.loads(STATE.read_text())
    for name, pid in (st.get('pids') or {}).items():
        try:
            os.killpg(pid, signal.SIGTERM)
        except (ProcessLookupError, PermissionError):
            pass
    time.sleep(1.5)
    for name, pid in (st.get('pids') or {}).items():
        try:
            os.killpg(pid, signal.SIGKILL)
        except (ProcessLookupError, PermissionError):
            pass
    STATE.unlink()
    root = Path(st.get('root') or '')
    if st.get('made_root') and root.name.startswith('petal-regression-replica-'):
        shutil.rmtree(root, ignore_errors=True)  # the throwaway root it made, nothing else


def state() -> dict | None:
    return json.loads(STATE.read_text()) if STATE.exists() else None


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('what', choices=['up', 'down', 'state'])
    ap.add_argument('--py')
    ap.add_argument('--root')
    a = ap.parse_args()
    if a.what == 'up':
        s = up(a.py, a.root)
        print(json.dumps({k: v for k, v in s.items() if k not in ('password', 'token')}, indent=1))
    elif a.what == 'down':
        down()
    else:
        print(json.dumps(state(), indent=1))

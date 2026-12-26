"""🧪 petal-regression · every suite runs on stand-ins

isolate() gives a suite (or the replica) a throwaway HOME, DATA_DIR, STATIC_DIR and Petal-App-Data, and points every
door to a rig service (the launcher, the voice, the live sense, the forge…) at a dead port or a stand-in, all before
anything of OWUI's is imported. nothing here ever reads or writes her real files, and nothing reaches her services.
"""

from __future__ import annotations

import atexit
import os
import shutil
import sys
import tempfile
from pathlib import Path

FORK = Path(__file__).resolve().parents[2]
HERE = FORK / 'petal-regression'
DEAD = 'http://127.0.0.1:9'  # nothing listens there: a door that must stay shut

# the replica's own ports (high, so they never meet her rig's 3000 · 8000 · 8010 · 8100 · 87xx · 88xx)
PORTS = {'owui': 18080, 'voice': 18100, 'model': 18200, 'decide': 18300, 'sleep': 18400, 'ledger': 18500,
         'cloud': 18600}  # ☁️ A-CLOUD · a cloud stand-in, reached at 0.0.0.0 (never loopback by its URL)


def isolation(root: Path, voice_url: str = DEAD + '/v1') -> dict:
    """the environment a suite or the replica runs in (every path inside root)"""
    return {
        'HOME': str(root / 'home'),
        'DATA_DIR': str(root / 'data'),
        'STATIC_DIR': str(root / 'static'),
        'PETAL_APP_DATA': str(root / 'app'),
        'WEBUI_SECRET_KEY': 'petal-regression-stand-in',
        'OFFLINE_MODE': 'true',
        'HF_HUB_OFFLINE': '1',
        'ENABLE_OLLAMA_API': 'false',
        'RAG_EMBEDDING_ENGINE': 'openai',
        'ENABLE_VERSION_UPDATE_CHECK': 'false',
        'ENABLE_TITLE_GENERATION': 'false',
        'ENABLE_TAGS_GENERATION': 'false',
        'ENABLE_FOLLOW_UP_GENERATION': 'false',
        'ENABLE_AUTOCOMPLETE_GENERATION': 'false',
        'PETAL_OWUI_DIR': str(FORK),
        # 🌸 A-SMALL · hush's lenses (her words and dials, petal-lenses/ at the fork's root on her rig) are never read
        # by a test: the replica's lenses folder lives inside this throwaway root
        'PETAL_LENSES_DIR': str(root / 'lenses'),
        # every door to her rig: shut, or a stand-in
        'PETAL_STREAM_TTS_URL': voice_url,
        'PETAL_VOICE_BOX_URL': voice_url.rsplit('/v1', 1)[0] if voice_url.endswith('/v1') else voice_url,
        'PETAL_LAUNCHER_URL': DEAD,
        'PETAL_LAUNCHER_HEALTH': DEAD + '/health',
        'PETAL_LIVE_URL': DEAD,
        'PETAL_EYES_TOKENIZE_URL': DEAD + '/tokenize',
        'PETAL_VOICE_DIR': str(root / 'voice'),
        'PETAL_VOICE_REPORT': str(root / 'voice' / 'report'),
        'PETAL_HARVEST_DIR': str(root / 'app' / 'petal-open-webui' / 'harvests'),
        'PETAL_FORGE_CORE': str(root / 'forge' / 'core'),
        'PETAL_FORGE_PY': str(root / 'forge' / 'core'),
        'PETAL_NAMES_JSON': str(root / 'app' / 'names' / 'names.json'),
        'PETAL_NAMES_PY': str(root / 'nowhere' / 'petal_names.py'),
        'PETAL_STRINGS_NOTES': str(root / 'app' / 'petal-emotions' / 'notes'),
        'PETAL_STRINGS_SHELF': str(root / 'app' / 'petal-emotions' / 'shelf'),
        # '' = taken out of the environment: these keys then live at their defaults inside the throwaway app data,
        # and a key path exported in her shell is never followed to her real key
        'PETAL_VEIL_KEY_FILE': '',
        'PETAL_STREAM_KEY_FILE': '',
        'PETAL_MARK_KEY_FILE': '',
        'PETAL_ASK_KEY_FILE': '',
        'PETAL_OWUI_KEY': '',
        'OWUI_TOKEN': '',
        'PETAL_ROUTE_URL': '',
        # 🍒 A60 · the decision service the arms ask: shut (the replica points it at its own stand-in), never her :8800
        'PETAL_DECIDE_URL': DEAD,
        # 😴 A61b · the sleep watcher: shut (the replica points it at its own stand-in), never her :8794
        'PETAL_SLEEP_URL': DEAD,
        # 🌿 A61c · the ledger's review door: shut (the replica's own stand-in), never her :8781; her key never followed
        'PETAL_LEDGER_URL': DEAD,
        'PETAL_LEDGER_ADMIN_KEY': '',
        'PETAL_LEDGER_PAIRS': '',
        'PETAL_LEDGER_OUT': '',  # item 3 · its record read back from inside the throwaway app data, never hers
    }


def isolate(tag: str, keep: bool = False, voice_url: str = DEAD + '/v1') -> Path:
    """call first thing in a python suite: → the throwaway root (removed at exit unless keep)"""
    root = Path(tempfile.mkdtemp(prefix=f'petal-regression-{tag}-'))
    for d in ('home', 'data', 'static', 'app', 'voice', 'forge'):
        (root / d).mkdir(parents=True, exist_ok=True)
    for k, v in isolation(root, voice_url).items():
        if v == '':
            os.environ.pop(k, None)
        else:
            os.environ[k] = v
    if str(FORK / 'backend') not in sys.path:
        sys.path.insert(0, str(FORK / 'backend'))
    if str(HERE / 'lib') not in sys.path:
        sys.path.insert(0, str(HERE / 'lib'))
    if not keep:
        atexit.register(shutil.rmtree, root, True)
    return root

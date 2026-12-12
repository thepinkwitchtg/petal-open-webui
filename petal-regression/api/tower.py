"""🧪 api · the tower probe (A58b): ./petal-tower.sh against the stand-in model, the way it runs against her vLLM

the same 10-turn chat with 3 pictures, four ways: before (no names, as A57 sent them) · after (each picture named by
the sha256 of its bytes) · every-reply (a new name each reply) · fade (her notes in place after 3 replies). the
stand-in keys its tower the way vLLM ≥ 0.10.2 does (the name, else a hash of the bytes) and charges a stand-in cost
per picture token run through it. what it must show: each picture through the tower once (before and after alike on a
vLLM-like tower), every picture every reply when the name changes, fewer prompt tokens when pictures fade, numbers
only on screen, and a plain word when something on the way lets the names go or vLLM is too old to keep anything.
one `@@petal-measure` line carries the stand-in's numbers"""

import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / 'lib'))
from api import Api  # noqa: E402
from check import Suite  # noqa: E402
from env import PORTS  # noqa: E402

S = Suite('api · the tower probe')
A = Api()
CLI = HERE.parent / 'petal-tower.py'
MODEL = f"http://127.0.0.1:{PORTS['model']}"
SECRET_WORDS = ('garden lantern river', 'what do you feel now', 'here is one more to look at', 'The colours sit softly')


def probe(*args: str, knobs: dict) -> subprocess.CompletedProcess:
    A.model_knobs(**knobs)
    env = {**os.environ, 'VLLM_URL': MODEL}
    return subprocess.run([sys.executable, '-I', str(CLI), *args], capture_output=True, text=True, timeout=600, env=env)


S.eq('cli · stdlib only, beside the fork (petal-tower.sh runs it)', (CLI.exists(), (HERE.parent / 'petal-tower.sh').exists()), (True, True))
S.eq('cli · the launcher may run', oct((HERE.parent / 'petal-tower.sh').stat().st_mode & 0o111) != '0o0', True)

# ── the four ways on a vLLM-like tower ──
VLLM_LIKE = {'prefix_cache': True, 'tower': 'vllm', 'tower_ms': 60, 'prefill_ms': 2}
r = probe('--json', '--turns', '10', '--pictures', '3', '--size', '832x1216', knobs=VLLM_LIKE)
S.eq('ways · it ran', r.returncode, 0)
rep = json.loads(r.stdout) if r.returncode == 0 else {'ways': {}, 'vllm': {}, 'notes': []}
ways = rep['ways']
S.eq('ways · all four', sorted(ways), ['after', 'before', 'every-reply', 'fade'])
tower = {w: wy.get('tower') for w, wy in ways.items()}
S.eq('ways · the tower: once per picture with names (and on a vLLM-like tower without, by their bytes) · every picture '
     'every reply when the name changes', tower, {'before': 3, 'after': 3, 'every-reply': 27, 'fade': 3})
S.eq('ways · reply by reply, named', [x['tower'] for x in ways.get('after', {}).get('rows', [])], [1, 1, 1, 0, 0, 0, 0, 0, 0, 0])
S.eq('ways · reply by reply, a new name each time', [x['tower'] for x in ways.get('every-reply', {}).get('rows', [])],
     [1, 2, 3, 3, 3, 3, 3, 3, 3, 3])
S.eq('ways · the names change no token of the prompt', [x['prompt'] for x in ways.get('before', {}).get('rows', [])],
     [x['prompt'] for x in ways.get('after', {}).get('rows', [])])
S.true('ways · fading her pictures sends fewer prompt tokens', (ways.get('fade', {}).get('prompt_sum') or 0) < (ways.get('after', {}).get('prompt_sum') or 0),
       {w: wy.get('prompt_sum') for w, wy in ways.items()})
S.true("ways · the tower's work shows in the first word (every-reply waits longer)",
       (ways.get('every-reply', {}).get('first_ms_median') or 0) > (ways.get('after', {}).get('first_ms_median') or 0) + 60,
       {w: wy.get('first_ms_median') for w, wy in ways.items()})
S.true('ways · kept tokens read from usage (--enable-prompt-tokens-details)', all(x['kept'] is not None for wy in ways.values() for x in wy['rows']))
S.true('ways · every way starts cold: on its first reply nothing is kept past the opening lines all ways share',
       all((wy['rows'][0]['kept'] or 0) < 0.05 * (wy['rows'][0]['prompt'] or 1) for wy in ways.values()),
       [(wy['rows'][0]['kept'], wy['rows'][0]['prompt']) for wy in ways.values()])
S.eq('ways · vLLM as it says itself', (rep['vllm'].get('version'), rep['vllm'].get('prefix_caching'), rep['vllm'].get('picture_cache')),
     ('0.23.0', True, True))
S.eq('ways · nothing to warn about', rep.get('notes'), [])
print('@@petal-measure ' + json.dumps({'stand_in': 'vLLM-like tower (name, else bytes) · 60 ms per 1000 picture tokens',
                                       'tower': tower,
                                       'first_ms_median': {w: wy.get('first_ms_median') for w, wy in ways.items()},
                                       'prompt_sum': {w: wy.get('prompt_sum') for w, wy in ways.items()}}))

# ── what she reads on screen: numbers only ──
r = probe('--turns', '4', '--pictures', '2', '--size', '320x240', '--ways', 'before,after', knobs=VLLM_LIKE)
S.eq('screen · it ran', r.returncode, 0)
S.true('screen · the four lines she reads', all(x in r.stdout for x in ('🗼 vLLM 0.23.0', '🌸 tower runs: before 2 · after 2',
                                                                     '🌸 the names themselves:')), r.stdout[-600:])
S.eq('screen · not a word of the chat it made', [w for w in SECRET_WORDS if w in r.stdout + r.stderr], [])

# ── a tower that trusts only names: the names are the whole difference ──
r = probe('--json', '--turns', '6', '--pictures', '3', '--size', '320x240', '--ways', 'before,after', knobs={'prefix_cache': True, 'tower': 'uuid'})
rep = json.loads(r.stdout) if r.returncode == 0 else {'ways': {}}
S.eq('names only · before reads every picture every reply, after once', {w: wy.get('tower') for w, wy in rep['ways'].items()},
     {'before': 15, 'after': 3})

# ── something on the way lets the names go ──
r = probe('--json', '--turns', '4', '--pictures', '2', '--size', '320x240', '--ways', 'after,every-reply', '--via', MODEL,
          knobs={'prefix_cache': True, 'tower': 'vllm', 'drop_names': True})
rep = json.loads(r.stdout) if r.returncode == 0 else {'notes': []}
S.true('lost names · said plainly, naming the way', any("names didn't reach vLLM through" in n for n in rep['notes']), rep.get('notes'))

# ── an old vLLM, both caches off ──
r = probe('--json', '--turns', '3', '--pictures', '1', '--size', '320x240', '--ways', 'before',
          knobs={'prefix_cache': False, 'tower': 'none', 'version': '0.10.1'})
rep = json.loads(r.stdout) if r.returncode == 0 else {'notes': []}
notes = ' · '.join(rep.get('notes') or [])
S.true('old vLLM · keeping it ourselves is the way there', '0.10.1 keeps no tower output between requests' in notes, notes)
S.true("old vLLM · the picture cache can't be read, the ms still can", "the tower column can't be read" in notes, notes)
S.true('old vLLM · both caches off is named', 'prefix caching is off' in notes, notes)
S.true('old vLLM · no kept-token count without the flag', '--enable-prompt-tokens-details' in notes, notes)

# ── its doors ──
r = probe('--ways', 'sideways', knobs={})
S.true('doors · an unknown way is refused with the four names', r.returncode != 0 and 'before, after, every-reply, fade' in (r.stderr + r.stdout),
       r.stderr[-200:])
r = probe('--size', 'big', knobs={})
S.true('doors · a size like 832x1216', r.returncode != 0 and '832x1216' in r.stderr, r.stderr[-200:])
A.model_knobs()
S.done()

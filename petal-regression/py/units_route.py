"""🧪 py · A61c addendum · the route tag: her map read (and read again when it changes), the name a reply was served by
(a preset read through to its base, a connection's own id), creative · everyday · unsorted (never guessed: no map, an
unknown name, a name both routes claim), the stamp never raising, the rig's meta.route kept over a page's save and
over other meta writes, the status door's rows · a throwaway home, stand-in models"""

import json
import os
import sys
import time
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from env import isolate  # noqa: E402

ROOT = isolate('units-route')
from check import Suite  # noqa: E402

S = Suite('py · units-route')

from open_webui.models.chats import ChatTable  # noqa: E402
from open_webui.utils import petal_route_tag as R  # noqa: E402

HOME = ROOT / 'app' / 'petal-open-webui'
MAP = HOME / 'routes.json'


_planted = [0]


def plant(doc) -> None:
    HOME.mkdir(parents=True, exist_ok=True)
    MAP.write_text(doc if isinstance(doc, str) else json.dumps(doc))
    os.chmod(MAP, 0o600)
    _planted[0] += 1  # a later time each plant: a rewrite within the same clock tick still reads as changed
    t = time.time_ns() + _planted[0] * 1_000_000_000
    os.utime(MAP, ns=(t, t))


MODELS = {
    'base-27b': {'id': 'base-27b', 'openai': {'id': 'base-27b', 'parent': None}},
    'everyday-lora': {'id': 'everyday-lora', 'openai': {'id': 'everyday-lora', 'parent': 'base-27b'}},
    'art-lora': {'id': 'art-lora', 'openai': {'id': 'art-lora', 'parent': 'base-27b'}},
    'petal-everyday': {'id': 'petal-everyday', 'info': {'base_model_id': 'everyday-lora'}},  # her preset
    'petal-cozy': {'id': 'petal-cozy', 'info': {'base_model_id': 'base-27b'}},  # a preset on the base
    'rig.base-27b': {'id': 'rig.base-27b', 'openai': {'id': 'rig.base-27b'}},  # a connection with its own prefix
    'odd': {'id': 'odd', 'openai': {'id': 'odd-upstream'}},
}
REQ = SimpleNamespace(app=SimpleNamespace(state=SimpleNamespace(MODELS=MODELS)))

# ── her map ──
S.eq('route · no map yet: nothing', R.read_map(), (None, 'no map yet'))
S.eq('route · parse: a string or a list each, other keys ignored', R.parse(
    {'creative': 'base-27b', 'everyday': ['everyday-lora', ' ', 7], 'art': ['art-lora']}),
    ({'creative': ['base-27b'], 'everyday': ['everyday-lora']}, None))
S.eq('route · parse: a map that names nothing, or isn\'t a map', (R.parse({'creative': [], 'everyday': ''}), R.parse([1])),
     ((None, 'the map names no model'), (None, 'the map is not an object')))
plant({'creative': ['base-27b'], 'everyday': ['everyday-lora']})
S.eq('route · her map is read', R.read_map(), ({'creative': ['base-27b'], 'everyday': ['everyday-lora']}, None))
plant({'creative': ['base-27b'], 'everyday': ['everyday-*']})
S.eq('route · …and read again when it changes', R.read_map()[0]['everyday'], ['everyday-*'])
plant('{"creative": ["base-27b"')
S.eq('route · a broken map: nothing stamped, said why', R.read_map(), (None, 'the map is unreadable (JSONDecodeError)'))

# ── what served a request ──
S.eq('route · served: a model by its own name', R.served(MODELS, 'base-27b'), ['base-27b'])
S.eq('route · served: a preset read through to its base (the weights that answered)', (
    R.served(MODELS, 'petal-everyday'), R.served(MODELS, 'petal-cozy')), (['everyday-lora'], ['base-27b']))
S.eq('route · served: a connection\'s own id rides beside it', R.served(MODELS, 'odd'), ['odd', 'odd-upstream'])
S.eq('route · served: unknown models keep their name · nothing asked: nothing', (
    R.served(MODELS, 'not-listed'), R.served(MODELS, None), R.served(None, 'x')), (['not-listed'], [], ['x']))

# ── creative · everyday · unsorted ──
M = {'creative': ['base-27b', 'rig.*'], 'everyday': ['everyday-lora']}
S.eq('route · the base → creative · the adapter → everyday', (
    R.route_of(['base-27b'], M), R.route_of(['everyday-lora'], M), R.route_of(['rig.base-27b'], M)),
    (('creative', 'mapped'), ('everyday', 'mapped'), ('creative', 'mapped')))
S.eq('route · never guessed: unknown, claimed by both, no map, no name, case kept', (
    R.route_of(['art-lora'], M), R.route_of(['base-27b'], {'creative': ['base-*'], 'everyday': ['*-27b']}),
    R.route_of(['base-27b'], None), R.route_of([], M), R.route_of(['BASE-27B'], M)),
    ((None, 'not in the map'), (None, 'both routes name it'), (None, 'no map'), (None, 'no served name'),
     (None, 'not in the map')))

# ── the stamp ──
MAP.unlink()
before = dict(R._counts)
S.eq('route · stamp: no map → nothing', R.stamp(REQ, 'base-27b'), {})
plant({'creative': ['base-27b'], 'everyday': ['everyday-lora']})
S.eq('route · stamp: what served it, presets read through', (
    R.stamp(REQ, 'base-27b'), R.stamp(REQ, 'petal-everyday'), R.stamp(REQ, 'petal-cozy'), R.stamp(REQ, 'art-lora')),
    ({'route': 'creative'}, {'route': 'everyday'}, {'route': 'creative'}, {}))
S.eq('route · stamp: a broken request never raises', (R.stamp(None, 'base-27b'), R.stamp(object(), 'base-27b'),
                                                       R.stamp(REQ, {'not': 'a name'})),
     ({'route': 'creative'}, {'route': 'creative'}, {}))
after = R._counts
S.eq('route · counted since boot, numbers only', {k: after[k] - before.get(k, 0) for k in after},
     {'creative': 4, 'everyday': 1, 'unsorted': 2, 'both': 0, 'no_map': 1})

# ── the rig's copy wins ──
old = {'messages': {'r': {'id': 'r', 'role': 'assistant', 'content': 'x', 'meta': {'response_ended_at': 5, 'route': 'everyday'}}},
       'currentId': 'r'}
page_none = {'messages': {'r': {'id': 'r', 'role': 'assistant', 'content': 'x'}}, 'currentId': 'r'}
page_meta = {'messages': {'r': {'id': 'r', 'role': 'assistant', 'content': 'x', 'meta': {'voice': {'v': 1}}}}, 'currentId': 'r'}
page_same = {'messages': {'r': {'id': 'r', 'role': 'assistant', 'content': 'x', 'meta': {'route': 'everyday'}}}, 'currentId': 'r'}
page_other = {'messages': {'r': {'id': 'r', 'role': 'assistant', 'content': 'x', 'meta': {'route': 'creative'}}}, 'currentId': 'r'}
S.eq('route · a page\'s save without it never drops it', (
    ChatTable.merge_history(old, page_none)['messages']['r'].get('meta'),
    ChatTable.merge_history(old, page_meta)['messages']['r'].get('meta'),
    ChatTable.merge_history(old, page_same)['messages']['r'].get('meta'),
    ChatTable.merge_history(old, page_other)['messages']['r'].get('meta')),
    ({'route': 'everyday'}, {'voice': {'v': 1}, 'route': 'everyday'}, {'route': 'everyday'}, {'route': 'everyday'}))
S.eq('route · an untagged reply stays untagged over a save', ChatTable.merge_history(
    {'messages': {'r': {'id': 'r', 'role': 'assistant', 'meta': {'response_ended_at': 5}}}}, page_none)['messages']['r'].get('meta'),
    None)
h = {'messages': {'r': {'id': 'r', 'role': 'assistant', 'meta': {'response_ended_at': 5, 'route': 'creative'}}}, 'currentId': 'r'}
ChatTable.upsert_message_to_history(h, 'r', {'meta': {'session_id': 's', 'tool_ids': []}})
kept_wide = dict(h['messages']['r']['meta'])
ChatTable.upsert_message_to_history(h, 'r', {'meta': {'voice': {'v': 2}}})
kept_voice = dict(h['messages']['r']['meta'])
ChatTable.upsert_message_to_history(h, 'r', {'meta': {'response_ended_at': 9, 'route': 'everyday'}})
S.eq('route · other meta writes keep it · a new serving says its own', (
    kept_wide.get('route'), kept_voice.get('route'), h['messages']['r']['meta'].get('route'),
    h['messages']['r']['meta'].get('response_ended_at')), ('creative', 'creative', 'everyday', 9))

# ── her eyes ──
st = R.status(REQ)
rows = {r['id']: r for r in st['models']}
S.eq('route · status: the map\'s shape', st['map'], {'file': True, 'ok': True, 'names': {'creative': 1, 'everyday': 1}})
S.eq('route · status: what each model would wear', (
    (rows['base-27b']['route'], rows['base-27b']['adapter']), (rows['everyday-lora']['route'], rows['everyday-lora']['adapter']),
    (rows['petal-everyday']['route'], rows['petal-everyday']['served_as']), (rows['art-lora']['route'], rows['art-lora']['why'])),
    (('creative', False), ('everyday', True), ('everyday', 'everyday-lora'), (None, 'not in the map')))
S.true('route · status: numbers and model names only', set(st) == {'map', 'models', 'since_boot'} and
       all(set(r) <= {'id', 'served_as', 'adapter', 'route', 'why'} for r in st['models']), st)

sys.exit(S.done())

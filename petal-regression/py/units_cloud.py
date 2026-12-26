"""🧪 py · A-CLOUD · cloud rooms on their own: local or cloud by the connection (never the name: loopback only, a
workspace model through its base, a router through every route and its decider, an ollama tag served from ollama's
cloud, her config's force, anything unplaceable cloud) · the room's tick (hers alone, `at` the server's) · the last
door's grant (this chat, this model, a cloud-built payload) · what leaves (OpenAI's own keys, role + content, no user
headers, no Petal names) · what each side reads (the cloud without her pairs, Petal with each cloud turn labelled) ·
the stamps a reply wears, a touched chat's stamp on every message, the rig's copy kept over a page's save"""

import asyncio
import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from env import isolate  # noqa: E402

ROOT = isolate('units-cloud')
from check import Suite, raises  # noqa: E402

S = Suite('py · units-cloud')

from fastapi import HTTPException  # noqa: E402

from open_webui.models.chats import ChatTable  # noqa: E402
from open_webui.utils import petal_cloud as C  # noqa: E402

# ── loopback, by the URL alone ──
LOCAL = ['http://127.0.0.1:8000/v1', 'http://127.9.8.7:8701', 'http://localhost:11434', 'https://localhost:8443/v1',
         'http://[::1]:8000/v1', 'http://[::ffff:127.0.0.1]:8000', 'HTTP://LOCALHOST:8000']
CLOUD = ['http://0.0.0.0:18600/v1', 'http://192.168.1.5:8000/v1', 'https://api.example.test/v1',
         'http://localhost.example.test/v1', 'http://127.0.0.1.example.test/v1', 'ftp://127.0.0.1/v1',
         'http://[::2]:8000', '', None, 7, 'not a url', 'http://user:pw@:80']
S.eq('loopback · 127/8, ::1 (mapped too), localhost', [C.is_loopback_url(u) for u in LOCAL], [True] * len(LOCAL))
S.eq('loopback · everything else is not (0.0.0.0, a LAN, a name, a scheme, junk)',
     [C.is_loopback_url(u) for u in CLOUD], [False] * len(CLOUD))
S.eq('label · scheme://host[:port], never a path, a key or a user', (
    C.connection_label('https://user:sk-secret@api.example.test:8443/v1/chat?k=1'),
    C.connection_label('http://[::1]:8000/v1'), C.connection_label('nonsense')),
    ('https://api.example.test:8443', 'http://[::1]:8000', 'unknown'))

# ── local or cloud, by the connection ──
CONNS = C.Connections(
    ['http://127.0.0.1:8000/v1', 'https://api.example.test/v1', 'http://127.0.0.1:8100/v1'],
    {'2': {'petal_cloud': True}},  # a loopback proxy to a cloud: her config says so
    ['http://127.0.0.1:11434', 'https://ollama.example.test'],
    {},
    [{'id': 'router-dec', 'config': {'decisions': {'model_id': 'cloudy'}}}],
)
MODELS = {
    'petal': {'id': 'petal', 'urlIdx': 0, 'owned_by': 'openai'},
    'cloudy': {'id': 'cloudy', 'urlIdx': 1, 'owned_by': 'openai'},
    'proxy': {'id': 'proxy', 'urlIdx': 2, 'owned_by': 'openai'},
    'gone-conn': {'id': 'gone-conn', 'urlIdx': 9, 'owned_by': 'openai'},
    'llama:7b': {'id': 'llama:7b', 'owned_by': 'ollama', 'ollama': {'urls': [0]}},
    'far:7b': {'id': 'far:7b', 'owned_by': 'ollama', 'ollama': {'urls': [1]}},
    'mixed:7b': {'id': 'mixed:7b', 'owned_by': 'ollama', 'ollama': {'urls': [0, 1]}},
    'big:cloud': {'id': 'big:cloud', 'owned_by': 'ollama', 'ollama': {'urls': [0], 'remote_host': 'https://ollama.com:443'}},
    'petal-cozy': {'id': 'petal-cozy', 'owned_by': 'openai', 'info': {'base_model_id': 'petal'}},
    'cloud-preset': {'id': 'cloud-preset', 'owned_by': 'openai', 'info': {'base_model_id': 'cloudy'}},
    'orphan': {'id': 'orphan', 'owned_by': 'openai', 'info': {'base_model_id': 'nowhere'}},
    'llama-preset': {'id': 'llama-preset', 'owned_by': 'ollama', 'info': {'base_model_id': 'llama'}},
    'router-local': {'id': 'router-local', 'owned_by': 'router',
                     'info': {'meta': {'routes': [{'model_id': 'petal'}, {'model_id': 'petal-cozy'}]}}},
    'router-mixed': {'id': 'router-mixed', 'owned_by': 'router',
                     'info': {'meta': {'routes': [{'model_id': 'petal'}, {'model_id': 'cloudy'}]}}},
    'router-dec': {'id': 'router-dec', 'owned_by': 'router', 'info': {'meta': {'routes': [{'model_id': 'petal'}]}}},
    'router-empty': {'id': 'router-empty', 'owned_by': 'router', 'info': {'meta': {'routes': []}}},
    'a-pipe': {'id': 'a-pipe', 'pipe': {'type': 'pipe'}},
    'agent:m:claude:x': {'id': 'agent:m:claude:x', 'agent': {'machine_id': 'm'}},
    'tethered': {'id': 'tethered', 'base_url': 'tether://abc', 'service': 'openai'},
    'mystery': {'id': 'mystery'},
}


def side(mid):
    return C.side_of(MODELS.get(mid), MODELS, CONNS)[0]


S.eq('side · loopback connections are local, a remote one cloud', (side('petal'), side('cloudy')), ('local', 'cloud'))
S.eq('side · her config forces a loopback proxy to cloud (never the other way)', side('proxy'), 'cloud')
S.eq('side · a connection gone from her config: cloud', side('gone-conn'), 'cloud')
S.eq('side · ollama: local, a remote one, any remote url among its own, a tag from ollama\'s cloud', (
    side('llama:7b'), side('far:7b'), side('mixed:7b'), side('big:cloud')), ('local', 'cloud', 'cloud', 'cloud'))
S.eq('side · a workspace model through its base (missing base: cloud) · an ollama base named without its tag', (
    side('petal-cozy'), side('cloud-preset'), side('orphan'), side('llama-preset')), ('local', 'cloud', 'cloud', 'local'))
S.eq('side · a router: local only when every route and its decider are', (
    side('router-local'), side('router-mixed'), side('router-dec'), side('router-empty')), ('local', 'cloud', 'cloud', 'cloud'))
S.eq('side · a function, an agent, her tether, anything unplaceable: cloud', (
    side('a-pipe'), side('agent:m:claude:x'), side('tethered'), side('mystery'), side('absent')),
    ('cloud',) * 5)
S.eq('side · the name never decides (a "cloud"-named local, a "local"-named cloud)', (
    C.side_of({'id': 'gpt-cloud-4', 'urlIdx': 0}, MODELS, CONNS)[0],
    C.side_of({'id': 'localhost-petal', 'urlIdx': 1}, MODELS, CONNS)[0]), ('local', 'cloud'))
S.eq('side · its connection says where (a stamp\'s connection)', C.side_of(MODELS['cloudy'], MODELS, CONNS),
     ('cloud', 'https://api.example.test'))

# ── the room ──
S.eq('room · a tick on is a room, its lists clean · off, absent, odd: no room', (
    C.room_of({'data': {'petal_cloud': {'on': True, 'at': 5, 'functions': ['f1', 'f1', ' ', 3], 'tools': ['feature:web_search']}}}),
    C.room_of({'data': {'petal_cloud': {'on': False}}}), C.room_of({'data': {}}), C.room_of({'data': {'petal_cloud': 'yes'}}),
    C.room_of(None)),
    ({'on': True, 'at': 5, 'functions': ['f1'], 'tools': ['feature:web_search'], 'skills': []}, None, None, None, None))
tick = C.settle_tick({'on': True, 'functions': ['f1'], 'at': 1}, None, is_admin=True, now=1000)
S.eq('tick · hers: on, `at` the server\'s (a page\'s `at` is ignored)', tick,
     {'on': True, 'at': 1000, 'functions': ['f1'], 'tools': [], 'skills': []})
S.eq('tick · on again keeps its first `at`, its lists kept unless sent', C.settle_tick({'on': True}, tick, is_admin=True, now=2000),
     {'on': True, 'at': 1000, 'functions': ['f1'], 'tools': [], 'skills': []})
S.eq('tick · off: no `at`', C.settle_tick({'on': False}, tick, is_admin=True, now=3000)['at'], None)
S.true('tick · anyone else, or a shape that isn\'t one: refused', all((
    raises(C.TickRefused, C.settle_tick, {'on': True}, None, is_admin=False),
    raises(C.TickRefused, C.settle_tick, 'on', None, is_admin=True))))
S.eq('tick · nothing sent: nothing changes', C.settle_tick(None, tick, is_admin=False), None)
S.eq('list · a page sees {on, at} only', C.list_shape({'petal_cloud': {'on': True, 'at': 9, 'tools': ['x']}}),
     {'on': True, 'at': 9})

# ── the last door ──
def req(grant=None):
    state = SimpleNamespace()
    if grant is not None:
        state.petal_cloud = grant
    return SimpleNamespace(state=state)


GRANT = {'chat_id': 'c1', 'room': {'on': True}, 'folder_id': 'f1', 'models': {'cloudy', 'cloud-preset'}}
SEND = {'chat_id': 'c1', 'petal_cloud_send': {'room': {}}}


def refused(fn):
    try:
        fn()
    except HTTPException as e:
        return e.status_code == 403 and isinstance(e.detail, dict) and e.detail.get('code') == 'cloud_outside_room'
    return False


S.eq('door · a local send needs nothing', C.check_send(req(), None, 'petal', cloud=False), None)
S.true('door · a cloud send without a grant (a raw door, a forged body): 403 cloud_outside_room', all((
    refused(lambda: C.check_send(req(), SEND, 'cloudy', cloud=True)),
    refused(lambda: C.check_send(req(), {**SEND, 'petal_cloud_grant': GRANT}, 'cloudy', cloud=True)))))
S.true('door · another chat, another model, or a payload not built for the cloud: refused', all((
    refused(lambda: C.check_send(req(GRANT), {**SEND, 'chat_id': 'c2'}, 'cloudy', cloud=True)),
    refused(lambda: C.check_send(req(GRANT), SEND, 'petal', cloud=True)),
    refused(lambda: C.check_send(req(GRANT), {'chat_id': 'c1'}, 'cloudy', cloud=True)))))
S.eq('door · its room\'s reply, or its room\'s task, passes', (
    C.check_send(req(GRANT), SEND, 'cloud-preset', cloud=True) is GRANT,
    C.check_send(req(GRANT), {'chat_id': 'c1', 'task': 'title_generation'}, 'cloudy', cloud=True) is GRANT), (True, True))
S.eq('door · a workspace model is granted with its base', C._chain('cloud-preset', MODELS), {'cloud-preset', 'cloudy'})
S.true('door · a raw door never reaches a cloud (local ones pass)', (
    refused(lambda: C.raw_door('https://api.example.test/v1'))
    and refused(lambda: C.raw_door('http://127.0.0.1:11434', None, {'remote_host': 'https://ollama.com'}, ollama=True))
    and C.raw_door('http://127.0.0.1:8000/v1') is None))

# ── what leaves ──
PAYLOAD = {
    'model': 'cloudy', 'stream': True, 'temperature': 0.7, 'seed': 3, 'stream_options': {'include_usage': True},
    'metadata': {'chat_id': 'c1'}, 'vllm_xargs': {'petal': 1}, 'prompt_embeds': 'AAAA', 'user': {'name': 'her'},
    'chat_template_kwargs': {'x': 1}, 'petal_pick': {}, 'tools': [{'type': 'function'}], 'tool_choice': 'auto',
    'messages': [
        {'role': 'system', 'content': 'the room', 'name': 'lily'},
        {'role': 'user', 'content': [{'type': 'text', 'text': 'hi', 'cache_control': {}}, {'type': 'image_url',
         'image_url': {'url': 'data:x', 'detail': 'high', 'uuid': 'u'}}, {'type': 'petal'}], 'files': [1], 'id': 'm1'},
        {'role': 'assistant', 'content': 'yo', 'reasoning_content': 'r', 'model': 'cloudy', 'petal_cloud': {}},
        {'role': 'petal', 'content': 'never'},
    ],
}
S.eq('leaves · OpenAI\'s own keys only, every message role + content (its own parts)', C.clean_payload(PAYLOAD), {
    'model': 'cloudy', 'stream': True, 'temperature': 0.7, 'seed': 3, 'stream_options': {'include_usage': True},
    'messages': [{'role': 'system', 'content': 'the room'},
                 {'role': 'user', 'content': [{'type': 'text', 'text': 'hi'},
                                              {'type': 'image_url', 'image_url': {'url': 'data:x', 'detail': 'high'}}]},
                 {'role': 'assistant', 'content': 'yo'}]})
S.eq('leaves · tools only when her room ticked some', sorted(C.clean_payload(PAYLOAD, tools=True)),
     ['messages', 'model', 'seed', 'stream', 'stream_options', 'temperature', 'tool_choice', 'tools'])
S.eq('leaves · ollama\'s own shape', C.clean_payload({'model': 'far:7b', 'options': {'temperature': 1, 'x': {}},
                                                      'keep_alive': '5m', 'petal': 1, 'messages': [
                                                          {'role': 'user', 'content': 'hi', 'images': ['b64'], 'x': 1}]},
                                                     ollama=True),
     {'model': 'far:7b', 'options': {'temperature': 1}, 'keep_alive': '5m',
      'messages': [{'role': 'user', 'content': 'hi', 'images': ['b64']}]})
S.eq('leaves · no user headers, no chat id, no cookie, no Petal names · the provider\'s own kept', C.clean_headers({
    'Content-Type': 'application/json', 'Authorization': 'Bearer k', 'X-OpenWebUI-User-Name': 'her',
    'X-OpenWebUI-Chat-Id': 'c1', 'X-Petal-Kind': 'whisper', 'Cookie': 's', 'User-Agent': 'petal-ask/door',
    'X-Custom': 'hers'}), {'Content-Type': 'application/json', 'Authorization': 'Bearer k', 'X-Custom': 'hers'})

# ── what each side reads ──
CHAIN = [
    {'id': 'u1', 'role': 'user', 'content': 'first'},
    {'id': 'c1', 'role': 'assistant', 'content': 'cloud words', 'model': 'cloudy', 'modelName': 'Cloud One',
     'petal_cloud': {'room': 'f1', 'model': 'cloudy', 'connection': 'https://api.example.test', 'turn': True}},
    {'id': 'u2', 'role': 'user', 'content': 'petal, come', 'petal_cloud_pair': {'reply': 'p2', 'shown': False}},
    {'id': 'p2', 'role': 'assistant', 'content': 'petal here', 'model': 'petal', 'petal_cloud_pair': {'of': 'u2', 'shown': False}},
    {'id': 'u3', 'role': 'user', 'content': 'shown one', 'petal_cloud_pair': {'reply': 'p3', 'shown': True}},
    {'id': 'p3', 'role': 'assistant', 'content': 'shown petal', 'petal_cloud_pair': {'of': 'u3', 'shown': True}},
    {'id': 'c4', 'role': 'assistant', 'content': '', 'output': [{'type': 'message', 'content': [{'type': 'output_text', 'text': 'from output'}]}],
     'model': 'cloudy', 'petal_cloud': {'model': 'cloudy', 'turn': True}},
    {'id': 'u5', 'role': 'user', 'content': 'now', 'petal_cloud_pair': {'reply': 'p5', 'shown': False}},
]
S.eq('cloud view · her summoned pairs stay out, a shown pair goes, the message it answers always stays',
     [m['id'] for m in C.cloud_view(CHAIN, 'u5')], ['u1', 'c1', 'u3', 'p3', 'c4', 'u5'])
view = C.petal_view(CHAIN, {'cloudy': 'Listed Name'})
S.eq('petal view · each cloud turn opens with its label (its own name, else the listed one), as plain words', (
    view[1]['content'], view[6]['content'].split('\n')[0], 'output' in view[6]),
    ('[☁️ Cloud One wrote this turn, not you]\n\ncloud words', '[☁️ Listed Name wrote this turn, not you]', False))
S.eq('petal view · her turns and Petal\'s untouched', [view[i] is CHAIN[i] for i in (0, 2, 3, 4, 5, 7)], [True] * 6)
S.true('petal view · a cloud turn\'s words read from its output when its content is empty',
       view[6]['content'].endswith('from output'), view[6]['content'])

# ── the stamps a reply wears ──
TURN = {'cloud': True, 'folder_id': 'f1', 'sides': {
    'cloudy': {'side': 'cloud', 'connection': 'https://api.example.test'}, 'petal': {'side': 'local', 'connection': 'x'}}}
S.eq('stamps · a cloud reply: its own stamp, turn: true · Petal\'s beside it: her pair · no turn: nothing', (
    C.reply_stamps(TURN, 'cloudy', 'u9'), C.reply_stamps(TURN, 'petal', 'u9'), C.reply_stamps(None, 'cloudy', 'u9')),
    ({'petal_cloud': {'room': 'f1', 'model': 'cloudy', 'connection': 'https://api.example.test', 'turn': True}},
     {'petal_cloud_pair': {'of': 'u9', 'shown': False}}, {}))
S.eq('stamps · a Petal turn in a touched chat: the chat\'s newest cloud turn', C.stamp_for(
    {'cloud': False, 'sides': {'petal': {'side': 'local'}}, 'last': {'room': 'f1', 'model': 'cloudy', 'connection': 'h', 'at': 1}}, 'petal'),
    {'room': 'f1', 'model': 'cloudy', 'connection': 'h'})
S.eq('stamps · only a turn of Petal\'s alone is a summons', (C.summons({'cloud': False}), C.summons(TURN), C.summons(None)),
     (True, False, False))

BLOB = {'petal_cloud_touched': True, 'petal_cloud': {'room': 'f1', 'model': 'cloudy', 'connection': 'h', 'at': 1}}
S.eq('touched · every message of a touched chat wears its stamp (one already stamped keeps its own)', (
    ChatTable.petal_cloud_wear(BLOB, {'id': 'x'}), ChatTable.petal_cloud_wear({}, {'id': 'x'}),
    ChatTable.petal_cloud_wear(BLOB, {'id': 'y', 'petal_cloud': {'turn': True}})),
    ({'id': 'x', 'petal_cloud': {'room': 'f1', 'model': 'cloudy', 'connection': 'h'}}, {'id': 'x'},
     {'id': 'y', 'petal_cloud': {'turn': True}}))
S.true('touched · the chat\'s keys are the rig\'s alone', {'petal_cloud_touched', 'petal_cloud'} <= set(ChatTable.PETAL_CHAT_STAMPS))
existing = {'messages': {'m1': {'id': 'm1', 'role': 'assistant', 'content': 'a',
                                'petal_cloud': {'turn': True}, 'petal_cloud_pair': {'of': 'u', 'shown': False}}}}
page = {'messages': {'m1': {'id': 'm1', 'role': 'assistant', 'content': 'a edited',
                            'petal_cloud_pair': {'of': 'u', 'shown': True}}}}
merged = ChatTable.merge_history(existing, page)['messages']['m1']
S.eq('touched · a page\'s save never drops a stamp, never shows a pair itself', (
    merged['content'], merged['petal_cloud'], merged['petal_cloud_pair']),
    ('a edited', {'turn': True}, {'of': 'u', 'shown': False}))

sys.exit(S.done())

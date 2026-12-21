"""🧪 api · the lounge (A43, Petal speaking first): her profiles folder, a chat turned on and off, a profile that isn't
there refused, and one real stand-in turn: built like her own (her card, her filters' inlets, the chat's system prompt),
named a stream at the wellspring, thinking off, her words landing in the chat with their stamp"""

import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
import standins  # noqa: E402
from api import Api  # noqa: E402
from check import Suite  # noqa: E402

S = Suite('api · lounge')
A = Api()
standins.install(A)
A.get('/api/models')

folder = Path(A.state['app']) / 'petal-open-webui' / 'stream'
folder.mkdir(parents=True, exist_ok=True)
(folder / 'evening.md').write_text('---\ntitle: Evening Stand-in\nmean: 2s\nmin: 1s\nmax: 3s\nquiet: none\nvoice: off\n---\n'
                                   'a stand-in card for the lounge: {{since_last}} since her last word.\n')
(folder / 'sleepy.md').write_text('---\ntitle: Asleep\nenabled: false\n---\nnothing\n')

pr = A.get('/api/v1/petal/stream/profiles')
names = [p.get('name') for p in (pr.json or {}).get('profiles', [])]
S.true('lounge · her awake profiles listed, a sleeping one counted apart', 'evening' in names and 'sleepy' not in names
       and (pr.json or {}).get('asleep') == 1, pr.json)
S.eq('lounge · the folder is named, never a full path', (pr.json or {}).get('folder'), 'Petal-App-Data/petal-open-webui/stream/')
S.eq('lounge · knobs answer', A.get('/api/v1/petal/stream/knobs').status, 200)

chat = A.chat('a lounge stand-in', model=standins.CARD_ID, ago_s=600, system='the chat keeps its own stand-in prompt')
cid, leaf = chat['id'], chat['message_ids'][-1]
st = A.post('/api/v1/petal/stream/state', {'chat_id': cid, 'page': 'standin-page', 'visible': True})
S.eq('lounge · a new chat is off', (st.json or {}).get('on'), False)
S.eq('lounge · a profile not in her folder is refused', A.post('/api/v1/petal/stream/on', {'chat_id': cid, 'profile': 'nobody', 'page': 'standin-page'}).status, 404)
S.eq('lounge · a sleeping profile is refused', A.post('/api/v1/petal/stream/on', {'chat_id': cid, 'profile': 'sleepy', 'page': 'standin-page'}).status, 409)
S.eq('lounge · not a chat', A.post('/api/v1/petal/stream/state', {'chat_id': ''}).status, 400)
on = A.post('/api/v1/petal/stream/on', {'chat_id': cid, 'profile': 'evening', 'page': 'standin-page', 'visible': True,
                                        'leaf': {'id': leaf, 'at': time.time() - 600, 'role': 'assistant', 'done': True}})
S.eq('lounge · on', (on.status, (on.json or {}).get('on')), (200, True))

mark = A.model_mark()
sp = None
for _ in range(8):
    sp = A.post('/api/v1/petal/stream/speak', {'chat_id': cid, 'page': 'standin-page', 'visible': True, 'filter_ids': [standins.TOGGLE_ID],
                                               'leaf': {'id': leaf, 'at': time.time() - 600, 'role': 'assistant', 'done': True}},
                timeout=120)
    if (sp.json or {}).get('status') != 'wait':
        break
    time.sleep(1)
S.eq('lounge · she speaks first', (sp.json or {}).get('status'), 'spoke')
OTHERS = ('petal-open-webui/titles', 'petal-open-webui/seen', 'petal-open-webui/fusion')  # background looks of other suites' chats
seen = [x for x in A.model_log(mark) if (x.get('headers') or {}).get('User-Agent') not in OTHERS]
S.eq('lounge · one ask reached the model', len(seen), 1)
if seen:
    body, h = seen[0]['body'], seen[0]['headers']
    sysm = body['messages'][0]['content'] if body.get('messages') else ''
    S.eq('lounge · named a stream at the wellspring (A51)', h.get('X-Petal-Kind'), 'stream')
    S.eq('lounge · her caller name at the wellspring (A26)', h.get('User-Agent'), 'petal-open-webui/stream')
    S.true("lounge · her card's prompt and the chat's own, as a normal turn", sysm.startswith(standins.CARD_SYSTEM)
           and 'the chat keeps its own stand-in prompt' in sysm, sysm[:300])
    S.true("lounge · her filters' inlets ran", f'[{standins.FILTER_ID} saw:' in sysm and f'[{standins.TOGGLE_ID} saw:' in sysm, sysm)
    S.eq('lounge · thinking off', (body.get('chat_template_kwargs') or {}).get('enable_thinking'), False)
    S.true('lounge · the floor marks never leave (only words)', 'petal_floor' not in json.dumps(body), body['messages'][-1])
    S.true('lounge · no tools ride on it', 'tools' not in body, list(body))
msg = (sp.json or {}).get('message') or {}
saved = A.get(f'/api/v1/chats/{cid}').json or {}
landed = ((saved.get('chat') or {}).get('history') or {}).get('messages', {}).get(msg.get('id'), {})
S.true('lounge · her words landed in the chat, under the leaf, stamped', landed.get('parentId') == leaf and landed.get('content')
       and isinstance(landed.get('petal_stream'), dict), landed)
S.eq('lounge · it wears its pull like any reply (A60: nothing pulled here)', landed.get('petal_wore'), {'strength': 0, 'by': 'none'})
off = A.post('/api/v1/petal/stream/off', {'chat_id': cid})
S.eq('lounge · off', (off.json or {}).get('on'), False)
S.eq('lounge · off speaks no more', (A.post('/api/v1/petal/stream/speak', {'chat_id': cid, 'page': 'standin-page', 'visible': True}).json or {}).get('status'), 'off')

sys.exit(S.done())

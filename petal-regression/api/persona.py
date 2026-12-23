"""🧪 api · whose voice a reply is (A-ECHO): a card whose meta names a persona stamps `petal_persona` on every reply it
answers (top level, from the first write), never sent to the model · a card without one stamps nothing · a page's save
never drops it nor writes another · her stream's words on that card carry it too · the persona is the card's, as she
wrote it (a stand-in name here: the fork names none)"""

import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
import standins  # noqa: E402
import turns as T  # noqa: E402
from api import Api  # noqa: E402
from check import Suite  # noqa: E402

S = Suite('api · persona')
A = Api()
standins.install(A)
NAME = 'Moth Lantern'  # a stand-in persona
CARD = standins.install_heart(A, persona=f'  {NAME}  ')
standins.pull(A, None)


def messages(cid: str) -> dict:
    return (((A.get(f'/api/v1/chats/{cid}').json or {}).get('chat') or {}).get('history') or {}).get('messages') or {}


# ── a turn on a card that names one ──
cid = T.chat_for(A, CARD, 'persona · a card that names one')
t = T.turn_full(A, CARD, cid, None, 'hello there [[single]]')
msgs = messages(cid)
S.eq('persona · its reply carries the card\'s persona, one line', msgs[t['reply']].get('petal_persona'), NAME)
S.true('persona · top level only (never in meta)', 'petal_persona' not in (msgs[t['reply']].get('meta') or {}), msgs[t['reply']].get('meta'))
S.eq('persona · her own message carries none', msgs[t['user']].get('petal_persona'), None)
sent = json.dumps(t['body'], ensure_ascii=False)
S.true('persona · never sent to the model', 'petal_persona' not in sent and NAME not in sent, sent[:300])

# a second turn in the same chat (the later-turn path)
t2 = T.turn_full(A, CARD, cid, t['reply'], 'and again [[single]]')
S.eq('persona · every later reply too', messages(cid)[t2['reply']].get('petal_persona'), NAME)

# ── a card without one ──
pid = T.chat_for(A, 'stub', 'persona · a plain card')
t3 = T.turn_full(A, 'stub', pid, None, 'hello [[single]]')
S.eq('persona · a card without one stamps nothing', messages(pid)[t3['reply']].get('petal_persona'), None)

# ── a page's save ──
chat = (A.get(f'/api/v1/chats/{cid}').json or {}).get('chat') or {}
forged = json.loads(json.dumps(chat))
for m in forged['history']['messages'].values():
    m.pop('petal_persona', None)
A.post(f'/api/v1/chats/{cid}', {'chat': forged})
S.eq('persona · a page\'s save without it keeps it', messages(cid)[t['reply']].get('petal_persona'), NAME)
forged['history']['messages'][t['reply']]['petal_persona'] = 'someone else'
A.post(f'/api/v1/chats/{cid}', {'chat': forged})
S.eq('persona · …and writes no other', messages(cid)[t['reply']].get('petal_persona'), NAME)

# ── her stream's words on that card ──
folder = Path(A.state['app']) / 'petal-open-webui' / 'stream'
folder.mkdir(parents=True, exist_ok=True)
(folder / 'echo-moth.md').write_text('---\ntitle: Echo Stand-in\nmean: 2s\nmin: 1s\nmax: 3s\nquiet: none\nvoice: off\n---\n'
                                     'a stand-in card for the lounge: {{since_last}} since her last word.\n')
lounge = A.chat('persona · her stream', model=CARD, ago_s=600)
lid, leaf = lounge['id'], lounge['message_ids'][-1]
on = A.post('/api/v1/petal/stream/on', {'chat_id': lid, 'profile': 'echo-moth', 'page': 'echo-page', 'visible': True,
                                        'leaf': {'id': leaf, 'at': time.time() - 600, 'role': 'assistant', 'done': True}})
S.eq('stream · on', (on.status, (on.json or {}).get('on')), (200, True))
sp = None
for _ in range(8):
    sp = A.post('/api/v1/petal/stream/speak', {'chat_id': lid, 'page': 'echo-page', 'visible': True,
                                               'leaf': {'id': leaf, 'at': time.time() - 600, 'role': 'assistant', 'done': True}},
                timeout=120)
    if (sp.json or {}).get('status') != 'wait':
        break
    time.sleep(1.2)
spoke = (sp.json or {}).get('message') or {}
S.eq('stream · she spoke', (sp.json or {}).get('status'), 'spoke')
S.eq('stream · her words carry the card\'s persona', spoke.get('petal_persona'), NAME)
S.eq('stream · …kept in the chat', messages(lid).get(spoke.get('id'), {}).get('petal_persona'), NAME)
A.post('/api/v1/petal/stream/off', {'chat_id': lid, 'page': 'echo-page'})

sys.exit(S.done())

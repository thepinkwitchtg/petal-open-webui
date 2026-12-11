"""🧪 api · her own turn, as the model receives it: her card's system prompt, her filters' inlets (attached always,
toggles when the chat turns them on), her state notes, her card's params · no Petal name at the wellspring (her turn
reads as hers) · contract 0: a temporary chat leaves only the time it was opened"""

import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
import standins  # noqa: E402
from api import Api  # noqa: E402
from check import Suite  # noqa: E402

S = Suite('api · her chat turn')
A = Api()
standins.install(A)
A.get('/api/models')  # the page's own refresh: the card joins the models OWUI serves


def turn(model='standin-card', text='hello [[echo]]', **extra):
    mark = A.model_mark()
    r = A.post('/api/chat/completions', {'model': model, 'messages': [{'role': 'user', 'content': text}], 'stream': False, **extra},
               timeout=120)
    return r, A.model_log(mark)


r, seen = turn(filter_ids=[standins.TOGGLE_ID])
S.eq('turn · answered', r.status, 200)
S.eq('turn · one request reached the model', len(seen), 1)
body = seen[0]['body'] if seen else {}
system = (body.get('messages') or [{}])[0].get('content', '') if seen else ''
S.true("turn · her card's system prompt opens it", system.startswith(standins.CARD_SYSTEM), system[:120])
S.true('turn · the attached filter ran its inlet (her own turn)', f'[{standins.FILTER_ID} saw: her own turn]' in system, system)
S.true('turn · the toggle she turned on ran too', f'[{standins.TOGGLE_ID} saw: her own turn]' in system, system)
S.true('turn · her state notes ride in the system prompt', 'quiet notes from the rig' in system, system)
S.eq("turn · her card's params reach the model", body.get('temperature'), 0.7)
S.eq('turn · the card asks its base model', body.get('model'), 'stub')
h = seen[0]['headers'] if seen else {}
S.true('turn · no Petal name at the wellspring (her turn reads as hers)', not str(h.get('User-Agent') or '').startswith('petal-'), h)
S.eq('turn · no X-Petal-Kind on her turn', h.get('X-Petal-Kind'), None)
S.eq('turn · the reply is the model\'s', (r.json or {}).get('choices', [{}])[0].get('message', {}).get('content', '')[:5], 'echo ')

r2, seen2 = turn(filter_ids=[])
sys2 = (seen2[0]['body']['messages'][0]['content'] if seen2 else '')
S.true('turn · a toggle she left off never runs', f'[{standins.TOGGLE_ID} saw' not in sys2 and f'[{standins.FILTER_ID} saw' in sys2, sys2)

r3, seen3 = turn(model='stub', text='plain [[single]]')
S.eq('turn · the bare model answers too', r3.status, 200)
S.true('turn · no card, no card prompt', standins.CARD_SYSTEM not in json.dumps(seen3[0]['body']) if seen3 else False)

# contract 0 · a temporary chat lives only with her page's session: without one it is refused and leaves nothing
opened = Path(A.state['app']) / 'temp-chats' / 'opened.jsonl'
before = opened.read_text().splitlines() if opened.exists() else []
r4, seen4 = turn(model='stub', text='a temp hello [[single]]', chat_id=f'temporary:{int(time.time() * 1000)}')
S.eq('contract 0 · a temp chat with no page session is refused', (r4.status, (r4.json or {}).get('detail')),
     (404, 'Temporary chat expired or unavailable'))
S.eq('contract 0 · …and never reaches the model', len(seen4), 0)
S.eq('contract 0 · …and is never counted', len(opened.read_text().splitlines()) if opened.exists() else 0, len(before))

sys.exit(S.done())

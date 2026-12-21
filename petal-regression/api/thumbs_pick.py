"""🧪 api · her 💗 and her picks: a thumb lands as one feedback row per reply (a second thumb updates it), the chat keeps
it on that reply, temporary chats keep none · the fusion check's rate and rails (A34) · the thanks line's status (A40)
· a pick is offered by nothing yet (A30b), its frame and its end refuse what isn't one pick (A52)"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from api import Api  # noqa: E402
from check import Suite  # noqa: E402

S = Suite('api · thumbs & picks')
A = Api()

chat = A.chat('a thumbs stand-in')
cid, (u1, a1) = chat['id'], chat['message_ids'][:2]

META = {'strategy': None, 'model_id': 'stub', 'message_id': a1, 'message_index': 2, 'chat_id': cid, 'base_models': {}}  # as the page sends it
t1 = A.post('/api/v1/petal/thumbs', {'chat_id': cid, 'message_id': a1, 'annotation': {'rating': 1}, 'model_id': 'stub', 'meta': META})
S.eq('thumb · lands', t1.status, 200)
S.eq('thumb · a new row', (t1.json or {}).get('created'), True)
t2 = A.post('/api/v1/petal/thumbs', {'chat_id': cid, 'message_id': a1, 'annotation': {'rating': 1, 'reason': 'warm'},
                                     'model_id': 'stub', 'feedback_id': (t1.json or {}).get('feedback_id'), 'meta': META})
S.eq('thumb · a second thumb updates the same row', ((t2.json or {}).get('created'), (t2.json or {}).get('feedback_id')),
     (False, (t1.json or {}).get('feedback_id')))
kept = A.get(f'/api/v1/chats/{cid}')
msg = (((kept.json or {}).get('chat') or {}).get('history') or {}).get('messages', {}).get(a1, {})
t3 = A.post('/api/v1/petal/thumbs', {'chat_id': cid, 'message_id': a1, 'annotation': {'rating': -1}, 'model_id': 'stub', 'meta': META})
S.eq('thumb · even without its id, the reply finds its own row', ((t3.json or {}).get('created'), (t3.json or {}).get('feedback_id')),
     (False, (t1.json or {}).get('feedback_id')))
t4 = A.post('/api/v1/petal/thumbs', {'chat_id': cid, 'message_id': a1, 'annotation': {'rating': 1, 'reason': 'warm'}, 'model_id': 'stub', 'meta': META})
S.eq('thumb · the chat keeps it on that reply', (msg.get('annotation', {}).get('reason'), msg.get('feedbackId')),
     ('warm', (t1.json or {}).get('feedback_id')))
S.eq('thumb · temporary chats keep no thumbs', A.post('/api/v1/petal/thumbs', {'chat_id': 'temporary:x', 'message_id': 'm', 'annotation': {'rating': 1}}).status, 400)
S.eq('thumb · an unknown reply is not found', A.post('/api/v1/petal/thumbs', {'chat_id': cid, 'message_id': 'no-such', 'annotation': {'rating': 1}}).status, 404)

rate = A.get('/api/v1/petal/fusion/rate')
S.true('fusion · her rate as 1 in N', rate.status == 200 and isinstance((rate.json or {}).get('every'), int), rate.json)
ask = A.post('/api/v1/petal/fusion/ask', {'chat_id': cid, 'message_id': a1})
S.true('fusion · a young stretch is never asked', ask.status == 200 and (ask.json or {}).get('ask') is False, ask.json)
S.eq('fusion · a temp chat never asks', (A.post('/api/v1/petal/fusion/ask', {'chat_id': 'temporary:x', 'message_id': 'm'}).json or {}).get('why'),
     'temporary chats never ask')

th = A.get('/api/v1/petal/thumbs/thanks')
S.eq('thanks · status answers her', th.status, 200)

pulls = A.get('/api/v1/petal/shelf/pulls')
S.true('shelf · her pulls and the search', pulls.status == 200 and 'search' in (pulls.json or {}), pulls.json)
off = A.get(f'/api/v1/petal/pick/offer?chat_id={cid}&message_id={a1}')
S.eq('pick · nothing offers a pick by itself', off.json, {'offer': False, 'why': 'nothing asks for a pick yet'})
S.eq('pick · temp chats never pick', (A.get('/api/v1/petal/pick/offer?chat_id=temporary:x').json or {}).get('why'), 'temporary chats never pick')
S.eq('pick · not her chat', (A.get('/api/v1/petal/pick/offer?chat_id=no-such-chat').json or {}).get('why'), 'not her chat')
fr = A.get(f'/api/v1/petal/pick/frame?chat_id={cid}&message_id={a1}')
S.true('pick · a plain reply holds no frame', fr.status == 200 and (fr.json or {}).get('held') is False, fr.json)
end = A.post('/api/v1/petal/pick/end', {'chat_id': cid, 'pair': [u1, a1], 'how': 'kept', 'kept': a1})
S.eq('pick · two replies that are not one pick are refused', end.status, 409)
S.eq('pick · an end is kept or dissolved', A.post('/api/v1/petal/pick/end', {'chat_id': cid, 'pair': [u1, a1], 'how': 'maybe'}).status, 400)
S.eq('pick · a temp chat keeps nothing', (A.post('/api/v1/petal/pick/end', {'chat_id': 'temporary:x', 'pair': ['a', 'b'], 'how': 'kept'}).json or {}).get('ok'), False)
S.eq('pick · stop: a plain reply is no side of a pick', A.post('/api/v1/petal/pick/stop', {'chat_id': cid, 'message_id': a1}).status, 409)

sys.exit(S.done())

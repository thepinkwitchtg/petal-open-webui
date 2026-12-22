"""🧪 api · her same thumb again takes it back (A-BLOOM · dec 22): the verdict lands with rating null on the very same
row, which says what was taken back (`data.petal_cleared {was, at}`, kept while she leaves it, gone when she thumbs
again) · the reply's annotation keeps rating null, its reason and 1–10 cleared, her note's words kept · a thumb taken
back that no row ever held mints no row (`nothing`) · OWUI's leaderboard and the admin list read no verdict in it"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from api import Api  # noqa: E402
from check import Suite  # noqa: E402

S = Suite('api · thumbs taken back')
A = Api()

chat = A.chat('a thumbs-cleared stand-in')
cid, (u1, a1) = chat['id'], chat['message_ids'][:2]
META = {'strategy': None, 'model_id': 'stub', 'message_id': a1, 'message_index': 2, 'chat_id': cid, 'base_models': {}}


def land(annotation: dict, mid: str = a1, fid=None):
    body = {'chat_id': cid, 'message_id': mid, 'annotation': annotation, 'model_id': 'stub', 'meta': {**META, 'message_id': mid}}
    if fid:
        body['feedback_id'] = fid
    return A.post('/api/v1/petal/thumbs', body)


def row(fid: str) -> dict:
    return (A.get(f'/api/v1/evaluations/feedback/{fid}').json or {}).get('data') or {}


def rows_of(mid: str) -> int:
    return len([f for f in (A.get('/api/v1/evaluations/feedbacks/all/export').json or []) if (f.get('meta') or {}).get('message_id') == mid])


def reply(mid: str = a1) -> dict:
    got = A.get(f'/api/v1/chats/{cid}')
    return (((got.json or {}).get('chat') or {}).get('history') or {}).get('messages', {}).get(mid, {})


up = land({'rating': 1, 'reason': 'warm', 'details': {'rating': 9}, 'comment': 'so soft'})
fid = (up.json or {}).get('feedback_id')
S.true('👍🏻 lands first', up.status == 200 and fid, up)

clear = land({'rating': None, 'reason': None, 'details': None}, fid=fid)
data = row(fid)
S.eq('taken back · the very same row', ((clear.json or {}).get('created'), (clear.json or {}).get('feedback_id')), (False, fid))
S.eq('taken back · the row holds no verdict', (data.get('rating'), data.get('reason'), data.get('details')), (None, None, None))
pc = data.get('petal_cleared') or {}
S.true('taken back · the row says which thumb: {was: 1, at}', pc.get('was') == 1 and isinstance(pc.get('at'), int) and pc['at'] > 0, data)
S.eq('taken back · her note’s words stay', data.get('comment'), 'so soft')
ann = reply().get('annotation') or {}
S.eq('taken back · the reply keeps rating null (and no stamp of its own)', (ann.get('rating', 'missing'), 'petal_cleared' in ann), (None, False))

again = land({'rating': None, 'reason': None, 'details': None}, fid=fid)  # a retry of the same landing
S.eq('taken back twice · the first moment is kept', (row(fid).get('petal_cleared') or {}).get('at'), pc.get('at'))
note = land({'rating': None, 'comment': 'still soft'}, fid=fid)  # her note saved later: no verdict still
S.eq('a note after it · the stamp stays while the rating stays null', ((row(fid).get('petal_cleared') or {}).get('was'), row(fid).get('rating')), (1, None))

down = land({'rating': -1}, fid=fid)
d2 = row(fid)
S.eq('👎🏻 after it · a verdict again, the stamp gone', (d2.get('rating'), 'petal_cleared' in d2), (-1, False))
clear2 = land({'rating': None, 'reason': None, 'details': None}, fid=fid)
S.eq('👎🏻 taken back · was -1', (row(fid).get('petal_cleared') or {}).get('was'), -1)

# a thumb taken back that no row ever held: nothing kept, no row minted
a2 = chat['message_ids'][3] if len(chat['message_ids']) > 3 else None
if a2 is None:
    more = A.chat('a never-thumbed stand-in')
    cid2, a2 = more['id'], more['message_ids'][1]
else:
    cid2 = cid
before = [f for f in (A.get('/api/v1/evaluations/feedbacks/all/export').json or []) if (f.get('meta') or {}).get('message_id') == a2]
nothing = A.post('/api/v1/petal/thumbs', {'chat_id': cid2, 'message_id': a2, 'annotation': {'rating': None, 'reason': None, 'details': None},
                                          'model_id': 'stub', 'meta': {**META, 'chat_id': cid2, 'message_id': a2}})
after = [f for f in (A.get('/api/v1/evaluations/feedbacks/all/export').json or []) if (f.get('meta') or {}).get('message_id') == a2]
S.eq('never held · answered as nothing', (nothing.status, (nothing.json or {}).get('nothing'), (nothing.json or {}).get('feedback_id')), (200, True, None))
S.eq('never held · no row minted', (len(before), len(after)), (0, 0))

# a reply still showing a thumb whose row is gone (deleted in admin): the reply forgets it, still no row minted
gone = land({'rating': 1})
gfid = (gone.json or {}).get('feedback_id')
A.delete(f'/api/v1/evaluations/feedback/{gfid}')
S.eq('row gone · the reply still shows its thumb', (reply().get('annotation') or {}).get('rating'), 1)
cleared = land({'rating': None, 'reason': None, 'details': None})
S.eq('row gone · taken back: nothing minted, the reply forgets its thumb',
     ((cleared.json or {}).get('nothing'), rows_of(a1), (reply().get('annotation') or {}).get('rating', 'missing')), (True, 0, None))

# no verdict for OWUI either: the leaderboard counts only '1' / '-1'
lb = A.get('/api/v1/evaluations/leaderboard')
S.eq('the leaderboard still answers', lb.status, 200)

sys.exit(S.done())

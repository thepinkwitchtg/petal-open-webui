"""🧪 api · what Petal sees is what she sees (A-PICS-b): a note is never shared, the eye off is nothing, a faded picture
becomes her note or nothing (her setting), and every picture's mark is what the request really carried

three pictures in one message of hers. the stand-in model answers the ask for them all without numbers (one answer
about every picture): no note is shared · she is asked again one picture at a time, each picture alone in its own ask
(the request she answered with that picture alone in sight, her words kept, then her reply, then the md's `alone`
words), and each note is that picture's own · an answer that is one numbered line per picture still takes one ask · a
picture whose own ask came back empty has no note (it stays whole while fading to her note) · her eye off on one of
three: nothing of it reaches her (no picture, no note, no line in its place) · her setting "a faded picture becomes:
nothing" · an older note shared by every picture (A58's shape, planted in the replica's own database) is kept on her
message, never used, never rewritten · before every reply, the page's marks (chat_state) are exactly what the request
then carried, picture by picture, and what the reply's stamp (`petal_held` v2) says"""

import hashlib
import json
import sqlite3
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
import standins  # noqa: E402
import turns as T  # noqa: E402
from api import Api  # noqa: E402
from check import Suite  # noqa: E402

S = Suite('api · what Petal sees')
A = Api()
standins.install(A)
standins.install_pictures(A)
A.get('/api/models')
CARD = standins.PICTURES_CARD
DB = Path(A.state['root']) / 'data' / 'webui.db'
LINE_START = '‹ a picture '
TOGETHER = 'a lotus, a moon and a star, all three at once'
OWN = 'only this one: {pic}'
SEEN = 'petal-open-webui/seen'
FADE = {'v': 2, 'expire': True, 'after': 1, 'pin_art': False}


def sha12(url: str) -> str:
    return hashlib.sha256(url.encode('utf-8', 'surrogatepass')).hexdigest()[:12]


def chat(cid: str) -> dict:
    return (A.get(f'/api/v1/chats/{cid}').json or {}).get('chat') or {}


def messages(cid: str) -> dict:
    return (chat(cid).get('history') or {}).get('messages') or {}


def held_of(cid: str, mid: str):
    return (messages(cid).get(mid) or {}).get('petal_held')


def wait_seen(cid: str, mid: str, timeout: float = 40) -> dict | None:
    end = time.time() + timeout
    while time.time() < end:
        seen = (messages(cid).get(mid) or {}).get('petal_seen')
        if isinstance(seen, dict):
            return seen
        time.sleep(0.25)
    return None


def state(cid: str) -> dict:
    return A.get(f'/api/v1/petal/hands/chat/{cid}').json or {}


def tap(cid: str, msg: str, did: str, pic: str | None = None):
    return A.post(f'/api/v1/petal/hands/chat/{cid}', {'msg': msg, 'did': did, **({'pic': pic} if pic else {})})


def url_of(part: dict) -> str:
    v = part.get('image_url')
    return v.get('url') if isinstance(v, dict) else str(v)


def pictures_in(body: dict) -> list[str]:
    return [url_of(p) for m in body.get('messages') or [] if isinstance(m.get('content'), list) for p in m['content']
            if isinstance(p, dict) and p.get('type') == 'image_url']


def texts_in(body: dict) -> list[str]:
    out = []
    for m in body.get('messages') or []:
        c = m.get('content')
        if isinstance(c, str):
            out.append(c)
        elif isinstance(c, list):
            out += [p['text'] for p in c if isinstance(p, dict) and isinstance(p.get('text'), str)]
    return out


def lines_in(body: dict) -> list[str]:
    return [x for x in texts_in(body) if x.startswith(LINE_START)]


def carried(body: dict, notes: dict) -> dict:
    """what the request really carried for each picture {sha12: note or None}: whole (its very bytes) · note (a line
    holding its own note) · none (nothing of it at all)"""
    urls = {sha12(u) for u in pictures_in(body)}
    lines = lines_in(body)
    return {pic: 'whole' if pic in urls else 'note' if note and any(note in x for x in lines) else 'none'
            for pic, note in notes.items()}


def marks(st: dict, mid: str) -> dict:
    return {p['pic']: p['as'] for p in ((st.get('messages') or {}).get(mid) or {}).get('pictures') or []}


def held_forms(held) -> dict:
    return {p['sha12']: p['as'] for p in (held or {}).get('pictures') or []}


def agree(label: str, before: dict, turn: dict, mid: str, notes: dict) -> dict:
    """the marks she saw before the reply = what the request carried = what the reply's stamp says, picture by picture"""
    got = carried(turn['body'], notes)
    held = held_of(turn_cid[turn['reply']], turn['reply'])
    S.eq(f'{label} · her marks are what the request really carried, picture by picture', marks(before, mid), got)
    S.eq(f'{label} · …and what the stamp says it held', {k: v for k, v in held_forms(held).items() if k in notes}, got)
    S.eq(f'{label} · one in-place line per note, never a placeholder', len(lines_in(turn['body'])),
         sum(1 for v in got.values() if v == 'note'))
    return got


turn_cid: dict = {}


def turn(cid: str, parent, text: str, pictures=(), um=None) -> dict:
    t = T.turn_full(A, CARD, cid, parent, text, pictures, um=um)
    turn_cid[t['reply']] = cid
    return t


A.ui(petalPictures=FADE)
A.model_knobs(task=TOGETHER, task_one=OWN)

# ── three pictures, an answer about all of them at once: never shared, each picture alone ──
P = [T.picture(901 + i, 320, 240) for i in range(3)]
PS = [sha12(u) for u in P]
cid = T.chat_for(A, CARD, 'what petal sees · three pictures')
mark = A.model_mark()
t1 = turn(cid, None, 'three for you [[single]]', tuple(P))
seen = wait_seen(cid, t1['user'])
S.true('notes · kept on her message after her reply', isinstance(seen, dict), seen)
seen = seen or {}
asks = T.asks_by(A, mark, SEEN)
S.eq('asks · one for all three, then each picture alone, its own ask', [len(pictures_in(x['body'])) for x in asks], [3, 1, 1, 1])
S.eq('asks · …picture 1, then 2, then 3, each the very picture she sent', [sha12(pictures_in(x['body'])[0]) for x in asks[1:]], PS)
alone_asks = asks[1:]
S.true("asks · each alone ask names which picture it is (md `alone`)",
       all(f'picture {k} of the 3' in texts_in(x['body'])[-1] for k, x in enumerate(alone_asks, 1)),
       [texts_in(x['body'])[-1][-160:] for x in alone_asks])
S.eq('asks · …after her reply, as she wrote it', [(x['body']['messages'][-2]['role'], x['body']['messages'][-2]['content'])
                                                  for x in alone_asks][:1], [('assistant', asks[0]['body']['messages'][-2]['content'])])
S.true('asks · her words stay in each alone ask', all('three for you [[single]]' in texts_in(x['body']) for x in alone_asks),
       [texts_in(x['body'])[:4] for x in alone_asks])


def only(msgs: list, k: int) -> list:
    """the request with picture k of her last message alone in sight, every other picture part let go"""
    out = json.loads(json.dumps(msgs))
    last = max(i for i, m in enumerate(out) if m.get('role') == 'user')
    for i, m in enumerate(out):
        if isinstance(m.get('content'), list):
            pics = [p for p in m['content'] if p.get('type') == 'image_url']
            keep = pics[k - 1] if i == last and len(pics) >= k else None
            m['content'] = [p for p in m['content'] if p.get('type') != 'image_url' or p is keep]
    return out


S.eq('asks · …each the very request she answered, her reply, with only that picture left in sight',
     [x['body']['messages'][:-1] for x in alone_asks], [only(asks[0]['body']['messages'][:-1], k) for k in (1, 2, 3)])
S.eq('asks · the together ask is the request she answered, byte for byte (her eyes)', asks[0]['body']['messages'][:-2],
     t1['body']['messages'])
S.true('asks · thinking off, a task each', all((x['body'].get('chat_template_kwargs') or {}).get('enable_thinking') is False for x in asks))
S.eq('notes · each picture its own note, never one shared', [(n['n'], n['pic'], n['note']) for n in seen.get('notes') or []],
     [(k, PS[k - 1], OWN.replace('{pic}', PS[k - 1])) for k in (1, 2, 3)])
S.eq('notes · the stamp (v2): never shared, asked alone, four asks, none missing, from her eyes',
     {k: seen.get(k) for k in ('v', 'shared', 'alone', 'asks', 'missing', 'how')},
     {'v': 2, 'shared': False, 'alone': True, 'asks': 4, 'missing': [], 'how': 'eyes'})
S.true('notes · the answer about all three is nobody\'s note', TOGETHER not in json.dumps(seen), seen)
NOTES = {PS[k]: OWN.replace('{pic}', PS[k]) for k in range(3)}

# ── after her reply: each picture fades into its own note ──
st = state(cid)
S.eq("marks · after her reply: her note on each, each its own", [(p['as'], p['seen'], p['note']) for p in st['messages'][t1['user']]['pictures']],
     [('note', 'hers', NOTES[s]) for s in PS])
t2 = turn(cid, t1['reply'], 'tell me more [[single]]')
got = agree('turn 2 · faded into her notes', st, t2, t1['user'], NOTES)
S.eq('turn 2 · three notes, no picture', (got, len(pictures_in(t2['body']))), ({s: 'note' for s in PS}, 0))
S.true('turn 2 · each line holds that picture\'s own note, in order',
       [next((s for s in PS if NOTES[s] in x), None) for x in lines_in(t2['body'])] == PS, lines_in(t2['body']))
S.eq('turn 2 · the stamp says why', [(p['as'], p.get('why')) for p in held_of(cid, t2['reply'])['pictures']], [('note', 'faded')] * 3)

# ── her eye off on one of three: nothing of it reaches her ──
f = tap(cid, t1['user'], 'forget', PS[1])
S.eq('eye off · the tap answers with the marks as Petal will now receive them', [p['as'] for p in f.json['messages'][t1['user']]['pictures']],
     ['note', 'none', 'note'])
st = f.json
S.eq('eye off · its own note is still shown to her (never sent)', st['messages'][t1['user']]['pictures'][1]['note'], NOTES[PS[1]])
t3 = turn(cid, t2['reply'], 'and now [[single]]')
got = agree('turn 3 · eye off on picture 2', st, t3, t1['user'], NOTES)
S.eq('turn 3 · the lotus and the star as their notes, the moon nothing', got, {PS[0]: 'note', PS[1]: 'none', PS[2]: 'note'})
S.true('turn 3 · nothing of the moon anywhere in the request: no note, no line, no picture',
       NOTES[PS[1]] not in json.dumps(t3['body']) and P[1] not in json.dumps(t3['body']))
S.eq('turn 3 · its stamp: nothing, because her eye is off', [(p['as'], p.get('why')) for p in held_of(cid, t3['reply'])['pictures']],
     [('note', 'faded'), ('none', 'forgot'), ('note', 'faded')])

# ── her setting: a faded picture becomes nothing ──
A.ui(petalPictures={**FADE, 'becomes': 'nothing'})
st = state(cid)
S.eq('becomes nothing · her setting, read by the page', (st.get('becomes'), st.get('nothing'), st.get('fading')), ('nothing', 3, 0))
S.eq('becomes nothing · every mark says nothing, each with its reason', [(p['as'], p['why']) for p in st['messages'][t1['user']]['pictures']],
     [('none', 'faded'), ('none', 'forgot'), ('none', 'faded')])
t4 = turn(cid, t3['reply'], 'only words [[single]]')
got = agree('turn 4 · faded into nothing', st, t4, t1['user'], NOTES)
S.eq('turn 4 · no picture, no note, no line', (got, len(pictures_in(t4['body'])), len(lines_in(t4['body']))),
     ({s: 'none' for s in PS}, 0, 0))
S.true('turn 4 · her words of that message still reach her', 'three for you [[single]]' in texts_in(t4['body']), texts_in(t4['body'])[:4])
h4 = held_of(cid, t4['reply'])
S.eq('turn 4 · the stamp names her setting then', (h4.get('becomes'), [p.get('why') for p in h4['pictures']]), ('nothing', ['faded', 'forgot', 'faded']))
b = tap(cid, t1['user'], 'bring_back', PS[1])
st = b.json
t5 = turn(cid, t4['reply'], 'the moon again [[single]]')
got = agree('turn 5 · the moon brought back', st, t5, t1['user'], NOTES)
S.eq('turn 5 · the moon whole (the very picture), the others still nothing', (got, pictures_in(t5['body'])),
     ({PS[0]: 'none', PS[1]: 'whole', PS[2]: 'none'}, [P[1]]))
A.ui(petalPictures=FADE)

# ── one numbered line per picture: one ask, as before ──
A.model_knobs(task='1. a lotus\n2. a moon', task_one=OWN)
Q = [T.picture(921 + i, 320, 240) for i in range(2)]
QS = [sha12(u) for u in Q]
cn = T.chat_for(A, CARD, 'what petal sees · numbered')
mark = A.model_mark()
n1 = turn(cn, None, 'two for you [[single]]', tuple(Q))
sn = wait_seen(cn, n1['user']) or {}
S.eq('numbered · one ask, a note of its own for each', ([len(pictures_in(x['body'])) for x in T.asks_by(A, mark, SEEN)],
                                                       [(n['n'], n['note']) for n in sn.get('notes') or []], sn.get('alone'), sn.get('asks')),
     ([2], [(1, 'a lotus'), (2, 'a moon')], False, 1))

# ── a picture whose own ask came back empty: no note of its own, it stays whole (said so) ──
A.model_knobs(task=TOGETHER, task_one=OWN, task_one_quiet=[sha12(T.picture(942, 320, 240))])
R = [T.picture(941 + i, 320, 240) for i in range(3)]
RS = [sha12(u) for u in R]
cq = T.chat_for(A, CARD, 'what petal sees · one with no note')
q1 = turn(cq, None, 'three more [[single]]', tuple(R))
sq = wait_seen(cq, q1['user']) or {}
S.eq('no note · the picture whose own ask came back empty has none (named missing), the others theirs',
     ([n['n'] for n in sq.get('notes') or []], sq.get('missing'), sq.get('shared')), ([1, 3], [2], False))
st = state(cq)
S.eq('no note · its mark: whole, no note of its own (never "waiting" for one that will not come)',
     [(p['as'], p['why'], p['seen']) for p in st['messages'][q1['user']]['pictures']],
     [('note', 'faded', 'hers'), ('whole', 'waiting', 'missing'), ('note', 'faded', 'hers')])
S.eq('no note · counted as staying whole, not waiting', (st.get('unnoted'), st.get('waiting')), (1, 0))
q2 = turn(cq, q1['reply'], 'go on [[single]]')
agree('no note · the next reply', st, q2, q1['user'], {RS[0]: OWN.replace('{pic}', RS[0]), RS[1]: None, RS[2]: OWN.replace('{pic}', RS[2])})

# ── an older note shared by every picture: kept on her message, never used ──
A.model_knobs(task=TOGETHER, task_one=OWN)
V = [T.picture(961 + i, 320, 240) for i in range(2)]
VS = [sha12(u) for u in V]
cs = T.chat_for(A, CARD, 'what petal sees · an older shared note')
s1 = turn(cs, None, 'two old ones [[single]]', tuple(V))
wait_seen(cs, s1['user'])
SHARED = 'two pictures at once, a lotus and a moon said together'
OLD = {'notes': [{'n': 1, 'pic': VS[0], 'note': SHARED}, {'n': 2, 'pic': VS[1], 'note': SHARED}], 'at': 1766800000, 'by': s1['reply'],
       'model': 'stub', 'ms': 12, 'how': 'eyes', 'shared': True, 'words': 'shipped'}
con = sqlite3.connect(DB, timeout=30)
try:  # A58's shape, as an older message keeps it (the replica's own database: her data is never here)
    row = con.execute('select data from chat_message where id = ?', (f'{cs}-{s1["user"]}',)).fetchone()
    data = json.loads(row[0]) if row and row[0] else {}
    data['petal_seen'] = OLD
    con.execute('update chat_message set data = ? where id = ?', (json.dumps(data), f'{cs}-{s1["user"]}'))
    con.commit()
finally:
    con.close()
S.eq('shared · planted as an older message keeps it', (messages(cs).get(s1['user']) or {}).get('petal_seen'), OLD)
st = state(cs)
S.eq('shared · each mark: whole, no note of its own, the old answer shown as shared, not used',
     [(p['as'], p['why'], p['note'], p['seen'], p.get('shared')) for p in st['messages'][s1['user']]['pictures']],
     [('whole', 'waiting', None, 'shared', SHARED)] * 2)
S.eq('shared · counted as staying whole, never as notes', (st.get('noted'), st.get('fading'), st.get('unnoted'), st.get('waiting')), (0, 0, 2, 0))
mark = A.model_mark()
s2 = turn(cs, s1['reply'], 'after the old ones [[single]]')
got = agree('shared · the next reply', st, s2, s1['user'], {VS[0]: SHARED, VS[1]: SHARED})
S.eq('shared · both pictures ride whole, the shared words nowhere', (got, SHARED in json.dumps(s2['body'])), ({VS[0]: 'whole', VS[1]: 'whole'}, False))
sib = turn(cs, None, '', um=messages(cs).get(s1['user']))
time.sleep(3)  # the note writer looks at the message the sibling answered
S.eq('shared · a sibling reply never rewrites it (written once): no ask, the old stamp as it was',
     (len(T.asks_by(A, mark, SEEN)), (messages(cs).get(s1['user']) or {}).get('petal_seen')), (0, OLD))
A.ui(petalPictures={**FADE, 'becomes': 'nothing'})
st = state(cs)
s3 = turn(cs, s2['reply'], 'into nothing [[single]]')
got = agree('shared · faded into nothing', st, s3, s1['user'], {VS[0]: SHARED, VS[1]: SHARED})
S.eq('shared · …nothing at all, the shared words nowhere', (got, SHARED in json.dumps(s3['body'])), ({VS[0]: 'none', VS[1]: 'none'}, False))

# ── the mirror's numbers ──
status = A.get('/api/v1/petal/pictures/status').json or {}
S.true('status · alone asks and pictures left without a note, counted', (status.get('alone') or 0) >= 6 and (status.get('missing') or 0) >= 1,
       {k: status.get(k) for k in ('alone', 'missing', 'written')})
S.eq('status · numbers only: no note, no word', any(x in json.dumps(status) for x in (NOTES[PS[0]], SHARED, TOGETHER)), False)
print('@@petal-measure ' + json.dumps({
    'three_pictures_unnumbered': {'asks': [len(pictures_in(x['body'])) for x in asks], 'notes': len(seen.get('notes') or []),
                                  'shared': seen.get('shared')},
    'carried': {'after_her_reply': list(carried(t2['body'], NOTES).values()), 'eye_off_on_2': list(carried(t3['body'], NOTES).values()),
                'becomes_nothing': list(carried(t4['body'], NOTES).values()), 'brought_back_2': list(carried(t5['body'], NOTES).values())},
}, ensure_ascii=False))
A.ui(petalPictures=None)  # the replica's own again: no setting of hers
A.model_knobs()
S.done()

"""🧪 api · her hands (A59 · A-PICS-b: eye off = nothing): what Petal holds, seen and chosen by her, reply by reply

a sitting with two pictures, her words between them. a stand-in model counts what each reply received (pictures
whole, her notes standing in their place, messages present), and each reply's stamp (`petal_held`) must say exactly
that: written once at generation, never rewritten by a later fade, forget, bring-back or set-aside. pictures fade
after her reply by default; her taps (forget now · bring back · set aside) change what the next reply receives, never
the chat she keeps, and each is a dated event on the chat (`petal_hands`, by her or by the rig). the pin keeps every
picture whole; an art chat may start pinned. two siblings of one message compare as one frame only when they held the
same things (`held_mismatch` otherwise: kept, flagged, left out of training by default). a page's save never writes
or drops what the server alone keeps. one `@@petal-measure` line carries what each reply received"""

import copy
import hashlib
import importlib.util
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
import standins  # noqa: E402
import turns as T  # noqa: E402
from api import Api  # noqa: E402
from check import Suite  # noqa: E402
from env import FORK  # noqa: E402

S = Suite('api · her hands')
A = Api()
standins.install(A)
standins.install_pictures(A)
A.get('/api/models')
CARD = standins.PICTURES_CARD
NOTE = 'a pink lotus opening on dark water'
LINE_START = '‹ a picture '
spec = importlib.util.spec_from_file_location('held_core', FORK / 'backend/open_webui/utils/petal_held_core.py')
L = importlib.util.module_from_spec(spec)
spec.loader.exec_module(L)  # the ledger's own way in: the core by path from the fork, never copied


def sha12(url: str) -> str:
    return hashlib.sha256(url.encode('utf-8', 'surrogatepass')).hexdigest()[:12]


def chat(cid: str) -> dict:
    return (A.get(f'/api/v1/chats/{cid}').json or {}).get('chat') or {}


def messages(cid: str) -> dict:
    return (chat(cid).get('history') or {}).get('messages') or {}


def held_of(cid: str, mid: str):
    return (messages(cid).get(mid) or {}).get('petal_held')


def wait_note(cid: str, mid: str, timeout: float = 20) -> bool:
    end = time.time() + timeout
    while time.time() < end:
        if isinstance((messages(cid).get(mid) or {}).get('petal_seen'), dict):
            return True
        time.sleep(0.25)
    return False


def received(body: dict) -> dict:
    """what the stand-in model received for one reply, counted"""
    out = {'messages': 0, 'pictures': 0, 'notes': 0, 'lines': [], 'words': []}
    for m in body.get('messages') or []:
        if m.get('role') == 'system':
            continue
        out['messages'] += 1
        content = m.get('content')
        for p in content if isinstance(content, list) else [{'type': 'text', 'text': content}]:
            if p.get('type') == 'image_url':
                out['pictures'] += 1
            elif isinstance(p.get('text'), str):
                (out['lines'] if p['text'].startswith(LINE_START) else out['words']).append(p['text'])
    out['notes'] = len(out['lines'])
    return out


def tap(cid: str, msg: str, did: str, pic: str | None = None, token: str | None = ''):
    return A.post(f'/api/v1/petal/hands/chat/{cid}', {'msg': msg, 'did': did, **({'pic': pic} if pic else {})}, token=token)


def state(cid: str) -> dict:
    return A.get(f'/api/v1/petal/hands/chat/{cid}').json or {}


A.ui(petalPictures={'v': 2, 'expire': True, 'after': 1, 'pin_art': False})  # her default, said as her own
A.model_knobs(task=f'1. {NOTE}')
status0 = A.get('/api/v1/petal/pictures/status').json or {}

# ── a reply in a chat with no picture still says what it held ──
cw = T.chat_for(A, CARD, 'hands · words only')
w = T.turn_full(A, CARD, cw, None, 'only words today [[single]]')
hw = held_of(cw, w['reply'])
S.eq('stamp · every reply says what it held, even when it held words alone', (hw or {}).get('pictures'), [])
S.eq('stamp · its shape (v2: what a faded picture became, her setting then)', sorted(hw or {}),
     ['aside', 'at', 'becomes', 'pictures', 'pinned', 'v'])
S.true('stamp · dated when the reply was made', abs((hw or {}).get('at', 0) - time.time()) < 60, hw)

# ── a sitting: two pictures, her words between ──
P1, P2, P3 = T.picture(601, 320, 240), T.picture(602, 320, 240), T.picture(603, 320, 240)
S1, S2, S3 = sha12(P1), sha12(P2), sha12(P3)
cid = T.chat_for(A, CARD, 'hands · a sitting')
t = {}
t[1] = T.turn_full(A, CARD, cid, None, 'a lotus for you [[single]]', (P1,))
S.eq('turn 1 · the picture she just sent rides whole', (received(t[1]['body'])['pictures'], received(t[1]['body'])['notes']), (1, 0))
S.eq('turn 1 · its stamp says so, and why', held_of(cid, t[1]['reply']),
     {'v': 2, 'at': held_of(cid, t[1]['reply'])['at'], 'pictures': [{'msg': t[1]['user'], 'sha12': S1, 'as': 'whole', 'why': 'newest'}],
      'aside': [], 'pinned': False, 'becomes': 'note'})
S.true('turn 1 · her note of it is written after her reply', wait_note(cid, t[1]['user']))
st1 = state(cid)
S.eq('state · after her reply the lotus rests as her note (the next turn receives it so)',
     [(p['as'], p['why'], p['note']) for p in (st1.get('messages') or {}).get(t[1]['user'], {}).get('pictures', [])], [('note', 'faded', NOTE)])

t[2] = T.turn_full(A, CARD, cid, t[1]['reply'], 'tell me more [[single]]')
r2 = received(t[2]['body'])
S.eq('turn 2 · faded after her reply: no picture, her note in its place', (r2['pictures'], r2['notes']), (0, 1))
S.true("turn 2 · …in her in-place line, with her note", r2['lines'] and NOTE in r2['lines'][0], r2['lines'])
h2 = held_of(cid, t[2]['reply'])
S.eq('turn 2 · its stamp: the lotus as her note', [(p['msg'], p['sha12'], p['as']) for p in (h2 or {}).get('pictures', [])],
     [(t[1]['user'], S1, 'note')])
S.eq("turn 2 · …the stamp's line is the very words she received", (h2 or {}).get('pictures', [{}])[0].get('line'),
     hashlib.sha256(r2['lines'][0].encode()).hexdigest()[:12] if r2['lines'] else None)
ev = chat(cid).get('petal_hands') or []
S.eq('events · the first reply that received it as her note: a dated event by the rig, once',
     [(e['did'], e['by'], e['msg'], e.get('pic')) for e in ev], [('faded', 'auto', t[1]['user'], S1)])

t[3] = T.turn_full(A, CARD, cid, t[2]['reply'], 'and the moon [[single]]', (P2,))
r3 = received(t[3]['body'])
S.eq('turn 3 · the moon whole, the lotus still her note', (r3['pictures'], r3['notes']), (1, 1))
S.eq('events · a picture already resting never adds another fade', len(chat(cid).get('petal_hands') or []), 1)
S.true('turn 3 · her note of the moon is written', wait_note(cid, t[3]['user']))

# ── her hands: forget now ──
f = tap(cid, t[3]['user'], 'forget', S2)
S.eq('forget · her tap answers with the chat as Petal will now receive it', f.status, 200)
S.eq('forget · the moon: nothing reaches her (eye off = nothing, A-PICS-b)',
     [(p['as'], p['why']) for p in (f.json or {}).get('messages', {}).get(t[3]['user'], {}).get('pictures', [])], [('none', 'forgot')])
t[4] = T.turn_full(A, CARD, cid, t[3]['reply'], 'only words now [[single]]')
r4 = received(t[4]['body'])
S.eq('turn 4 · the lotus as her note, the moon nothing at all (no picture, no note, no line)', (r4['pictures'], r4['notes']), (0, 1))
S.true("turn 4 · …the moon's note is nowhere in what she received",
       not any(NOTE in l for l in r4['lines'][1:]) and len(r4['lines']) == 1, r4['lines'])

# ── bring back ──
b = tap(cid, t[1]['user'], 'bring_back', S1)
S.eq('bring back · the lotus whole again, whatever fading says', [(p['as'], p['why']) for p in (b.json or {}).get('messages', {}).get(t[1]['user'], {}).get('pictures', [])],
     [('whole', 'back')])
t[5] = T.turn_full(A, CARD, cid, t[4]['reply'], 'the lotus again [[single]]')
r5 = received(t[5]['body'])
S.eq('turn 5 · the lotus whole, the moon still nothing', (r5['pictures'], r5['notes']), (1, 0))
S.eq('turn 5 · the lotus is the very picture she sent (its bytes)', [p['image_url']['url'] for m in t[5]['body']['messages']
                                                                    if isinstance(m.get('content'), list) for p in m['content']
                                                                    if p.get('type') == 'image_url'], [P1])

# ── set aside: a message absent from what she receives, the same tap brings it back ──
a = tap(cid, t[2]['user'], 'forget')
S.eq('aside · her words of turn 2 set aside', (a.json or {}).get('messages', {}).get(t[2]['user'], {}).get('aside'), True)
t[6] = T.turn_full(A, CARD, cid, t[5]['reply'], 'focus [[single]]')
r6 = received(t[6]['body'])
S.eq('turn 6 · her words of turn 2 are absent, every other message present', ('tell me more [[single]]' in r6['words'], r6['messages']),
     (False, 10))
S.eq('turn 6 · its stamp names the message set aside', (held_of(cid, t[6]['reply']) or {}).get('aside'), [t[2]['user']])
S.eq('aside · the chat she keeps still holds it, word for word', (messages(cid).get(t[2]['user']) or {}).get('content'), 'tell me more [[single]]')
tap(cid, t[2]['user'], 'bring_back')
t[7] = T.turn_full(A, CARD, cid, t[6]['reply'], 'all of it again [[single]]')
r7 = received(t[7]['body'])
S.eq('turn 7 · brought back: her words of turn 2 are there again', ('tell me more [[single]]' in r7['words'], r7['messages']), (True, 13))

# ── the stamps are written once: a later fade, forget, bring-back or set-aside never rewrites one ──
first = {}
for i in (1, 2, 3, 4, 5, 6, 7):
    first[i] = held_of(cid, t[i]['reply'])
want = {1: [(t[1]['user'], 'whole')], 2: [(t[1]['user'], 'note')], 3: [(t[1]['user'], 'note'), (t[3]['user'], 'whole')],
        4: [(t[1]['user'], 'note'), (t[3]['user'], 'none')], 5: [(t[1]['user'], 'whole'), (t[3]['user'], 'none')],
        6: [(t[1]['user'], 'whole'), (t[3]['user'], 'none')], 7: [(t[1]['user'], 'whole'), (t[3]['user'], 'none')]}
S.eq('stamps · each reply says exactly what it received', {i: [(p['msg'], p['as']) for p in (first[i] or {}).get('pictures', [])] for i in first},
     want)
S.eq('stamps · …and its counts match what the stand-in model counted',
     [(L.counts(first[i])['whole'], L.counts(first[i])['note']) for i in first],
     [(received(t[i]['body'])['pictures'], received(t[i]['body'])['notes']) for i in first])
S.eq('stamps · the set-aside, reply by reply', [len((first[i] or {}).get('aside') or []) for i in first], [0, 0, 0, 0, 0, 1, 0])
tap(cid, t[1]['user'], 'forget', S1)
tap(cid, t[3]['user'], 'bring_back', S2)
tap(cid, t[4]['user'], 'forget')
S.eq('stamps · three more taps later, every stamp is the one it was written as', {i: held_of(cid, t[i]['reply']) for i in first}, first)
tap(cid, t[1]['user'], 'bring_back', S1)
tap(cid, t[3]['user'], 'forget', S2)
tap(cid, t[4]['user'], 'bring_back')

ev = chat(cid).get('petal_hands') or []
S.eq('events · every change dated on the chat, by her or by the rig, in order',
     [(e['did'], e['by'], e['msg'] == t[1]['user'], e['msg'] == t[3]['user'], e.get('pic')) for e in ev][:5],
     [('faded', 'auto', True, False, S1), ('forget', 'lily', False, True, S2), ('bring_back', 'lily', True, False, S1),
      ('forget', 'lily', False, False, None), ('bring_back', 'lily', False, False, None)])
S.true('events · their times only move forward', all(ev[i]['at'] <= ev[i + 1]['at'] for i in range(len(ev) - 1)), [e['at'] for e in ev])
S.eq('events · eleven, nothing rewritten', len(ev), 11)

# ── what she holds now (the heart's quiet count) ──
st = state(cid)
S.eq('holds · messages · pictures whole · her notes · set aside',
     {k: st.get('holds', {}).get(k) for k in ('messages', 'pictures', 'notes', 'aside')}, {'messages': 14, 'pictures': 1, 'notes': 0, 'aside': 0})
S.true('holds · and roughly how many tokens', (st.get('holds') or {}).get('tokens', 0) > 50, st.get('holds'))
S.eq('holds · the events counted', st.get('events'), 11)
S.true('holds · numbers and her own notes only: no word of a message', 'tell me more' not in json.dumps(st) and 'garden wakes' not in json.dumps(st))

# ── odd taps ──
S.eq('tap · a deed it doesn\'t know', tap(cid, t[1]['user'], 'erase').status, 400)
S.eq('tap · a message not in this chat', tap(cid, 'no-such-message', 'forget').status, 404)
S.eq('tap · a picture not on that message', tap(cid, t[1]['user'], 'forget', 'abcdefabcdef').status, 404)
S.eq("tap · someone else's chat reads as not found", tap(cid, t[1]['user'], 'forget', token=A.second_user()).status, 404)
S.eq('tap · a temporary chat keeps nothing', A.post('/api/v1/petal/hands/chat/temporary:123', {'msg': 'x', 'did': 'forget'}).status, 400)
S.eq('tap · an odd tap left no event', len(chat(cid).get('petal_hands') or []), 11)

# ── a page's save never writes or drops what the server alone keeps ──
before = chat(cid)
stale = copy.deepcopy(before)
stale['petal_hands'] = [{'at': 1, 'msg': t[1]['user'], 'did': 'forget', 'by': 'lily'}]
for m in (stale.get('history') or {}).get('messages', {}).values():
    m.pop('petal_held', None)
    m.pop('petal_seen', None)
r = A.post(f'/api/v1/chats/{cid}', {'chat': stale})
S.eq("page save · answered", r.status, 200)
after = chat(cid)
S.eq("page save · her hands' events stay as the server wrote them", after.get('petal_hands'), before.get('petal_hands'))
S.eq('page save · every reply keeps its stamp', {i: held_of(cid, t[i]['reply']) for i in first}, first)
S.eq('page save · her notes stay', [isinstance((messages(cid).get(t[i]['user']) or {}).get('petal_seen'), dict) for i in (1, 3)], [True, True])
A.post(f'/api/v1/chats/{cid}', {'chat': {'title': 'hands · a sitting, renamed'}})
S.eq('page save · a save that never names them keeps them too', chat(cid).get('petal_hands'), before.get('petal_hands'))

# ── the pin keeps every picture whole (her art sessions) ──
p = A.post(f'/api/v1/petal/pictures/chat/{cid}', {'keep': True})
S.eq('pin · kept', (p.json or {}).get('keep'), True)
t[8] = T.turn_full(A, CARD, cid, t[7]['reply'], 'a star for the session [[single]]', (P3,))
wait_note(cid, t[8]['user'])
t[9] = T.turn_full(A, CARD, cid, t[8]['reply'], 'stay with it [[single]]')
h9 = held_of(cid, t[9]['reply'])
S.eq('pin · after her reply the star stays whole (pinned), the lotus whole, the moon still forgotten (nothing)',
     ([(p_['sha12'], p_['as']) for p_ in (h9 or {}).get('pictures', [])], (h9 or {}).get('pinned')), ([(S1, 'whole'), (S2, 'none'), (S3, 'whole')], True))
S.eq('pin · what the model received', (received(t[9]['body'])['pictures'], received(t[9]['body'])['notes']), (2, 0))
# ── siblings: one frame only when they held the same things ──
um9 = messages(cid).get(t[9]['user'])
sib_a = T.turn_full(A, CARD, cid, None, '', um=um9)
ha = held_of(cid, sib_a['reply'])
S.eq('siblings · regenerated as it was: the same things held', L.parity(h9, ha), 'same')
tap(cid, t[8]['user'], 'forget', S3)
sib_b = T.turn_full(A, CARD, cid, None, '', um=um9)
hb = held_of(cid, sib_b['reply'])
S.eq('siblings · regenerated after she forgot the star: held_mismatch', L.parity(h9, hb), 'held_mismatch')
S.eq('siblings · …kept and named, left out of training by default', L.trains_by_default(L.parity(h9, hb)), False)
S.eq('siblings · what each received differs as their stamps say',
     (received(sib_a['body'])['pictures'], received(sib_b['body'])['pictures']), (L.counts(ha)['whole'], L.counts(hb)['whole']))
S.eq("siblings · the first reply's stamp never moved", held_of(cid, t[9]['reply']), h9)
sib_msgs = [messages(cid).get(x) or {} for x in (t[9]['reply'], sib_a['reply'], sib_b['reply'])]
S.eq('siblings · all three are replies to her same message', {m.get('parentId') for m in sib_msgs}, {t[9]['user']})
A.post(f'/api/v1/petal/pictures/chat/{cid}', {'keep': False})
ev = chat(cid).get('petal_hands') or []
S.eq('pin · a dated event each way, by her', [(e['did'], e['by']) for e in ev if e['did'] in ('pin', 'unpin')], [('pin', 'lily'), ('unpin', 'lily')])

# ── the input as she received it, rebuilt from the branch and the stamp (what training reads) ──
hist = messages(cid)
branch, mid = [], t[5]['user']
while mid:
    branch.insert(0, hist[mid])
    mid = hist[mid].get('parentId')
notes = {k: {n['pic']: n['note'] for n in (m.get('petal_seen') or {}).get('notes') or []} for k, m in hist.items() if m.get('petal_seen')}
rebuilt, rep = L.received(branch, held_of(cid, t[5]['reply']), notes, line=lambda note, n, m: r5['lines'][0] if note == NOTE else '',
                          answering=t[5]['user'])
S.eq('rebuilt · turn 5 as she received it: the lotus whole, the moon nothing, every word in place',
     ([sum(1 for p_ in (x['content'] if isinstance(x['content'], list) else []) if p_.get('type') == 'image_url') for x in rebuilt],
      rep['notes'], rep['line_mismatch'], rep['unknown']),
     ([1, 0, 0, 0, 0, 0, 0, 0, 0], 0, 0, 0))
S.eq('rebuilt · …and as many messages as reached the model', len(rebuilt), received(t[5]['body'])['messages'])

# ── 🎨 an art chat may start pinned (her setting, off by default) ──
A.ui(petalPictures={'v': 2, 'expire': True, 'after': 1, 'pin_art': True, 'art_cards': [CARD], 'art_modes': []})
ca = T.chat_for(A, CARD, 'hands · an art session')
T.turn_full(A, CARD, ca, None, 'paint with me [[single]]', (T.picture(604, 320, 240),))
S.eq('art · a chat whose first reply runs on her art card starts pinned', (A.get(f'/api/v1/petal/pictures/chat/{ca}').json or {}).get('keep'), True)
S.eq('art · …said as an event by the rig', [(e['did'], e['by']) for e in chat(ca).get('petal_hands') or []], [('pin', 'auto')])
A.post(f'/api/v1/petal/pictures/chat/{ca}', {'keep': False})
c2 = T.turn_full(A, CARD, ca, None, '', um=messages(ca).get(next(k for k, m in messages(ca).items() if m.get('role') == 'user')))
S.eq('art · lifted by her, it stays lifted (no second auto pin)', (A.get(f'/api/v1/petal/pictures/chat/{ca}').json or {}).get('keep'), False)
A.ui(petalPictures={'v': 2, 'expire': True, 'after': 1, 'pin_art': False})
cn = T.chat_for(A, CARD, 'hands · not art')
T.turn_full(A, CARD, cn, None, 'no art today [[single]]')
S.eq('art · off: no chat starts pinned', (A.get(f'/api/v1/petal/pictures/chat/{cn}').json or {}).get('keep'), False)

# ── the mirror's numbers ──
st = A.get('/api/v1/petal/pictures/status').json or {}
S.true('status · replies stamped and what they held, her events', all(isinstance(st.get(k), int) for k in ('held', 'whole', 'note', 'none', 'aside', 'hands'))
       and st['held'] - status0.get('held', 0) >= 14 and st['hands'] - status0.get('hands', 0) >= 14, st)
S.eq('status · numbers only: no note, no word', NOTE in json.dumps(st) or 'tell me' in json.dumps(st), False)

# ── the weight she carries: one sitting, fading off (A58's default) and after her reply (A59's) ──
A.model_knobs(task=f'1. {NOTE}', prefix_cache=True)  # the stand-in counts a picture's tokens as a vision tower would


def weight(expire: bool, seed: int) -> list:
    A.ui(petalPictures={'v': 2, 'expire': expire, 'after': 1})
    c = T.chat_for(A, CARD, f'hands · the weight, fading {"on" if expire else "off"}')
    parent, out = None, []
    for i in range(10):
        pics = (T.picture(seed + i, 512, 768),) if i < 3 else ()
        tt = T.turn_full(A, CARD, c, parent, f'turn {i + 1} [[single]]', pics)
        if pics:
            wait_note(c, tt['user'])
        out.append(tt)
        parent = tt['reply']
    return out


off, on = weight(False, 700), weight(True, 800)
pt_off, pt_on = [x['usage'].get('prompt_tokens') or 0 for x in off], [x['usage'].get('prompt_tokens') or 0 for x in on]
S.eq('weight · fading off: every earlier picture rides every reply', [received(x['body'])['pictures'] for x in off], [1, 2, 3, 3, 3, 3, 3, 3, 3, 3])
S.eq('weight · after her reply: each picture rides once, then her note', [received(x['body'])['pictures'] for x in on], [1, 1, 1, 0, 0, 0, 0, 0, 0, 0])
S.true('weight · …so the sitting sends far fewer prompt tokens', sum(pt_on) < sum(pt_off) * 0.6, (sum(pt_on), sum(pt_off)))
print('@@petal-measure ' + json.dumps({
    'sitting': 'a lotus (turn 1), her words, a moon (turn 3), forget the moon, bring back the lotus, set turn 2 aside, back',
    'received_per_reply': {i: {k: received(t[i]['body'])[k] for k in ('messages', 'pictures', 'notes')} for i in sorted(t)},
    'weight': {'chat': '10 turns · a 512×768 picture (384 stand-in tokens) on each of the first 3',
               'pictures_per_reply': {'fading_off': [received(x['body'])['pictures'] for x in off],
                                      'after_her_reply': [received(x['body'])['pictures'] for x in on]},
               'prompt_tokens_sum': {'fading_off': sum(pt_off), 'after_her_reply': sum(pt_on)},
               'prompt_tokens_last_reply': {'fading_off': pt_off[-1], 'after_her_reply': pt_on[-1]}},
}, ensure_ascii=False))
A.ui(petalPictures=None)  # the replica's own again: no setting of hers
A.model_knobs()
S.done()

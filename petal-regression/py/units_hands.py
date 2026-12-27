"""🧪 py · her hands (A59 · A-PICS-b): what Petal holds, reply by reply · the held core v2 (forms: eye off = nothing, a
faded picture becomes her note or nothing · her own notes, never a shared one · events, stamps with why, parity, her
input rebuilt as she received it, a v1 reply's shared note counted), what one request receives (pictures fading after
her reply, her hands on pictures and messages, a message set aside, an older shared note ignored), an art chat's
start, a pick's frame with what she held, the door's away word, hush's small store · pure pieces on stand-ins, no
server"""

import asyncio
import importlib.util
import json
import os
import stat
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from env import FORK, isolate  # noqa: E402

ROOT = isolate('units-hands')
from check import Suite, raises  # noqa: E402

S = Suite('py · units-hands')

from open_webui.utils import petal_held_core as H  # noqa: E402
from open_webui.utils import petal_pictures as PI  # noqa: E402

# ── 🖐️ the held core: one truth for OWUI and the ledger ──
CORE = FORK / 'backend/open_webui/utils/petal_held_core.py'
spec = importlib.util.spec_from_file_location('petal_held_core_by_path', CORE)
L = importlib.util.module_from_spec(spec)
spec.loader.exec_module(L)  # the ledger's way in: by path, stdlib only, never copied
S.eq('core · loads by path with the standard library alone (the ledger reads this very file)',
     (L.VERSION, L.FORMS, L.DIDS, L.BY, L.BECOMES), (2, ('whole', 'note', 'none'), ('forget', 'bring_back', 'faded', 'pin', 'unpin'),
                                                     ('lily', 'auto'), ('note', 'nothing')))
S.true('core · imports nothing of OWUI', 'open_webui' not in ''.join(l for l in CORE.read_text().splitlines() if l.startswith(('import', 'from'))))
md = (FORK / 'backend/open_webui/utils/petal_seen.md').read_text()
shipped = md.split('\n## in place\n', 1)[1].strip().splitlines()[0]  # the section itself, past the comment's guide
S.eq("core · its shipped line is the fork's shipped in-place line", L.SHIPPED_LINE.replace('{user}', '{{user}}').replace('{note}', '{{note}}'),
     shipped)

S.eq('event · dated to the ms, names who', H.event('u1', 'forget', pic='aaa', at=1.23456),
     {'at': 1.235, 'msg': 'u1', 'did': 'forget', 'by': 'lily', 'pic': 'aaa'})
S.eq('event · the pin names no message', H.event('', 'pin', by='auto', at=2), {'at': 2.0, 'msg': None, 'did': 'pin', 'by': 'auto'})
S.true('event · a deed it doesn\'t know is refused', isinstance(raises(ValueError, H.event, 'u1', 'erase'), ValueError))
S.true('event · nobody but her or the rig', isinstance(raises(ValueError, H.event, 'u1', 'forget', by='someone'), ValueError))
S.true('event · a forget names a message', isinstance(raises(ValueError, H.event, '', 'forget'), ValueError))

h = H.hands_of([H.event('u1', 'forget', pic='aaa', at=1), H.event('u1', 'bring_back', pic='aaa', at=2),
                H.event('u2', 'forget', at=3), H.event('u4', 'forget', at=4), H.event('u4', 'bring_back', at=5),
                H.event('u1', 'faded', by='auto', pic='bbb', at=6), H.event('', 'pin', at=7), H.event('', 'unpin', at=8),
                {'did': 'forget'}, 'not an event', None])
S.eq('hands · replayed in order, the last word on each thing wins',
     (h['pictures'], h['aside'], h['faded'], h['pinned']), ({('u1', 'aaa'): 'bring_back'}, {'u2'}, {('u1', 'bbb')}, False))
S.eq('hands · none yet', H.hands_of(None), {'pictures': {}, 'aside': set(), 'faded': set(), 'pinned': None})

F = dict(hand=None, newest=False, replies_after=1, has_note=True, expire=True, after=1, pinned=False)
for label, kw, want in [
    ('her picture rides whole until Petal has replied to it', {'newest': True, 'replies_after': 0}, ('whole', 'newest')),
    ('after her reply, her note in its place', {}, ('note', 'faded')),
    ('no note written yet: whole, waiting', {'has_note': False}, ('whole', 'waiting')),
    ('more turns, as she set it', {'after': 3, 'replies_after': 2}, ('whole', 'riding')),
    ('…then her note', {'after': 3, 'replies_after': 3}, ('note', 'faded')),
    ('fading off: whole', {'expire': False}, ('whole', 'off')),
    ('a pinned chat: whole', {'pinned': True}, ('whole', 'pinned')),
    ('her eye off: nothing reaches her, even the picture she just sent', {'hand': 'forget', 'newest': True}, ('none', 'forgot')),
    ('her eye off: nothing, even with a note of its own (v2: no note, no line)', {'hand': 'forget'}, ('none', 'forgot')),
    ('her eye off with no note: nothing', {'hand': 'forget', 'has_note': False}, ('none', 'forgot')),
    ('her eye off wins over a pin', {'hand': 'forget', 'pinned': True}, ('none', 'forgot')),
    ('her bring-back: whole, whatever fading says', {'hand': 'bring_back'}, ('whole', 'back')),
    ('a faded picture becomes nothing, when she says so', {'becomes': 'nothing'}, ('none', 'faded')),
    ('…with no note needed', {'becomes': 'nothing', 'has_note': False}, ('none', 'faded')),
    ('…and only once faded: still riding, whole', {'becomes': 'nothing', 'after': 3, 'replies_after': 2}, ('whole', 'riding')),
    ('…never the picture she just sent', {'becomes': 'nothing', 'newest': True, 'replies_after': 0}, ('whole', 'newest')),
    ('…never in a pinned chat', {'becomes': 'nothing', 'pinned': True}, ('whole', 'pinned')),
    ('…brought back stays whole', {'becomes': 'nothing', 'hand': 'bring_back'}, ('whole', 'back')),
    ('a word it doesn\'t know reads as her note', {'becomes': 'sideways'}, ('note', 'faded')),
]:
    S.eq(f'form · {label}', H.form_of(**{**F, **kw}), want)

s1 = H.stamp([{'msg': 'u1', 'sha12': 'aaa', 'as': 'note', 'line': 'l1'}, {'msg': 'u3', 'sha12': 'ccc', 'as': 'whole', 'line': 'x'}],
             ['u2', 'u2', '', 'r1'], False, 10.98765)
S.eq('stamp · its shape (v2): pictures in order, a line only for a note, the aside sorted once, the time to the ms, her fade', s1,
     {'v': 2, 'at': 10.988, 'pictures': [{'msg': 'u1', 'sha12': 'aaa', 'as': 'note', 'line': 'l1'},
                                         {'msg': 'u3', 'sha12': 'ccc', 'as': 'whole'}], 'aside': ['r1', 'u2'], 'pinned': False,
      'becomes': 'note'})
S.eq('stamp · each picture says why (a reason it knows), and what a faded picture became then',
     H.stamp([{'msg': 'u', 'sha12': 's', 'as': 'none', 'why': 'faded'}, {'msg': 'u', 'sha12': 't', 'as': 'none', 'why': 'mystery'}],
             [], False, 1, becomes='nothing'),
     {'v': 2, 'at': 1.0, 'pictures': [{'msg': 'u', 'sha12': 's', 'as': 'none', 'why': 'faded'}, {'msg': 'u', 'sha12': 't', 'as': 'none'}],
      'aside': [], 'pinned': False, 'becomes': 'nothing'})
S.eq("stamp · a fade it doesn't know reads as her note", H.stamp([], [], False, 1, becomes='gone')['becomes'], 'note')
S.eq("stamp · a form it doesn't know reads whole", H.stamp([{'msg': 'u', 'sha12': 's', 'as': 'blurred'}], [], True, 1)['pictures'][0]['as'],
     'whole')
s2 = H.stamp([{'msg': 'u3', 'sha12': 'ccc', 'as': 'whole'}, {'msg': 'u1', 'sha12': 'aaa', 'as': 'note'}], ['r1', 'u2'], True, 99)
s3 = H.stamp([{'msg': 'u1', 'sha12': 'aaa', 'as': 'whole'}, {'msg': 'u3', 'sha12': 'ccc', 'as': 'whole'}], ['r1', 'u2'], False, 10)
s4 = H.stamp([{'msg': 'u1', 'sha12': 'aaa', 'as': 'note'}, {'msg': 'u3', 'sha12': 'ccc', 'as': 'whole'}], ['r1'], False, 10)
s5 = H.stamp([{'msg': 'u1', 'sha12': 'aaa', 'as': 'note'}], ['r1', 'u2'], False, 10)
S.eq('parity · the same things held (time, the pin, the words and the order left out)', L.parity(s1, s2), 'same')
S.eq('parity · why and her fade setting left out too: only what was really sent',
     L.parity(H.stamp([{'msg': 'u1', 'sha12': 'aaa', 'as': 'none', 'why': 'forgot'}], [], False, 1, becomes='note'),
              H.stamp([{'msg': 'u1', 'sha12': 'aaa', 'as': 'none', 'why': 'faded'}], [], False, 1, becomes='nothing')), 'same')
v1_note = {'v': 1, 'at': 1, 'pictures': [{'msg': 'u1', 'sha12': 'aaa', 'as': 'note', 'line': 'l1'}], 'aside': [], 'pinned': False}
S.eq('parity · a v1 forgotten picture sent her note, a v2 one sends nothing: they did differ',
     L.parity(v1_note, H.stamp([{'msg': 'u1', 'sha12': 'aaa', 'as': 'none', 'why': 'forgot'}], [], False, 1)), 'held_mismatch')
S.eq('parity · a picture held in another form', L.parity(s1, s3), 'held_mismatch')
S.eq('parity · another set of messages set aside', L.parity(s1, s4), 'held_mismatch')
S.eq('parity · a picture one held and the other never saw', L.parity(s1, s5), 'held_mismatch')
S.eq('parity · a reply older than A59 says nothing on this axis', (L.parity(s1, None), L.parity(None, None)), (None, None))
S.eq('parity · flags, never cuts: a mismatch is kept, left out of training by default',
     (L.trains_by_default('held_mismatch'), L.trains_by_default('same'), L.trains_by_default(None)), (False, True, True))
S.eq("parity · the frame's hash says the same", (H.held_sha(s1) == H.held_sha(s2), H.held_sha(s1) == H.held_sha(s3), H.held_sha(None)),
     (True, False, None))
S.eq('counts · for the mirror', H.counts(s1), {'whole': 1, 'note': 1, 'none': 0, 'aside': 2})
S.eq('counts · nothing held, nothing counted', H.counts(None), {'whole': 0, 'note': 0, 'none': 0, 'aside': 0})
S.eq('holds · an empty stamp holds nothing special', (H.holds_anything(H.stamp([], [], True, 1)), H.holds_anything(s1)), (False, True))

# ── 🖼️ what one request receives ──
u1, u2, u3 = 'data:image/png;base64,ONE', 'data:image/png;base64,TWO', 'data:image/png;base64,THREE'
p1, p2, p3 = PI.sha12(u1), PI.sha12(u2), PI.sha12(u3)


def conv():
    return [
        {'role': 'system', 'content': 'card'},
        {'id': 'm1', 'role': 'user', 'content': [{'type': 'text', 'text': 'a lotus'}, {'type': 'image_url', 'image_url': {'url': u1}}]},
        {'id': 'r1', 'role': 'assistant', 'content': 'r1'},
        {'id': 'm2', 'role': 'user', 'content': [{'type': 'text', 'text': 'a moon'}, {'type': 'image_url', 'image_url': {'url': u2}}]},
        {'id': 'r2', 'role': 'assistant', 'content': 'r2'},
        {'id': 'm3', 'role': 'user', 'content': [{'type': 'text', 'text': 'and a star'}, {'type': 'image_url', 'image_url': {'url': u3}}]},
    ]


BRANCH = [{'id': 'm1', 'role': 'user', 'content': 'a lotus', 'files': [{'type': 'image', 'url': u1}]},
          {'id': 'r1', 'role': 'assistant', 'content': 'r1'},
          {'id': 'm2', 'role': 'user', 'content': 'a moon', 'files': [{'type': 'image', 'url': u2}]},
          {'id': 'r2', 'role': 'assistant', 'content': 'r2'},
          {'id': 'm3', 'role': 'user', 'content': 'and a star', 'files': [{'type': 'image', 'url': u3}]}]
NOTES = {'m1': {p1: 'a pink lotus'}, 'm2': {p2: 'a silver moon'}, 'm3': {p3: 'a white star'}}
PREFS = PI.prefs_of(None)
NONE = H.hands_of([])


def forms(got):
    return [(e['msg'], e['as'], e['why']) for e in got['pictures']]


def rebuilt(got, hands_events=(), notes=NOTES, pinned=False):
    """her input rebuilt the ledger's way (the stored branch + the stamp) next to what the request received"""
    c = conv()
    out = PI.apply(c, H.hands_of(list(hands_events)), notes, PREFS, pinned, 'm3')
    held = H.stamp(out['pictures'], out['aside'], pinned, 1)
    msgs, rep = L.received(BRANCH, held, notes, line=lambda note, n, mid: PI.in_place(note, n), answering='m3')
    return msgs, rep, [{'role': m['role'], 'content': m['content']} for m in c[1:]]


c = conv()
got = PI.apply(c, NONE, NOTES, PREFS, False, 'm3')
S.eq('fade · after her reply: the lotus and the moon reach her as her notes, the star she just sent rides whole', forms(got),
     [('m1', 'note', 'faded'), ('m2', 'note', 'faded'), ('m3', 'whole', 'newest')])
S.true('fade · …each in her in-place line, where its picture stood', c[1]['content'][1] == {'type': 'text', 'text': PI.in_place('a pink lotus', 1)}
       and 'a silver moon' in c[3]['content'][1]['text'], c[1])
S.eq('fade · the words before it untouched', c[1]['content'][0], {'type': 'text', 'text': 'a lotus'})
S.eq('fade · the star still a picture', c[5]['content'][1], {'type': 'image_url', 'image_url': {'url': u3}})
S.eq('fade · counted', got['counts'], {'whole': 1, 'note': 2, 'none': 0, 'waiting': 0})
S.eq("fade · each note carries its line's sha12 (the words checked later)", [e.get('line') for e in got['pictures']],
     [H.sha12(c[1]['content'][1]['text']), H.sha12(c[3]['content'][1]['text']), None])
S.eq('fade · her eyes are told where each note stood', [(i, n) for i, n, _ in got['parts']], [(1, 1), (3, 1)])
c = conv()
S.eq('after 2 · the moon (one reply past it) still rides, the lotus (two) rests', forms(PI.apply(c, NONE, NOTES, {**PREFS, 'after': 2}, False, 'm3'))[:2],
     [('m1', 'note', 'faded'), ('m2', 'whole', 'riding')])
c = conv()
S.eq('off · every picture whole', [e['why'] for e in PI.apply(c, NONE, NOTES, {**PREFS, 'expire': False}, False, 'm3')['pictures']],
     ['off', 'off', 'newest'])
S.eq('off · …the request exactly as it was built', c, conv())
c = conv()
S.eq('pinned · every picture whole', [e['why'] for e in PI.apply(c, NONE, NOTES, PREFS, True, 'm3')['pictures']], ['pinned'] * 3)
c = conv()
S.eq('waiting · without her note a picture keeps its place', PI.apply(c, NONE, {}, PREFS, False, 'm3')['counts'],
     {'whole': 1, 'note': 0, 'none': 0, 'waiting': 2})
c = conv()
S.eq('waiting · a note of another picture is no note of this one', forms(PI.apply(c, NONE, {'m1': {'other': 'x'}}, PREFS, False, 'm3'))[0],
     ('m1', 'whole', 'waiting'))
forget3 = [H.event('m3', 'forget', pic=p3, at=1)]
c = conv()
got = PI.apply(c, H.hands_of(forget3), NOTES, PREFS, False, 'm3')
S.eq('eye off · even the picture she just sent, when she says so: nothing', forms(got)[2], ('m3', 'none', 'forgot'))
S.eq('eye off · nothing at all reaches her: no picture, no note, no line in its place, her words stay', c[5]['content'],
     [{'type': 'text', 'text': 'and a star'}])
S.true('eye off · …its note is nowhere in what she receives', 'a white star' not in json.dumps(c), c)
c = conv()
got = PI.apply(c, H.hands_of(forget3), {k: v for k, v in NOTES.items() if k != 'm3'}, PREFS, False, 'm3')
S.eq('eye off · no note either: the same nothing, her words stay', (forms(got)[2], c[5]['content']),
     (('m3', 'none', 'forgot'), [{'type': 'text', 'text': 'and a star'}]))
forget1 = [H.event('m1', 'forget', pic=p1, at=1)]
c = conv()
got = PI.apply(c, H.hands_of(forget1), NOTES, PREFS, False, 'm3')
S.eq('eye off · an older picture with her note: nothing, never her note', (forms(got)[0], c[1]['content'], got['counts']),
     (('m1', 'none', 'forgot'), [{'type': 'text', 'text': 'a lotus'}], {'whole': 1, 'note': 1, 'none': 1, 'waiting': 0}))
S.eq('eye off · her eyes are told of the note that still stood (the moon), never of the forgotten one',
     [(i, n) for i, n, _ in got['parts']], [(3, 1)])
NOTHING = {**PREFS, 'becomes': 'nothing'}
c = conv()
got = PI.apply(c, NONE, NOTES, NOTHING, False, 'm3')
S.eq('becomes nothing · after her reply the lotus and the moon leave nothing, the star she just sent rides whole', forms(got),
     [('m1', 'none', 'faded'), ('m2', 'none', 'faded'), ('m3', 'whole', 'newest')])
S.eq('becomes nothing · her words stay, nothing stands where the pictures were', [c[1]['content'], c[3]['content']],
     [[{'type': 'text', 'text': 'a lotus'}], [{'type': 'text', 'text': 'a moon'}]])
S.eq('becomes nothing · no note needed (none written yet)', forms(PI.apply(conv(), NONE, {}, NOTHING, False, 'm3'))[:2],
     [('m1', 'none', 'faded'), ('m2', 'none', 'faded')])
S.eq('becomes nothing · counted, no line for her eyes', (got['counts'], got['parts']), ({'whole': 1, 'note': 0, 'none': 2, 'waiting': 0}, []))
SHARED_MSG = {'m1': PI.notes_of({'petal_seen': {'notes': [{'n': 1, 'pic': p1, 'note': 'a lotus and a moon, together'}], 'shared': True}})}
c = conv()
got = PI.apply(c, NONE, {**NOTES, **SHARED_MSG}, PREFS, False, 'm3')
S.eq('shared · an older note shared by every picture is no note: the lotus stays whole, waiting (never that note)',
     forms(got)[0], ('m1', 'whole', 'waiting'))
S.true('shared · …its words reach her nowhere', 'together' not in json.dumps(c), c)
back1 = [H.event('m1', 'forget', pic=p1, at=1), H.event('m1', 'bring_back', pic=p1, at=2)]
c = conv()
S.eq('bring back · whole again, whatever fading says (the last word wins)', forms(PI.apply(c, H.hands_of(back1), NOTES, PREFS, False, 'm3'))[0],
     ('m1', 'whole', 'back'))
aside = [H.event('m2', 'forget', at=1), H.event('r1', 'forget', at=2)]
c = conv()
got = PI.apply(c, H.hands_of(aside), NOTES, PREFS, False, 'm3')
S.eq('aside · the moon message and the first reply leave what she receives', [m.get('id') for m in c], [None, 'm1', 'r2', 'm3'])
S.eq('aside · named in order', got['aside'], ['r1', 'm2'])
S.eq("aside · a picture on a message set aside isn't held", [e['msg'] for e in got['pictures']], ['m1', 'm3'])
S.eq('aside · her eyes still point at the right place', [(i, n) for i, n, _ in got['parts']], [(1, 1)])
c = conv()
got = PI.apply(c, H.hands_of([H.event('m3', 'forget', at=1)]), NOTES, PREFS, False, 'm3')
S.eq('aside · never the message she is answering now', (got['aside'], c[-1]['id']), ([], 'm3'))
c = conv()
c.insert(1, {'role': 'user', 'content': 'a message the request made itself'})
got = PI.apply(c, H.hands_of([H.event('m1', 'forget', at=1)]), NOTES, PREFS, False, 'm3')
S.eq('aside · a message without an id is never touched', [m.get('id') for m in c], [None, None, 'r1', 'm2', 'r2', 'm3'])
c = conv()
got = PI.apply(c, NONE, NOTES, PREFS, False, None)
S.eq("aside · with nobody named, the newest of her messages is the one she's answering", forms(got)[2], ('m3', 'whole', 'newest'))
real_line = PI.in_place
PI.in_place = lambda note, n: ''
try:
    c = conv()
    S.eq('her copy silenced the line · a fade keeps the picture (said so), a forget lets it go',
         [(e['as'], e['why']) for e in PI.apply(c, H.hands_of(forget3), NOTES, PREFS, False, 'm3')['pictures']],
         [('whole', 'silent'), ('whole', 'silent'), ('none', 'forgot')])
finally:
    PI.in_place = real_line

# ── 🧵 her input as she received it: the ledger rebuilds it from the branch and the stamp ──
for label, events in [('fading after her reply', ()), ('a forget and a set-aside', (*forget3, *aside)),
                      ('a bring-back over a fade', back1), ('an older picture forgotten (nothing, v2)', forget1)]:
    msgs, rep, want = rebuilt(None, events)
    S.eq(f'rebuilt · {label}: exactly what the request received', msgs, want)
    S.true(f'rebuilt · {label}: every line checked against the stamp, nothing guessed',
           rep['line_mismatch'] == 0 and rep['unknown'] == 0 and rep['line_checked'] == rep['notes'], rep)
SEEN_BRANCH = [{**m, 'petal_seen': {'v': 2, 'notes': [{'n': 1, 'pic': PI.sha12(m['files'][0]['url']), 'note': NOTES[m['id']][PI.sha12(m['files'][0]['url'])]}]}}
               if m.get('files') else m for m in BRANCH]
c = conv()
got = PI.apply(c, NONE, NOTES, PREFS, False, 'm3')
held = H.stamp(got['pictures'], got['aside'], False, 1)
msgs, rep = L.received(SEEN_BRANCH, held, line=lambda note, n, mid: PI.in_place(note, n), answering='m3')
S.eq('rebuilt · her notes read from the branch itself (no list passed): exactly what the request received',
     msgs, [{'role': m['role'], 'content': m['content']} for m in c[1:]])
S.eq('rebuilt · …nothing unknown, nothing shared', (rep['unknown'], rep['shared'], rep['notes']), (0, 0, 2))
OLD_BRANCH = [{**SEEN_BRANCH[0], 'petal_seen': {'notes': [{'n': 1, 'pic': p1, 'note': 'a lotus and a moon, together'}], 'shared': True}},
              *SEEN_BRANCH[1:]]
v1_held = {**held, 'v': 1}
msgs, rep = L.received(OLD_BRANCH, v1_held, answering='m3')
S.eq("rebuilt · a v1 reply really received an older shared note: rebuilt with it, counted as shared (flag it, never cut)",
     (rep['shared'], 'a lotus and a moon, together' in json.dumps(msgs)), (1, True))
msgs, rep = L.received(OLD_BRANCH, held, answering='m3')
S.eq('rebuilt · a v2 stamp never reads a shared note (it could not have sent one)', (rep['shared'], rep['unknown']), (0, 1))
c = conv()
got = PI.apply(c, NONE, NOTES, PREFS, False, 'm3')
held = H.stamp(got['pictures'], got['aside'], False, 1)
msgs, rep = L.received(BRANCH, held, {'m1': {p1: 'a pink lotus'}}, answering='m3')
S.eq('rebuilt · a note the ledger lacks is counted, never guessed (and its line left out)', (rep['unknown'], rep['notes']), (1, 1))
msgs, rep = L.received(BRANCH, held, NOTES, line=lambda note, n, mid: f'other words: {note}', answering='m3')
S.eq("rebuilt · words that aren't the ones she received are named", rep['line_mismatch'], 2)
msgs, rep = L.received(BRANCH, None, NOTES, answering='m3')
S.eq('rebuilt · a reply with no stamp: its pictures counted as unknown, kept whole', (rep['unknown'], rep['pictures']), (3, 3))
whole = H.stamp([{**e, 'as': 'whole'} for e in got['pictures']], [], False, 1)
S.true("rebuilt · never the chat's present state: each reply's own stamp decides (one branch, two stamps, two inputs)",
       L.received(BRANCH, held, NOTES, answering='m3')[0] != L.received(BRANCH, whole, NOTES, answering='m3')[0]
       and L.received(BRANCH, whole, NOTES, answering='m3')[1]['pictures'] == 3)

# ── 🎨 an art chat may start pinned ──
ART = {**PREFS, 'pin_art': True, 'art_cards': ['petal-art'], 'art_modes': ['canvas']}
one = [{'role': 'system', 'content': 'x'}, {'id': 'u', 'role': 'user', 'content': 'hi'}]
S.eq('art · a first reply on her art card (any case)', PI._starts_art(one, {'model': {'id': 'Petal-Art'}}, ART), True)
S.eq('art · …or in one of her art modes', PI._starts_art(one, {'model': {'id': 'stub'}, 'petal_mode': 'Canvas'}, ART), True)
S.eq('art · any other card, any other mode', PI._starts_art(one, {'model': {'id': 'stub'}, 'petal_mode': 'tea'}, ART), False)
S.eq('art · only the first reply of a chat',
     PI._starts_art(one + [{'role': 'assistant', 'content': 'r'}, {'role': 'user', 'content': 'more'}], {'model': {'id': 'petal-art'}}, ART), False)
S.eq('art · nothing named, nothing pinned', PI._starts_art(one, {}, ART), False)

# ── 🍒 a pick's frame carries what she held ──
from open_webui.utils import petal_pick as PK  # noqa: E402

base = {'model': 'm', 'messages': [{'role': 'user', 'content': 'hi'}], 'seed': 3}
S.eq('frame · a turn that held no picture and set nothing aside hashes exactly as before',
     [PK.frame_sha(base, None), PK.frame_sha(base, H.stamp([], [], True, 1))], [PK.frame_sha(base)] * 2)
fa = H.stamp([{'msg': 'm1', 'sha12': 'aaa', 'as': 'note', 'line': 'l1'}], [], False, 1)
fb = H.stamp([{'msg': 'm1', 'sha12': 'aaa', 'as': 'note'}], [], True, 99)
fw = H.stamp([{'msg': 'm1', 'sha12': 'aaa', 'as': 'whole'}], [], False, 1)
S.eq('frame · time, the pin and the words left out (one frame)', PK.frame_sha(base, fa), PK.frame_sha(base, fb))
S.true('frame · a picture held in another form is another frame', PK.frame_sha(base, fa) != PK.frame_sha(base, fw))
S.true('frame · a message set aside is another frame', PK.frame_sha(base, H.stamp([], ['m2'], False, 1)) != PK.frame_sha(base))
S.true("frame · both siblings of a pick carry their own copy of what she held", 'petal_held' in PK.PLAIN)

# ── 🌙 the door when she's away ──
import aiohttp  # noqa: E402
from fastapi import HTTPException  # noqa: E402

from open_webui.utils import petal_ask as PA  # noqa: E402


def raised_from(inner, outer):
    try:
        try:
            raise inner
        except BaseException:
            raise outer
    except BaseException as e:
        return e


async def _refused():
    async with aiohttp.ClientSession() as s:
        try:
            await s.get('http://127.0.0.1:9/', timeout=aiohttp.ClientTimeout(total=3))
        except Exception as e:
            return e


real = asyncio.run(_refused())
S.true("away · a real refusal at a closed door (aiohttp's own)", isinstance(real, aiohttp.ClientConnectionError), repr(real))
S.eq("away · …raised as OWUI raises it (500, its connection error, from aiohttp's refusal)",
     PA.away_of(raised_from(real, HTTPException(500, 'Server Connection Error'))), True)
S.eq('away · a refused connection, plainly', PA.away_of(ConnectionRefusedError(111, 'refused')), True)
S.eq('away · no answer in time', PA.away_of(raised_from(asyncio.TimeoutError(), HTTPException(500, 'x'))), True)
S.eq('away · a door that hung up before any answer', PA.away_of(aiohttp.ServerDisconnectedError()), True)
S.eq('away · a fault inside her turn is not away', PA.away_of(raised_from(ValueError('a body that made no sense'), HTTPException(500, 'x'))), False)
S.eq('away · nothing at all', PA.away_of(None), False)
loop_chain = RuntimeError('a')
loop_chain.__context__ = loop_chain
S.eq('away · a chain that loops ends', PA.away_of(loop_chain), False)
S.eq("retry · her model's door named it", PA.retry_after_of({'Retry-After': '7'}), 7)
S.eq('retry · read in any case', PA.retry_after_of({'retry-after': '12.5'}), 12)
S.eq('retry · kept inside an hour', (PA.retry_after_of({'Retry-After': '99999'}), PA.retry_after_of({'Retry-After': '0'})), (3600, 1))
S.eq('retry · none, or a date: a minute', (PA.retry_after_of({}), PA.retry_after_of(None), PA.retry_after_of({'Retry-After': 'Wed, 21 Oct'})),
     (60, 60, 60))

# ── 🌸 hush's small store: names and numbers only ──
from open_webui.routers import tasks as TK  # noqa: E402

TK._petal_hush_note('written', mode='open', device='phone', chars=42, streamed=True,
                    words='never kept: a long string past forty characters of words, anything of hers', chat_id=None)
TK._petal_hush_note('written', mode='reply', device='computer', chars=17, streamed=False)
TK._petal_hush_note('answered', kind='open', origin='petal', device='phone', waited_s=3, wrote_s=9, lingers=0)
TK._petal_hush_note('answered', kind='open', origin='pool', device='computer', waited_s=1, wrote_s=2, lingers=1)
home = ROOT / 'app' / 'petal-hush'
files = sorted(home.glob('whispers-*.jsonl'))
S.eq('hush store · one file a month, 600 in a 700 folder', ([stat.S_IMODE(f.stat().st_mode) for f in files], stat.S_IMODE(home.stat().st_mode)),
     ([0o600], 0o700))
rows = [json.loads(x) for x in files[0].read_text().splitlines()] if files else []
S.eq('hush store · a line per deed', [r.get('ev') for r in rows], ['written', 'written', 'answered', 'answered'])
S.true('hush store · names and numbers only (a long string is never kept)', 'words' not in rows[0] and 'never kept' not in files[0].read_text(),
       rows[:1])
old = int(time.time()) - 45 * 86400
with files[0].open('a') as f:
    f.write(json.dumps({'at': old, 'ev': 'written'}) + '\n' + 'a broken line\n')
sh = TK._petal_hush_share(7)
S.eq("hush share · written, answered, answered live (a pool line isn't Petal's live answer)",
     (sh['written'], sh['answered'], sh['answered_live'], sh['share']), (2, 2, 1, 0.5))
S.eq('hush share · by origin, per day', [d['by_origin'] for d in sh['days'].values()], [{'petal': 1, 'pool': 1}])
S.eq('hush share · older than the window, left out (a broken line too)', TK._petal_hush_share(60)['written'], 3)
S.eq('hush share · names its store, never a path of hers', sh['store'], 'Petal-App-Data/petal-hush/whispers-YYYY-MM.jsonl')
S.done()

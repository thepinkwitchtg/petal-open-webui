"""🧪 py · A61 · a goto never moves her path, and the moons counted: the finder for chats an old goto may have moved
(utils/petal_paths.py), and the moon audit's counting (utils/petal_fusion_audit.py), on fabricated chats only"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from env import isolate  # noqa: E402

ROOT = isolate('units-paths')
from check import Suite  # noqa: E402

S = Suite('py · units-paths')

from open_webui.utils import petal_fusion as F  # noqa: E402
from open_webui.utils import petal_fusion_audit as A  # noqa: E402
from open_webui.utils import petal_paths as P  # noqa: E402

T0 = 1_900_000_000  # seconds; a ms stamp reads the same


def msg(role, parent, t, **k):
    return {'role': role, 'parentId': parent, 'timestamp': t, 'childrenIds': [], 'done': True, **k}


def chain(spec):
    """[(id, role, parent, t, extra)] → messages with childrenIds in the order given (later = newer sibling)"""
    out = {}
    for mid, role, parent, t, extra in spec:
        out[mid] = msg(role, parent, t, **extra)
        if parent:
            out[parent]['childrenIds'].append(mid)
    return out


# ── the finder ──
# her path: u1 → a1 (older, hers) · u2 → a2 · u3 → a3 (older, hers) · u4 → a4; the newest siblings a1b, a3b are leaves
regens = chain([
    ('u1', 'user', None, T0, {}),
    ('a1', 'assistant', 'u1', T0 + 10, {}),
    ('a1b', 'assistant', 'u1', T0 + 20, {}),
    ('u2', 'user', 'a1', T0 + 30, {}),
    ('a2', 'assistant', 'u2', T0 + 40, {}),
    ('a2b', 'assistant', 'u2', T0 + 45, {}),
    ('u3', 'user', 'a2', T0 + 50, {}),
    ('a3', 'assistant', 'u3', T0 + 60, {}),
    ('a3b', 'assistant', 'u3', T0 + 70, {}),
    ('u4', 'user', 'a3', T0 + 80, {}),
    ('a4', 'assistant', 'u4', T0 + 90, {}),
])
S.eq('paths · her path, root first', P.path_of(regens, 'a4'), ['u1', 'a1', 'u2', 'a2', 'u3', 'a3', 'u4', 'a4'])
S.eq('paths · a cycle never loops', P.path_of({'x': {'parentId': 'y'}, 'y': {'parentId': 'x'}}, 'x'), ['y', 'x'])
S.eq('paths · her latest words and the leaf below them', P.leaf_of_latest_words(regens), ('u4', 'a4'))
S.eq('paths · a chat with no words of hers', P.leaf_of_latest_words({'a': msg('assistant', None, T0)}), (None, None))

kept = P.look('c-kept', {'messages': regens, 'currentId': 'a4'}, ['a2'])
S.eq('paths · her own path: nothing looks moved', (kept['looks_moved'], kept['latest_words_elsewhere'],
                                                    kept['left_pick_sides'], kept['thumbed_down_on_path']),
     (False, False, 0, 0))
S.eq('paths · below the mark: one turn with siblings, her older pick kept there', (
    kept['turns_with_siblings_below'], kept['newest_taken_below'], kept['newest_below_mark']), (1, 0, False))

# what an old goto on a1b's side left: the path through the newest sibling at every turn
moved_hist = {'messages': regens, 'currentId': 'a1b'}
moved = P.look('c-moved', moved_hist, ['a1b'])
S.eq('paths · her latest words on another branch: looks moved, and where she wrote last', (
    moved['looks_moved'], moved['latest_words_elsewhere'], moved['suggest']), (True, True, P.pointer('a4')))
S.eq('paths · ids leave only as short pointers', (moved['pointer'], moved['at']), ('#c-moved', '#a1b'))

# a goto below a2 took the newest regen at u3 (a3b): she never wrote after it
newest = dict(regens)
gone_to = P.look('c-newest', {'messages': newest, 'currentId': 'a3b'}, ['a2'])
S.eq('paths · the newest regen below a mark, her latest words elsewhere', (
    gone_to['newest_below_mark'], gone_to['newest_taken_below'], gone_to['latest_words_elsewhere']), (True, 1, True))

# a pick side she left (her 💗 on the sibling) on the path
pick = chain([
    ('u1', 'user', None, T0, {}),
    ('p1', 'assistant', 'u1', T0 + 10, {'petal_pick': {'slot': 1}, 'annotation': {'petal_pick': True, 'rating': 1}}),
    ('p2', 'assistant', 'u1', T0 + 10, {'petal_pick': {'slot': 2}, 'annotation': {'petal_pick': True, 'rating': -1}}),
])
S.eq('paths · a pick side she left, on the path: looks moved', (
    P.look('c-pick', {'messages': pick, 'currentId': 'p2'}, [])['left_pick_sides'],
    P.look('c-pick', {'messages': pick, 'currentId': 'p2'}, [])['looks_moved'],
    P.look('c-pick', {'messages': pick, 'currentId': 'p1'}, [])['looks_moved']), (1, True, False))
thumbs = chain([
    ('u1', 'user', None, T0, {}),
    ('t1', 'assistant', 'u1', T0 + 10, {'annotation': {'rating': 1}}),
    ('t2', 'assistant', 'u1', T0 + 20, {'annotation': {'rating': -1}}),
])
S.eq('paths · a reply she thumbed down beside one she thumbed up', (
    P.look('c', {'messages': thumbs, 'currentId': 't2'}, [])['thumbed_down_on_path'],
    P.look('c', {'messages': thumbs, 'currentId': 't1'}, [])['thumbed_down_on_path']), (1, 0))
S.eq('paths · a mark on a message the chat lost counts nothing', P.look('c', {'messages': regens, 'currentId': 'a4'},
                                                                     ['gone'])['marks'], 0)
by = P.marks_by_chat([
    {'kind': 'climax', 'chat_id': 'c1', 'message_id': 'm1'},
    {'kind': 'orbit', 'chat_id': 'c1', 'message_id': 'm2'},
    {'kind': 'climax', 'chat_id': None, 'message_id': None},
    {'kind': 'status.start', 'chat_id': 'c2', 'message_id': 'm3'},
    {'kind': 'climax', 'chat_id': 'c3', 'message_id': 'm4', 'temp': True},
])
S.eq('paths · marks by chat: climaxes and orbits on a reply only', by, {'c1': ['m1', 'm2']})
S.eq('paths · totals', P.totals([kept, moved, gone_to, {'gone': True, 'marks': 1}]), {
    'chats_with_marks': 4, 'looks_moved': 2, 'left_pick_sides': 0, 'thumbed_down_on_path': 0,
    'latest_words_elsewhere': 2, 'newest_below_mark': 1, 'gone': 1})

S.eq('paths · a row read light: her thumbs and picks kept, words never',
     P.light('assistant', 'u1', T0, {'content': 'x', 'annotation': {'rating': -1, 'petal_pick': True, 'reason': 'y'},
                                     'petal_pick': {'slot': 1, 'pull': {'s': 1}}, 'timestamp': T0 * 1000}),
     {'role': 'assistant', 'parentId': 'u1', 'timestamp': T0 * 1000, 'childrenIds': [],
      'annotation': {'rating': -1, 'petal_pick': True}, 'petal_pick': {'slot': 1}})
S.eq('paths · a chat with no mark is read the same way (a search opened it)',
     P.look('c-search', {'messages': regens, 'currentId': 'a3b'}, [])['looks_moved'], True)

# ── 🌕 the moon audit ──
S.eq('audit · a row read light: stamps kept, words never', A.light('assistant', 'u1', T0, None, None, {'internal': True},
                                                                  {'content': 'x', 'petal_pick': {'slot': 1},
                                                                   'petal_fusion': {'asked_at': T0}, 'timestamp': T0 * 1000}),
     {'role': 'assistant', 'parentId': 'u1', 'timestamp': T0 * 1000, 'done': True, 'error': False, 'internal': True,
      'petal_fusion': {'asked_at': T0}, 'petal_pick': True})


def sitting(prefix, t, n, moon_at=None, score=None, answered_after=60, parent=None, **moon):
    """one stretch of n exchanges starting at t (a minute apart) · a moon on reply number moon_at"""
    spec, last = [], parent
    for i in range(1, n + 1):
        u, a = f'{prefix}u{i}', f'{prefix}a{i}'
        spec.append((u, 'user', last, t + i * 60, {}))
        extra = {}
        if moon_at == i:
            stamp = {'asked_at': t + i * 60 + 30, 'stretch_replies': i}
            if score:
                stamp.update(score=score, answered_at=t + i * 60 + 30 + answered_after, **moon)
            extra['petal_fusion'] = stamp
        spec.append((a, 'assistant', u, t + i * 60 + 20, extra))
        last = a
    return spec, last


# chat 1: a flowing stretch (moon on reply 3 of 6), an hour's quiet, a flowing stretch again (moon on 4 of 5)
s1, end1 = sitting('x', T0, 6, moon_at=3, score='flowing')
s2, end2 = sitting('y', T0 + 2 * 3600, 5, moon_at=4, score='flowing', parent=end1)
c1 = chain(s1 + s2)
# chat 2: an off moon (on 3 of 3), an hour's quiet, a stretch asked but never answered, then a young stretch
s3, end3 = sitting('o', T0 + 86400, 3, moon_at=3, score='off', answered_after=1200)
s4, end4 = sitting('p', T0 + 86400 + 2 * 3600, 4, moon_at=3, parent=end3)
s5, end5 = sitting('q', T0 + 86400 + 4 * 3600, 2, parent=end4)
c2 = chain(s3 + s4 + s5)
# chat 3: a pass on a branch she left (moon on a regen she didn't keep), and a pick inside her path
s6, end6 = sitting('r', T0 + 2 * 86400, 3)
c3 = chain(s6 + [('rz', 'assistant', 'ru3', T0 + 2 * 86400 + 3 * 60 + 25,
                  {'petal_fusion': {'asked_at': T0 + 2 * 86400 + 3 * 60 + 40, 'stretch_replies': 3, 'score': 'mixed',
                                    'answered_at': T0 + 2 * 86400 + 3 * 60 + 50, 'changes': 1}})])
c3['ra1']['petal_pick'] = True
internal = chain(sitting('i', T0, 4, moon_at=3, score='flowing')[0])
s7, end7 = sitting('n', T0 + 2 * 86400 + 3600, 4)  # chat 4: a stretch of 4 never asked
c4 = chain(s7)
chats = [{'internal': False, 'current': end2, 'messages': c1}, {'internal': False, 'current': end5, 'messages': c2},
         {'internal': False, 'current': end6, 'messages': c3}, {'internal': True, 'current': 'ia4', 'messages': internal},
         {'internal': False, 'current': end7, 'messages': c4}]
S.eq('audit · stretches cut as the moon cuts them (an hour of quiet)', [len(s['replies']) for s in
                                                                        A.stretches(F.path_to(c1, end2))], [6, 5])
long = chain(sitting('l', T0, 30)[0])
S.eq('audit · …and at 24 replies', [len(s['replies']) for s in A.stretches(F.path_to(long, 'la30'))], [24, 6])

rows = [{'chat_id': 'c', 'message_id': 'xa3', 'score': 'flowing', 'answered_at': T0 + 300},
        {'chat_id': 'c', 'message_id': 'gone', 'score': 'off', 'answered_at': T0 + 400}]
rep = A.audit(chats, rows, now=T0 + 3 * 86400, rules={'start': 4, 'floor': 40})
S.eq('audit · her numbers now', rep['your numbers now'], {'on': True, '1 in N at first': 4, 'calming to 1 in N': 40,
                                                         '1 in N today': 4})
S.eq('audit · since the day of her first moon', (rep['since'], rep['days']),
     (A._day(T0 + 3 * 60 + 30), round((T0 + 3 * 86400 - A.day_start(T0 + 3 * 60 + 30)) / 86400, 1)))
shown = rep['moons shown']
S.eq('audit · moons shown: 5 (the internal chat never counts), 1 on a branch she left',
     (shown['total'], shown['on the path you kept'], shown['on a branch you left'], shown['days with at least one']),
     (5, 4, 1, 3))
ans = rep['your answers']
S.eq('audit · her answers', (ans['answered'], ans['never answered'], ans['flowing'], ans['ignore (a pass)'], ans['off'],
                            ans['changed later'], ans['answered within 10 minutes']), (4, 1, 2, 1, 1, 1, 3))
S.eq('audit · minutes to answer (median of 1, 1, 0.17, 20)', ans['minutes to answer (median)'], 1.0)
reps = rep['replies along the paths you kept']
# chat 1: 11 replies · stretch 1: 2 young, a3 could (asked there), 3 already asked · stretch 2: 2 young, a3 a4 could, 1 asked
# chat 2: 3 + 4 + 2 replies · o: 2 young, 1 could · p: 2 young, 1 could, 1 asked · q: 2 young
# chat 3: 3 replies, the first a pick · 1 young, 1 could (the moon sat on the regen beside it)
# chat 4: 4 replies · 2 young, 2 could
S.eq('audit · replies counted along her paths', (reps['finished replies'], reps['in a pick (never asked)'],
                                                 reps['in a stretch still young (under 3 replies)'],
                                                 reps['in a stretch already asked'], reps['could have been asked']),
     (27, 1, 13, 5, 8))
sts = rep['stretches along the paths you kept']
S.eq('audit · stretches: 7, ripe 6, asked 5 (a regen beside one counts, as the moon counts it), the never-asked one '
     'is 4 long', (sts['stretches'], sts['with 3 replies or more (could be asked)'], sts['asked'], sts['never asked'],
                   sts['never-asked ones (replies, median)'], sts['longest (replies)']), (7, 6, 5, 1, 4.0, 6))
S.eq('audit · per 100 replies that could have been asked', rep['moons shown']['per 100 replies that could have been asked'],
     62.5)
fl = rep['after a flowing moon']
S.eq('audit · after a flowing moon: the stretch went on 3 and 1 replies', fl['replies after it in its stretch (median)'], 2.0)
S.eq('audit · …the next moon in the same chat was flowing again once, then none yet', (
    fl['the next moon in the same chat'], fl['the next moon in the same chat was flowing again']),
     ({'flowing': 1, 'ignore': 0, 'off': 0, 'none yet': 1}, 1.0))
S.eq('audit · …anywhere, in time order: flowing → flowing → off', fl['the next moon anywhere'],
     {'flowing': 1, 'ignore': 0, 'off': 1})
S.eq('audit · after an off moon: nothing answered after it in that chat', rep['after an off moon']['the next moon in the same chat'],
     {'flowing': 0, 'ignore': 0, 'off': 0, 'none yet': 1})
S.eq('audit · replies so far when asked', rep['replies so far when the moon asked (median)'],
     {'flowing': 3.5, 'ignore': 3.0, 'off': 3.0})
S.eq('audit · moon rows: one on a reply still here, one since deleted', rep['moon rows'],
     {'rows': 2, 'on a reply still here': 1, 'on a reply since deleted': 1})
S.eq('audit · by week', sum(w['shown'] for w in rep['by week (week of, Monday)']), 5)
S.true('audit · numbers and dates only: no id or word leaves', all(
    x not in str(rep) for x in ('xa3', 'oa3', 'rz', 'c-', 'gone')), str(rep)[:300])
S.eq('audit · a window of days counts only those days', A.audit(chats, [], now=T0 + 3 * 86400, days=1)['moons shown']['total'], 1)
S.eq('audit · no moons yet: zeros, never an error', A.audit([], [], now=T0)['moons shown']['total'], 0)

sys.exit(S.done())

"""🧪 api · A61b · the sleep check through the rig: a stand-in watcher's guess, real turns of hers, the check under the
next reply (once per guess), her tap sent from the rig (never with an Origin), the measured wrong when she writes
within the window, her tap outranking it, away then sent, her setting off, never in a pick or a temporary chat, the
stamp kept over a page's save, admin only"""

import sys
import time
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from api import Api  # noqa: E402
from check import Suite  # noqa: E402
from turns import chat_for, turn_full  # noqa: E402

S = Suite('api · sleep check')
A = Api()
VIA = 'petal-open-webui/sleep-check'


def guess(gid, said='asleep', p=0.82, ago_min=120.0, window=15):
    t = int(time.time() - ago_min * 60)
    return {'id': gid, 'question': 'asleep', 'at': t, 'asked_at': t + 3, 'said': said, 'p': p, 'window_min': window}


def labels(since: int) -> list:
    return [x for x in A.stand_log('sleep', since) if x.get('path') == '/sleep/label']


def wait_labels(since: int, n: int, s: float = 6.0) -> list:
    end = time.time() + s
    while time.time() < end:
        got = labels(since)
        if len(got) >= n:
            return got
        time.sleep(0.1)
    return labels(since)


def ask(cid, mid, token=None):
    body = {'chat_id': cid, 'message_id': mid}
    return A.post('/api/v1/petal/sleep/ask', body, token=token) if token else A.post('/api/v1/petal/sleep/ask', body)


def tap(cid, mid, verdict):
    return A.post('/api/v1/petal/sleep/label', {'chat_id': cid, 'message_id': mid, 'verdict': verdict})


def stamp_of(cid, mid):
    msgs = ((A.get(f'/api/v1/chats/{cid}').json or {}).get('chat') or {}).get('history', {}).get('messages', {})
    return (msgs.get(mid) or {}).get('petal_sleep')


def fabricated(tag, extra=None):
    """a saved chat with one finished reply (no turn ran): u → a"""
    u, a = str(uuid.uuid4()), str(uuid.uuid4())
    now = int(time.time()) - 60
    hist = {u: {'id': u, 'parentId': None, 'childrenIds': [a], 'role': 'user', 'content': f'{tag} rose', 'timestamp': now,
                'models': ['stub']},
            a: {'id': a, 'parentId': u, 'childrenIds': [], 'role': 'assistant', 'content': f'{tag} petal', 'timestamp': now + 5,
                'model': 'stub', 'done': True, **(extra or {})}}
    r = A.post('/api/v1/chats/new', {'chat': {'title': f'sleep · {tag}', 'models': ['stub'],
                                              'history': {'messages': hist, 'currentId': a}, 'messages': [hist[u], hist[a]]}})
    assert r.status == 200, r
    return r.json['id'], u, a


# a clean slate in the replica's throwaway home (a rerun on the same replica starts as the first run did)
import shutil  # noqa: E402

shutil.rmtree(Path(A.state['app']) / 'petal-open-webui' / 'sleep-check', ignore_errors=True)
A.ui(petalSleepCheck={'on': True, 'window_min': None})
cid = chat_for(A, 'stub', 'sleep · the check')

# ── nothing to ask ──
A.stand_knobs('sleep')
t1 = turn_full(A, 'stub', cid, None, '[[single]] hello rose')
S.eq('sleep · no guess yet: no check', (ask(cid, t1['reply']).json or {}).get('show'), False)
A.stand_knobs('sleep', guess=guess('g-awake', said='awake', p=0.9))
S.eq('sleep · the guess says awake: no check', (ask(cid, t1['reply']).json or {}).get('show'), False)
A.stand_knobs('sleep', guess=guess('g-unsure', p=0.41))
S.eq('sleep · asleep but unsure (p < 0.5): no check', (ask(cid, t1['reply']).json or {}).get('show'), False)

# ── a night: asleep two hours ago, she comes back ──
A.stand_knobs('sleep', guess=guess('g-night', ago_min=120))
mark = A.stand_mark('sleep')
t2 = turn_full(A, 'stub', cid, t1['reply'], '[[single]] good morning petal')
time.sleep(0.8)
S.eq('sleep · her turn two hours after the guess: nothing measured', labels(mark), [])
got = ask(cid, t2['reply']).json or {}
st = got.get('stamp') or {}
S.eq('sleep · the next reply carries its check', (got.get('show'), st.get('guess_id'), st.get('said'), st.get('p'),
                                                 'hers' in st, 'auto' in st), (True, 'g-night', 'asleep', 0.82, False, False))
S.eq('sleep · …kept on the reply itself', (stamp_of(cid, t2['reply']) or {}).get('guess_id'), 'g-night')
t3 = turn_full(A, 'stub', cid, t2['reply'], '[[single]] and again')
S.eq('sleep · one guess, one check: the next reply carries none', (ask(cid, t3['reply']).json or {}).get('show'), False)

mark = A.stand_mark('sleep')
r = tap(cid, t2['reply'], 'right')
S.eq('sleep · her tap: right, sent', (r.status, (r.json or {}).get('sent'), ((r.json or {}).get('stamp') or {}).get(
    'hers', {}).get('verdict')), (200, True, 'right'))
sent = labels(mark)
S.eq('sleep · …as the watcher reads it, from the rig (no Origin)', (len(sent), sent[0]['body'].get('guess_id'),
                                                                     sent[0]['body'].get('verdict'), sent[0]['body'].get('auto'),
                                                                     sent[0]['body'].get('via'), sent[0]['origin']),
     (1, 'g-night', 'right', False, VIA, None))
r = tap(cid, t2['reply'], 'wrong')
S.eq('sleep · she changes it: wrong goes too', ([x['body']['verdict'] for x in labels(mark)],
                                               (stamp_of(cid, t2['reply']) or {}).get('hers', {}).get('verdict')),
     (['right', 'wrong'], 'wrong'))

# ── she was awake: she writes four minutes after the guess ──
A.stand_knobs('sleep', guess=guess('g-awake-really', ago_min=4))
mark = A.stand_mark('sleep')
t4 = turn_full(A, 'stub', cid, t3['reply'], '[[single]] still here')
auto = wait_labels(mark, 1)
S.eq('sleep · her turn inside the window: wrong, measured, by the rig', (len(auto), auto[0]['body'].get('verdict') if auto else None,
                                                                         auto[0]['body'].get('auto') if auto else None,
                                                                         auto[0]['origin'] if auto else 'x'),
     (1, 'wrong', True, None))
S.true('sleep · …with how long after the guess', 3.5 <= float((auto[0]['body'] if auto else {}).get('after_min') or 0) <= 6,
       auto[0]['body'] if auto else None)
got = ask(cid, t4['reply']).json or {}
S.eq('sleep · the next reply shows the guess with the measured wrong', (got.get('show'), (got.get('stamp') or {}).get('auto', {}).get('verdict'),
                                                                        'hers' in (got.get('stamp') or {})), (True, 'wrong', False))
mark = A.stand_mark('sleep')
r = tap(cid, t4['reply'], 'right')
S.eq('sleep · her tap outranks it: right goes as hers', ([(x['body']['verdict'], x['body']['auto']) for x in labels(mark)],
                                                        (r.json or {}).get('stamp', {}).get('hers', {}).get('verdict')),
     ([('right', False)], 'right'))

# ── her tap first, then a turn inside the window: nothing measured ──
A.stand_knobs('sleep', guess=guess('g-tapped-first', ago_min=1))
fc, fu, fa = fabricated('tapped first')
S.eq('sleep · a finished reply shows the newest guess', ((ask(fc, fa).json or {}).get('stamp') or {}).get('guess_id'), 'g-tapped-first')
mark = A.stand_mark('sleep')
tap(fc, fa, 'wrong')
turn_full(A, 'stub', fc, fa, '[[single]] i am awake')
time.sleep(0.8)
S.eq('sleep · …her tap stands: the turn inside the window sends nothing more',
     [(x['body']['verdict'], x['body']['auto']) for x in labels(mark)], [('wrong', False)])

# ── the watcher away: her tap waits, then goes ──
A.stand_knobs('sleep', guess=guess('g-away', ago_min=200), label='away')
ac, au, aa = fabricated('away')
ask(ac, aa)
r = tap(ac, aa, 'right')
S.eq('sleep · the watcher away: kept, said so', ((r.json or {}).get('sent'), bool((r.json or {}).get('why'))), (False, True))
A.stand_knobs('sleep', guess=guess('g-away', ago_min=200))
mark = A.stand_mark('sleep')
turn_full(A, 'stub', ac, aa, '[[single]] are you there')
went = wait_labels(mark, 1)
S.eq('sleep · …and goes at the next sign of her', [(x['body'].get('guess_id'), x['body'].get('verdict'), x['body'].get('auto'))
                                                  for x in went], [('g-away', 'right', False)])
S.eq('sleep · …her reply learns it went', (stamp_of(ac, aa) or {}).get('hers', {}).get('sent'), True)

# ── rails ──
A.stand_knobs('sleep', guess=guess('g-rails', ago_min=200))
pc, pu, pa = fabricated('a pick', {'petal_pick': {'pair': 'p', 'slot': 0}})
S.eq('sleep · never under a pick', ((ask(pc, pa).json or {}).get('show'), (ask(pc, pa).json or {}).get('why')),
     (False, 'never in a pick'))
S.eq('sleep · never in a temporary chat', (ask('local:' + str(uuid.uuid4()), str(uuid.uuid4())).json or {}).get('show'), False)
S.eq('sleep · admin only', ask(cid, t4['reply'], token=A.second_user()).status in (401, 403), True)
A.ui(petalSleepCheck={'on': False, 'window_min': None})
oc, ou, oa = fabricated('off')
S.eq('sleep · her setting off: no check', (ask(oc, oa).json or {}).get('why'), 'off')
A.stand_knobs('sleep', guess=guess('g-off', ago_min=2))
mark = A.stand_mark('sleep')
turn_full(A, 'stub', oc, oa, '[[single]] off now')
time.sleep(0.8)
S.eq('sleep · …and nothing measured either', labels(mark), [])
A.ui(petalSleepCheck={'on': True, 'window_min': None})

# ── the stamp is the rig's ──
before = stamp_of(cid, t2['reply'])
msgs = ((A.get(f'/api/v1/chats/{cid}').json or {}).get('chat') or {}).get('history', {}).get('messages', {})
stale = {k: {kk: vv for kk, vv in v.items() if kk != 'petal_sleep'} for k, v in msgs.items()}
A.post(f'/api/v1/chats/{cid}', {'chat': {'history': {'messages': stale, 'currentId': t4['reply']}}})
S.eq('sleep · a page\'s save without it never drops it', stamp_of(cid, t2['reply']), before)
st = A.get('/api/v1/petal/sleep/status').json or {}
S.true('sleep · status: numbers only', st.get('on') is True and (st.get('counts') or {}).get('asked', 0) >= 3 and
       'rose' not in str(st) and 'petal' not in str(st.get('counts')), st)

A.stand_knobs('sleep')
sys.exit(S.done())

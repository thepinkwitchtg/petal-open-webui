"""🧪 py · item 3 (dec 16) · the path review reads the ledger's answers back: the ledger's own record (its reviews, and
its one replay of the picks it had refused) read only, each kept pick taking the ledger's latest word (held by her
hand, held already, confirmed, taken back, refused again at the replay), the word before kept in `was`, the body never
touched, her file written only when something changed, a pick the ledger already holds never sent again, the ledger's
own `why` read on a refusal · fabricated records, a stand-in door in a thread, a throwaway home"""

import asyncio
import hashlib
import json
import os
import socket
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from env import isolate  # noqa: E402

ROOT = isolate('units-path-readback')
from check import Suite  # noqa: E402

S = Suite('py · units-path-readback')
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'replica'))
import stand_ledger  # noqa: E402

from open_webui.utils import petal_path_review as R  # noqa: E402

OUT = ROOT / 'app' / 'petal-ledger'
REVIEWS = OUT / 'soft-hints' / 'reviews.jsonl'
REPLAYED = OUT / 'soft-hints' / 'replayed.json'


def body(chat='c1', chosen='a1', rejected='a1b', parent='u1', sha='0123456789ab', **over):
    return {'pair_sha12': sha, 'verdict': 'pick', 'ids': {'chat_id': chat, 'chosen_message_id': chosen,
                                                          'rejected_message_id': rejected, 'parent_message_id': parent},
            'reviewer': 'lily', 'from': 'path-review', 'at': '2026-12-14T03:00:00Z', **over}


def row(b, sha=None, verdict='pick', **over):
    """a line of the ledger's own record, as it writes one (ids sorted, received_at its own clock)"""
    return {'pair_sha12': sha or b['pair_sha12'], 'verdict': verdict, 'ids': {k: b['ids'][k] for k in sorted(b['ids'])},
            'reviewer': 'lily', 'from': b['from'], 'at': b['at'], 'received_at': '2026-12-15T21:00:00+00:00', **over}


def write_record(rows, replayed=None):
    REVIEWS.parent.mkdir(parents=True, exist_ok=True)
    REVIEWS.write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows))
    if replayed is None:
        REPLAYED.unlink(missing_ok=True)
    else:
        REPLAYED.write_text(json.dumps({'v': 1, 'at': '2026-12-15T21:00:00+00:00', 'done': replayed}))


def ledger_key_of(b):
    """the ledger's own replay key, copied from its code (L-SIBLINGS · replay_refused)"""
    return hashlib.sha256(json.dumps(b, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()[:16]


# ── the ledger's names ──
uni = body(chat='c-ünï', sha='fedcba987654')
S.eq('key · the ledger\'s replay key, its own formula (unicode kept)', R.replay_key(uni), ledger_key_of(uni))
S.true('key · …a different body is a different key', R.replay_key(body()) != R.replay_key(body(parent='u2')))

# ── its record, read only, kept to ids, names, verdicts and times ──
S.eq('record · nothing here: not readable, nothing in it', R.ledger_record(), {'readable': False, 'reviews': [],
                                                                                 'replayed': None})
b1 = body()
write_record([row(b1, sha='aaaaaaaaaaaa', hand=True, asked_sha12=b1['pair_sha12']),
              {'pair_sha12': 'not-hex', 'verdict': 'pick'}, {'pair_sha12': 'bbbbbbbbbbbb', 'verdict': 'maybe'}])
with open(REVIEWS, 'a') as f:
    f.write('not json\n')
rec = R.ledger_record()
S.eq('record · its lines read, the odd ones stepped over', (rec['readable'], len(rec['reviews']), rec['replayed']),
     (True, 1, None))
S.eq('record · …kept to what the read-back needs (no words, no reviewer, no asked name)', sorted(rec['reviews'][0]),
     ['already', 'at', 'from', 'hand', 'id3', 'pair_sha12', 'verdict'])
before = REVIEWS.read_bytes()

# ── the ledger's word on one pick ──
t = R.truth_of(b1, rec)
S.eq('truth · a pair by her hand, under the ledger\'s own name', (t['verdict'], t['how'], t['pair_sha12']),
     ('pick', 'hand', 'aaaaaaaaaaaa'))
b2 = body(chat='c2')
write_record([row(b2, sha='cccccccccccc', already='thumbs', asked_sha12=b2['pair_sha12'])])
t = R.truth_of(b2, R.ledger_record())
S.eq('truth · a pair it held already: its source said', (t['verdict'], t['how'], t.get('already'), t['pair_sha12']),
     ('pick', 'already', 'thumbs', 'cccccccccccc'))
b3 = body(chat='c3')
write_record([row(b3, sha='dddddddddddd', hand=True),
              {'pair_sha12': 'dddddddddddd', 'verdict': 'no', 'ids': {'chat_id': 'c3'}, 'reviewer': 'lily',
               'from': 'elsewhere', 'received_at': '2026-12-16T01:00:00+00:00'}])
t = R.truth_of(b3, R.ledger_record())
S.eq('truth · a later no on the ledger\'s name takes it back (wherever she said it)', (t['verdict'], t['how'], t.get('from')),
     ('no', 'hand', 'elsewhere'))
write_record([row(b3, sha='dddddddddddd', hand=True),
              {'pair_sha12': 'dddddddddddd', 'verdict': 'no', 'ids': {'chat_id': 'c3'}, 'from': 'elsewhere'},
              {'pair_sha12': 'dddddddddddd', 'verdict': 'pick', 'ids': {'chat_id': 'c3'}, 'from': 'elsewhere'}])
S.eq('truth · …and a pick after it holds it again (her latest word)', R.truth_of(b3, R.ledger_record())['verdict'], 'pick')
write_record([row(body(chat='other'), sha='eeeeeeeeeeee', hand=True)])
S.eq('truth · another pick\'s line says nothing of this one', R.truth_of(b1, R.ledger_record()), None)
write_record([], {ledger_key_of(b1): {'ok': True, 'pair_sha12': 'ffffffffffff', 'at': '2026-12-15T21:00:00+00:00'}})
t = R.truth_of(b1, R.ledger_record())
S.eq('truth · taken at its one replay, its reviews not readable: held all the same', (t['verdict'], t['how'], t['pair_sha12']),
     ('pick', 'replayed', 'ffffffffffff'))
write_record([], {ledger_key_of(b1): {'ok': False, 'why': 'the two replies don\'t share the parent', 'at': 'x'}})
t = R.truth_of(b1, R.ledger_record())
S.eq('truth · refused again at its replay: said, with its why', (t.get('replay'), t.get('why')),
     ('refused', 'the two replies don\'t share the parent'))
S.eq('truth · no ids, no replay: nothing to say', R.truth_of({'pair_sha12': 'x'}, R.ledger_record()), None)

# ── her pick takes the ledger's word ──
p = {'body': b1, 'state': 'refused', 'why': 'no continued pair has this pair_sha12', 'tries': 1}
raw = json.dumps(b1, sort_keys=True)
write_record([row(b1, sha='aaaaaaaaaaaa', hand=True)])
rec = R.ledger_record()
S.eq('settle · refused → held, the word before kept, the body untouched', (
    R.settle(p, R.truth_of(b1, rec)), p['state'], p.get('why'), p['was'], p['ledger']['how'], p['ledger']['pair_sha12'],
    json.dumps(p['body'], sort_keys=True) == raw),
     (True, 'held', None, {'state': 'refused', 'why': 'no continued pair has this pair_sha12'}, 'hand', 'aaaaaaaaaaaa', True))
S.eq('settle · twice: nothing more to change', R.settle(p, R.truth_of(b1, rec)), False)
write_record([row(b1, sha='aaaaaaaaaaaa', hand=True),
              {'pair_sha12': 'aaaaaaaaaaaa', 'verdict': 'no', 'ids': {'chat_id': 'c1'}, 'from': 'elsewhere'}])
S.eq('settle · held → withdrawn by a later no, its first word still in was', (
    R.settle(p, R.truth_of(b1, R.ledger_record())), p['state'], p['was']['state']), (True, 'withdrawn', 'refused'))
q = {'body': b2, 'state': 'waiting', 'why': 'the ledger is slow', 'tries': 3}
write_record([row(b2, sha='cccccccccccc', already='pick')])
S.eq('settle · waiting → held (the ledger had it all along)', (R.settle(q, R.truth_of(b2, R.ledger_record())), q['state'],
                                                                 q['was'], q['ledger'].get('already')),
     (True, 'held', {'state': 'waiting', 'why': 'the ledger is slow'}, 'pick'))
r = {'body': b1, 'state': 'refused', 'why': 'no continued pair has this pair_sha12', 'tries': 1}
write_record([], {ledger_key_of(b1): {'ok': False, 'why': 'a reply isn\'t in the chat', 'at': 'x'}})
S.eq('settle · refused again at the replay: still refused, the replay\'s word beside it', (
    R.settle(r, R.truth_of(b1, R.ledger_record())), r['state'], r['why'], r['ledger']),
     (True, 'refused', 'no continued pair has this pair_sha12', {'replay': 'refused', 'why': 'a reply isn\'t in the chat',
                                                                 'at': 'x'}))
s = {'body': b1, 'state': 'sent', 'tries': 1}
S.eq('settle · nothing in its record: her pick as it was', (R.settle(s, None), s), (False, {'body': b1, 'state': 'sent',
                                                                                            'tries': 1}))

# ── her review file: read back, written only when something changed ──
doc = {'v': 1, 'kept': {
    'c1': {'now': 'a1', 'newest': 'a1b', 'at': 10, 'pair': {'body': b1, 'state': 'refused', 'why': 'x', 'tries': 1}},
    'c2': {'now': 'a1', 'newest': 'a1b', 'at': 20, 'pair': {'body': b2, 'state': 'sent', 'tries': 1,
                                                             'answer': {'pair_sha12': 'cccccccccccc'}}},
    'c4': {'now': 'x', 'newest': 'y', 'at': 30}}}
R._ready()
R.review_path().write_text(json.dumps(doc))
os.chmod(R.review_path(), 0o600)
write_record([row(b1, sha='aaaaaaaaaaaa', hand=True)])
ledger_before = REVIEWS.read_bytes()
S.eq('file · read back: one pick changed', R._read_back_now(R.ledger_record()), 1)
kept = json.loads(R.review_path().read_text())['kept']
S.eq('file · …it says held now, the other as it was, a keep with no pair untouched', (
    kept['c1']['pair']['state'], kept['c2']['pair']['state'], 'pair' in kept['c4'],
    oct(R.review_path().stat().st_mode & 0o777)), ('held', 'sent', False, '0o600'))
st = R.review_path().stat()
time.sleep(0.02)
S.eq('file · nothing new: not written again', (R._read_back_now(R.ledger_record()), R.review_path().stat().st_mtime_ns),
     (0, st.st_mtime_ns))
S.eq('file · the ledger\'s record is only read, never written', REVIEWS.read_bytes(), ledger_before)
picks = R.picks_of(json.loads(R.review_path().read_text()))
S.eq('picks · newest first, each named by the ledger\'s own word', [(x['chat_id'], x['state'], x['pair_sha12'], x.get('was'))
                                                                   for x in picks],
     [('c2', 'sent', 'cccccccccccc', None), ('c1', 'held', 'aaaaaaaaaaaa', 'refused')])
S.eq('picks · kept in the same second: the later keep first (her file\'s order, never the ids\')',
     [x['chat_id'] for x in R.picks_of({'kept': {cid: {'at': 7, 'pair': {'body': body(chat=cid), 'state': 'sent'}}
                                                 for cid in ('zz', 'aa', 'mm')}})], ['mm', 'aa', 'zz'])

# ── the door: its own why, its answer kept, a pick it holds never sent again ──
sock = socket.socket()
sock.bind(('127.0.0.1', 0))
port = sock.getsockname()[1]
sock.close()
knobs, log = ROOT / 'stand-knobs.json', ROOT / 'stand-log.jsonl'
stand_ledger.serve(port, str(knobs), str(log), 'units-key', str(OUT))
os.environ['PETAL_LEDGER_URL'] = f'http://127.0.0.1:{port}'
os.environ['PETAL_LEDGER_ADMIN_KEY'] = 'units-key'


def posts() -> list:
    try:
        return [json.loads(x) for x in log.read_text().splitlines() if x.strip()]
    except OSError:
        return []


knobs.write_text(json.dumps({'refuse': 'the parent isn\'t a message of hers'}))
got = asyncio.run(R.tell_ledger(body(chat='c9')))
S.eq('door · a refusal says the ledger\'s own why', (got['state'], got['why']), ('refused', 'the parent isn\'t a message of hers'))
knobs.write_text(json.dumps({}))
got = asyncio.run(R.tell_ledger(body(chat='c9')))
S.eq('door · a yes keeps its answer: its name, by her hand', (got['state'], got.get('answer')),
     ('sent', {'pair_sha12': '0123456789ab', 'hand': True}))
knobs.write_text(json.dumps({'held': {'c8|a1|a1b': {'source': 'thumbs', 'pair_sha12': '999999999999'}}}))
got = asyncio.run(R.tell_ledger(body(chat='c8')))
S.eq('door · …or held already, under its own name', got.get('answer'), {'pair_sha12': '999999999999', 'already': 'thumbs'})
knobs.write_text(json.dumps({}))

bw, bn = body(chat='cw'), body(chat='cn')
write_record([row(bw, sha='abababababab', hand=True)])
R.review_path().write_text(json.dumps({'v': 1, 'kept': {
    'cw': {'now': 'a1', 'newest': 'a1b', 'at': 40, 'pair': {'body': bw, 'state': 'waiting', 'why': 'the ledger is slow', 'tries': 2}},
    'cn': {'now': 'a1', 'newest': 'a1b', 'at': 50, 'pair': {'body': bn, 'state': 'waiting', 'why': 'away', 'tries': 2}}}}))
n0 = len(posts())
tried = asyncio.run(R.flush_pairs())
sent = [x['body']['ids']['chat_id'] for x in posts()[n0:]]
kept = json.loads(R.review_path().read_text())['kept']
S.eq('flush · a waiting pick the ledger holds is never sent again, the other goes once', (tried, sent), (1, ['cn']))
S.eq('flush · …the held one says so, the other was heard', (kept['cw']['pair']['state'], kept['cw']['pair']['tries'],
                                                            kept['cn']['pair']['state']), ('held', 2, 'sent'))
n1 = len(posts())
asyncio.run(R.flush_pairs())
S.eq('flush · again: nothing waits, nothing sent', len(posts()) - n1, 0)
S.eq('flush · the stand-in kept its own record of the one it heard (as the ledger does)',
     [r['ids']['chat_id'] for r in (json.loads(x) for x in REVIEWS.read_text().splitlines())], ['cw', 'cn'])
sys.exit(S.done())

"""🧪 py · A61c · her review of moved paths: who is a candidate, the newest leaf, where a path sits, siblings, the
card and its previews, the pair's name (the ledger's formula, its own row first), the admin key only while it's hers
alone, her put-backs standing or undone · fabricated chats, a throwaway home"""

import hashlib
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from env import isolate  # noqa: E402

ROOT = isolate('units-review')
from check import Suite  # noqa: E402

S = Suite('py · units-review')

from open_webui.utils import petal_path_review as R  # noqa: E402

T0 = 1_900_000_000


def chain(spec):
    out = {}
    for mid, role, parent, t, extra in spec:
        out[mid] = {'role': role, 'parentId': parent, 'timestamp': t, 'childrenIds': [], 'content': f'{mid} words', **extra}
        if parent:
            out[parent]['childrenIds'].append(mid)
    return out


regens = chain([('u1', 'user', None, T0, {}), ('a1', 'assistant', 'u1', T0 + 10, {}), ('a1b', 'assistant', 'u1', T0 + 20, {}),
                ('u2', 'user', 'a1', T0 + 30, {}), ('a2', 'assistant', 'u2', T0 + 40, {}),
                ('u3', 'user', 'a2', T0 + 50, {}), ('a3', 'assistant', 'u3', T0 + 60, {}),
                ('a3b', 'assistant', 'u3', T0 + 70, {}), ('u4', 'user', 'a3', T0 + 80, {}),
                ('a4', 'assistant', 'u4', T0 + 90, {})])

S.eq('review · candidates: moved, nothing taken below a mark, no mark holding it', [R.candidate(r) for r in (
    {'looks_moved': True, 'newest_taken_below': 0, 'newest_below_mark': False},
    {'looks_moved': True, 'newest_taken_below': 2, 'newest_below_mark': True},
    {'looks_moved': True, 'newest_taken_below': 0, 'newest_below_mark': True},
    {'looks_moved': False, 'newest_taken_below': 0},
    {'looks_moved': True, 'gone': True}, None)], [True, False, False, False, False, False])
S.eq('review · the newest leaf', R.newest_leaf(regens), 'a4')
S.eq('review · an empty chat has none', R.newest_leaf({}), None)
S.eq('review · where a path sits: its leaf (a current that isn\'t one walks its newest child)',
     (R.leaf_of(regens, 'a3b'), R.leaf_of(regens, 'u3'), R.leaf_of(regens, 'gone')), ('a3b', 'a3b', None))
S.eq('review · siblings: two replies to one message of hers', (
    R.siblings(regens, 'a3', 'a3b'), R.siblings(regens, 'a3b', 'a4'), R.siblings(regens, 'a1', 'a1'),
    R.siblings(regens, 'u2', 'u3')), (True, False, False, False))

row = {'looks_moved': True, 'newest_taken_below': 0, 'latest_words_elsewhere': True}
c = R.card('c1', 'a rose chat', {'messages': regens, 'currentId': 'a3b'}, row)
S.eq('review · the card: now beside the newest leaf', (c['now']['id'], c['newest']['id'], c['siblings'], c['parent_id'],
                                                       c['why'], c['now']['at'], c['title']),
     ('a3b', 'a4', False, 'u3', ['latest_words_elsewhere'], T0 + 70, 'a rose chat'))
S.eq('review · nothing to put back: no card', R.card('c1', '', {'messages': regens, 'currentId': 'a4'}, row), None)
S.eq('review · a preview: one line, tool calls out, short', (
    R.preview({'content': 'a\n\n<details type="tool_calls">x</details>  b'}),
    len(R.preview({'content': 'w ' * 400})), R.preview({'content': 'w ' * 400})[-1]), ('a b', R.PREVIEW, '…'))

# ── the pair's name ──
want = hashlib.sha256(json.dumps({'chosen': [{'role': 'assistant', 'content': 'a3 words'}],
                                  'rejected': [{'role': 'assistant', 'content': 'a3b words'}]},
                                 sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode()).hexdigest()[:12]
p = R.pair_of('c1', regens, 'a3', 'a3b')
S.eq('pair · the ledger\'s formula over its own sides', (p['pair_sha12'], R.pair_sha12(
    [{'role': 'assistant', 'content': 'a3 words'}], [{'role': 'assistant', 'content': 'a3b words'}])), (want, want))
S.eq('pair · what the ledger hears', {k: p[k] for k in ('verdict', 'ids', 'reviewer', 'from')}, {
    'verdict': 'pick', 'ids': {'chat_id': 'c1', 'chosen_message_id': 'a3', 'rejected_message_id': 'a3b',
                               'parent_message_id': 'u3'}, 'reviewer': 'lily', 'from': 'path-review'})
S.true('pair · …and when, in UTC', p['at'].endswith('Z') and len(p['at']) == 20, p['at'])
pairs = ROOT / 'app' / 'petal-ledger' / 'pairs.jsonl'
pairs.parent.mkdir(parents=True, exist_ok=True)
pairs.write_text('\n'.join(json.dumps(x) for x in (
    {'chosen': [], 'rejected': [], 'meta': {'chat_id': 'c1', 'chosen_id': 'a3', 'rejected_id': 'other'}},
    {'chosen': [{'role': 'assistant', 'content': 'q'}], 'rejected': [{'role': 'assistant', 'content': 'r'}],
     'meta': {'chat_id': 'c1', 'chosen_id': 'a3', 'rejected_id': 'a3b', 'pair_sha12': 'feedface0123'}})) + '\nnot json\n')
S.eq('pair · the ledger\'s own row names it when its file is here', R.pair_of('c1', regens, 'a3', 'a3b')['pair_sha12'],
     'feedface0123')
pairs.write_text(json.dumps({'chosen': [{'role': 'assistant', 'content': 'q'}], 'rejected': [{'role': 'assistant', 'content': 'r'}],
                             'meta': {'chat_id': 'c1', 'chosen_id': 'a3', 'rejected_id': 'a3b'}}) + '\n')
S.eq('pair · …its own sides, by the formula, when the row has no name yet', R.ledger_sha('c1', 'a3', 'a3b'),
     R.pair_sha12([{'role': 'assistant', 'content': 'q'}], [{'role': 'assistant', 'content': 'r'}]))
pairs.unlink()

# ── the key, only hers ──
os.environ.pop('PETAL_LEDGER_ADMIN_KEY', None)
key = ROOT / 'app' / '_secrets' / 'petal-ledger-admin.key'
key.parent.mkdir(parents=True, exist_ok=True)
key.write_text('a-stand-in-key\n')
os.chmod(key, 0o644)
S.eq('key · a key file others can read is never used', R.ledger_key(), None)
os.chmod(key, 0o600)
S.eq('key · …hers alone (600): read', R.ledger_key(), 'a-stand-in-key')
os.environ['PETAL_LEDGER_ADMIN_KEY'] = 'from-env'
S.eq('key · the env first', R.ledger_key(), 'from-env')
S.eq('ledger · loopback only', [(lambda v: (os.environ.__setitem__('PETAL_LEDGER_URL', v), R.ledger_url()[0] is not None)[1])(v)
                                for v in ('http://127.0.0.1:8781', 'http://192.168.1.4:8781', 'off')], [True, False, False])

# ── her put-backs ──
for row in ({'chat_id': 'c1', 'from_id': 'a', 'to_id': 'b', 'at': 1}, {'chat_id': 'c2', 'from_id': 'x', 'to_id': 'y', 'at': 2},
            {'chat_id': 'c1', 'from_id': 'b', 'to_id': 'a', 'at': 3, 'undo': True}):
    R._append(row)
S.eq('restores · standing: undone ones step out, newest first', [r['chat_id'] for r in R.standing_restores()], ['c2'])
S.eq('restores · its file is hers alone', oct(R.restores_path().stat().st_mode & 0o777), '0o600')
doc = {'kept': {'c1': {'now': 'a3b', 'newest': 'a4', 'at': 1}}}
S.eq('keep · a keep holds for these two only', (R.kept_for(doc, c) is not None,
                                                R.kept_for(doc, {**c, 'newest': {'id': 'a9'}}) is None), (True, True))
sys.exit(S.done())

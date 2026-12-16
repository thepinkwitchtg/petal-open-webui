"""🧪 py · A62 · units of the replay: the seed drawn only for a saved chat's first request (her own never replaced) · the
stamp's few facts and the params as sent · the request kept 700/600 with its exact bytes, once · what came back heard
from SSE lines (cut across chunks, reasoning, tool calls, a stream cut short) and from a whole answer · the same, or how
far it went · another served name changes only `model` · her keep in days and what it lets go · a throwaway home"""

import asyncio
import hashlib
import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from env import isolate  # noqa: E402

ROOT = isolate('units-replay')
from check import Suite  # noqa: E402

S = Suite('py · units-replay')

from open_webui.utils import petal_replay as R  # noqa: E402
from open_webui.utils.json_codec import JSONCodec  # noqa: E402

HOME = ROOT / 'app' / 'petal-open-webui' / 'replay'


class User:
    def __init__(self, uid='u1', keep=None):
        self.id = uid
        self.settings = type('S', (), {'ui': {'petalReplay': {'keep_days': keep}} if keep is not None else {}})()


def meta(chat='c-1', mid='m-1', **k):
    return {'chat_id': chat, 'message_id': mid, R.SLOT: {}, 'petal_wore': {'strength': 0, 'by': 'none'}, **k}


# ── the seed ──
m, p = meta(), {'model': 'base', 'messages': [{'role': 'user', 'content': 'hi'}]}
R.ensure_seed(m, p)
S.true('seed · a saved chat\'s reply without one gets 31 bits', isinstance(p.get('seed'), int) and 0 <= p['seed'] < 2**31, p)
S.eq('seed · and says it was drawn here', m.get(R.DRAWN), True)
m2, p2 = meta(), {'model': 'base', 'messages': [], 'seed': 4242}
R.ensure_seed(m2, p2)
S.eq('seed · her own is never replaced', (p2['seed'], m2.get(R.DRAWN)), (4242, None))
m3, p3 = meta(), {'model': 'base', 'messages': [], 'seed': 0}
R.ensure_seed(m3, p3)
S.eq('seed · a zero is a seed too', p3['seed'], 0)
seen = []
for chat in ('temporary:123', 'local:abc', None):
    mm, pp = meta(chat=chat), {'model': 'base', 'messages': []}
    R.ensure_seed(mm, pp)
    seen.append('seed' in pp)
mt, pt = {'chat_id': 'c-1', 'message_id': 'm', 'task': 'title_generation'}, {'model': 'base', 'messages': []}
R.ensure_seed(mt, pt)
mf, pf = meta(), {'model': 'base', 'messages': []}
mf[R.SLOT] = {'seed': 1}  # a later round of the same reply (its tools ran)
R.ensure_seed(mf, pf)
S.eq('seed · never for temp chats, tasks, or a later round', seen + ['seed' in pt, 'seed' in pf], [False] * 5)

# ── the stamp and the kept request ──
m, p = meta(), {'model': 'base', 'messages': [{'role': 'system', 'content': 'her card · 14:05'}, {'role': 'user', 'content': 'hi'}],
                'stream': True, 'stream_options': {'include_usage': True}, 'temperature': 0.8, 'top_p': 0.95, 'top_k': 40,
                'min_p': 0.05, 'max_tokens': 4096, 'chat_template_kwargs': {'enable_thinking': False},
                'vllm_xargs': {'petal_steer': '{"strings": {"x": 0.1}}'}, 'tools': [{'type': 'function'}]}
R.ensure_seed(m, p)
body = JSONCodec.dumps(p).encode('utf-8')


async def keep_now(*a, **k):
    out = R.keep(*a, **k)
    await asyncio.gather(*list(R._pending))
    return out


sha = asyncio.run(keep_now(m, p, body, url_idx=0, url='http://127.0.0.1:8010/v1',
                           request_url='http://127.0.0.1:8010/v1/chat/completions', user=User()))
st = m[R.SLOT]
S.eq('stamp · its few facts', sorted(st), ['drawn', 'model', 'params', 'request_sha', 'seed', 'wore'])
S.eq('stamp · the sampling params as sent (never the conversation, the seed, tools or the steer)', st['params'],
     {'temperature': 0.8, 'top_p': 0.95, 'top_k': 40, 'min_p': 0.05, 'max_tokens': 4096,
      'chat_template_kwargs': {'enable_thinking': False}})
S.eq('stamp · its sha is the bytes\' own, its wore the reply\'s', (sha, st['request_sha'], st['wore']),
     (hashlib.sha256(body).hexdigest(),) * 2 + ({'strength': 0, 'by': 'none'},))
rec_path = HOME / f'{sha}.json'
S.eq('kept · 700 / 600', (oct(HOME.stat().st_mode & 0o777), oct(rec_path.stat().st_mode & 0o777)), ('0o700', '0o600'))
rec = R.load(sha)
S.eq('kept · its body, encoded again, is the exact bytes', str(rec['body']).encode('utf-8'), body)
S.eq('kept · where it went, how it went', (rec['url_idx'], rec['path'], rec['stream'], rec['user_id'], rec['chat_id']),
     (0, '/chat/completions', True, 'u1', 'c-1'))
S.eq('kept · its head (user, time) read from its first bytes', R.head_of(rec_path)['user_id'], 'u1')
m4 = meta()
m4[R.SLOT] = {'request_sha': 'x'}
S.eq('kept · once: a later round keeps the first', R.keep(m4, p, body, url_idx=0, url='u', request_url='u/x'), None)
S.eq('kept · never a temp chat, a tether or a responses call',
     [R.keep(meta(chat='temporary:1'), p, body, url_idx=0, url='u', request_url='u/x'),
      R.keep(meta(), p, body, url_idx=0, url='u', request_url='u/x', direct=False),
      R.keep(meta(), p, body, url_idx=None, url='u', request_url='u/x')], [None, None, None])
os.environ['PETAL_REPLAY'] = 'off'
moff, poff = meta(), {'model': 'base', 'messages': []}
R.ensure_seed(moff, poff)
S.eq('off · no seed drawn, nothing kept', ('seed' in poff, R.keep(moff, poff, b'{}', url_idx=0, url='u', request_url='u/x')),
     (False, None))
os.environ.pop('PETAL_REPLAY')
msg = {'id': 's1', 'role': 'assistant'}
S.eq('stream message · it wears the stamp too', R.stamp_message(msg, m).get(R.SLOT, {}).get('request_sha'), sha)

# ── what came back ──
h = R.Heard()
lines = [b'data: ' + json.dumps({'choices': [{'index': 0, 'delta': d, 'finish_reason': f}]}).encode() + b'\n\n'
         for d, f in (({'role': 'assistant', 'content': ''}, None), ({'content': 'The garden '}, None),
                      ({'reasoning_content': 'a thought'}, None), ({'content': 'wakes 🌸'}, None), ({}, 'stop'))]
raw = b''.join(lines) + b'data: [DONE]\n\n'
for i in range(0, len(raw), 7):  # cut across chunks, an emoji split too
    h.feed(raw[i:i + 7])
h.close()
S.eq('heard · SSE across chunks, emoji whole, reasoning apart',
     (h.text, ''.join(h.reasoning), h.finish, h.row()['cut']), ('The garden wakes 🌸', 'a thought', 'stop', False))
h2 = R.Heard()
h2.feed(lines[1] + lines[3][:20])
h2.close()
S.eq('heard · a stream cut short says so', (h2.text, h2.row()['cut']), ('The garden ', True))
h3 = R.Heard()
h3.whole({'choices': [{'index': 0, 'message': {'content': 'whole words', 'tool_calls': [{'id': 'a'}, {'id': 'b'}]},
                       'finish_reason': 'tool_calls'}], 'usage': {'completion_tokens': 2}})
r3 = h3.row()
S.eq('heard · a whole answer, its tool calls counted', (r3['content'], r3['tool_calls'], r3['finish'], r3['cut'], r3['usage']),
     ('whole words', 2, 'tool_calls', False, {'completion_tokens': 2}))


async def tee_it(chunks, sha_):
    async def gen():
        for c in chunks:
            yield c
    got = [c async for c in R.tee(gen(), sha_, 'm-9')]
    await asyncio.gather(*list(R._pending))
    return got


passed = asyncio.run(tee_it(lines, sha))
S.eq('tee · the stream passes through untouched', passed, lines)
orig = R.original_for(sha, 'm-9')
S.eq('tee · what came back kept beside its request', (orig['content'], orig['against'], orig['cut']),
     ('The garden wakes 🌸', 'raw', False))
S.eq('tee · the runs file 600', oct(R.runs_path(sha).stat().st_mode & 0o777), '0o600')

# ── the same, or how far ──
S.eq('verdict · the same', R.verdict('a b c', 'a b c'), {'same': True, 'words': 3})
v = R.verdict('She opens the same way. Amber light pours.', 'She opens the same way. Birch light pours.')
S.eq('verdict · how far it went the same, how alike', (v['same'], v['same_words'], v['words']), (False, 5, [8, 8]))
S.true('verdict · alike as a share', 0.7 < v['alike'] < 1, v)
S.eq('verdict · only the spacing differs', R.verdict('a  b', 'a b').get('spacing_only'), True)

# ── another served name ──
swapped = R.swap_model(body, 'petal-lora')
S.eq('swap · only `model` changed', {**JSONCodec.loads(swapped), 'model': 'base'}, JSONCodec.loads(body))
S.eq('swap · the rest byte for byte where the codec writes it', swapped.replace(b'"petal-lora"', b'"base"'), body)
try:
    R.swap_model(b'{"model":  "base"}', 'x')  # bytes the codec would write differently are never changed
    S.true('swap · refused when its bytes do not read back identically', False)
except ValueError:
    S.true('swap · refused when its bytes do not read back identically', True)

# ── her keep ──
S.eq('keep · her days, or everything', [R.keep_days_of(User(keep=k)) for k in (None, 7, 7.6, 0, -3, 'x', True, 10**9)],
     [None, 7, 8, None, None, None, None, 36500])
old = HOME / ('a' * 64 + '.json')
old.write_text(json.dumps({**rec, 'request_sha': 'a' * 64, 'at': time.time() - 10 * 86400}))
(HOME / ('a' * 64 + '.runs.jsonl')).write_text('{}\n')
other = HOME / ('b' * 64 + '.json')
other.write_text(json.dumps({**rec, 'request_sha': 'b' * 64, 'user_id': 'someone', 'at': time.time() - 10 * 86400}))
dry = R.prune('u1', 5, dry=True)
S.eq('keep · a dry look lets nothing go', (dry['let_go'], old.exists()), (1, True))
S.eq('keep · nothing when she keeps everything', R.prune('u1', None)['let_go'], 0)
done = R.prune('u1', 5)
S.eq('keep · older than her days let go, hers only, with what came back',
     (done['let_go'], old.exists(), (HOME / ('a' * 64 + '.runs.jsonl')).exists(), other.exists(), rec_path.exists()),
     (1, False, False, True, True))
n = R.kept_numbers('u1')
S.eq('keep · her numbers', (n['kept'], n['bytes'] > 0), (1, True))
S.eq('status · numbers only', set(R.status(User())), {'kept', 'bytes', 'oldest_at', 'keep_days', 'queue', 'since_boot', 'on',
                                                      'match'})  # A62c · the match tally (counts only)
S.eq('shas · named by 64 hex only', [R.valid_sha(x) for x in ('a' * 64, 'A' * 64, 'a' * 63, '../x', None)],
     [True, False, False, False, False])

# ── a pick's second side: its seed the pick's own, drawn when she set none (and her own +1 is never "drawn") ──
from open_webui.utils import petal_pick as P  # noqa: E402

side, form = {'petal_pick': {'pair': ['a', 'b'], 'slot': 1}, R.SLOT: {}, 'chat_id': 'c-1'}, {'model': 'base'}
P.dress(form, side)
mine, hers = {'petal_pick': {'pair': ['a', 'b'], 'slot': 1}}, {'model': 'base', 'seed': 4242}
P.dress(hers, mine)
first, f0 = {'petal_pick': {'pair': ['a', 'b'], 'slot': 0}}, {'model': 'base'}
P.dress(f0, first)
S.eq("pick · the second side's seed: drawn when she set none, hers +1 never called drawn, the first side untouched",
     (isinstance(form.get('seed'), int), side.get(R.DRAWN), hers['seed'], mine.get(R.DRAWN), 'seed' in f0, first.get(R.DRAWN)),
     (True, True, 4243, None, False, None))
S.eq('pick · each side keeps its own stamp slot (a pick never shares one)', 'petal_replay' in P.OWN, True)

# ── where quiet is read: beside the connection, or vLLM itself when she names it (loopback only) ──
for k in ('PETAL_REPLAY_METRICS_URL',):
    os.environ.pop(k, None)
plain = R.metrics_url('http://127.0.0.1:8000')
os.environ['PETAL_REPLAY_METRICS_URL'] = 'http://127.0.0.1:8001/metrics'
own = R.metrics_url('http://127.0.0.1:8000')
os.environ['PETAL_REPLAY_METRICS_URL'] = 'http://example.org/metrics'
far = R.metrics_url('http://127.0.0.1:8000')
os.environ.pop('PETAL_REPLAY_METRICS_URL')
S.eq('quiet · read beside the connection, or at vLLM itself when named (never off the rig)', (plain, own, far),
     ('http://127.0.0.1:8000/metrics', 'http://127.0.0.1:8001/metrics', 'http://127.0.0.1:8000/metrics'))

sys.exit(S.done())

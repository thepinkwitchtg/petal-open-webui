"""🧪 py · A62c · units of the fair comparisons: the kept bytes reshaped (model · seed · temperature, nothing else, keys in
their places) · seeds for a run (the reply's own first, the rest drawn, the same for every body) · a run's replays in
order (seed by seed, every body at each) and which of them are the reply's own bytes again · the wellspring's quiet
gate read in its shapes, closed and opened around a run, held by another closer, gone, and opening on its own mid-run
(said, never hidden) · each text's numbers (length · how much of the reply before it repeats) · the match tally, the
gate closed vs open · the view's runs, sets and what she brought in · a throwaway home"""

import asyncio
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from env import isolate  # noqa: E402

ROOT = isolate('units-replay-fair')
from check import Suite  # noqa: E402

S = Suite('py · units-replay-fair')

from open_webui.utils import petal_replay as R  # noqa: E402
from open_webui.utils.json_codec import JSONCodec  # noqa: E402

HOME = ROOT / 'app' / 'petal-open-webui' / 'replay'

# ── the kept bytes, reshaped ──
body = JSONCodec.dumps({'model': 'base', 'messages': [{'role': 'user', 'content': 'hi ✨'}], 'stream': True, 'seed': 7,
                        'temperature': 0.8, 'max_tokens': 64}).encode()
again = R.reshape(body, model='lora', seed=9, temperature=0)
obj = json.loads(again)
S.eq('reshape · only what she changed', ({k: v for k, v in obj.items() if k not in ('model', 'seed', 'temperature')},
                                          obj['model'], obj['seed'], obj['temperature']),
     ({k: v for k, v in json.loads(body).items() if k not in ('model', 'seed', 'temperature')}, 'lora', 9, 0))
S.eq('reshape · every key keeps its place', list(obj), list(json.loads(body)))
S.eq('reshape · nothing asked, the very same bytes', R.reshape(body), body)
no_temp = JSONCodec.dumps({'model': 'base', 'messages': [], 'seed': 1}).encode()
S.eq('reshape · a temperature she never sent is added last', list(json.loads(R.reshape(no_temp, temperature=0))),
     ['model', 'messages', 'seed', 'temperature'])
S.eq('reshape · swap_model is the model alone', json.loads(R.swap_model(body, 'other')),
     {**json.loads(body), 'model': 'other'})
odd = b'{"model":  "base", "messages": []}'  # bytes the codec wouldn't write back the same
try:
    R.reshape(odd, seed=3)
    refused = False
except ValueError:
    refused = True
S.true('reshape · bytes that read back differently are never changed', refused)

# ── seeds ──
s3 = R.seeds_for({'seed': 4242}, 3)
S.eq("seeds · the reply's own first, then drawn, all different", (s3[0], len(s3), len(set(s3))), (4242, 3, 3))
S.true('seeds · 31 bits each', all(isinstance(x, int) and 0 <= x < 2**31 for x in s3), s3)
S.eq('seeds · 1 to 5', (len(R.seeds_for({'seed': 1}, 0)), len(R.seeds_for({'seed': 1}, 9))), (1, 5))
drawn = R.seeds_for({}, 1)
S.true('seeds · a request that kept no seed gets one drawn', len(drawn) == 1 and isinstance(drawn[0], int), drawn)

# ── a run's replays ──
run = R.Run('a' * 64, ['base', 'lora'], [7, 11], 'hers', 'closed', 'u1', 'm1', rec_model='base', rec_seed=7)
S.eq('run · seed by seed, every body at each', [(j.seed, j.served) for j in run.jobs],
     [(7, 'base'), (7, 'lora'), (11, 'base'), (11, 'lora')])
S.eq("run · only the reply's own model at its own seed is its exact bytes again", [j.exact for j in run.jobs],
     [True, False, False, False])
cold = R.Run('a' * 64, ['base'], [7, 11], 0, 'closed', 'u1', 'm1', rec_model='base', rec_seed=7)
S.eq('run · at temperature 0 none is the exact bytes (her temperature changed)', [j.exact for j in cold.jobs], [False, False])
S.eq('run · its view names its bodies, seeds, temperature, gate', {k: run.view()[k] for k in ('served', 'seeds', 'temperature')}
     | {'gate': run.view()['gate']['wanted'], 'jobs': len(run.view()['jobs'])},
     {'served': ['base', 'lora'], 'seeds': [7, 11], 'temperature': 'hers', 'gate': 'closed', 'jobs': 4})
S.eq("run · the gate's limit grows with the run, never past its cap",
     (R.gate_max_s(1), R.gate_max_s(4), R.gate_max_s(1000)),
     (int(R.GATE_BASE_S + R.GATE_PER_S), int(R.GATE_BASE_S + 4 * R.GATE_PER_S), int(R.GATE_CAP_S)))

# ── the gate's words ──
S.eq('gate · read in its shapes', [R.gate_reads(x)[0] for x in (
    {'closed': True}, {'on': False}, {'gate': {'closed': True, 'by': 'x'}}, {'state': 'open'}, {'ok': True}, None, [1])],
    [True, False, True, False, None, None, None])
S.eq('gate · who closed it and its limit', R.gate_reads({'closed': True, 'by': 'bench', 'max_s': 90}), (True, 'bench', 90))


# ── the gate around a run (a stand-in wellspring, in process) ──
async def gate_flow():
    from aiohttp import web, ClientSession

    g = {'closed': False, 'by': None, 'since': None, 'max_s': None, 'absent': False, 'posts': []}

    def now_view():
        if g['closed'] and g['max_s'] is not None and time.time() - g['since'] >= g['max_s']:
            g.update(closed=False, by=None, since=None, max_s=None)
        return {'ok': True, 'closed': g['closed'], 'by': g['by'], 'max_s': g['max_s']}

    async def gate(req):
        if g['absent']:
            return web.json_response({'detail': 'Not Found'}, status=404)
        if req.method == 'POST':
            b = await req.json()
            g['posts'].append(b)
            now_view()
            if b.get('closed'):
                g.update(closed=True, by=b.get('by'), since=time.time(), max_s=min(b.get('max_s') or 3600, g.get('cap', 3600)))
            else:
                g.update(closed=False, by=None, since=None, max_s=None)
        return web.json_response(now_view())

    app = web.Application()
    app.router.add_get('/__wellspring/gate', gate)
    app.router.add_post('/__wellspring/gate', gate)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, '127.0.0.1', 0)
    await site.start()
    port = site._server.sockets[0].getsockname()[1]
    url = f'http://127.0.0.1:{port}/__wellspring/gate'
    out = {}
    async with ClientSession() as s:
        r = R.Run('b' * 64, ['base'], [7], 'hers', 'closed', 'u1', 'm1', rec_model='base', rec_seed=7)
        ours = await R._close_gate(s, url, r)
        out['closed'] = (ours, r.gate.get('state'), r.gate.get('by'), g['posts'][-1].get('by'), g['posts'][-1].get('max_s'))
        out['still'] = await R._gate_still(s, url, r)
        await R._open_gate(s, url, r)
        out['opened'] = (g['closed'], 'opened_at' in r.gate, 'reopened_at' in r.gate)
        # someone else's close: kept as theirs, never opened by the run
        g.update(closed=True, by='bench', since=time.time(), max_s=None)
        g['posts'].clear()
        h = R.Run('b' * 64, ['base'], [7], 'hers', 'closed', 'u1', 'm1')
        ours = await R._close_gate(s, url, h)
        held = await R._gate_still(s, url, h)
        out['held'] = (ours, h.gate.get('state'), h.gate.get('by'), held, len(g['posts']))
        g.update(closed=False, by=None, since=None, max_s=None)
        # it opens on its own mid-run (its limit): said, never hidden
        g['cap'] = 0.4
        m = R.Run('b' * 64, ['base'], [7], 'hers', 'closed', 'u1', 'm1')
        await R._close_gate(s, url, m)
        first = await R._gate_still(s, url, m)
        await asyncio.sleep(0.6)
        second = await R._gate_still(s, url, m)
        out['reopened'] = (first, second, 'reopened_at' in m.gate, isinstance(m.gate.get('after_s'), float), R._gate_holds(m))
        await R._open_gate(s, url, m)
        out['no_reopen_post'] = g['posts'][-1].get('closed')
        g['cap'] = 3600
        # no gate door here
        g['absent'] = True
        n = R.Run('b' * 64, ['base'], [7], 'hers', 'closed', 'u1', 'm1')
        out['none'] = (await R._close_gate(s, url, n), n.gate.get('state'), 'quiet' in (n.gate.get('why') or ''))
    await runner.cleanup()
    return out


got = asyncio.run(gate_flow())
S.eq('gate · a run closes it, named a62c, with a limit', got['closed'], (True, 'closed', 'a62c', 'a62c', R.gate_max_s(1)))
S.eq('gate · still closed while it runs', got['still'], True)
S.eq('gate · opened after (by the run that closed it)', got['opened'], (False, True, False))
S.eq("gate · another's close is kept: held, never asked to close or open", got['held'], (False, 'held', 'bench', True, 0))
S.eq('gate · it opened on its own mid-run: seen, said, the run no longer held',
     got['reopened'], (True, False, True, True, False))
S.eq('gate · …and nothing is opened that already opened (no second post)', got['no_reopen_post'], True)
S.eq('gate · no gate door: each waits for quiet instead, said', got['none'], (False, 'none', True))

# ── each text's numbers ──
prev = 'She walks the path barefoot, counting the stones that are still warm.'
S.eq('numbers · a reply that says the one before again', (R.overlap(prev, prev), R.template_score(prev, prev)), (1.0, 1.0))
S.eq('numbers · nothing in common', (R.overlap('A bright new morning sings above every river', prev),
                                     R.template_score('A bright new morning sings above every river', prev)), (0.0, 0.0))
half = 'She walks the path barefoot and then the rain begins to fall'
S.eq('numbers · words shared (each once): 5 of its 11', R.overlap(half, prev), round(5 / 11, 3))
S.eq("numbers · the audit's template score: 2 of its 9 four-word phrases were said before", R.template_score(half, prev),
     round(2 / 9, 3))
S.eq('numbers · too short for a 4-word phrase: 0, as the audit counts it', R.template_score('She walks there.', prev), 0.0)
S.eq('numbers · no reply before: nothing to compare', (R.overlap(half, None), R.template_score(half, '  ')), (None, None))
S.eq("numbers · words as the audit reads them (lowercased, apostrophes kept)", R.words_of("Night's Rain, and_more 42"),
     ["night's", 'rain', 'and_more', '42'])
S.eq('numbers · her reasoning folds never count as words',
     R.words_of('<details type="reasoning">a b c</details><think>d e</think> two words'), ['two', 'words'])
mx = R.metrics(half, prev)
S.eq('numbers · length, the overlap, the template, no near copy', (mx['words'], mx['overlap_prev'], mx['template'],
                                                                     mx['near_copy']), (12, round(5 / 11, 3), 0.222, False))
S.eq('numbers · a near copy at half of the one before', R.metrics(prev + ' And more.', prev)['near_copy'], True)

# ── the match tally ──
rows = [
    {'state': 'done', 'exact': True, 'gate': 'closed', 'verdict': {'same': True}},
    {'state': 'done', 'exact': True, 'gate': 'closed', 'verdict': {'same': True}},
    {'state': 'done', 'exact': True, 'gate': 'open', 'verdict': {'same': False}},
    {'state': 'done', 'exact': True, 'gate': 'reopened', 'verdict': {'same': False}},
    {'state': 'done', 'exact': False, 'gate': 'closed', 'verdict': None},  # another seed: never tallied
    {'state': 'done', 'served': 'base', 'verdict': {'same': True}},  # an A62 replay (before the gate): open
    {'state': 'error', 'exact': True, 'gate': 'closed', 'verdict': None},
]
S.eq('tally · the same bytes again, the gate closed vs open', R._tally(rows, 'base'),
     {'closed': {'same': 2, 'of': 2}, 'open': {'same': 1, 'of': 2}, 'reopened': {'same': 0, 'of': 1}})
for row in ({'gate': 'closed', 'same': True, 'user_id': 'u1'}, {'gate': 'open', 'same': False, 'user_id': 'u1'},
            {'gate': 'none', 'same': True, 'user_id': 'u2'}):
    R.append_match({'at': time.time(), **row})
S.eq('tally · every reply, read back (hers alone)', R.match_rates('u1'),
     {'closed': {'same': 1, 'of': 1}, 'open': {'same': 0, 'of': 1}, 'reopened': {'same': 0, 'of': 0}})
S.eq('tally · no gate counts as open', R.match_rates()['open'], {'same': 1, 'of': 2})
S.eq('tally · its file 600', oct(R.matches_path().stat().st_mode & 0o777), '0o600')

# ── the view: runs, sets, what she brought in ──
sha = 'c' * 64
HOME.mkdir(parents=True, exist_ok=True)
(HOME / f'{sha}.json').write_text(json.dumps({'v': 1, 'request_sha': sha, 'at': time.time(), 'user_id': 'u1',
                                              'chat_id': 'chat-1', 'message_id': 'm1', 'model': 'base', 'seed': 7,
                                              'params': {}, 'body': '{}'}))
for row in (
    {'kind': 'original', 'message_id': 'm1', 'content': 'the first words', 'finish': 'stop', 'cut': False},
    {'kind': 'run', 'id': 'j1', 'served': 'base', 'state': 'done', 'at': 1.0, 'content': 'the first words', 'seed': 7,
     'temperature': 'hers', 'run': 'r1', 'exact': True, 'gate': 'closed', 'verdict': {'same': True}, 'finish': 'stop',
     'cut': False},
    {'kind': 'run', 'id': 'j2', 'served': 'lora', 'state': 'done', 'at': 2.0, 'content': 'other words', 'seed': 7,
     'temperature': 'hers', 'run': 'r1', 'exact': False, 'gate': 'closed', 'verdict': None, 'finish': 'stop', 'cut': False},
    {'kind': 'set', 'id': 'r1', 'at': 0.5, 'served': ['base', 'lora'], 'seeds': [7], 'temperature': 'hers',
     'gate': {'wanted': 'closed', 'state': 'closed'}, 'state': 'done', 'jobs': ['j1', 'j2']},
    {'kind': 'brought', 'id': 'j2', 'message_id': 'new-1', 'of': 'm1', 'at': 3.0, 'user_id': 'u1'},
):
    R.append_run(sha, row)
v = R.view(sha)
S.eq('view · its runs, each knowing what she brought in', [(r['id'], (r.get('brought') or {}).get('message_id')) for r in v['runs']],
     [('j1', None), ('j2', 'new-1')])
S.eq('view · its sets, with how the gate stood', [(x['id'], x['gate']['state'], x['jobs']) for x in v['sets']],
     [('r1', 'closed', ['j1', 'j2'])])
S.eq("view · this reply's tally", v['match'], {'closed': {'same': 1, 'of': 1}, 'open': {'same': 0, 'of': 0},
                                                 'reopened': {'same': 0, 'of': 0}})
S.eq('view · the bring stamp is the one the ledger reads', R.BROUGHT, 'petal_brought')

sys.exit(S.done())

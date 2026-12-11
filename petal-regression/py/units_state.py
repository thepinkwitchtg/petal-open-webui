"""🧪 py · what Petal is told and kept: her state's charges and lines (9.x · A12), her eyes (A10: a temp reply only in
the ring, a saved one on disk 600, the parts' tints, the render body, the wellspring's names), the follower's segments
(A45), the homecoming's settings and pins (A54), the shelf's pulls (A30)"""

import asyncio
import gzip
import json
import stat
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from env import isolate  # noqa: E402

ROOT = isolate('units-state')
from check import Suite, raises  # noqa: E402

S = Suite('py · units-state')

from open_webui.utils import petal_state as ST  # noqa: E402

H = ST.H
K = {'charges': 1, 'charge_window_h': 24, 'cooldown_h': 0, 'spends': {'owned': 1, 'unknown': 1}, 'orbit_spends': {'leaked': 0.5},
     'trail_days': 7, 'orbit_trail_days': 7}
now = 1_900_000_000
S.eq('state · a fresh day has its charge', ST.charges([], now, K)['left'], 1.0)
S.eq('state · a climax spends it', ST.charges([now - H], now, K)['left'], 0.0)
S.eq('state · …and it returns when the window rolls past', ST.charges([now - H], now, K)['next'], now - H + 24 * H)
S.eq('state · a leaked orbit spends half', ST.charges(ST.spends([], [{'at': now - H, 'outcome': 'leaked'}], K), now, K)['left'], 0.5)
S.eq('state · a held orbit spends nothing', ST.spends([], [{'at': now, 'outcome': 'held'}], K), [])
S.eq('state · a cooldown holds the charge back', ST.charges([now - H], now, {**K, 'charges': 3, 'cooldown_h': 2})['left'], 0.0)
S.eq('state · a broken template line falls back to the shipped one', ST.fill({'trail_none': '{oops'}, 'trail_none'), ST.fill({}, 'trail_none'))
S.eq('state · an unknown slot stays blank, never an error', ST.fill({'x': 'a {nope} b'}, 'x'), 'a  b')
facts = ST.trail_facts([now - 30 * H], [], now, K)
S.eq('state · day 2 after a climax 30 h ago', (facts['n'], facts['hours']), (2, 30))
block, parts = ST.system_block([], now, K, ST.templates())
S.true('state · the block names her charge', 'charge' in block, block)
S.true('state · its parts are tinted for her eyes', parts and all(p.get('source') for p in parts), parts)
msg = {'role': 'user', 'content': 'hello'}
ST._prepend(msg, 'a note')
S.eq('state · a note goes before her words', msg['content'], 'a note\n\nhello')
msg2 = {'role': 'user', 'content': [{'type': 'image_url'}, {'type': 'text', 'text': 'hi'}]}
ST._prepend(msg2, 'n')
S.eq('state · …into the text part of a picture message', msg2['content'][1]['text'], 'n\n\nhi')
names = ST.chip_names(facts, 2, 1, ST.templates())
S.true('state · the chip names count thumbs and notes', '2 thumbs' in names['thumbs'] and '1 note' in names['thumbs'], names)

# ── 👁 her eyes (A10) ──
from open_webui.utils import petal_eyes as E  # noqa: E402

meta = {'chat_id': 'temporary:x', 'message_id': 'm1'}
E.part(meta, '🌸 petal-state', 'a line')
S.eq('eyes · an injector names its line', meta[E.KEY], [{'source': '🌸 petal-state', 'text': 'a line'}])
sha = E.see(meta, b'{"messages":[]}', model='stub', url='http://user:pw@127.0.0.1:18200/v1/chat/completions')
S.true('eyes · a temp reply: its sha, kept in the ring only', isinstance(sha, str) and len(sha) == 64 and E.get('temporary:x', 'm1'), sha)
S.eq('eyes · the ring never keeps a user:pass', E.get('temporary:x', 'm1')[0].get('to') if E.get('temporary:x', 'm1') else None, '127.0.0.1:18200')
S.eq('eyes · a task is never kept', E.see({'chat_id': 'c', 'message_id': 'm', 'task': 'title_generation'}, b'{}'), None)
S.eq('eyes · no reply, nothing kept', E.see({'chat_id': None, 'message_id': None}, b'{}'), None)
saved = {'chat_id': 'c-saved-1', 'message_id': 'm-saved-1'}


async def _see_saved():  # her eyes keep a saved reply in the background, on the server's own loop
    E.see(saved, b'{"messages":[{"role":"user","content":"hi"}]}', model='stub')
    for _ in range(50):
        await asyncio.sleep(0.02)
        if list(E.home().rglob('*.json.gz')):
            return


S.check('eyes · a saved reply is kept in the background', _see_saved)
kept = sorted(E.home().rglob('*.json.gz'))
S.true('eyes · a saved reply is kept on disk, 600', kept and all(stat.S_IMODE(p.stat().st_mode) == 0o600 for p in kept), kept)
S.true('eyes · its record holds the exact bytes sent', kept and 'hi' in gzip.decompress(kept[-1].read_bytes()).decode(), kept)
S.eq('eyes · reads back in order', [r.get('round', 1) for r in E.get('c-saved-1', 'm-saved-1')], [1])
S.eq('eyes · the render body: messages and template knobs only', E.render_body({'model': 'm', 'messages': [{'role': 'user', 'content': 'x'}], 'chat_template_kwargs': {'enable_thinking': False}, 'seed': 3}),
     {'messages': [{'role': 'user', 'content': 'x'}], 'add_generation_prompt': True, 'return_token_strs': False, 'model': 'm',
      'chat_template_kwargs': {'enable_thinking': False}})
S.eq('eyes · no messages, nothing to render', raises(E.RenderError, E.render_body, {'input': 'x'}).status, 422)
wv = E.wellspring_view({'choices': [{'message': {'content': 'words', 'reasoning_content': 'thought'}}]})
S.eq("eyes · the wellspring's names, read best-effort", (wv['content'], wv['reasoning']), ('words', 'thought'))
S.true('eyes · stats are numbers only', all(isinstance(v, int) for v in E.stats().values()), E.stats())

# ── 🧵 the follower's segments (A45) ──
from open_webui.utils import petal_follow as FO  # noqa: E402

seg = FO.Segment.of({'message_id': 'm' * 200, 'chat_id': 'c', 'lead': 'x' * 500, 'whole': True, 'given': 3})
S.eq('follow · a segment keeps its id, lead and count, cut to size', (len(seg.message_id), len(seg.lead), seg.whole, seg.given), (128, 400, True, 3))
S.eq('follow · not a segment', (FO.Segment.of({'message_id': ''}), FO.Segment.of('x'), FO.Segment.of({'message_id': 'm', 'given': True}).given), (None, None, 0))
S.eq('follow · a reply nobody provides has no snapshot', FO.snapshot('no-such'), None)
def out(text):  # a reply's output as the middleware holds it
    return [{'type': 'message', 'content': [{'type': 'output_text', 'text': text}]}]


FO.provide('m-live', lambda: out('growing words'))
S.eq('follow · a live reply reads as it grows', FO.snapshot('m-live')[:2], ('growing words', False))
FO.done('m-live', out('all the words'))
S.eq('follow · a finished one reads whole', FO.snapshot('m-live')[:2], ('all the words', True))

# ── 💗 the homecoming (A54) ──
from open_webui.utils import petal_homecoming as HC  # noqa: E402

U = lambda ui: type('U', (), {'settings': type('S', (), {'ui': ui})()})()  # noqa: E731
S.eq('homecoming · defaults', HC.prefs_of(U({})), HC.DEFAULTS)
S.eq('homecoming · her minutes kept in range', HC.prefs_of(U({'petalHomecoming': {'away_min': 99999, 'on': False}})), {'on': False, 'away_min': HC.AWAY_RANGE[1]})
S.eq('homecoming · the pin a filter wears', HC.pinned_emoji('data:image/svg+xml;x' + HC.PIN + '%F0%9F%92%97'), '💗')
S.eq('homecoming · no pin, no heart', HC.pinned_emoji('data:x'), '')
S.eq('homecoming · nothing pinned says so', HC._quiet_why([]), 'no filter pinned to 💗')
for meta, want in [({}, True), ({'internal': True}, False), ({'task': 'x'}, False), ({'petal_stream': {}}, True),
                   ({'petal_stream': {'profile': 'p'}}, False), ({'petal_pick': {'slot': 1}}, False),
                   ({'user_agent': 'petal-open-webui/stream'}, False), ({'user_agent': 'Mozilla/5.0'}, True)]:
    S.eq(f'homecoming · hers({meta})', HC.hers(meta), want)

# ── 🍒 the shelf (A30) ──
from open_webui.utils import petal_shelf as SH  # noqa: E402

p = SH.pulls({'manifest': {}, 'why': 'no shelf here'})
S.eq('shelf · no shelf: says why, offers nothing', (p['ok'], p['why'], p['pulls']), (False, 'no shelf here', []))

sys.exit(S.done())

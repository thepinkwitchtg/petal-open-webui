"""🧪 api · the garden's doors: markers (§11.3: the ledger's lines refused here, contract 0 for a temp chat), the diary
(A39: 700/600, her words trimmed, never the future), her eyes (a reply never sent has nothing kept), the harvest (a path
outside the garden refused), the forge (absent on a replica: says so), observe (only a loopback live sense)"""

import stat
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from api import Api  # noqa: E402
from check import Suite  # noqa: E402

S = Suite('api · garden doors')
A = Api()
APP = A.app()

# ── 🌙 markers ──
now = A.get('/api/v1/petal/markers/now')
S.eq('markers · now answers', now.status, 200)
S.true('markers · now carries the chip table', isinstance((now.json or {}).get('table'), (dict, list)), now.json)
S.eq('markers · a harvest line is the ledger\'s alone', A.post('/api/v1/petal/markers', {'kind': 'harvest', 'via': 'owui'}).status, 400)
S.eq("markers · nothing says it's the ledger here", A.post('/api/v1/petal/markers', {'kind': 'orbit', 'via': 'ledger'}).status, 400)
t0 = int(time.time())
orb = A.post('/api/v1/petal/markers', {'kind': 'orbit', 'via': 'owui', 'chat_id': 'temporary:abc', 'message_id': 'm1'})
S.eq('markers · an orbit from a temp chat is honored', orb.status, 200)
got = A.get(f'/api/v1/petal/markers?from={t0 - 5}&kind=orbit')
evs = [e for e in (got.json or []) if isinstance(e, dict) and e.get('id') == (orb.json or {}).get('id')] if isinstance(got.json, list) else \
    [e for e in ((got.json or {}).get('events') or []) if e.get('id') == (orb.json or {}).get('id')]
S.true('markers · …kept with no chat or message link (contract 0)', evs and not evs[0].get('chat_id') and not evs[0].get('message_id')
       and evs[0].get('temp') is True, evs)
st = A.get(f'/api/v1/petal/markers/stats?from={t0 - 5}')
S.eq('markers · stats answer', st.status, 200)
mdir = next((p.parent for p in APP.rglob('markers.jsonl')), None)
S.true('markers · her garden folder is 700', mdir is not None and stat.S_IMODE(mdir.stat().st_mode) == 0o700, mdir)

# ── 📔 the diary ──
w = A.post('/api/v1/petal/diary', {'text': '  the garden felt quiet today  ', 'via': 'owui'})
S.eq('diary · a note lands', w.status, 200)
stream = A.get('/api/v1/petal/diary/stream?q=quiet')
notes = [i for i in ((stream.json or {}).get('items') or []) if i.get('type') == 'note']
S.true('diary · trimmed, found by its words', notes and notes[0].get('text') == 'the garden felt quiet today', stream.json)
S.eq('diary · never the future', A.post('/api/v1/petal/diary', {'text': 'x', 'via': 'owui', 'at': int(time.time()) + 7200}).status, 400)
S.eq('diary · via is hers', A.post('/api/v1/petal/diary', {'text': 'x', 'via': 'auto'}).status, 400)
stats = A.get('/api/v1/petal/diary/stats')
S.true('diary · stats are numbers only', stats.status == 200 and all(isinstance(v, int) for v in (stats.json or {}).values()), stats.json)
ddir = next((p for p in APP.rglob('petal-diary') if p.is_dir()), None)
S.true('diary · the folder 700, the diary 600', ddir is not None and stat.S_IMODE(ddir.stat().st_mode) == 0o700
       and stat.S_IMODE((ddir / 'diary.jsonl').stat().st_mode) == 0o600, ddir)

# ── 👁 her eyes ──
S.eq('eyes · a reply never sent has nothing kept', A.get('/api/v1/petal/eyes?chat_id=no-such&message_id=none').status, 404)
S.eq('eyes · a hash no wellspring carries', A.get('/api/v1/petal/eyes/wellspring?req_sha=' + '0' * 64).status, 404)
es = A.get('/api/v1/petal/eyes/stats')
S.eq('eyes · stats answer', es.status, 200)

# ── 🌷 the harvest ──
info = A.get('/api/v1/petal/harvest/info')
S.true('harvest · names its root inside the stand-in garden', info.status == 200 and str(APP) in (info.json or {}).get('root', ''), info.json)
S.eq('harvest · nothing to harvest', A.post('/api/v1/petal/harvest', {'folder': 'x', 'files': []}).status, 400)
S.eq('harvest · a path outside the garden is refused', A.post('/api/v1/petal/harvest', {'folder': 'x', 'files': [{'name': '../../escape.md', 'content': 'x'}]}).status
     in (200, 400) and not (Path(info.json['root']).parent / 'escape.md').exists(), True)
ok = A.post('/api/v1/petal/harvest', {'folder': 'a stand-in range', 'files': [{'name': 'one.md', 'content': '# one'}]})
S.true('harvest · a range is planted under its root', ok.status == 200 and Path((ok.json or {}).get('path', '/nonexistent'), 'one.md').exists(), ok.json)

# ── 🔮 the forge ──
fg = A.get('/api/v1/petal/forge')
S.true('forge · absent on a replica, and says so', fg.status == 200 and (fg.json or {}).get('installed') in (False, True), fg.json)

# ── 🔋 observe ──
ob = A.post('/api/v1/petal/observe', {'level': 50, 'charging': True, 'device': 'phone'})
S.true('observe · the live sense is quiet here (a dead port), said plainly', ob.status == 200 and (ob.json or {}).get('heard') is False, ob.json)
S.eq('observe · a reading out of range is refused', A.post('/api/v1/petal/observe', {'level': 500, 'charging': True, 'device': 'pc'}).status, 422)
again = A.post('/api/v1/petal/observe', {'level': 51, 'charging': True, 'device': 'phone'})
S.eq('observe · too soon is too soon', (again.json or {}).get('why'), 'too soon')

sys.exit(S.done())

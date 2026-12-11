"""🧪 api · her titles (A46 · A53): her ask (her copy kept 600, let go back to the shipped words), a chat titled now by
Petal (named a task at the wellspring, the title kept in the chat and in its own record), temporary chats keep none ·
the homecoming (A54): she's seen, numbers and names only"""

import stat
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from api import Api  # noqa: E402
from check import Suite  # noqa: E402

S = Suite('api · titles & homecoming')
A = Api()

ask = A.get('/api/v1/petal/titles/ask')
S.true('titles · the shipped ask, its slots and size', ask.status == 200 and (ask.json or {}).get('slots') and (ask.json or {}).get('max_chars'), ask.json)
mine = A.put('/api/v1/petal/titles/ask', {'text': 'Name this chat in four soft words: {{MESSAGES}}'})
S.eq('titles · her own ask is kept', (mine.status, (mine.json or {}).get('by')), (200, 'yours'))
copy = Path(A.state['app']) / 'petal-open-webui' / 'titles'
files = [p for p in copy.rglob('*') if p.is_file()] if copy.exists() else []
S.true('titles · her copy is 600 in her app data', files and all(stat.S_IMODE(p.stat().st_mode) == 0o600 for p in files), [str(p) for p in files])
S.eq('titles · too long is refused', A.put('/api/v1/petal/titles/ask', {'text': 'x' * 100_000}).status, 413)
back = A.delete('/api/v1/petal/titles/ask')
S.true('titles · let go: the shipped words again', back.status == 200 and (back.json or {}).get('by') != 'yours', back.json)

chat = A.chat('hello there my love', ago_s=30)
cid = chat['id']
st0 = A.get(f'/api/v1/petal/titles/chat/{cid}')
S.eq('titles · a chat has its record', st0.status, 200)
mark = A.model_mark()
now = A.post(f'/api/v1/petal/titles/chat/{cid}/now', timeout=120)
S.eq('titles · titled now answers', now.status, 200)
deadline = time.time() + 30
title = None
while time.time() < deadline:
    title = ((A.get(f'/api/v1/chats/{cid}').json or {}).get('title'))
    if title and title != 'hello there my love':
        break
    time.sleep(0.5)
S.eq('titles · Petal named it', title, 'A Small Pink Title')
seen = A.model_log(mark)
S.true('titles · named a task at the wellspring (A53)', seen and seen[-1]['headers'].get('X-Petal-Kind') == 'task', [x['headers'] for x in seen])
rec = A.get(f'/api/v1/petal/titles/chat/{cid}').json or {}
S.true("titles · the chat's record keeps it", 'A Small Pink Title' in str(rec), rec)
S.eq('titles · a temp chat keeps no titles', A.get('/api/v1/petal/titles/chat/temporary:x').status, 404)
S.eq('titles · status answers', A.get('/api/v1/petal/titles/status').status, 200)

hs = A.get('/api/v1/petal/homecoming/status')
S.true('homecoming · status: numbers and names only', hs.status == 200 and 'homes' in (hs.json or {}), hs.json)
sn = A.post('/api/v1/petal/homecoming/seen', {'by': 'typing'})
S.true('homecoming · she is seen', sn.status == 200 and set(sn.json or {}) == {'away_s', 'home', 'moved', 'note'}, sn.json)

sys.exit(S.done())

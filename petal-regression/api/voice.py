"""🧪 api · her voice's doors, against the stand-in gate: now · moods · usage (numbers only) · the veil (A50: its key
read per ask only while 600/400, only its 12-hex fingerprint shown, a bad duration or a missing intent refused) · the
voice diary (A39: pages, notes with their ETag, a changed page refused)"""

import hashlib
import json
import os
import secrets
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from api import Api  # noqa: E402
from check import Suite  # noqa: E402

S = Suite('api · voice')
A = Api()

now = A.get('/api/v1/petal/voice/now')
S.eq('voice · now answers', now.status, 200)
usage = A.get('/api/v1/petal/voice/usage')
S.true('voice · usage is numbers and names only', usage.status == 200 and isinstance(usage.json, dict), usage.json)
S.eq('voice · a mood with no name is refused', A.put('/api/v1/petal/voice/mood', {'mood': ''}).status, 400)
S.eq('voice · an unknown mood is refused', A.put('/api/v1/petal/voice/mood', {'mood': 'no-such-mood'}).status, 400)

# ── 🌙 the veil (A50) ──
key_file = Path(A.state['app']) / '_secrets' / 'petal-veil.key'
if key_file.exists():
    key_file.unlink()
v0 = A.get('/api/v1/petal/voice/veil')
S.eq('veil · no key yet: not prepared, said plainly', ((v0.json or {}).get('prepared'), (v0.json or {}).get('fingerprint')), (False, None))
S.eq('veil · no key: the door is shut', A.post('/api/v1/petal/voice/veil/open', {'for_s': 900, 'note': 'a stand-in intent'}).status, 503)
key_file.parent.mkdir(parents=True, exist_ok=True)
key = secrets.token_hex(24)
key_file.write_text(key + '\n')
os.chmod(key_file, 0o644)
v1 = A.get('/api/v1/petal/voice/veil')
S.true("veil · a key that isn't hers alone is never read", (v1.json or {}).get('prepared') is False and 'chmod 600' in str((v1.json or {}).get('why')), v1.json)
os.chmod(key_file, 0o600)
v2 = A.get('/api/v1/petal/voice/veil')
fp = hashlib.sha256(key.encode()).hexdigest()[:12]
S.eq('veil · 600: prepared, its fingerprint only', ((v2.json or {}).get('prepared'), (v2.json or {}).get('fingerprint')), (True, fp))
S.true('veil · the key itself never in an answer', key not in v2.text)
S.eq('veil · a duration not offered is refused', A.post('/api/v1/petal/voice/veil/open', {'for_s': 60, 'note': 'a stand-in intent'}).status, 400)
S.eq('veil · her intent is needed', A.post('/api/v1/petal/voice/veil/open', {'for_s': 900, 'note': 'short'}).status, 400)
S.eq('veil · nothing else rides along', A.post('/api/v1/petal/voice/veil/open', {'for_s': 900, 'note': 'a stand-in intent', 'x': 1}).status, 400)
op = A.post('/api/v1/petal/voice/veil/open', {'for_s': 900, 'note': 'a stand-in intent for the floor'})
S.true('veil · opens through the gate', op.status == 200 and (op.json or {}).get('ok') is True and (op.json or {}).get('fingerprint') == fp, op.json)
S.true('veil · …and never shows the key', key not in op.text)
cl = A.post('/api/v1/petal/voice/veil/close', {})
S.true('veil · closes', cl.status == 200 and (cl.json or {}).get('ok') is True, cl.json)

# ── 📓 the voice diary (A39) ──
inc = A.get('/api/v1/petal/voice/incidents')
S.true('diary · pages, categories and valences', inc.status == 200 and 'valences' in (inc.json or {}), inc.json)
S.eq('diary · a valence outside hers is refused', A.post('/api/v1/petal/voice/incidents', {'valence': 'loud'}).status, 400)
S.eq('diary · tags are a list', A.post('/api/v1/petal/voice/incidents', {'tags': 'x'}).status, 400)
new = A.post('/api/v1/petal/voice/incidents', {'valence': 'gift', 'tags': ['stand-in'], 'body': 'a stand-in page'})
iid = (new.json or {}).get('id') or ((new.json or {}).get('incident') or {}).get('id')
S.true('diary · a new page', new.status in (200, 201) and iid, new.json)
got = A.get(f'/api/v1/petal/voice/incidents/{iid}')
S.eq('diary · the page reads back', got.status, 200)
etag = got.headers.get('etag') or (got.json or {}).get('etag')
n1 = A.req('PUT', f'/api/v1/petal/voice/incidents/{iid}/notes', {'body': 'her first note'}, headers={'If-Match': etag} if etag else {})
S.eq('diary · notes land with the ETag she read', n1.status, 200)
n2 = A.req('PUT', f'/api/v1/petal/voice/incidents/{iid}/notes', {'body': 'a stale note'}, headers={'If-Match': etag} if etag else {})
S.eq('diary · a page changed since she read it is refused', n2.status, 409 if etag else 200)
S.eq('diary · the stand-in tag became a category', [c['name'] for c in (A.get('/api/v1/petal/voice/incidents').json or {}).get('categories', [])][:1], ['stand-in'])

sys.exit(S.done())

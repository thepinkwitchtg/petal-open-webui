"""🧪 petal-regression · a small client for the replica's API (stdlib only)"""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from pathlib import Path

from env import HERE


class Resp:
    def __init__(self, status: int, body: bytes, headers):
        self.status = status
        self.body = body
        self.headers = {k.lower(): v for k, v in (headers or {}).items()}
        try:
            self.json = json.loads(body or b'null')
        except ValueError:
            self.json = None

    @property
    def text(self) -> str:
        return self.body.decode('utf-8', 'replace')

    def __repr__(self) -> str:
        return f'<{self.status} {self.text[:200]!r}>'


class Api:
    def __init__(self, state: dict | None = None):
        st = state or json.loads((HERE / 'out' / 'replica.json').read_text())
        self.state = st
        self.base = st['base']
        self.token = st['token']

    def req(self, method: str, path: str, body=None, token: str | None = '', headers: dict | None = None,
            raw: bytes | None = None, timeout: float = 30) -> Resp:
        tok = self.token if token == '' else token
        data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
        h = {'Content-Type': 'application/json', **({'Authorization': f'Bearer {tok}'} if tok else {}), **(headers or {})}
        rq = urllib.request.Request(self.base + path, method=method, data=data, headers=h)
        try:
            with urllib.request.urlopen(rq, timeout=timeout) as r:
                return Resp(r.status, r.read(), dict(r.headers))
        except urllib.error.HTTPError as e:
            return Resp(e.code, e.read(), dict(e.headers or {}))

    def get(self, path, **kw):
        return self.req('GET', path, **kw)

    def post(self, path, body=None, **kw):
        return self.req('POST', path, body, **kw)

    def put(self, path, body=None, **kw):
        return self.req('PUT', path, body, **kw)

    def delete(self, path, **kw):
        return self.req('DELETE', path, **kw)

    def lines(self, method: str, path: str, body=None, token: str | None = '', headers: dict | None = None,
              timeout: float = 60):
        """an NDJSON answer, line by line (→ (status, [objects], headers))"""
        tok = self.token if token == '' else token
        h = {'Content-Type': 'application/json', **({'Authorization': f'Bearer {tok}'} if tok else {}), **(headers or {})}
        rq = urllib.request.Request(self.base + path, method=method, data=json.dumps(body).encode() if body is not None else None,
                                    headers=h)
        out = []
        try:
            with urllib.request.urlopen(rq, timeout=timeout) as r:
                for raw in r:
                    raw = raw.strip()
                    if raw:
                        out.append(json.loads(raw))
                return r.status, out, {k.lower(): v for k, v in dict(r.headers).items()}
        except urllib.error.HTTPError as e:
            body = e.read()
            try:
                return e.code, [json.loads(body)], {k.lower(): v for k, v in dict(e.headers or {}).items()}
            except ValueError:
                return e.code, [{'raw': body.decode('utf-8', 'replace')}], {}

    # ── the stand-ins' own logs ──
    def model_log(self, since: int = 0) -> list[dict]:
        p = Path(self.state['model_log'])
        if not p.exists():
            return []
        return [json.loads(x) for x in p.read_text().splitlines()[since:] if x.strip()]

    def model_mark(self) -> int:
        p = Path(self.state['model_log'])
        return len(p.read_text().splitlines()) if p.exists() else 0

    def voice_log(self, since: int = 0) -> list[dict]:
        p = Path(self.state['voice_log'])
        if not p.exists():
            return []
        return [json.loads(x) for x in p.read_text().splitlines()[since:] if x.strip()]

    def voice_mark(self) -> int:
        p = Path(self.state['voice_log'])
        return len(p.read_text().splitlines()) if p.exists() else 0

    def knobs(self, **k) -> None:
        p = Path(self.state['voice_knobs'])
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(k))

    def voice_clear(self) -> int:
        """🤫 A-HUSH-b · the stand-in voice lets go of readings left by suites before (pages closed mid-reading): hush
        holds every whisper while her voice reads, so a hush suite starts quiet · → how many were let go"""
        try:
            req = urllib.request.Request(f"http://127.0.0.1:{self.state['ports']['voice']}/__readings/clear", method='POST', data=b'')
            with urllib.request.urlopen(req, timeout=5) as r:
                return int(json.loads(r.read() or b'{}').get('cleared') or 0)
        except Exception:  # noqa: BLE001 · an older stand-in: nothing to let go
            return 0

    def model_knobs(self, **k) -> None:
        """the stand-in model's knobs (whisper · chunk_bytes), read at every ask · none: its defaults"""
        p = Path(self.state['model_knobs'])
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(k, ensure_ascii=False))

    def decide_knobs(self, **k) -> None:
        """🍒 A60 · the stand-in decision service's knobs (mode · value · sleep · by · tell), read at every ask"""
        p = Path(self.state['decide_knobs'])
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(k))

    def decide_log(self, since: int = 0) -> list[dict]:
        p = Path(self.state.get('decide_log') or '/nonexistent')
        if not p.exists():
            return []
        return [json.loads(x) for x in p.read_text().splitlines()[since:] if x.strip()]

    def decide_mark(self) -> int:
        p = Path(self.state.get('decide_log') or '/nonexistent')
        return len(p.read_text().splitlines()) if p.exists() else 0

    def stand_knobs(self, which: str, **k) -> None:
        """😴 A61b / 🌿 A61c · a stand-in's knobs (`sleep`: guess · health · label · `ledger`: known · mode)"""
        p = Path(self.state[f'{which}_knobs'])
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(k))

    def stand_log(self, which: str, since: int = 0) -> list[dict]:
        p = Path(self.state.get(f'{which}_log') or '/nonexistent')
        if not p.exists():
            return []
        return [json.loads(x) for x in p.read_text().splitlines()[since:] if x.strip()]

    def stand_mark(self, which: str) -> int:
        p = Path(self.state.get(f'{which}_log') or '/nonexistent')
        return len(p.read_text().splitlines()) if p.exists() else 0

    def ui(self, **k) -> dict:
        """her ui settings, merged (A58: petalPictures, petalFusion…) · → what she has now"""
        cur = (self.get('/api/v1/users/user/settings').json or {}).get('ui') or {}
        cur.update(k)
        r = self.post('/api/v1/users/user/settings/update', {'ui': cur})
        assert r.status == 200, r
        return cur

    def app(self) -> Path:
        """the replica's own Petal-App-Data (a stand-in)"""
        return Path(self.state['app'])

    def second_user(self) -> str:
        """a plain user beside the stand-in admin (for the doors that refuse everyone but her) → its token"""
        if self.state.get('user_token'):
            return self.state['user_token']
        # a name of her own each time: two suites asking within the same second never collide (A61c found it)
        cred = {'email': f'iris-{time.time_ns()}@example.test', 'password': 'stand-in-Iris-pass-1', 'name': 'Iris Stand-in'}
        r = self.post('/api/v1/auths/add', {**cred, 'role': 'user'})
        assert r.status == 200, r
        tok = self.post('/api/v1/auths/signin', {'email': cred['email'], 'password': cred['password']}, token=None).json['token']
        self.state['user_token'] = tok
        return tok

    def chat(self, title: str = 'a stand-in chat', messages: list | None = None, model: str = 'stub', ago_s: int = 0,
             system: str | None = None) -> dict:
        """a saved chat with a few turns, made the way the page saves one (history in the request) · ago_s: its turns
        that long ago · system: the chat's own system prompt"""
        msgs = messages or [('user', 'hello there [[single]]'), ('assistant', 'The garden wakes in a slow pink light.')]
        hist, prev, ids = {}, None, []
        stamp = int(time.time()) - ago_s
        for role, content in msgs:
            mid = f'm-{len(ids)}-{time.time_ns() % 10**9}'
            hist[mid] = {'id': mid, 'parentId': prev, 'childrenIds': [], 'role': role, 'content': content,
                         'timestamp': stamp, **({'model': model, 'done': True} if role == 'assistant' else {})}
            if prev:
                hist[prev]['childrenIds'].append(mid)
            prev = mid
            ids.append(mid)
        chat = {'title': title, 'models': [model], 'history': {'messages': hist, 'currentId': prev},
                'messages': [hist[i] for i in ids], **({'params': {'system': system}} if system else {})}
        r = self.post('/api/v1/chats/new', {'chat': chat})
        assert r.status == 200, r
        return {**r.json, 'message_ids': ids}

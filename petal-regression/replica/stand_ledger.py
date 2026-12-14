"""🧪 petal-regression · a stand-in for the ledger's pair-review door (A61c), stdlib only

    python3 petal-regression/replica/stand_ledger.py <port>       (the replica starts it; knobs + log + key from env)
    import stand_ledger; stand_ledger.serve(port, knobs, log, key)   (a python suite, in a thread)

like the real one: POST /pairs/review, `Authorization: Bearer <its admin key>`,
{pair_sha12, verdict: pick|no, ids: {chat_id, *_message_id…}, reviewer: "lily", from, at} → {ok, pair_sha12, verdict,
superseded} · 401 a missing or wrong key · 403 with an Origin header or a foreign Host · 400 a bad body, or a
pair_sha12 it doesn't know when the knobs list the ones it knows.

its knobs (json, read at every request): {"known": [pair_sha12…] | null (null: every pair is known),
"mode": "ok" | "away"} · every request is a line in its log ({at, path, origin, auth_ok, body}).
"""

from __future__ import annotations

import json
import os
import re
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


def _knobs(path: str | None) -> dict:
    try:
        doc = json.loads(Path(path).read_text()) if path else {}
    except (OSError, ValueError):
        doc = {}
    return doc if isinstance(doc, dict) else {}


def handler(knobs_path: str | None, log_path: str | None, key: str | None):
    lock = threading.Lock()
    reviews: dict = {}

    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _send(self, code: int, body):
            data = json.dumps(body).encode()
            try:
                self.send_response(code)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Content-Length', str(len(data)))
                self.end_headers()
                self.wfile.write(data)
            except (BrokenPipeError, ConnectionResetError):
                pass

        def do_POST(self):
            n = int(self.headers.get('Content-Length') or 0)
            try:
                body = json.loads(self.rfile.read(n) or b'null')
            except ValueError:
                body = None
            auth = self.headers.get('Authorization') or ''
            auth_ok = bool(key) and auth == f'Bearer {key}'
            if log_path:
                with lock, open(log_path, 'a') as f:
                    f.write(json.dumps({'at': time.time(), 'path': self.path, 'origin': self.headers.get('Origin'),
                                        'auth_ok': auth_ok, 'body': body}) + '\n')
            if self.path != '/pairs/review':
                return self._send(404, {'ok': False, 'error': 'not here'})
            if _knobs(knobs_path).get('mode') == 'away':
                return self._send(503, {'ok': False, 'error': 'away'})
            if not auth_ok:
                return self._send(401, {'ok': False, 'error': 'the admin key'})
            host = (self.headers.get('Host') or '').rsplit(':', 1)[0].strip('[]')
            if self.headers.get('Origin') is not None or host not in ('127.0.0.1', 'localhost', '::1', ''):
                return self._send(403, {'ok': False, 'error': 'loopback only'})
            if not isinstance(body, dict):
                return self._send(400, {'ok': False, 'error': 'a review is a JSON object'})
            sha = str(body.get('pair_sha12') or '')
            if not re.fullmatch(r'[0-9a-f]{12}', sha):
                return self._send(400, {'ok': False, 'error': 'pair_sha12 must be 12 hex'})
            if body.get('verdict') not in ('pick', 'no'):
                return self._send(400, {'ok': False, 'error': 'verdict must be pick or no'})
            if body.get('reviewer') != 'lily':
                return self._send(400, {'ok': False, 'error': 'reviewer must be lily'})
            ids = body.get('ids')
            if not isinstance(ids, dict) or not isinstance(ids.get('chat_id'), str) or any(
                    not (k == 'chat_id' or k.endswith('_message_id')) or not isinstance(v, str) for k, v in ids.items()):
                return self._send(400, {'ok': False, 'error': 'ids is {chat_id, *_message_id} as strings'})
            if not str(body.get('from') or ''):
                return self._send(400, {'ok': False, 'error': 'from names the app'})
            known = _knobs(knobs_path).get('known')
            if isinstance(known, list) and sha not in known:
                return self._send(400, {'ok': False, 'error': 'no continued pair has this pair_sha12'})
            prev = reviews.get(sha)
            reviews[sha] = body
            return self._send(200, {'ok': True, 'pair_sha12': sha, 'verdict': body['verdict'], 'superseded': bool(prev)})

    return H


def serve(port: int, knobs_path: str | None = None, log_path: str | None = None, key: str | None = None):
    srv = ThreadingHTTPServer(('127.0.0.1', port), handler(knobs_path, log_path, key))
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


if __name__ == '__main__':
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 18500
    srv = ThreadingHTTPServer(('127.0.0.1', port), handler(os.environ.get('STAND_LEDGER_KNOBS'),
                                                           os.environ.get('STAND_LEDGER_LOG'),
                                                           os.environ.get('PETAL_LEDGER_ADMIN_KEY')))
    srv.daemon_threads = True
    srv.serve_forever()

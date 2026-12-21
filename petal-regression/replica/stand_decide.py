"""🧪 petal-regression · a stand-in for the decision service an arm asks (A60), stdlib only

    python3 petal-regression/replica/stand_decide.py <port>          (the replica starts it; knobs + log from env)
    import stand_decide; stand_decide.serve(port, knobs, log)         (a python suite, in a thread)

its knobs (json, read at every request; none: away, so every other suite's arms are the search's, as before):
    {"mode": "away" | "slow" | "value" | "zero" | "check" | "error" | "junk" | "below",
     "value": 0.12, "sleep": 3, "by": "<a word>", "tell": "renewed" | "confirmed" | "noted" | "away"}

  away   503 to every ask        slow   answers after `sleep` seconds      value  {decision_id, value, …}
  zero   value 0 (home)          check  value + check: true                 error  200 + {error: "down"} (a fallback)
  junk   200, not JSON           below  a strength below 0

every ask and tell is a line in its log ({at, path, body}), in the replica's throwaway root: her words never meet it.
"""

from __future__ import annotations

import json
import os
import sys
import threading
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


def _knobs(path: str | None) -> dict:
    try:
        doc = json.loads(Path(path).read_text()) if path else {}
    except (OSError, ValueError):
        doc = {}
    return doc if isinstance(doc, dict) else {}


def handler(knobs_path: str | None, log_path: str | None):
    lock = threading.Lock()

    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):  # quiet: its own log says enough
            pass

        def _send(self, code: int, body, raw: bytes | None = None):
            data = raw if raw is not None else json.dumps(body).encode()
            try:
                self.send_response(code)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Content-Length', str(len(data)))
                self.end_headers()
                self.wfile.write(data)
            except (BrokenPipeError, ConnectionResetError):  # a slow answer its asker stopped waiting for
                pass

        def do_POST(self):
            n = int(self.headers.get('Content-Length') or 0)
            try:
                body = json.loads(self.rfile.read(n) or b'null')
            except ValueError:
                body = None
            k = _knobs(knobs_path)
            if log_path:
                with lock, open(log_path, 'a') as f:
                    f.write(json.dumps({'at': time.time(), 'path': self.path, 'body': body}) + '\n')
            if self.path == '/tell':
                said = str(k.get('tell') or 'renewed')
                if said == 'away':
                    return self._send(503, {'detail': 'away'})
                return self._send(200, {said: True, 'decision_id': (body or {}).get('decision_id')})
            if self.path != '/ask':
                return self._send(404, {'detail': 'no such door'})
            mode = str(k.get('mode') or 'away')
            if mode == 'away':
                return self._send(503, {'detail': 'away'})
            if mode == 'slow':
                time.sleep(float(k.get('sleep') or 3))
            if mode == 'error':
                return self._send(200, {'error': 'down', 'value': None})
            if mode == 'junk':
                return self._send(200, None, raw=b'not json at all')
            value = 0 if mode == 'zero' else (-0.2 if mode == 'below' else float(k.get('value', 0.12)))
            out = {'decision_id': f'stand-{uuid.uuid4().hex[:10]}', 'value': value, 'uncertainty': 0.05, 'n_eff': 3.0,
                   'unverified_age': 0, 'neighbours': [], 'why': 'a stand-in answer', 'trimmed': False}
            if mode == 'check':
                out['check'] = True
            if k.get('by'):
                out['by'] = k['by']
            return self._send(200, out)

    return H


def serve(port: int, knobs_path: str | None = None, log_path: str | None = None) -> ThreadingHTTPServer:
    """started in a daemon thread → the server (.shutdown() to stop it)"""
    srv = ThreadingHTTPServer(('127.0.0.1', port), handler(knobs_path, log_path))
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


if __name__ == '__main__':
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 18300
    srv = ThreadingHTTPServer(('127.0.0.1', port), handler(os.environ.get('STAND_DECIDE_KNOBS'),
                                                           os.environ.get('STAND_DECIDE_LOG')))
    srv.daemon_threads = True
    srv.serve_forever()

"""🧪 petal-regression · a stand-in for the sleep watcher the sleep check reads (A61b), stdlib only

    python3 petal-regression/replica/stand_sleep.py <port>        (the replica starts it; knobs + log from env)
    import stand_sleep; stand_sleep.serve(port, knobs, log)       (a python suite, in a thread)

its knobs (json, read at every request; none: no guess yet):
    {"guess": {id, question, at, asked_at, said, p, window_min} | null,
     "health": "ok" | "away" | "slow",  "sleep": 3,
     "label": "ok" | "away" | "forget"}      forget: 404 to every label (it no longer knows the guess)

like the real one: POST /sleep/label {guess_id | at, verdict: right|wrong, auto, via, question?, after_min?}
→ {ok, label, truth} · the same label again → {ok, again: true} · 403 with an Origin header or a foreign Host ·
400 a bad body · 404 a guess it doesn't know (only the knobs' guess, and the guesses it has served, are known).
every request is a line in its log ({at, path, origin, body}), in the replica's throwaway root.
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
    known: dict = {}  # every guess it has served: id → guess
    labels: dict = {}  # guess id → its standing label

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

        def _log(self, body):
            if log_path:
                with lock, open(log_path, 'a') as f:
                    f.write(json.dumps({'at': time.time(), 'path': self.path, 'origin': self.headers.get('Origin'),
                                        'body': body}) + '\n')

        def do_GET(self):
            k = _knobs(knobs_path)
            if self.path.split('?')[0] != '/health':
                return self._send(404, {'error': 'not here'})
            if k.get('health') == 'away':
                return self._send(503, {'error': 'away'})
            if k.get('health') == 'slow':
                time.sleep(float(k.get('sleep') or 3))
            g = k.get('guess')
            if isinstance(g, dict) and g.get('id'):
                known[g['id']] = g
            return self._send(200, {'service': 'stand-in', 'watcher': {'guess': g if isinstance(g, dict) else None,
                                                                       'asked': {}}})

        def do_POST(self):
            n = int(self.headers.get('Content-Length') or 0)
            try:
                body = json.loads(self.rfile.read(n) or b'null')
            except ValueError:
                body = None
            self._log(body)
            if self.path != '/sleep/label':
                return self._send(404, {'error': 'not here'})
            host = (self.headers.get('Host') or '').rsplit(':', 1)[0].strip('[]')
            if self.headers.get('Origin') is not None or host not in ('127.0.0.1', 'localhost', '::1', ''):
                return self._send(403, {'error': 'loopback only, never from a browser'})
            k = _knobs(knobs_path)
            if k.get('label') == 'away':
                return self._send(503, {'error': 'away'})
            if not isinstance(body, dict) or body.get('verdict') not in ('right', 'wrong') \
                    or not isinstance(body.get('auto'), bool) or not str(body.get('via') or '').strip():
                return self._send(400, {'error': 'send json: {guess_id | at, verdict, auto, via}'})
            g = k.get('guess') if isinstance(k.get('guess'), dict) else None
            if g and g.get('id'):
                known[g['id']] = g
            gid = body.get('guess_id')
            if k.get('label') == 'forget' or gid not in known:
                return self._send(404, {'error': 'no such guess'})
            g = known[gid]
            truth = g.get('said') if body['verdict'] == 'right' else ('awake' if g.get('said') == 'asleep' else 'asleep')
            standing = labels.get(gid)
            if standing and (standing['verdict'], standing['auto'], standing['via']) == (body['verdict'], body['auto'], body['via']):
                return self._send(200, {'ok': True, 'again': True, 'label': standing, 'truth': standing['truth']})
            row = {'id': str(uuid.uuid4()), 'at': int(time.time()), 'kind': 'guess', 'guess': {'id': gid},
                   'verdict': body['verdict'], 'truth': truth, 'auto': body['auto'], 'via': body['via']}
            if isinstance(body.get('after_min'), (int, float)):
                row['after_min'] = body['after_min']
            out = {'ok': True, 'label': row, 'truth': truth}
            if standing and not standing['auto'] and body['auto']:
                out['note'] = 'her own label on this guess still stands'
            else:
                labels[gid] = row
            return self._send(200, out)

    return H


def serve(port: int, knobs_path: str | None = None, log_path: str | None = None) -> ThreadingHTTPServer:
    """started in a daemon thread → the server (.shutdown() to stop it)"""
    srv = ThreadingHTTPServer(('127.0.0.1', port), handler(knobs_path, log_path))
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


if __name__ == '__main__':
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 18400
    srv = ThreadingHTTPServer(('127.0.0.1', port), handler(os.environ.get('STAND_SLEEP_KNOBS'),
                                                           os.environ.get('STAND_SLEEP_LOG')))
    srv.daemon_threads = True
    srv.serve_forever()

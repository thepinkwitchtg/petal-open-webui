"""🧪 petal-regression · a stand-in for the ledger's pair-review door (A61c · L-SIBLINGS), stdlib only

    python3 petal-regression/replica/stand_ledger.py <port>       (the replica starts it; knobs + log + key + its
                                                                   folder from env)
    import stand_ledger; stand_ledger.serve(port, knobs, log, key, out)   (a python suite, in a thread)

like the real one: POST /pairs/review, `Authorization: Bearer <its admin key>`,
{pair_sha12, verdict: pick|no, ids: {chat_id, *_message_id…}, reviewer: "lily", from, at} → {ok, pair_sha12, verdict,
superseded} · a pick from the path review naming its parent is a pair by her hand (`hand: true`, L-SIBLINGS) · a pair
it holds already answers with its own name and `already: <source>` · 401 a missing or wrong key · 403 with an Origin
header or a foreign Host · 400 a bad body (`{ok: false, why}`, the ledger's own key), or a pair_sha12 it doesn't
know when the knobs list the ones it knows · like the real one, every review it takes is a line in its own record,
`<its folder>/soft-hints/reviews.jsonl` (600), the record the fork reads back (item 3).

its knobs (json, read at every request): {"known": [pair_sha12…] | null (null: every pair is known),
"mode": "ok" | "away", "refuse": "<why>" (every review refused with it), "hand": true (false: no pairs by her hand),
"held": {"<chat_id>|<chosen>|<rejected>": {"source": "thumbs", "pair_sha12": "<12 hex>"}}, "record": true (false:
its record isn't kept here)} · every request is a line in its log ({at, path, origin, auth_ok, body}).
"""

from __future__ import annotations

import json
import os
import re
import sys
import threading
import time
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


def _knobs(path: str | None) -> dict:
    try:
        doc = json.loads(Path(path).read_text()) if path else {}
    except (OSError, ValueError):
        doc = {}
    return doc if isinstance(doc, dict) else {}


def _record(out: str | None, row: dict) -> None:
    """its own record, as the real ledger keeps it: soft-hints/reviews.jsonl (600, folder 700), append-only"""
    if not out:
        return
    d = Path(out) / 'soft-hints'
    d.mkdir(parents=True, exist_ok=True)
    os.chmod(d, 0o700)
    fd = os.open(d / 'reviews.jsonl', os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
    try:
        os.write(fd, (json.dumps(row, ensure_ascii=False) + '\n').encode('utf-8'))
    finally:
        os.close(fd)


def handler(knobs_path: str | None, log_path: str | None, key: str | None, out: str | None = None):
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
                return self._send(404, {'ok': False, 'why': 'not here'})
            kn = _knobs(knobs_path)
            if kn.get('mode') == 'away':
                return self._send(503, {'ok': False, 'why': 'away'})
            if not auth_ok:
                return self._send(401, {'ok': False, 'why': 'the admin token is missing or wrong'})
            host = (self.headers.get('Host') or '').rsplit(':', 1)[0].strip('[]')
            if self.headers.get('Origin') is not None or host not in ('127.0.0.1', 'localhost', '::1', ''):
                return self._send(403, {'ok': False, 'why': 'this door only opens on 127.0.0.1, server to server'})
            if not isinstance(body, dict):
                return self._send(400, {'ok': False, 'why': 'a review is a JSON object'})
            sha = str(body.get('pair_sha12') or '')
            if not re.fullmatch(r'[0-9a-f]{12}', sha):
                return self._send(400, {'ok': False, 'why': 'pair_sha12 must be 12 hex'})
            if body.get('verdict') not in ('pick', 'no'):
                return self._send(400, {'ok': False, 'why': 'verdict must be pick or no'})
            if body.get('reviewer') != 'lily':
                return self._send(400, {'ok': False, 'why': 'reviewer must be lily'})
            ids = body.get('ids')
            if not isinstance(ids, dict) or not isinstance(ids.get('chat_id'), str) or any(
                    not (k == 'chat_id' or k.endswith('_message_id')) or not isinstance(v, str) for k, v in ids.items()):
                return self._send(400, {'ok': False, 'why': 'ids is {chat_id, *_message_id} as strings'})
            frm = str(body.get('from') or '')
            if not frm:
                return self._send(400, {'ok': False, 'why': 'from names the app'})
            if isinstance(kn.get('refuse'), str) and kn['refuse']:
                return self._send(400, {'ok': False, 'why': kn['refuse']})
            known = kn.get('known')
            if isinstance(known, list) and sha not in known:
                return self._send(400, {'ok': False, 'why': 'no continued pair has this pair_sha12'})
            three = '|'.join(str(ids.get(k) or '') for k in ('chat_id', 'chosen_message_id', 'rejected_message_id'))
            held = (kn.get('held') or {}).get(three) if isinstance(kn.get('held'), dict) else None
            hand = frm == 'path-review' and bool(ids.get('parent_message_id')) and kn.get('hand', True) is not False
            mine = held.get('pair_sha12') if isinstance(held, dict) and held.get('pair_sha12') else sha
            row = {'pair_sha12': mine, 'verdict': body['verdict'], 'ids': {k: ids[k] for k in sorted(ids)},
                   'reviewer': 'lily', 'from': frm, 'at': body.get('at'),
                   'received_at': datetime.now(timezone.utc).isoformat(timespec='seconds')}
            answer = {'ok': True, 'pair_sha12': mine, 'verdict': body['verdict']}
            if isinstance(held, dict):
                row = {**row, 'asked_sha12': sha, 'already': str(held.get('source') or 'pick')}
                answer['already'] = row['already']
            elif hand:
                row = {**row, 'asked_sha12': sha, 'hand': True}
                answer['hand'] = True
            with lock:
                prev = reviews.get(mine)
                reviews[mine] = body
                if kn.get('record', True) is not False:
                    _record(out, row)
            return self._send(200, {**answer, 'superseded': bool(prev)})

    return H


def serve(port: int, knobs_path: str | None = None, log_path: str | None = None, key: str | None = None,
          out: str | None = None):
    srv = ThreadingHTTPServer(('127.0.0.1', port), handler(knobs_path, log_path, key, out))
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


if __name__ == '__main__':
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 18500
    srv = ThreadingHTTPServer(('127.0.0.1', port), handler(os.environ.get('STAND_LEDGER_KNOBS'),
                                                           os.environ.get('STAND_LEDGER_LOG'),
                                                           os.environ.get('PETAL_LEDGER_ADMIN_KEY'),
                                                           os.environ.get('STAND_LEDGER_OUT')))
    srv.daemon_threads = True
    srv.serve_forever()

"""🧪 petal-regression · her turns the way her page sends them (A58 · A58b): a saved chat, her message (pictures as
files), the reply the stand-in model writes, the very request it received, what its vision tower did · stdlib only"""

from __future__ import annotations

import base64
import struct
import time
import uuid
import zlib


def png(w: int, h: int, seed: int) -> bytes:
    """a stand-in photo: w × h, its colours shifted by the seed (rows built once, then rolled: fast at any size)"""
    row = bytes(v for x in range(w) for v in ((x * 7 + seed) % 256, (x + seed * 40) % 256, (x * 3 + seed * 11) % 256))
    raw = b''.join(b'\x00' + row[(y * 3) % len(row):] + row[:(y * 3) % len(row)] for y in range(h))

    def chunk(t, d):
        return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)

    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0))
            + chunk(b'IDAT', zlib.compress(raw)) + chunk(b'IEND', b''))


def picture(seed: int, w: int = 1024, h: int = 768) -> str:
    return 'data:image/png;base64,' + base64.b64encode(png(w, h, seed)).decode()


def chat_for(A, card: str, title: str) -> str:
    r = A.post('/api/v1/chats/new', {'chat': {'title': title, 'models': [card], 'history': {'messages': {}, 'currentId': None},
                                              'messages': []}})
    assert r.status == 200, r
    return r.json['id']


def turn_full(A, card: str, chat_id: str, parent, text: str, pictures=(), um: dict | None = None) -> dict:
    """one turn of hers → {reply, body, usage, tower, mark, user, um}: the reply's id, the request the model received
    for it, the reply's usage, what the stand-in's vision tower did for that request (A58b), the model log's mark before
    it, her message's id and the message itself (A59) · um: her message again (a sibling reply to it, as a regenerate)"""
    um = um or {'id': str(uuid.uuid4()), 'parentId': parent, 'childrenIds': [], 'role': 'user', 'content': text,
                'files': [{'type': 'image', 'url': u} for u in pictures], 'timestamp': int(time.time()), 'models': [card]}
    aid = str(uuid.uuid4())
    mark = A.model_mark()
    r = A.post('/api/chat/completions', {'model': card, 'chat_id': chat_id, 'id': aid, 'parent_id': um.get('parentId'),
                                         'user_message': um, 'messages': [{'role': 'user', 'content': um['content']}],
                                         'stream': False}, timeout=120)
    assert r.status == 200, r
    seen = [x for x in A.model_log(mark) if not (x.get('headers') or {}).get('X-Petal-Kind')]
    last = seen[-1] if seen else {}
    return {'reply': aid, 'body': last.get('body') or {}, 'usage': (r.json or {}).get('usage') or {},
            'tower': last.get('tower') or {}, 'mark': mark, 'user': um['id'], 'um': um}


def turn(A, card: str, chat_id: str, parent, text: str, pictures=()):
    """one turn of hers → (reply id, the request the model received for it, the reply's usage)"""
    t = turn_full(A, card, chat_id, parent, text, pictures)
    return t['reply'], t['body'], t['usage']


def asks_by(A, since: int, caller: str) -> list:
    """the background asks the stand-in model received from one of the fork's workers (User-Agent prefix)"""
    return [x for x in A.model_log(since) if (x.get('headers') or {}).get('X-Petal-Kind') == 'task'
            and str((x.get('headers') or {}).get('User-Agent') or '').startswith(caller)]

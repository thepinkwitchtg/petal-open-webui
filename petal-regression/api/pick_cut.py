"""🧪 api · 🍒 A-MEND-b · her 💗 on the side she hears drops everything queued for the other side, its cue included: a
stream that follows two replies (a pick read aloud, each after its cue) · a cut told while the other side's cue is
already flowing into her stream: not one more sample of it (its `saying` told, never its `sentence`; the stream ends
right there, long before the cue could have been said) · a cut told early: the other side never begins"""

import json
import sys
import threading
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from api import Api  # noqa: E402
from check import Suite  # noqa: E402

S = Suite('api · a pick read aloud, cut')
A = Api()

LEFT = 'Left side speaks first, softly. It tells of a lantern in the orchard.'
RIGHT = 'Right side answers with a brighter voice. It paints paper stars above the river.'
CUE = 'pick two, the one with the river and the paper stars and the frost'  # a long cue: seconds of her voice
A_ID, B_ID = 'standin-left', 'standin-right'


def open_pair() -> tuple[str, str]:
    op = A.post('/api/v1/audio/petal-stream', {
        'parts': [], 'growing': True, 'voice': 'petal', 'meta': {'message_id': A_ID},
        'follow': [{'message_id': A_ID, 'text': LEFT, 'finished': True, 'lead': 'pick one'},
                   {'message_id': B_ID, 'text': RIGHT, 'finished': True, 'lead': CUE}]})
    assert op.status == 200 and (op.json or {}).get('follow') == 2, op.json
    return op.json['id'], op.json['feed']


def play(ticket: str, out: dict) -> None:
    """her player: the whole stream, read as it comes"""
    rq = urllib.request.Request(f'{A.base}/api/v1/audio/petal-stream/{ticket}')
    with urllib.request.urlopen(rq, timeout=180) as r:
        n = 0
        while True:
            b = r.read(4096)
            if not b:
                break
            n += len(b)
        out['bytes'] = n


def read_events(ticket: str, on_event) -> list:
    """her events door, live: (kind, data) for each one, handed over as it lands, until `end` or `stop`"""
    seen = []
    rq = urllib.request.Request(f'{A.base}/api/v1/audio/petal-stream/{ticket}/events',
                                headers={'Authorization': f'Bearer {A.token}'})
    with urllib.request.urlopen(rq, timeout=180) as r:
        kind, data = None, None
        for raw in r:
            ln = raw.decode('utf-8').rstrip('\r\n')
            if ln.startswith('event: '):
                kind = ln[7:]
            elif ln.startswith('data: '):
                data = json.loads(ln[6:])
            elif ln == '' and kind:
                seen.append((kind, data))
                on_event(kind, data)
                if kind in ('end', 'stop'):
                    break
                kind, data = None, None
    return seen


def reading(when) -> tuple[list, dict]:
    """one pick read aloud; `when(kind, data)` → True the moment her 💗 keeps the left side"""
    ticket, feed = open_pair()
    out: dict = {}
    th = threading.Thread(target=play, args=(ticket, out), daemon=True)
    th.start()
    told = {}

    def on_event(kind, data):
        if 'cut' not in told and when(kind, data):
            told['at'] = data
            told['cut'] = A.post(f'/api/v1/audio/petal-stream/feed/{feed}', {'cut_after': A_ID}).status

    seen = read_events(ticket, on_event)
    th.join(60)
    return seen, told


A.knobs(pace={'petal': 15}, rtf={'petal': 0.25})
try:
    def left_said(seen) -> int:
        return len([d for k, d in seen if k == 'sentence' and d.get('message_id') == A_ID and not d.get('cue')])

    # ── no cut: both sides, each after its cue (and how the left side is said whole) ─────────────────────────
    seen, _ = reading(lambda k, d: False)
    cues = [d.get('message_id') for k, d in seen if k == 'sentence' and d.get('cue')]
    S.eq('no cut · both cues said, in turn', cues, [A_ID, B_ID])
    whole = left_said(seen)
    S.true('no cut · the left side said', whole >= 1, whole)

    # ── a cut told while the other side's cue already flows ─────────────────────────────────────────────────
    seen, told = reading(lambda k, d: k == 'saying' and d.get('message_id') == B_ID and d.get('cue'))
    S.eq('mid-cue · her 💗 reached the rig', told.get('cut'), 200)
    cue = told.get('at') or {}
    right_sentences = [d for k, d in seen if k == 'sentence' and d.get('message_id') == B_ID]
    right_words = [d for k, d in seen if k in ('saying', 'sentence') and d.get('message_id') == B_ID and not d.get('cue')]
    S.eq('mid-cue · the cue is never told as said (its take stopped mid-way)', right_sentences, [])
    S.eq('mid-cue · nothing of the right side after it', right_words, [])
    end = next((d for k, d in seen if k == 'end'), None)
    S.true('mid-cue · the stream ends (an end, never a stop)', end is not None, [k for k, _ in seen][-4:])
    # the cue alone runs ~4.4 s at her pace: the stream ended long before it could have been said
    gap = (end or {}).get('at', 99) - cue.get('start', 0)
    S.true(f'mid-cue · ends right where the cue began (+{gap:.2f} s of it in the stream)', 0 <= gap < 1.2, (cue, end))
    S.eq('mid-cue · the left side was said whole', left_said(seen), whole)

    # ── a cut told early: the other side never begins ───────────────────────────────────────────────────────
    seen, told = reading(lambda k, d: k == 'saying' and d.get('message_id') == A_ID and d.get('idx') == 0)
    S.eq('early · her 💗 reached the rig', told.get('cut'), 200)
    S.eq('early · nothing of the right side, not even its cue',
         [k for k, d in seen if (d or {}).get('message_id') == B_ID], [])
    S.true('early · the stream ends after the left side', any(k == 'end' for k, _ in seen), [k for k, _ in seen][-3:])
    S.eq('early · the left side was said whole', left_said(seen), whole)
finally:
    A.knobs()
sys.exit(S.done())

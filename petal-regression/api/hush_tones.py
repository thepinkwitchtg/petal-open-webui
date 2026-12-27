"""🧪 api · hush · porcelain only where skin lives (A-SMALL 3): Petal's whisper wrote a skin tone after an emoji that can't
wear one (her phone, dec 20: 👁️, a little square of skin, 🎀) · through the real route: a tone stays only right after an
emoji that can wear one (💅🏻 👍🏻 kept), every other leaves (👁️🏻 → 👁️, 🎀🏻 → 🎀, a lone 🏻 at the start), on every step
of the stream and in the whole answer, her marks counted after, on her computer and her phone, open and thumb alike"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from api import Api  # noqa: E402
from check import Suite  # noqa: E402
from turns import chat_for, turn_full  # noqa: E402

S = Suite('api · hush tones')
A = Api()
A.voice_clear()  # 🤫 A-HUSH-b · readings left by suites before let go: hush holds every whisper while her voice reads
DOOR = '/api/v1/tasks/petal_hush/completions'
TONES = range(0x1F3FB, 0x1F400)
RAW = '🏻a gentle look 👁️🏻🎀🏻 with 💅🏻 nails and a 👍🏻 for you'
WANT = 'a gentle look 👁️🎀 with 💅🏻 nails and a 👍🏻 for you'


def homeless(s: str) -> list:
    """tones with no emoji that wears one right before them (what her phone draws as a square)"""
    wears = ('💅', '👍')  # the only emojis that wear a tone in RAW
    return [i for i, c in enumerate(s or '') if ord(c) in TONES and not (i and s[i - 1] in wears)]


try:
    for device in ('computer', 'phone'):
        # the model's stream as raw UTF-8, 3 bytes at a time: a tone's four bytes always cross a chunk
        A.model_knobs(whisper=RAW, chunk_bytes=3)
        st, lines, _ = A.lines('POST', DOOR, {'mode': 'open', 'device': device, 'stream': True})
        grow = [x.get('text') or '' for x in lines if x.get('t') == 'line']
        last = lines[-1] if lines else {}
        S.eq(f'{device} · live: the whole whisper, every homeless tone gone', (st, last.get('t'), last.get('whisper')), (200, 'done', WANT))
        S.true(f'{device} · live: no step ever showed a homeless tone', grow and not any(homeless(g) for g in grow), grow[:6])
        S.true(f'{device} · live: each step the start of the next', all(grow[i + 1].startswith(grow[i]) for i in range(len(grow) - 1)), grow[:6])
        r = A.post(DOOR, {'mode': 'open', 'device': device})
        S.eq(f'{device} · one JSON answer: the same whisper', (r.status, (r.json or {}).get('whisper')), (200, WANT))

    # her marks are counted over the letters that stay
    A.model_knobs(whisper='👁️🏻 *soft* gaze 💅🏻')
    st, lines, _ = A.lines('POST', DOOR, {'mode': 'open', 'stream': True})
    last = lines[-1] if lines else {}
    S.eq('marks · counted after the mend (her italic on "soft")', (last.get('whisper'), last.get('marks')), ('👁️ soft gaze 💅🏻', [[3, 7, 'i']]))
    S.eq('marks · the italic lands on her word', (last.get('whisper') or '')[3:7], 'soft')

    # her thumb's whisper goes the same way
    A.model_knobs(whisper=RAW)
    cid = chat_for(A, 'stub', 'hush · tones')
    rid = turn_full(A, 'stub', cid, None, '[[single]] a story she will rate')['reply']
    st, lines, _ = A.lines('POST', DOOR, {'mode': 'thumb', 'chat_id': cid, 'message_id': rid, 'stream': True})
    last = lines[-1] if lines else {}
    S.eq('thumb · her thumb’s whisper, mended', (st, last.get('mode'), last.get('whisper')), (200, 'thumb', WANT))
    S.true('thumb · no step ever showed a homeless tone', not any(homeless(x.get('text')) for x in lines if x.get('t') == 'line'))

    # a line with nothing to mend is untouched
    A.model_knobs(whisper='soft 🙏🏽 and ✋🏿, as written')
    r = A.post(DOOR, {'mode': 'open'})
    S.eq('kept · every tone that sits on skin stays as written (not only porcelain)', (r.json or {}).get('whisper'), 'soft 🙏🏽 and ✋🏿, as written')
finally:
    A.model_knobs()

sys.exit(S.done())

"""🧪 api · A-HUSH-c · a whisper whose first line is empty-looking, through the real route: the reply whisper of a saved chat
(her report: one chat, every time, 12.9 s and not one letter), her open line and her thumb's, live and as one JSON
answer · a first line that is a divider, a lone marker, a quote, a label, a dash, one emoji, an empty quote, a tag: the
next line with words is her whisper, the very same one from both, every live step the start of it · the model stopped at
the end of her line (an answer of 1,139 characters is read for a hundred or so) · a fifth empty-looking line: the model
stopped, "no line with words" · the debug numbers say passed_over {count, kinds}, the server's log the same, never a
word of hers"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from api import Api  # noqa: E402
from check import Suite  # noqa: E402

S = Suite('api · hush line')
A = Api()
A.voice_clear()  # 🤫 A-HUSH-b · readings left by suites before let go: hush holds every whisper while her voice reads
DOOR = '/api/v1/tasks/petal_hush/completions'
LOG = Path(A.state['root']) / 'logs' / 'owui.log'
REAL = 'The garden kept a chair for you tonight.'
PROSE = ' '.join(f'and the lantern number {i} swings over the water while she tells you all of it.' for i in range(40))
FIRST = [('---', 'divider'), ('***', 'divider'), ('**', 'marker'), ('>', 'quote'), ('Line:', 'label'), ('—', 'divider'), ('🌸', 'emoji-only'),
         ('""', 'quote'), ('<voice name="nova">', 'tag')]


def said() -> str:
    return LOG.read_text(errors='replace') if LOG.exists() else ''


told: list = []  # every debug object the route answered


def live(body: dict) -> tuple[int, list, dict]:
    """a live ask → (status, her line at each step, the last word)"""
    st, lines, _ = A.lines('POST', DOOR, {**body, 'stream': True, 'debug': True})
    told.append((lines[-1] if lines else {}).get('debug'))
    return st, [x.get('text') or '' for x in lines if x.get('t') == 'line'], (lines[-1] if lines else {})


# a saved chat whose replies have a shape of their own (what Petal is shown, and mirrors)
chat = A.chat('a chat with a shape of its own', messages=[('user', 'tell me about the garden'),
                                                          ('assistant', '---\n\n**It waits.**\n\n> and the gate is open')])
REPLY = {'mode': 'reply', 'chat_id': chat['id'], 'message_id': chat['message_ids'][-1]}

try:
    for first, kind in FIRST:
        answer = f'{first}\n\n{REAL}\n\n{PROSE}'[:1139]
        A.model_knobs(whisper=answer)
        want = {'count': 1, 'kinds': {kind: 1}}
        st, steps, last = live(REPLY)
        dbg = last.get('debug') or {}
        S.eq(f'reply · live · first line {first!r}: her whisper is the next line, whole', (st, last.get('t'), last.get('whisper')), (200, 'done', REAL))
        S.true(f'reply · live · {first!r}: every step the start of it, nothing of the line passed over', steps and all(REAL.startswith(x) for x in steps),
               steps[:4])
        S.eq(f'reply · live · {first!r}: the debug numbers say it', dbg.get('passed_over'), want)
        S.true(f'reply · live · {first!r}: the model stopped at the end of her line', 0 < dbg.get('raw_chars', 0) < 150, dbg.get('raw_chars'))
        r = A.post(DOOR, {**REPLY, 'debug': True}).json or {}
        told.append(r.get('debug'))
        S.eq(f'reply · json · {first!r}: the same whisper, the same numbers', (r.get('whisper'), (r.get('debug') or {}).get('passed_over')), (REAL, want))

    # her open line, and her thumb's
    A.model_knobs(whisper=f'***\n\n**\n\n> *{REAL}*\n\n{PROSE}')
    st, steps, last = live({'mode': 'open'})
    S.eq('open · two of them, then a quote of hers: its look its own', (last.get('whisper'), last.get('quote'), last.get('marks')),
         (REAL, True, [[0, len(REAL), 'i']]))
    S.eq('open · both counted', (last.get('debug') or {}).get('passed_over'), {'count': 2, 'kinds': {'divider': 1, 'marker': 1}})
    st, steps, last = live({'mode': 'thumb', 'chat_id': chat['id'], 'message_id': chat['message_ids'][-1]})
    S.eq("thumb · her thumb's whisper, by the same rule", (st, last.get('whisper'), (last.get('debug') or {}).get('passed_over', {}).get('count')),
         (200, REAL, 2))

    # four at most
    A.model_knobs(whisper=f'---\n**\n>\n—\n{REAL}\n{PROSE}')
    st, steps, last = live(REPLY)
    S.eq('four passed over, then her line: taken', (last.get('whisper'), (last.get('debug') or {}).get('passed_over')),
         (REAL, {'count': 4, 'kinds': {'divider': 2, 'marker': 1, 'quote': 1}}))
    A.model_knobs(whisper=f'---\n**\n>\n—\n***\n{REAL}\n{PROSE}')
    st, steps, last = live(REPLY)
    dbg = last.get('debug') or {}
    S.eq('a fifth · no whisper, and why', (st, last.get('whisper'), last.get('reason'), steps), (200, None, 'no line with words (4 passed over)', []))
    S.true('a fifth · the model stopped there', 0 < dbg.get('raw_chars', 0) < 30, dbg.get('raw_chars'))
    r = A.post(DOOR, {**REPLY, 'debug': True}).json or {}
    S.eq('a fifth · as one JSON answer too', (r.get('whisper'), r.get('reason'), (r.get('debug') or {}).get('passed_over', {}).get('count')),
         (None, 'no line with words (4 passed over)', 4))

    # an ordinary whisper is as it was
    A.model_knobs(whisper=REAL)
    st, steps, last = live(REPLY)
    S.eq('an ordinary first line · as before, nothing passed over', (last.get('whisper'), (last.get('debug') or {}).get('passed_over')),
         (REAL, {'count': 0, 'kinds': {}}))
    A.model_knobs(whisper='🌸✨💗')
    st, steps, last = live(REPLY)
    S.eq('a whisper of emojis alone · still hers', last.get('whisper'), '🌸✨💗')
    S.true('the debug numbers · numbers and kinds only, never a word of hers', len(told) >= 20 and all(told)
           and not any(w in json.dumps(told, ensure_ascii=False) for w in ('garden', 'chair', 'lantern', '***', '🌸')), told[:1])
finally:
    A.model_knobs()

log = said()
S.true('the log · says what was passed over', ' · passed over 1 (divider)' in log and ' · passed over 4 (divider ×2, marker, quote)' in log
       and ' · passed over 1 (tag)' in log)
S.true("the log · never a word of hers or Petal's", 'kept a chair' not in log and 'lantern number' not in log)

sys.exit(S.done())

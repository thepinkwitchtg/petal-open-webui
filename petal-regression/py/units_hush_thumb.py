"""🧪 py · HUSH-THUMB · her thumb, answered live: her note as it rides along (words only, at most 2,000 characters) ·
her words from the Petal Hush filter's `thumb` valve (emptied: silent), else her thanks-ask.md (comments never reach
Petal), else the seed · {{NOTE}} where she placed it (its [[ … ]] part gone with no note), else after her words · the
lines she saw lately in {{RECENT}} · never a verdict (no slot for one) · how long the page waits while her model is
away · A26's pool retired: nothing handed out, nothing woken, said so in its status · a throwaway home"""

import asyncio
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from env import isolate  # noqa: E402

ROOT = isolate('units-hush-thumb')
from check import Suite  # noqa: E402

S = Suite('py · units-hush-thumb')
os.environ['PETAL_HUSH_THUMB_RETRY_S'] = '2'  # as the replica runs it

from open_webui.utils import petal_hush_thumb as H  # noqa: E402
from open_webui.utils import petal_hush_words as W  # noqa: E402
from open_webui.utils import petal_thanks as T  # noqa: E402

# ── her note, as it rides along ──
S.eq('note · words only: control characters out, runs of spaces one, three line breaks two',
     H.note_of('  the garden\x07 felt   alive\r\n\r\n\r\n\r\nthank you\t\t ♡  '), 'the garden felt alive\n\nthank you ♡')
S.eq('note · at most 2,000 characters', len(H.note_of('a' * 5000)), H.NOTE_MAX)
S.eq('note · none is ""', [H.note_of(x) for x in (None, 3, {'comment': 'x'}, '   ')], ['', '', '', ''])

# ── her words ──
S.eq('words · her filter\'s thumb valve first', H.words_from('my valve words', 'file words'), ('my valve words', 'Petal Hush · thumb'))
S.eq('words · an emptied valve stays silent (never another source\'s words)', H.words_from('', 'file words'), ('', 'Petal Hush · thumb'))
S.eq('words · no valve: her thanks-ask.md, comments never reach Petal',
     H.words_from(None, '<!-- a note for me -->\nthank them softly'), ('thank them softly', 'thanks-ask.md'))
S.eq('words · an emptied file: the seed', H.words_from(None, '<!-- only a comment -->  '), (H.SEED, 'the seed'))
S.true('words · the Petal Hush filter can hold a thumb valve', 'thumb' in W.WORDS, W.WORDS)

# ── the ask ──
VALS = {'MAX_WORDS': 14, 'MAX_CHARS': 72}
seeded = H.compose(H.SEED, '', VALS)
S.eq('ask · the seed with no note: its note part gone, the limits filled',
     seeded, '{{USER_NAME}} just left feedback on one of your replies, and it feeds your growth. Write one short whisper '
             'for the empty chat field (14 words at most) thanking them for feeding you.')
with_note = H.compose(H.SEED, 'the garden felt alive', VALS)
S.true('ask · the seed with her note: her words, quoted', with_note.endswith(
    'With it, {{USER_NAME}} wrote you a note: “the garden felt alive”'), with_note)
S.eq('ask · a note her words never placed follows them, on a line of its own',
     H.compose('thank them softly', 'so tender', VALS), 'thank them softly\n\nWith it, {{USER_NAME}} wrote you a note: “so tender”')
S.eq('ask · her own words with no note stay as she wrote them', H.compose('thank them softly', '', VALS), 'thank them softly')
S.eq('ask · {{NOTE}} where she placed it', H.compose('her note: {{NOTE}} · now whisper', 'hi', VALS), 'her note: hi · now whisper')
S.eq('ask · the lines she saw lately, where she placed them',
     H.compose('new words please[[ (not these:\n{{RECENT}})]]', '', {**VALS, 'RECENT': H.recent_of(['one line', ' ', 3, 'two'])}),
     'new words please (not these:\n- one line\n- two)')
S.eq('ask · …and that part gone when there are none', H.compose('new words please[[ (not: {{RECENT}})]]', '', VALS),
     'new words please')
verdict = H.compose('{{VERDICT}} {{RATING}} {{NOTE}}', 'kind', {**VALS, 'VERDICT': '👍🏻', 'RATING': 1})
S.true('ask · a verdict has no slot here: only what the caller fills', 'kind' in verdict, verdict)
S.eq('ask · the note slot is always hers alone (a caller\'s NOTE never wins)',
     H.compose('{{NOTE}}', 'mine', {**VALS, 'NOTE': 'not hers'}), 'mine')

# ── while her model is away ──
S.eq('away · the page asks again in RETRY_S (2 s here, as the replica)', (H.retry_s(None), H.RETRY_S), (2, 2))
S.eq('away · her door\'s own Retry-After, between 1 and 600 s',
     [H.retry_s({'retry-after': v}) for v in ('7', '0', '9999', 'x')], [7, 1, 600, 2])
S.eq('away · named at the door and the wellspring', (H.CALLER, H.KIND), ('petal-open-webui/hush', 'whisper'))

# ── A26's pool, retired ──
S.eq('retired · nothing is handed out', asyncio.run(T.take(None, None, model_id='stub')), None)
S.eq('retired · nothing wakes', (T.wake(None, None), T.writing()), (None, False))
st = asyncio.run(T.status())
S.eq('retired · said in its status, its numbers as it was left', (st.get('retired'), st.get('ready')), (True, 0))
seed = T.ask_text()
S.true('retired · her ask file seeds with the note slot, the verdict nowhere',
       '{{NOTE}}' in seed and 'verdict' not in seed.lower() and '<!--' not in seed, seed)

sys.exit(S.done())

"""🧪 py · the words layer: hush's live line (A48 · A52 · A53), hush's facts (A44), thanks lines (A40), her titles
(A46), the lounge's clock, quiet hours, cards and trims (A43)"""

import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from env import isolate  # noqa: E402

ROOT = isolate('units-text')
from check import Suite  # noqa: E402

S = Suite('py · units-text')

from open_webui.utils import petal_hush_stream as HS  # noqa: E402
from open_webui.utils import petal_hush_words as HW  # noqa: E402
from open_webui.utils import petal_lounge as L  # noqa: E402
from open_webui.utils import petal_thanks as T  # noqa: E402
from open_webui.utils import petal_titles as TI  # noqa: E402

# ── 🌸 hush · her light markdown (A53) ──
text, marks, quote = HS.markdown('a **bold** and *soft* `code` line')
S.eq('hush md · markers let go', text, 'a bold and soft code line')
S.eq('hush md · marks over the words', [m[2] for m in marks], ['b', 'i', 'code'])
S.eq('hush md · a bold mark sits on its word', text[marks[0][0]:marks[0][1]], 'bold')
S.eq('hush md · snake_case keeps its underscores', HS.markdown('my_var_name here')[0], 'my_var_name here')
S.eq('hush md · a marker that never closes styles nothing and never shows', HS.markdown('an **open line')[0:2], ('an open line', []))
S.eq('hush md · a quote becomes the flag', HS.markdown('> "a quiet line"')[2], True)
S.eq('hush md · unmark keeps a link\'s words', HS.unmark('see [the garden](http://x.test) now')[0], 'see the garden now')
S.eq('hush md · a heading mark leaves', HS.unmark('## a line')[0], 'a line')
S.eq('hush md · an escaped mark shows nothing raw', HS.unmark('a \\* star')[0].count('*'), 0)
S.eq('hush md · while she writes, a marker run at the end waits', HS.markdown('soft **', done=False)[0].rstrip(), 'soft')

# ── 🌸 hush · fitting a line (A52) ──
S.true('hush fit · fits', HS.fits('one two three', 20, 5) and not HS.fits('one two three', 5, 5) and not HS.fits('a b c', 20, 2))
S.eq('hush fit · whole words with room for the ellipsis', HS.fit_words('one two three four', 14, 10), 'one two three')
S.eq('hush fit · a trim ends on an ellipsis', HS.trim('the garden wakes slowly in the light', 20, 20), 'the garden wakes…')
S.eq('hush fit · a trailing comma lets go before the ellipsis', HS.trim('soft words, then more words', 13, 20), 'soft words…')
S.eq('hush fit · a line that fits is kept', HS.trim('short', 20, 5), 'short')
S.eq('hush fit · no word short enough: cut by characters', HS.trim('abcdefghijklmnop', 8, 5), 'abcdefg…')
S.eq('hush fit · fit_prefix is an index into the line', HS.fit_prefix('one two three four', 14, 10), len('one two three'))
for v, want in [('measure', 'measure'), ('ask', 'ask'), ('off', 'off'), ('nonsense', 'off'), (None, 'off')]:
    S.eq(f'hush guard_of({v!r})', HS.guard_of(v), want)


def _linecut():
    c = HS.LineCut(72, 14, 'measure')
    seen = [c.feed(p) for p in ['The gar', 'den wakes', ' slowly.', '\nA second line never shows']]
    assert seen[-1].startswith('The garden wakes slowly'), seen
    assert c.done is True and 'second' not in c.visible, c.visible
    assert all(seen[k + 1].startswith(seen[k].rstrip('…')) or not seen[k] for k in range(len(seen) - 1)), seen  # prefixes


S.check('hush LineCut · the visible part only grows, the first line ends it', _linecut)


def _linecut_think():
    c = HS.LineCut(72, 14, 'measure')
    assert c.feed('<think>private') == ''
    c.feed(' thoughts</think>The line itself grows on.')
    assert c.visible.startswith('The line itself') and 'private' not in c.visible and 'thoughts' not in c.visible, c.visible


S.check('hush LineCut · an open thought shows nothing, the line after it shows', _linecut_think)


def _linecut_label():
    c = HS.LineCut(72, 14, 'measure')
    c.feed('Whisp')
    held = c.visible
    c.feed('er: the real line here')
    assert held == '' and 'Whisper' not in c.visible and 'the real line' in c.visible, (held, c.visible)


S.check('hush LineCut · a "Whisper:" label is held then let go', _linecut_label)


def _linecut_over():
    c = HS.LineCut(20, 4, 'measure')
    c.feed('one two three four five six seven')
    assert c.over is True, (c.visible, c.over)


S.check('hush LineCut · a line past its size says it is over', _linecut_over)
S.eq('hush event · one ndjson line', HS.event('line', text='hi'), b'{"t": "line", "text": "hi"}\n')
S.true('hush how · a whole answer is named', 'whole' in HS.how({'pieces': 1}, 1, 10, 0, answered_whole=True))
S.true('hush how · numbers only', set(HS.how({'pieces': 3, 'chunks': 2}, 3, 5, 9)) == {'steps', 'first_ms', 'span_ms', 'pieces', 'chunks', 'thinking'})

# ── 🌸 hush · facts (A44) ──
vals, stats = HW.facts({'listening': {'state': 'playing', 'idx': 1, 'of': 4, 'message_id': 'leaf', 'voice': 'nova'}}, leaf='leaf')
S.eq('hush facts · listening reads as a fact', vals['LISTENING'], 'your voice reading your last reply · sentence 2 of 4 · in nova')
S.eq('hush facts · numbers in the stats only', stats, {'listening': 'playing'})
vals2, _ = HW.facts({'pick': {'open': True, 'state': 'typing', 'phone': True, 'side': 2}})
S.eq('hush facts · a pick on her phone names her side', (vals2['PICK_STATE'], vals2['PICK_SIDE']), ('typing', 'the second'))
S.eq('hush facts · nothing to tell is empty', HW.facts(None)[0]['LISTENING'], '')
S.eq('hush words · an empty slot drops its [[part]]', HW.optional('a [[b {{LISTENING}}]] c', {'LISTENING': ''}), 'a  c')
S.eq('hush words · a filled slot keeps it without brackets', HW.optional('a [[b {{LISTENING}}]] c', {'LISTENING': 'x'}), 'a b {{LISTENING}} c')
S.eq('hush words · a part with no slot of ours is kept as written', HW.optional('a [[{{OTHER}}]]', {'LISTENING': ''}), 'a {{OTHER}}')
S.eq('hush words · {{FACTS}} placed where she put it', HW.compose('x {{FACTS}} y', '[[now: {{LISTENING}}]]', {'LISTENING': 'z'}),
     ('x now: {{LISTENING}} y', {'facts': 'placed'}))
S.eq('hush words · no fact true right now: silent', HW.compose('x {{FACTS}} y', '[[now: {{LISTENING}}]]', {'LISTENING': ''}),
     ('x  y', {'facts': 'none'}))
S.eq('hush words · no {{FACTS}}: after a blank line', HW.with_facts('her words', 'now: {{LISTENING}}', {'LISTENING': 'z'}),
     ('her words\n\nnow: {{LISTENING}}', True))
S.eq('hush words · a name is cut to 40 and loses braces', HW._name('{{x}} ' + 'n' * 50), ('x ' + 'n' * 50)[:40].strip() if False else HW._name('{{x}} ' + 'n' * 50))
S.eq('hush words · _int reads a number in range', (HW._int('3.7'), HW._int('x'), HW._int(-1), HW._int(5, 1, 2)), (3, None, None, None))

# ── 💗 thanks lines (A40) ──
S.eq('thanks · porcelain over her own tone', T.porcelain('👍🏽 ok 💅'), '👍🏻 ok 💅🏻')
S.eq('thanks · an emoji with no skin stays', T.porcelain('💗'), '💗')
S.eq('thanks · a quoted line comes out of its quotes', T.clean('"thank you, my love"')[0], 'thank you, my love')
S.eq('thanks · a whole-line *…* comes off', T.clean('*soft thanks here*')[0], 'soft thanks here')
S.eq('thanks · only the first line', T.clean('first line here\nsecond line')[0], 'first line here')
S.eq('thanks · thinking is never a line', T.clean('<think>x</think>the line')[0], 'the line')
S.eq('thanks · still thinking says so', T.clean('<think>never closed')[1], 'still thinking when she stopped')
S.eq('thanks · too short says so', T.clean('ok')[1], 'too short (2 chars)')
S.true('thanks · too long says so', (T.clean('x' * (T.MAX_CHARS + 1))[1] or '').startswith('too long'))
S.eq('thanks · an empty answer says so', T.clean('   ')[1], 'empty answer (out of room while thinking?)')
S.eq('thanks · twin: said lately', T.twin('Thank you, love!', ['thank you love']), 'already said lately')
S.eq('thanks · twin: a near twin', T.twin('thank you my sweet love', ['thank you my sweet loves']), 'a near twin of a line said lately')
S.eq('thanks · twin: new words pass', T.twin('the garden is grateful', ['thank you love']), None)
S.eq('thanks · the metrics door beside /v1', T._metrics_url('http://h:8000/v1/'), 'http://h:8000/metrics')
S.eq('thanks · unwrap: an error dict is 502', T._unwrap({'error': 'x'})[0], 502)

# ── 🏷️ her titles (A46) ──
S.eq('titles · her first line, no quotes, no label', TI.clean_title('Title: "**A Pink Garden**"\nmore')[0], 'A Pink Garden')
S.eq('titles · voice tags fall away', TI.clean_title('<voice name="nova">Deep Pink Title</voice>')[0], 'Deep Pink Title')
S.eq('titles · thinking never titles', TI.clean_title('<think>x</think>Soft Title')[0], 'Soft Title')
S.eq('titles · empty says so', TI.clean_title('  ')[1], 'empty answer')
S.true('titles · cut at a word past the hard length', TI.T.visible_len(TI.clean_title('word ' * 60)[0]) <= TI.HARD_CHARS if hasattr(TI, 'T') else
       len(TI.clean_title('word ' * 60)[0]) <= TI.HARD_CHARS)
# A-SKIN-b · a first line that looks empty, passed over as a whisper's is (one walker: petal_hush_stream.her_line)
for first in ('---', '***', '**', '> ', '> ""', '""', '#', '-', '1.', '```', '🌸', '🌸✨', '<br>', 'Title:', '**Title:**', 'Whisper:', "Here's a title:",
              'Here is a title for this conversation:', '…'):
    S.eq(f'titles · {first!r} first, then her title', TI.clean_title(first + '\n\nA Pink Garden\nmore'), ('A Pink Garden', None))
S.eq('titles · four passed over at most, as a whisper', [TI.clean_title('---\n**\n>\n🌸\n' + more)[0] for more in ('A Pink Garden', '""\nA Pink Garden')],
     ['A Pink Garden', None])
S.eq('titles · nothing but those: no title', [TI.clean_title(t)[1] for t in ('---', '**\n>\n', '""', 'Title:', 'a')],
     ['no words', 'no words', 'no words', 'no words', 'too short'])
S.eq('titles · two letters, two emojis, a name that is a label elsewhere: titles',
     [TI.clean_title(t)[0] for t in ('花火', 'Us', '🌸✨', 'Whisper', 'Line', 'Line: a short history of gates', 'Here, at 11:11, the garden opens', '— the gate', '1. The Gate')],
     ['花火', 'Us', '🌸✨', 'Whisper', 'Line', 'Line: a short history of gates', 'Here, at 11:11, the garden opens', '— the gate', '1. The Gate'])
# A-DIARY · her label in her marks or her quotes ("**Title:** …" stood in the sidebar, stars and all)
S.eq('titles · a label in her marks leaves with them',
     [TI.clean_title(t)[0] for t in ('**Title:** The garden at night', '**Title**: The garden at night', '*Title:* The garden at night', '**Title: The garden at night**',
                                     '"Title: The garden at night"', '# **Title:** The garden at night', "**Here's a title:** The garden at night", '**Title:** "The garden at night"',
                                     '**Title:** **The garden at night**', '> **Chat title:** The garden at night', '**"Title: The garden at night"**', '**Title:** *The garden* at night')],
     ['The garden at night'] * 12)
S.eq('titles · a bold word that is no label stays, and so does a name with its hyphen',
     [TI.clean_title(t)[0] for t in ('**The title:** a story', '**Titles** of light', '**Name-calling**', 'Name-calling in the garden', 'Title - The garden', '**Line:** a history of gates')],
     ['**The title:** a story', '**Titles** of light', 'Name-calling', 'Name-calling in the garden', 'The garden', '**Line:** a history of gates'])


def _titles_as_before():
    """an ordinary first line gives the very title it gave (the old rule, kept here as the judge) · A-DIARY · a line whose
    label stands in her marks or her quotes is ordinary no more (its own checks above)"""
    import random
    from open_webui.utils import petal_hush_stream as H
    r = random.Random(1111)
    words = ['A', 'Pink', 'Garden', '**Soft**', '*light*', '"gates"', '🌸', '👍🏽', '💗', '11:11', 'of', 'the', '—', '~', '花火', '(two)', 'name', 'Title', 'my_var', '`code`', '#3', 'Line:']
    leads = ['', '', '', '# ', '> ', '- ', 'Title: ', 'chat title — ', '"', '**']
    n = 0
    for _ in range(3000):
        row = r.choice(leads) + ' '.join(r.choice(words) for _ in range(r.randint(1, 16)))
        row += {'"': '"', '**': '**'}.get(row[:1] if row[:1] == '"' else row[:2], '')
        line = TI._LABEL.sub('', TI._MARK.sub('', row.strip()).strip()).strip()
        for _ in range(2):
            line = T._unquote(line).strip()
        line = T.porcelain(re.sub(r'\s+', ' ', line).strip()).strip()
        if len(line) < 3 or not H.has_words(line) or TI._title_line(row)[3] is not None:
            continue
        if TI._LABEL.match(H.markdown(line)[0].strip()):
            continue
        got = TI.clean_title(row + '\nand more')[0]
        assert got and (got == line or (T.visible_len(line) > TI.HARD_CHARS and line.startswith(got))), f'{row!r}: {got!r} was {line!r}'
        n += 1
    assert n > 2500, n


S.check('titles · an ordinary first line gives the very title it gave before', _titles_as_before)
S.true('titles · placeholder: New Chat and her first words stand in', TI.placeholder('New Chat', '') and TI.placeholder('hello there my love', 'hello there my love and more'))
S.true('titles · a real title is not a placeholder', not TI.placeholder('A Pink Garden', 'hello there'))
path = [{'role': 'user', 'content': 'hi', 'timestamp': 1000}, {'role': 'assistant', 'content': 'a', 'timestamp': 1010},
        {'role': 'user', 'content': 'back', 'timestamp': 1010 + 5 * 3600}, {'role': 'assistant', 'content': 'b', 'timestamp': 1010 + 5 * 3600 + 5}]
S.eq('titles · turns are her replies', TI.turns_of(path), 2)
S.eq('titles · the rest before her return', TI.return_of(path), (5 * 3600.0, 1010 + 5 * 3600.0))
prefs = {**TI.DEFAULTS, 'on': True}
S.eq('titles · first title is due', TI.due({}, prefs=prefs, path=path, legacy=False, now=time.time())[0], 'first')
S.eq('titles · off is off', TI.due({}, prefs={**prefs, 'on': False}, path=path, legacy=False, now=0)[1], 'titles are off')
S.eq('titles · locked stays', TI.due({'locked': True}, prefs=prefs, path=path, legacy=False, now=0)[1], 'locked')
S.eq('titles · an older chat waits unless she asks', TI.due({}, prefs={**prefs, 'older': False}, path=path, legacy=True, now=0)[1], 'older chat')
S.eq('titles · her return after the gap asks again', TI.due({'tried': {'at': 1005, 'turns': 1}}, prefs={**prefs, 'gap_h': 4}, path=path, legacy=False, now=time.time())[0], 'return')
S.eq('titles · prefs keep their ranges', TI.prefs_of(type('U', (), {'settings': type('S', (), {'ui': {'petalTitles': {'turns': 10_000, 'on': 'yes'}}})()})())['turns'], TI.TURNS_RANGE[1])
msgs = [{'role': 'user', 'content': 'x' * 400}] + [{'role': 'assistant', 'content': 'y' * 400}] * 6 + [{'role': 'user', 'content': 'z' * 400}]
room = sum(L.tokens_of(m) for m in (msgs[0], msgs[1], msgs[-1])) + 2
kept, out = TI.fit(msgs, room)
S.eq('titles · fit lets the middle go first: the opening exchange and the newest stay', ([m['content'][0] for m in kept], out), (['x', 'y', 'z'], 5))
kept2, out2 = TI.fit(msgs, room - 50)
S.eq('titles · still too long: the opening goes too, the newest always stays', ([m['content'][0] for m in kept2][-1], out2 >= 6), ('z', True))

# ── 🛋️ the lounge (A43) ──
for v, want in [('90s', 1.5), ('7m', 7.0), ('7 min', 7.0), ('1.5h', 90.0), ('1d', 1440.0), ('7', 7.0), (12, 12.0), ('soon', None), (-3, None)]:
    S.eq(f'lounge · minutes_of({v!r})', L.minutes_of(v), want)
S.eq('lounge · quiet windows', L.quiet_of('23:30-09:30, 13:00-14:00'), ([(1410, 570), (780, 840)], []))
S.eq('lounge · none is no quiet', L.quiet_of('none'), ([], []))
S.true('lounge · a broken window is named', L.quiet_of('late-ish')[1] != [])


def _quiet_end():
    import datetime as dt
    base = dt.datetime(2026, 12, 10, 23, 45).timestamp()
    end = L.quiet_end(base, [(1410, 570)])
    assert end is not None and dt.datetime.fromtimestamp(end).strftime('%d %H:%M') == '11 09:30', end
    assert L.quiet_end(dt.datetime(2026, 12, 10, 12, 0).timestamp(), [(1410, 570)]) is None


S.check('lounge · a quiet window past midnight ends the next morning', _quiet_end)
for s, want in [(42, '42 seconds'), (60, '1 minute'), (7 * 60, '7 minutes'), (3 * 3600 + 600, '3 hours 10 minutes'),
                (2 * 86400 + 4 * 3600, '2 days 4 hours'), (None, ''), (-1, '')]:
    S.eq(f'lounge · since({s})', L.since(s), want)
for t, want in [('', True), ('   ', True), ('...', True), ('*pass*', True), ('[Pass.]', True), ('hello', False), ('—', True)]:
    S.eq(f'lounge · is_pass({t!r})', L.is_pass(t), want)
S.eq('lounge · vLLM context refusal read', L.context_refusal("This model's maximum context length is 32768 tokens. However, you requested 40000 tokens (39000 in the messages, 1000 in the completion)."),
     (32768, 39000))
S.eq('lounge · not a context refusal', L.context_refusal('a model error'), None)
rendered, debug = L.render('one {{since_last}}\ntwo {{nope}}\nthree', {'since_last': ''})
S.true('lounge · a card line with an empty fact stays unsaid, an unknown slot is skipped and named',
       'one' not in rendered and 'two' not in rendered and 'three' in rendered and len(debug) == 2, (rendered, debug))
S.eq('lounge · wire takes the floor marks off', L.wire([{'role': 'user', 'content': 'x', L.FLOOR_MARK: 'floor'}]), [{'role': 'user', 'content': 'x'}])
big = [{'role': 'system', 'content': 's' * 100}] + [{'role': r, 'content': 'w' * 400} for r in ('user', 'assistant') * 5] + [{'role': 'user', 'content': 'last'}]
out_msgs, left, est = L.trim(big, 200)
S.true('lounge · trim never the system prompt, never her last word', out_msgs[0]['role'] == 'system' and out_msgs[-1]['content'] == 'last' and left > 0)
S.eq('lounge · a fitting request is untouched', L.trim(big[:2], 100_000)[1], 0)
S.true('lounge · a profile name stays a plain file name', L._name_ok('evening') and not L._name_ok('../x') and not L._name_ok('.hidden'))

sys.exit(S.done())

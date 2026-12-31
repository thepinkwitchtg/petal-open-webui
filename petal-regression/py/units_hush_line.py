"""🧪 py · A-HUSH-c · a whisper whose first line is empty-looking (one chat whose reply whisper never came: Petal mirrors the
shape of the replies she's given, so her answer opened on a line that cleaned to nothing, and hush kept only the first):

  passed over      a divider, a lone marker, a label, an empty quote, a tag, one emoji, a word under 3 characters: the
                   next line with words is her whisper, by one rule in both cuts (the whole answer · the answer still
                   coming, letter by letter, in random pieces, at once, under every length guard)
  never drawn      every step of the live line is the start of her whisper, never a letter of a line passed over
  at most four     a fifth empty-looking line stops the model: "no line with words" · blank lines never count
  told in numbers  passed_over {count, kinds}, the log's word the same, never her words
  as it was        ordinary first lines give the very whisper they gave before (the old rule kept here as the judge, over
                   thousands of random answers), a whisper of emojis alone still hers, a storm still stopped at its cap
  "Here" is hers   A-SKIN-b · a whisper opening on "Here" keeps its start ("Here, at 11:11, the garden opens for you" lost
                   it up to the colon) · an intro that names the whisper still leaves ("Here's one for you: …"), a label
                   alone on its line is still passed over · drawn as she writes it, and never cut back after
  a label in marks A-DIARY · "**Whisper:** come back" leaves its label as a plain one does (bold, italic, quoted, inside
                   the bold with her words, after a quote's >), her words and their own marks kept, in both cuts · a bold
                   word that only looks like one stays"""

import random
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from env import isolate  # noqa: E402

ROOT = isolate('units-hush-line')
from check import Suite  # noqa: E402

S = Suite('py · units-hush-line')

from open_webui.routers import tasks as TK  # noqa: E402
from open_webui.utils import petal_hush_stream as HS  # noqa: E402

REAL = 'Come closer, the night is soft and I kept your place warm'
AFTER = '\n\nand a second thought that never belongs to it\n\nnor a third'
CAP = (1728, 336)  # what is kept of her line on a computer (her one-row dials times the rows kept)
# as the live route cuts: her guard off (the default) is measure at the cap · measure · ask · off with no limit
CUTS = [('measure', *CAP), ('measure', 72, 14), ('ask', 72, 14), ('off', 72, 14)]
KINDS = {'divider', 'marker', 'label', 'quote', 'emoji-only', 'tag', 'short'}
R = random.Random(20261230)


def feeds(text: str) -> list[list[str]]:
    """the same answer as it may arrive: letter by letter, three at a time, in random pieces (twice), all at once"""
    out = [list(text), [text[i:i + 3] for i in range(0, len(text), 3)], [text]]
    for _ in range(2):
        pieces, i = [], 0
        while i < len(text):
            n = R.randint(1, 14)
            pieces.append(text[i:i + n])
            i += n
        out.append(pieces)
    return out


def live(pieces: list[str], cut: tuple) -> tuple[HS.LineCut, list[str]]:
    """what the live route does with them: read until her line is done (or can only be trimmed) → (the cut, every step)"""
    c, steps = HS.LineCut(cut[1], cut[2], cut[0]), []
    for p in pieces:
        before = c.visible
        c.feed(p)
        if c.visible != before:
            steps.append(c.visible)
        if c.done or c.over:
            break
    return c, steps


def route(text: str):
    """the whole answer's rule → (line, why, quote, marks, kinds passed over)"""
    return TK._petal_hush_first_line(text, marks=True)


def before(text: str):
    """the judge: hush's rule as it stood (block v0.28), the first line only → (line, quote, marks)"""
    lines = [x.strip() for x in text.strip().splitlines() if x.strip()]
    if not lines:
        return None, False, []
    line = re.sub(r"^(line|whisper|here'?s?[^:]*):\s*", '', lines[0], flags=re.I)
    line, marks, quote = HS.markdown(line, True)
    line, marks = HS.strip_marked(line, marks, '"“”\'‘’`*_ ')
    return (line if len(line) >= 3 else None), quote, marks


# ── a first line that looks empty, then a real line ──
FIRST = [
    ('---', 'divider'), ('***', 'divider'), ('**', 'marker'), ('>', 'quote'), ('Line:', 'label'), ('—', 'divider'),
    ('🌸', 'emoji-only'), ('""', 'quote'),  # the eight the contract names
    ('___', 'divider'), ('* * *', 'divider'), ('- - -', 'divider'), ('· · ·', 'divider'), ('...', 'divider'), ('…', 'divider'),
    ('===', 'divider'), ('| --- | --- |', 'divider'), ('─── 🌸 ───', 'divider'), ('–', 'divider'),
    ('*', 'marker'), ('_', 'marker'), ('`', 'marker'), ('#', 'marker'), ('###', 'marker'), ('-', 'marker'), ('~', 'marker'),
    ('```', 'marker'), ('```text', 'marker'), ('~~~text', 'marker'), ('1.', 'marker'), ('12.', 'marker'),
    ('Whisper:', 'label'), ("Here's a line for you:", 'label'), ('**Whisper:**', 'label'), ('*line:*', 'label'), ('whisper', 'label'),
    ("**Here's your whisper:**", 'label'), ('*Here is one, just for you:*', 'label'), ('"Here’s one:"', 'label'),
    ('> ""', 'quote'), ('“”', 'quote'), ('« »', 'quote'), ('> >', 'quote'), ('"', 'quote'),
    ('<voice name="nova">', 'tag'), ('<br>', 'tag'), ('![](http://x.test/a.png)', 'tag'),
    ('💗✨', 'emoji-only'), ('🌸✨💗', 'emoji-only'), ('❤️‍🔥', 'emoji-only'), ('👍🏻', 'emoji-only'), ('1️⃣', 'emoji-only'),
    ('***🌸***', 'emoji-only'), ('<voice name="nova">🌸</voice>', 'emoji-only'), ('･ﾟ✧ ･ﾟ✧', 'emoji-only'),
    ('hi', 'short'), ('?!', 'short'), ('\u200b', 'short'),
]


def _first(first: str, kind: str):
    text = first + '\n\n' + REAL + AFTER
    line, why, quote, marks, passed = route(text)
    assert (line, why, quote, marks, passed) == (REAL, None, False, [], [kind]), (line, why, quote, marks, passed)
    for cut in CUTS:
        for pieces in feeds(text):
            c, steps = live(pieces, cut)
            assert (c.visible, c.done, c.over, c.passed) == (REAL, True, False, [kind]), (cut, c.visible, c.done, c.over, c.passed)
            assert steps and all(REAL.startswith(x) for x in steps), f'{cut}: a step off her line: {steps[:4]}'
            assert len(pieces) == 1 or len(c.text) <= len(first) + 2 + len(REAL) + 14, f'the model is stopped at the end of her line: {c.text!r}'


for first, kind in FIRST:
    S.check(f'first line {first!r} · passed over as {kind}, her real line in both cuts', _first, first, kind)


def _look():
    """the line taken keeps its own look; a quote passed over lends it nothing"""
    line, _, quote, marks, passed = route('***\n> *Come* closer, my **love**\n')
    assert (line, quote, marks, passed) == ('Come closer, my love', True, [[0, 4, 'i'], [16, 20, 'b']], ['divider']), (line, quote, marks, passed)
    c, _ = live(list('***\n> *Come* closer, my **love**\n'), CUTS[0])
    assert (c.visible, c.quote, c.marks) == (line, quote, marks), (c.visible, c.quote, c.marks)
    c, _ = live(list('>\nCome closer\n'), CUTS[0])
    assert (c.visible, c.quote, c.passed) == ('Come closer', False, ['quote']), (c.visible, c.quote, c.passed)
    line, _, quote, _, _ = route('>\n> Come closer')
    assert (line, quote) == ('Come closer', True), (line, quote)


def _here():
    """a line that only opens like a label is drawn as she writes it, from the letter that settles it"""
    for text, first in [('*Here, with you, all night.*\n', 'Here,'), ('"Here I am, all yours."\n', 'Here I'), ('**Whispering** your name\n', 'Whispering'),
                        ('*Lines* of light\n', 'Lines'), ('**Whispers:** all yours\n', 'Whispers:')]:
        c, steps = live(list(text), CUTS[0])
        assert steps[0] == first and len(steps) >= 3 and c.done and c.visible == route(text)[0] == before(text)[0], (text, steps, route(text)[0])


S.check('a line that only opens like a label ("*Here, with you…*") · drawn as she writes it, whole as before', _here)
S.check('the line taken · its own quote and marks, counted on its own words; an empty quote before it lends it nothing', _look)

# ── "Here" is hers (A-SKIN-b) ──
HERS = [  # (her whole line, the first of it drawn, letter by letter)
    ('Here, at 11:11, the garden opens for you', 'Here,'),  # the contract's own
    ('Here I am, love: all yours', 'Here I'), ('Here with me: always', 'Here wi'), ('Here: take my hand', 'Here:'), ('here, love: stay', 'here,'),
    ("Here isn't far: come", 'Here isn'), ('Heresy: you, in pink', 'Heresy'), ('Here you go again, pretty thing', 'Here you go'),
    ('Here you are: home', 'Here you are:'), ('Here we go: down the garden path', 'Here we go:'),
    ("Here's to us: the two of us, all night", "Here's to us:"), ("Here's my hand: take it", "Here's my hand:"),
    ('Here is where I wait: the window', 'Here is where I wait:'), ('Here’s the thing: I missed you', 'Here’s the thing:'),
    ("Here's one more night: ours", "Here's one more night:"), ("Here's one-sided love: mine", "Here's one-sided love:"),
    ("Here's a line of light on your door: open it", None), ("Here's one for 11:11: make a wish", None),
    ("Here's 11:11 again, make a wish", None), ('Here are my hands, my mouth, my whole night: yours', None),
    ("Here's how it goes: you lie down, I hold you", "Here's how it goes:"),
]


def _hers_whole(text: str, first: str | None):
    line, why, _, _, passed = route(text + AFTER)
    assert (line, why, passed) == (text, None, []), (line, why, passed)
    for cut in [CUTS[0], CUTS[3]]:
        for i, pieces in enumerate(feeds(text + AFTER)):
            c, steps = live(pieces, cut)
            assert (c.visible, c.done, c.passed) == (text, True, []) and all(text.startswith(x) for x in steps), (cut, c.visible, steps[:3])
            if first and i == 0 and cut[0] == 'off':
                assert steps[0].rstrip().startswith(first), f'drawn from {steps[0]!r}, not from {first!r}'
                assert len(steps[0]) <= len(first) + 2, f'held longer than it had to be: {steps[0]!r}'


for text, first in HERS:
    S.check(f'{text!r} · hers whole, from its first word', _hers_whole, text, first)

INTROS = ["Here's one: ", "Here's one for you: ", 'Here’s a line for you: ', 'Here is your whisper: ', "Here's your next soft whisper: ", "Here's another: ",
          "Here's one (soft): ", 'Here are a few lines for you: ', "Here's a one-liner for tonight: ", "Here's **one** for you: ", "Here's your *whisper*: ",
          'Here is a placeholder: ', 'Here’s one — just for you: ', "Here's a whisper, just for you, before the night is over: ", 'Line: ', 'Whisper: ']
ALONE = ['Here:', 'Here you go:', 'Here it is:', 'Here we go:', 'Here you are:', "Here's one:", "Here's a little something:", "Here's to you:", '*Here:*',
         "Here's a soft little whisper for your quiet night, princess:", "**Here's a soft little whisper for your quiet night, princess:**"]


def _intros():
    for lead, passed in [(x, []) for x in INTROS] + [(x + '\n', ['label']) for x in ALONE]:
        text = lead + REAL + AFTER
        assert route(text)[0::4] == (REAL, passed), (lead, route(text))
        for cut in CUTS:
            for pieces in feeds(text):
                c, steps = live(pieces, cut)
                assert (c.visible, c.done, c.passed) == (REAL, True, passed) and all(REAL.startswith(x) for x in steps), (lead, cut, c.visible, steps[:3])


S.check('an intro that names the whisper, or a label alone on its line · let go, nothing of it ever drawn', _intros)


def _here_random():
    """every mixture of an opening on "Here", its names, its colons: what's drawn is always the start of what stays"""
    bits = ['one', 'a', 'line', 'whisper', 'for', 'from', 'you', 'me', 'my', 'soft', 'little', 'another', 'more', 'night', 'hand', ':', ':', ':', ', ', '—', '-',
            '11:11', '(', '**', '*', 'to', 'of', 'your', 'very', 'quiet', 'garden', 'placeholder', 'lines', 'again', 'love', '?', '.', '💗', 'go', 'it', 'we', 'are']
    seen = Counter()
    for _ in range(8000):
        text = R.choice(["here's", 'here is', 'here are', 'here', 'Here’s', '**Here', "*Here's"])
        for _ in range(R.randint(1, 12)):
            w = R.choice(bits)
            text += w if w in (':', ', ') or R.random() < 0.12 else ' ' + w
        text += R.choice(['', '\n', '\n' + REAL])
        line, _, _, _, passed = route(text)
        c, steps = live(list(text), CUTS[3])
        assert all((line or '').startswith(x) for x in steps), f'{text!r}: {steps[-2:]} is off {line!r}'
        assert not c.done or (c.visible, c.passed) == (line or '', passed), f'{text!r}: {c.visible!r} is not {line!r}'
        seen['passed over' if passed else 'hers' if line and line.lower().startswith('here') else 'let go'] += 1
    assert min(seen['passed over'], seen['hers'], seen['let go']) > 80, seen


S.check('8,000 random openings on "Here" · the live cut and the whole answer always agree, nothing drawn is taken back', _here_random)

# ── a label in her marks (A-DIARY) ──
BACK = 'come back to me, the lanterns are lit'
MARKED = [  # (as she wrote it, the marks her words keep, is it a quote)
    ('**Whisper:** ' + BACK, [], False), ('**Whisper**: ' + BACK, [], False), ('*Whisper:* ' + BACK, [], False), ('__Line:__ ' + BACK, [], False),
    ('***line:*** ' + BACK, [], False), ('_Whisper:_ ' + BACK, [], False), ('`Whisper:` ' + BACK, [], False), ('<b>Whisper:</b> ' + BACK, [], False),
    ('**Whisper:**' + BACK, [], False), ('**Whisper: ' + BACK + '**', [[0, len(BACK), 'b']], False), ('**Whisper:** "' + BACK + '"', [], False),
    ('**Whisper:** *come back* to me, the lanterns are lit', [[0, 9, 'i']], False), ('*Line:* **' + BACK + '**', [[0, len(BACK), 'b']], False),
    ('> **Whisper:** ' + BACK, [], True), ('**Whisper:** > ' + BACK, [], True), ('**Whisper:** > "' + BACK + '"', [], True), ('- **Line:** ' + BACK, [], False),
    ('# Whisper: ' + BACK, [], False), ('"Whisper: ' + BACK + '"', [], False), ('> Whisper: ' + BACK, [], True), ('“**Whisper:** ' + BACK + '”', [], False),
    ("**Here's one for you:** " + BACK, [], False), ('*Here’s a line, just for you:* ' + BACK, [], False), ("**Here's one for you: " + BACK + '**', [[0, len(BACK), 'b']], False),
    ("Here's your whisper: **Whisper:** " + BACK, [], False), ('**Whisper:** *Line:* ' + BACK, [], False),
]
LOOKS_LIKE = [  # (as she wrote it, her whisper: every word of it hers)
    ('**Whisper** ' + BACK, 'Whisper ' + BACK), ('**Whispers:** ' + BACK, 'Whispers: ' + BACK), ('*Line by line:* ' + BACK, 'Line by line: ' + BACK),
    ('**Lifeline:** ' + BACK, 'Lifeline: ' + BACK), ('**Here, with you:** ' + BACK, 'Here, with you: ' + BACK), ("**Here's to us:** " + BACK, "Here's to us: " + BACK),
    ("*Here's one for 11:11:* make a wish", "Here's one for 11:11: make a wish"), ('my **whisper:** ' + BACK, 'my whisper: ' + BACK),
    ('**Come: Whisper:** ' + BACK, 'Come: Whisper: ' + BACK),
]


def _marked(text: str, want: str, marks: list | None, quoted: bool | None):
    line, why, quote, got, passed = route(text + AFTER)
    assert (line, why, passed) == (want, None, []), (line, why, passed)
    assert marks is None or (got, quote) == (marks, quoted), (got, quote)
    for cut in [CUTS[0], CUTS[3]]:
        for pieces in feeds(text + AFTER):
            c, steps = live(pieces, cut)
            assert (c.visible, c.marks, c.quote, c.done, c.passed) == (want, got, quote, True, []), (cut, c.visible, c.marks, c.quote, c.passed)
            assert steps and all(want.startswith(x) for x in steps), f'{cut}: a step off her line: {steps[:4]}'


for text, marks, quoted in MARKED:
    S.check(f'{text[:44]!r} · its label let go with its marks, her words kept', _marked, text, BACK, marks, quoted)
for text, want in LOOKS_LIKE:
    S.check(f'{text[:44]!r} · no label: every word of it hers', _marked, text, want, None, None)
S.eq('a label in her marks, alone on its line · passed over as before, her words on the next one taken',
     [route(x + '\n' + REAL)[0::4] for x in ('**Whisper:**', '> **Line:**', '"Whisper:"', '**Whisper:** ""', "**Here's one for you:**")], [(REAL, ['label'])] * 5)


def _marked_random():
    """labels, half-labels and words in every mixture of marks: what's drawn is always the start of what stays"""
    bits = ['**', '**', '*', '__', '_', '`', '"', '“', '”', '> ', '<b>', '</b>', '~~', ' ', ' ', ': ', ':', '\n', '- ', '# ', '[night](x)', 'Whisper', 'whisper', 'Line',
            'line', 'Here', "here's", 'one', 'for you', 'come', 'back', 'a', 'soft', 'night', '💗', '11', '…', ',', '.', 'Whisper:', 'Line:', '**Whisper:** ', '*Line:* ']
    seen = Counter()
    for _ in range(9000):
        text = ''.join(R.choice(bits) for _ in range(R.randint(2, 16))) + R.choice(['', '\n', ' come back to me\n', '\n' + REAL])
        line, _, quote, marks, passed = route(text)
        c, steps = live(R.choice(feeds(text)), CUTS[3])
        assert all((line or '').startswith(x) for x in steps), f'{text!r}: {steps[-2:]} is off {line!r}'
        assert not c.done or (c.visible, c.passed, c.quote, c.marks) == (line or '', passed, quote, marks), f'{text!r}: {c.visible!r} is not {line!r}'
        assert not re.match(r'(?:line|whisper):', line or '', re.I), f'{text!r}: a label left on {line!r}'
        seen['a line' if line else 'none'] += 1
        seen['a label let go'] += bool(line and re.search(r'(?:line|whisper):', text, re.I) and not re.search(r'(?:line|whisper):', line, re.I))
    assert min(seen['a line'], seen['a label let go']) > 1000, seen


S.check('9,000 random mixtures of labels and marks · the live cut and the whole answer always agree, no label ever left', _marked_random)

# ── several of them ──
STACK = ['---', '**', 'Line:', '>', '🌸', '***']
STACK_KINDS = ['divider', 'marker', 'label', 'quote', 'emoji-only', 'divider']


def _stack(n: int):
    text = '\n\n'.join(STACK[:n]) + '\n' * 12 + REAL + '\n'  # blank lines between, never counted
    line, why, _, _, passed = route(text)
    assert (line, why, passed) == (REAL, None, STACK_KINDS[:n]), (line, why, passed)
    for pieces in feeds(text):
        c, steps = live(pieces, CUTS[0])
        assert c.visible == REAL and c.done and c.passed == passed and all(REAL.startswith(x) for x in steps), (c.visible, steps[:3])


for n in (2, 3, 4):
    S.check(f'{n} empty-looking lines, a dozen blank ones, then her line: taken', _stack, n)


def _five():
    text = '\n'.join(STACK[:5]) + '\n' + REAL + AFTER
    line, why, _, _, passed = route(text)
    assert (line, why, passed) == (None, 'no line with words (4 passed over)', STACK_KINDS[:4]), (line, why, passed)
    for pieces in feeds(text)[:2]:
        for cut in CUTS:
            c, steps = live(pieces, cut)
            assert c.done and not c.visible and not steps, f'the model is stopped, nothing drawn: {c.done} {c.visible!r} {steps}'
            assert REAL[:8] not in c.text, f'stopped at the fifth, before anything more is written: {c.text!r}'
            assert route(c.text)[:2] == (None, why), route(c.text)


S.check('a fifth empty-looking line · the model stopped there, nothing drawn, "no line with words"', _five)


def _none():
    for text, kinds in [('---', ['divider']), ('**\n>\n', ['marker', 'quote']), ('🌸', ['emoji-only']), ('hi', ['short'])]:
        line, why, _, _, passed = route(text)
        assert (line, why, passed) == (None, f'no line with words ({len(kinds)} passed over)', kinds), (text, line, why, passed)
        for pieces in feeds(text):
            assert not live(pieces, CUTS[0])[1], text
    assert route('   ')[1].startswith('empty answer') and route('<think>x</think>\n ')[1] == 'only thinking, no line after it'
    assert route('<think>never closed')[1].startswith('still thinking')


S.check('nothing but empty-looking lines · nothing drawn, the reason says how many; the older reasons as they were', _none)

# ── the numbers ──
line, why, info = TK._petal_hush_shape('---\n***\n""\n' + REAL, 72, 14, 'off', CAP)
S.eq('numbers · passed_over {count, kinds}', (line, info.get('passed_over')), (REAL, {'count': 3, 'kinds': {'divider': 2, 'quote': 1}}))
S.eq('numbers · with no line at all, they still say what stood there', TK._petal_hush_shape('**\n\n>', 72, 14, 'off', CAP),
     (None, 'no line with words (2 passed over)', {'passed_over': {'count': 2, 'kinds': {'marker': 1, 'quote': 1}}}))
S.eq('numbers · an ordinary whisper passes over nothing', (TK._petal_hush_shape(REAL, 72, 14, 'off', CAP)[2].get('passed_over'), HS.passed_over(())),
     (None, {'count': 0, 'kinds': {}}))
S.eq("numbers · the log's word: kinds and how many", [TK._petal_hush_passed(i) for i in (info, {}, {'passed_over': HS.passed_over(['tag'])})],
     [' · passed over 3 (divider ×2, quote)', '', ' · passed over 1 (tag)'])
S.eq('numbers · the length guard reads the line taken, as any other', TK._petal_hush_shape('***\n' + REAL, 20, 5, 'measure')[0], 'Come closer, the…')
S.eq('numbers · `ask` too: too long is still its reason to ask once more', TK._petal_hush_shape('***\n' + REAL, 20, 50, 'ask')[1],
     f'too long ({len(REAL)} chars, max 20)')

# ── her chat's own shape: an answer of 1,139 characters that opened on nothing (12.9 s, not one letter shown) ──
PROSE = ' '.join(f'and the lantern number {i} swings over the water while she tells you all of it.' for i in range(40))


def _hers():
    text = ('***\n\nThe garden kept a chair for you tonight.\n\n' + PROSE)[:1139]
    for pieces in feeds(text)[:2]:
        c, steps = live(pieces, CUTS[0])
        assert c.visible == 'The garden kept a chair for you tonight.' and c.done, (c.visible, c.done)
        assert len(c.text) < 60, f'the model is stopped at the end of her line: {len(c.text)} of {len(text)} characters read'
        assert steps[0] == 'The', steps[:3]
    assert route(text)[0] == 'The garden kept a chair for you tonight.'


S.check('her report · a 1,139-character answer opening on a divider: her line, the model stopped 50 characters in', _hers)

# ── as it was ──
S.eq('emojis alone, 3 or more · still her whisper', [route(t)[0::4] for t in ('🌸✨💗', '---\n🌸✨💗', '🌸✨💗\n---')],
     [('🌸✨💗', []), ('🌸✨💗', ['divider']), ('🌸✨💗', [])])
S.eq('emojis first, words after · her words', route('🌸✨💗\n' + REAL)[0::4], (REAL, ['emoji-only']))
S.eq('a thought before it · never counted', route('<think>---\n**</think>\n---\n' + REAL)[0::4], (REAL, ['divider']))


def _storm():
    """a first line that never ends: held or not, it's stopped where a line is no longer kept"""
    for ch in ('🌸✨', '— '):
        c, steps = live([ch] * 4000, CUTS[0])
        assert c.over and len(c.text) <= CAP[0] + 4 and not steps, (ch, c.over, len(c.text), steps[:1])
    line, _, info = TK._petal_hush_shape('🌸✨' * 900, 72, 14, 'off', CAP)
    assert line and line.endswith('…') and info['trimmed']['at'] == 'cap', 'a wall of emojis is let go at the cap, as before'


S.check('a first line that never ends · the model stopped at the cap, as before', _storm)


S.eq('ordinary first lines · the very whisper they gave before',
     [t for t in ('soft', 'ok~ 💗', '11:11 ✨', '사랑해', '네~ 💗', '夜の花', 'I ♡ U', '*Come here.*', '**Bold** and `code`', '> "a quiet line"', '1. one wish',
                  '- a small thing', '# a line', 'Line: a labelled line', "Here's one: come back", '**Whispering** your name', 'Whispering your name',
                  'Lines of light', 'my_var and more', '<i>so</i> soft', '[the garden](http://x.test) waits', '"I miss you."', '— and then you came',
                  '100 kisses', '```soft```', 'Here, in the quiet, I keep your place warm all night')
      if (before(t + AFTER) != tuple(route(t + AFTER)[i] for i in (0, 2, 3)) or route(t + AFTER)[4])], [])

EMPTY = [f for f, _ in FIRST]
WORDS = ['come', 'closer,', 'the', 'night', 'is', '*soft*', '**warm**', '`glow`', '🌸', '💗', 'I', 'a', 'you~', '(shh)', '"now"', '_there_', 'my_var',
         '1111', '3', 'ok', '— and', 'é', '사랑', '밤이', '~', '…', '<i>so</i>', '[a link](http://x.test)', '✨', '“yes”', '***all***', "don't",
         'line', 'whisper', '*stay*.', 'wait...']


def _random():
    seen = Counter()
    for _ in range(4000):
        rows = [R.choice(EMPTY) if R.random() < 0.5 else '' if R.random() < 0.1 else ' '.join(R.choice(WORDS) for _ in range(R.randint(1, 8)))
                for _ in range(R.randint(1, 7))]
        text = '\n'.join(rows) + R.choice(['', '\n'])
        line, why, quote, marks, passed = route(text)
        assert len(passed) <= HS.PASS_MAX and set(passed) <= KINDS, passed
        c, steps = live(R.choice(feeds(text)), R.choice([CUTS[0], CUTS[3]]))
        assert all((line or '').startswith(x) for x in steps), f'{text!r}: {steps[:3]} is off {line!r}'
        assert route(c.text)[:4] == (line, why, quote, marks), f'{text!r}: live {route(c.text)[:2]}, whole {(line, why)}'
        if c.done:
            assert (c.visible, c.quote, c.marks) == (line or '', quote, marks), f'{text!r}: {c.visible!r} is not {line!r}'
        first = next((x.strip() for x in text.strip().splitlines() if x.strip()), '')
        if first and HS.read_line(first)[3] is None:  # an ordinary first line: exactly the old answer
            assert (line, quote, marks) == before(text) and not passed, f'{text!r}: {line!r} was {before(text)[0]!r}'
            seen['ordinary'] += 1
        seen['a line' if line else 'none'] += 1
        seen['passed over'] += bool(passed)
    assert min(seen['ordinary'], seen['passed over'], seen['none']) > 300, seen


S.check('4,000 random answers · the live cut and the whole answer always agree, ordinary first lines never moved', _random)
S.eq('one rule · the route reads her lines with the stream’s own walker', (TK._petal_hush_stream.her_line is HS.her_line, HS.PASS_MAX, HS.COUNTS_FROM),
     (True, 4, 3))

sys.exit(S.done())

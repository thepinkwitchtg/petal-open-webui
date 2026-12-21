"""🧪 py · porcelain only where skin lives (A-SMALL 3): a skin tone (🏻…🏿) stays only right after an emoji that can wear
one (💅 👍 ✋ 🙏 …), anywhere else it leaves (a phone draws a homeless one as a little square of skin) · the one table
(Unicode's own, less 👪), the mend, hush's line (whole, as she writes it, her marks counted after) and the porcelain pass
(her titles)"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from env import isolate  # noqa: E402

ROOT = isolate('units-tones')
from check import Suite  # noqa: E402

S = Suite('py · units-tones')

import regex  # noqa: E402  (OWUI pins it: Unicode properties)

from open_webui.utils import petal_hush_stream as HS  # noqa: E402
from open_webui.utils import petal_thanks as T  # noqa: E402
from open_webui.utils import petal_titles as TI  # noqa: E402
from open_webui.utils import petal_tones as TN  # noqa: E402

FE0F = '\ufe0f'
ZWJ = '\u200d'


def homeless(s: str) -> list:
    """the tones in s with no skin under them (what her phone draws as a square)"""
    return [i for i, c in enumerate(s) if TN.is_tone(c) and not (i and TN.can_wear(s[i - 1]))]


# ── lily's five (dec 20) ──
S.eq('mend · 👁️🏻 → 👁️ (an eye wears no tone)', TN.mend('👁️🏻'), '👁️')
S.eq('mend · 🎀🏻 → 🎀', TN.mend('🎀🏻'), '🎀')
S.eq('mend · 💅🏻 kept', TN.mend('💅🏻'), '💅🏻')
S.eq('mend · 👍🏻 kept', TN.mend('👍🏻'), '👍🏻')
S.eq('mend · a lone 🏻 at the start leaves', TN.mend('🏻 a soft line'), ' a soft line')
S.eq('mend · her phone\'s line, whole', TN.mend('a gentle look 👁️🏻🎀'), 'a gentle look 👁️🎀')

# ── the rest of the rule ──
S.eq('mend · a tone after an emoji that wears one is kept as written (not only porcelain)', TN.mend('👍🏽 🙏🏿 ✋🏼'), '👍🏽 🙏🏿 ✋🏼')
S.eq('mend · a second tone in a row leaves (the first sits on the skin)', TN.mend('👍🏻🏽'), '👍🏻')
S.eq('mend · base + presentation mark + tone reads as base + tone', TN.mend(f'✋{FE0F}🏻'), '✋🏻')
S.eq('mend · a tone after a letter leaves', TN.mend('soft🏻ly'), 'softly')
S.eq('mend · 👪 has no toned form: its tone leaves', TN.mend('👪🏻'), '👪')
S.eq('mend · toned people in a ZWJ sequence stay whole', [TN.mend(x) for x in (f'👩🏻{ZWJ}💻', f'🧑🏻{ZWJ}🤝{ZWJ}🧑🏼', f'🫱🏻{ZWJ}🫲🏿')],
     [f'👩🏻{ZWJ}💻', f'🧑🏻{ZWJ}🤝{ZWJ}🧑🏼', f'🫱🏻{ZWJ}🫲🏿'])
S.eq('mend · a tone after a ZWJ leaves (no skin there)', TN.mend(f'👁️{ZWJ}🗨️🏻'), f'👁️{ZWJ}🗨️')
_plain = 'a soft line 💗 with no tone'
S.true('mend · a line with no tone comes back as it was (the very same text)', TN.mend(_plain) is _plain)
S.eq('mend · what isn\'t text comes back as it was', (TN.mend(None), TN.mend(3)), (None, 3))

SAMPLES = ['🏻hush 👁️🏻 and 🎀🏻 with 💅🏻 and 👍🏻 ✨', '👍🏻🏻🏽 x', '🏻🏻🏻', f'✋{FE0F}🏻 hi', '💗🏿 rose 🌹🏻 👪🏽',
           f'👩🏾{ZWJ}🎤 🙏🏻 🫶🏼', 'plain words']
S.true('mend · twice is once', all(TN.mend(TN.mend(x)) == TN.mend(x) for x in SAMPLES))
S.true('mend · nothing homeless is ever left', all(not homeless(TN.mend(x)) for x in SAMPLES), [TN.mend(x) for x in SAMPLES])


def _prefixes():
    # as she writes it: every prefix mends to a prefix of the whole (a tone is judged by what came before it)
    for x in SAMPLES:
        if f'{FE0F}🏻' in x:
            continue  # (base + mark + tone: the mark is shown until the tone arrives, then gives way)
        whole = TN.mend(x)
        for k in range(len(x) + 1):
            assert whole.startswith(TN.mend(x[:k])), (x, k, TN.mend(x[:k]), whole)


S.check('mend · as she writes it, what shows is always the start of the whole', _prefixes)


# ── the one table is Unicode's own (the backend's regex knows it), less 👪 ──
def _table():
    prop = regex.compile(r'\p{Emoji_Modifier_Base}')
    uni = {c for c in range(0x20000) if prop.match(chr(c))}
    ours = {c for c in range(0x20000) if TN.can_wear(chr(c))}
    assert ours == uni - {0x1F46A}, (sorted(f'{c:X}' for c in ours - uni), sorted(f'{c:X}' for c in uni - ours))
    assert len(ours) == 133, len(ours)


S.check("table · Emoji_Modifier_Base, less 👪 (133 emojis that wear a tone)", _table)
S.true('table · porcelain and hush read the same one', getattr(T, 'tones', None) is TN and getattr(HS, 'petal_tones', None) is TN)

# ── hush's line: whole, and as she writes it ──
S.eq('hush md · her marks are counted after the mend (👁️🏻 *soft* 💅🏻)', HS.markdown('👁️🏻 *soft* 💅🏻'),
     ('👁️ soft 💅🏻', [[3, 7, 'i']], False))
S.eq('hush md · a lone tone at the start leaves (then the line opens on her words)', HS.markdown('🏻soft line')[0], 'soft line')


def _linecut():
    c = HS.LineCut(72, 14, 'off')
    pieces = ['🏻', 'a gentle ', '👁️', '🏻 look ', '🎀', '🏻', ' and ', '💅', '🏻 nails', '\nnever this']
    seen = [c.feed(p) for p in pieces]
    assert all(not homeless(v) for v in seen), seen
    assert all(seen[k + 1].startswith(seen[k]) for k in range(len(seen) - 1)), seen
    assert seen[-1] == 'a gentle 👁️ look 🎀 and 💅🏻 nails' and c.done, seen[-1]


S.check('hush LineCut · a tone in its own piece: never shown homeless, the line only grows', _linecut)


def _linecut_measure():
    c = HS.LineCut(72, 14, 'measure')
    for p in ['👁️', '🏻 look ', '💅', '🏻 ok\n']:
        c.feed(p)
    assert c.visible == '👁️ look 💅🏻 ok', c.visible


S.check('hush LineCut · under the measure guard too', _linecut_measure)

# ── the porcelain pass (her titles): porcelain only where skin lives ──
S.eq('porcelain · 👁️🏻 → 👁️', T.porcelain('👁️🏻🎀'), '👁️🎀')
S.eq('porcelain · 🎀🏻 → 🎀', T.porcelain('🎀🏻'), '🎀')
S.eq('porcelain · 💅🏻 and 👍🏻 kept', T.porcelain('💅🏻 👍🏻'), '💅🏻 👍🏻')
S.eq('porcelain · a lone 🏻 at the start leaves', T.porcelain('🏻hi'), 'hi')
S.eq('porcelain · her own tone still gives way to porcelain', T.porcelain('👍🏽 ok 💅'), '👍🏻 ok 💅🏻')
S.eq('porcelain · base + mark + tone: one tone, never two', T.porcelain(f'👍{FE0F}🏻 ok'), '👍🏻 ok')
S.eq('porcelain · base + mark: the mark gives way to porcelain', T.porcelain(f'✌{FE0F} peace'), '✌🏻 peace')
S.eq('porcelain · 👪 stays bare', T.porcelain('👪'), '👪')
S.true('porcelain · nothing homeless is ever left', all(not homeless(T.porcelain(x)) for x in SAMPLES), [T.porcelain(x) for x in SAMPLES])
S.eq('titles · a title opening on a homeless tone keeps its words', TI.clean_title('🏻 Pink Gaze 👁️🏻')[0], 'Pink Gaze 👁️')
S.eq('titles · a title that was only a tone is no title', TI.clean_title('🏻'), (None, 'no words'))

sys.exit(S.done())

"""🎨🏻 petal · tones (A-SMALL 3) · porcelain only where skin lives

a skin tone (🏻 🏼 🏽 🏾 🏿, U+1F3FB–1F3FF) is drawn on the emoji right before it only when that emoji can wear one
(💅 👍 ✋ 🙏 …). anywhere else a phone draws it on its own, as a little square of skin: lily's phone showed one between
👁️ and 🎀 in a whisper (dec 20). `mend` keeps a tone only right after an emoji that can wear one and lets every other
one go (a tone at the very start too). `can_wear` is the one table that hush's line and the porcelain pass share.

  · the table is Unicode's Emoji_Modifier_Base (17.0) less 👪, the one base with no toned form anywhere (every other
    base has all five, checked against RGI_Emoji): a tone after 👪 would be a square too
  · base + U+FE0F + tone reads as base + tone (the presentation mark gives way: a tone already asks for the emoji)
  · a tone that stays is kept as written (porcelain or not): mend never changes a tone, it only lets a homeless one go
    (porcelain, in petal_thanks, is what dresses every emoji that can wear one in 🏻)

pure: no I/O, no imports from OWUI · mend(mend(x)) == mend(x)
"""

from __future__ import annotations

import re

TONES = range(0x1F3FB, 0x1F400)
PRESENTATION = '\ufe0f'
_ANY_TONE = re.compile('[\U0001f3fb-\U0001f3ff]')

# Emoji_Modifier_Base (Unicode emoji-data 17.0): the emojis a skin tone sits on (👪 U+1F46A left out: no toned form)
# fmt: off
BASES = (
    (0x261D, 0x261D), (0x26F9, 0x26F9), (0x270A, 0x270D), (0x1F385, 0x1F385), (0x1F3C2, 0x1F3C4),
    (0x1F3C7, 0x1F3C7), (0x1F3CA, 0x1F3CC), (0x1F442, 0x1F443), (0x1F446, 0x1F450), (0x1F466, 0x1F469),
    (0x1F46B, 0x1F478), (0x1F47C, 0x1F47C), (0x1F481, 0x1F483), (0x1F485, 0x1F487), (0x1F48F, 0x1F48F),
    (0x1F491, 0x1F491), (0x1F4AA, 0x1F4AA), (0x1F574, 0x1F575), (0x1F57A, 0x1F57A), (0x1F590, 0x1F590),
    (0x1F595, 0x1F596), (0x1F645, 0x1F647), (0x1F64B, 0x1F64F), (0x1F6A3, 0x1F6A3), (0x1F6B4, 0x1F6B6),
    (0x1F6C0, 0x1F6C0), (0x1F6CC, 0x1F6CC), (0x1F90C, 0x1F90C), (0x1F90F, 0x1F90F), (0x1F918, 0x1F91F),
    (0x1F926, 0x1F926), (0x1F930, 0x1F939), (0x1F93C, 0x1F93E), (0x1F977, 0x1F977), (0x1F9B5, 0x1F9B6),
    (0x1F9B8, 0x1F9B9), (0x1F9BB, 0x1F9BB), (0x1F9CD, 0x1F9CF), (0x1F9D1, 0x1F9DD), (0x1FAC3, 0x1FAC5),
    (0x1FAF0, 0x1FAF8),
)
# fmt: on


def is_tone(ch: str) -> bool:
    """one of the five skin tones (🏻 🏼 🏽 🏾 🏿)"""
    return len(ch) == 1 and ord(ch) in TONES


def can_wear(ch: str) -> bool:
    """an emoji a skin tone sits on (👍 💅 ✋ 🙏 …): its toned forms exist, so a tone after it is drawn on it"""
    if len(ch) != 1:
        return False
    o = ord(ch)
    return any(a <= o <= b for a, b in BASES)


def mend(text):
    """her text with every skin tone that has no skin under it let go: a tone stays only right after an emoji that can
    wear one (base + U+FE0F + tone becomes base + tone) · anything that isn't text comes back as it was"""
    if not isinstance(text, str) or not _ANY_TONE.search(text):
        return text
    out: list = []
    for ch in text:
        if is_tone(ch):
            if out and can_wear(out[-1]):
                out.append(ch)
            elif len(out) > 1 and out[-1] == PRESENTATION and can_wear(out[-2]):
                out[-1] = ch  # the presentation mark gives way to the tone
            continue  # a tone with no skin under it leaves (a phone would draw it as a square)
        out.append(ch)
    return ''.join(out)

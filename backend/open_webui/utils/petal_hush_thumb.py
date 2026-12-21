"""✍🏻 petal hush · her thumb, answered live (HUSH-THUMB)

her thumb on a reply (and her note, when she writes one) wakes a whisper in her empty chat field, written by Petal right
then and streamed with the same typing as every live hush line. nothing is written ahead of time: A26's pool of lines
(utils/petal_thanks.py) is retired, and when her model is away the page waits and asks again (never a canned line).

what Petal is told (lily, dec 16: "your note only"):
  · that she left feedback on one of Petal's replies, in her own words: the Petal Hush filter's `thumb` valve when it has
    one (emptied: silent, as she chose), else her thanks-ask.md (A26's file, read live), else its seed
  · her note, when she wrote one: `{{NOTE}}` where her words place it (inside a `[[ … ]]` part it disappears with no
    note); words that never place it get the note after them, on a line of its own
  · never the verdict: no rating, no reason, no 1–10, nothing of a 👍🏻 or a 👎🏻 reaches this module or her ask

this module only shapes text: no network, no state. the hush block (routers/tasks.py) asks through the ask door.
"""

from __future__ import annotations

import os
import re
from typing import Any

from open_webui.utils import petal_hush_words as W

CALLER = 'petal-open-webui/hush'  # how the ask door and the wellspring name her thumb whispers
KIND = 'whisper'  # the ask door's kind (the wellspring's X-Petal-Kind); hush keeps it as mode/kind "thumb"
NOTE_MAX = 2000  # characters of her note that ride along
RETRY_S = max(1, min(600, int(float(os.getenv('PETAL_HUSH_THUMB_RETRY_S') or 15))))  # away: ask again in this long

SEED = """{{USER_NAME}} just left feedback on one of your replies, and it feeds your growth. \
Write one short whisper for the empty chat field ({{MAX_WORDS}} words at most) thanking them for feeding you.\
[[

With it, {{USER_NAME}} wrote you a note: “{{NOTE}}”]]"""

# a note her words never placed: it follows them, on a line of its own
NOTE_PART = '\n\nWith it, {{USER_NAME}} wrote you a note: “{{NOTE}}”'

_COMMENTS = re.compile(r'<!--.*?-->', re.S)
_CONTROL = re.compile(r'[\x00-\x08\x0b-\x1f\x7f]+')
_SPACES = re.compile(r'[ \t]+')
_LINES = re.compile(r'\n{3,}')


def note_of(value: Any) -> str:
    """her note as it rides along: words only (control characters out, runs of spaces made one, at most two line
    breaks in a row), trimmed, at most NOTE_MAX characters · '' when there's none"""
    if not isinstance(value, str):
        return ''
    text = _CONTROL.sub(' ', value.replace('\r\n', '\n').replace('\r', '\n'))
    text = _LINES.sub('\n\n', '\n'.join(_SPACES.sub(' ', line).strip() for line in text.split('\n'))).strip()
    return text[:NOTE_MAX].rstrip()


def words_from(valve: Any, file_text: Any) -> tuple[str, str]:
    """(her words, where they came from): the Petal Hush filter's `thumb` valve when it holds one ('' stays silent),
    else her thanks-ask.md (comments never reach her), else the seed"""
    if isinstance(valve, str):
        return valve, 'Petal Hush · thumb'
    text = _COMMENTS.sub('', file_text).strip() if isinstance(file_text, str) else ''
    if text:
        return text, 'thanks-ask.md'
    return SEED, 'the seed'


def compose(template: str, note: str, values: dict | None = None) -> str:
    """her thumb ask with its slots filled: {{NOTE}} where she placed it (its [[ … ]] part gone with no note), else her
    note after her words · {{RECENT}} (A26's slot) from the lines she saw lately · every other slot as given · the
    verdict never: there is no slot for it"""
    vals = {k: v for k, v in (values or {}).items() if k != 'NOTE'}
    note = note_of(note)
    if note and '{{NOTE}}' not in template:
        template = template.rstrip() + NOTE_PART
    vals['NOTE'] = note
    vals.setdefault('RECENT', '')
    text = W.optional(template, vals)
    for k, v in vals.items():
        text = text.replace('{{' + k + '}}', str(v) if v is not None else '')
    return text.strip()


def recent_of(lines: Any) -> str:
    """{{RECENT}}: the lines she saw lately (the page's own few), one per line"""
    if not isinstance(lines, list):
        return ''
    return '\n'.join(f'- {x.strip()}' for x in lines if isinstance(x, str) and x.strip())[:1200]


def retry_s(headers: Any = None) -> int:
    """how long the page waits before asking again while her model is away: its door's Retry-After when it named one
    (1 to 600 s), else RETRY_S"""
    try:
        v = (headers or {}).get('retry-after') or (headers or {}).get('Retry-After')
        return max(1, min(600, int(float(v))))
    except (TypeError, ValueError, AttributeError):
        return RETRY_S

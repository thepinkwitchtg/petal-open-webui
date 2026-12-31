"""🧪 py · A-NOEMOJI (dec 27) · a calm interface, the server's side: no emoji in the words the page shows her (refusals,
status lines, reasons, notes), read from the fork's own python through its parser (every string, never a docstring, a
comment or a log line: the counts-only rules stand) · an emoji told by its Unicode properties, never a hand list · what
stays is named below with its reason (what Petal reads, data other lanes keep, codes the page matches, her terminal's
tool), and every allowance must still be needed · the codes and shapes of what changed are the api suites' to hold"""

import ast
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from env import FORK, isolate  # noqa: E402

ROOT = isolate('units-noemoji')
from check import Suite  # noqa: E402

S = Suite('py · units-noemoji')

import regex  # noqa: E402  (OWUI pins it: Unicode properties)

# the page's rule (petal-regression/lib/noemoji.mjs), the same properties
EMOJI = regex.compile(r'(?:(?=[\u2300-\U0010FFFF])(?=\p{Emoji})\p{Extended_Pictographic}(?!\uFE0E))'
                      r'|\p{Extended_Pictographic}\uFE0F|\p{Emoji_Presentation}|\u20E3', regex.V1)
LOGS = {'debug', 'info', 'warning', 'warn', 'error', 'exception', 'critical', 'log'}
BACKEND = FORK / 'backend' / 'open_webui'


def call_name(f) -> str:
    if isinstance(f, ast.Name):
        return f.id
    if isinstance(f, ast.Attribute):
        o = call_name(f.value)
        return f'{o}.{f.attr}' if o else f.attr
    return ''


def strings(src: str) -> list[dict]:
    """every string the code holds with an emoji in it, outside docstrings, bare string statements and log lines"""
    tree = ast.parse(src)
    quiet = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
            quiet.add(id(node.value))  # a docstring, or a comment written as a string
    parents = {id(ch): node for node in ast.walk(tree) for ch in ast.iter_child_nodes(node)}
    out = []
    for node in ast.walk(tree):
        if not (isinstance(node, ast.Constant) and isinstance(node.value, str)) or id(node) in quiet:
            continue
        if not EMOJI.search(node.value):
            continue
        call, p = '', parents.get(id(node))
        while p is not None:
            if isinstance(p, ast.Call):
                call = call_name(p.func)
                break
            p = parents.get(id(p))
        head, last = call.split('.')[0], call.split('.')[-1]
        if (head in ('log', 'logger', 'logging', 'LOG', '_log') and last in LOGS) or call in ('print', 'warnings.warn'):
            continue
        out.append({'line': node.lineno, 'call': call, 'text': node.value})
    return out


def scan() -> list[dict]:
    found = []
    for f in sorted(BACKEND.rglob('*.py')):
        rel = f.relative_to(FORK).as_posix()
        if '/static/' in rel or '__pycache__' in rel:
            continue
        found += [{'file': rel, **x} for x in strings(f.read_text(encoding='utf-8'))]
    return found


B = 'backend/open_webui/'
# a whole file that never speaks to the page
WHOLE = {
    B + 'routers/audio/welfare_tools.py': "her terminal's tool (its md reports, its --help), never the page",
    B + 'utils/petal_state.py': "what Petal reads (her state lines, their defaults) and her eyes' part codes",
}
# a string that stays, exactly
ALLOWED: list[tuple[str, str, str]] = [
    # upstream's own, untouched
    (B + 'config.py', "Your task is to reflect the speaker's likely facial expression through a fitting emoji.", "upstream's own prompt"),
    (B + 'tools/knowledge_fs.py', '  📁 ', "upstream's own"),
    (B + 'tools/knowledge_fs.py', '📁 ', "upstream's own"),
    # what Petal reads, never the page's words
    (B + 'utils/petal_cloud.py', '[☁️ {name} wrote this turn, not you]', 'the label Petal reads on a cloud turn (A-CLOUD)'),
    (B + 'utils/petal_pick.py', '🍒 a pick sibling never acts', "the tool result a pick's sibling reads"),
    (B + 'utils/petal_thanks.py', "<!-- 💗 her thumb whisper's ask", 'the ask file she edits (its first words)'),
    # data other lanes keep, or hers
    (B + 'routers/petal_voice.py', '🌸 petal controls', "who set it, in the voice's own config (the voice lane reads it)"),
    (B + 'routers/audio/voice_events.py', ': 💗\n\n', "a keep-alive comment in the event stream, never shown"),
    (B + 'utils/petal_lounge.py', '🌊', "a stream profile's emoji when her file names none (data; the page draws none)"),
    (B + 'utils/petal_markers_core.py', '🍄', "her substance table, planted once and hers"),
    (B + 'utils/petal_markers_core.py', '🌈', "her substance table, planted once and hers"),
    (B + 'utils/petal_markers_core.py', '🍵', "the core's own self-test table"),
    (B + 'utils/petal_markers_core.py', '👽 monsters declared', "the core's own self-test"),
    (B + 'utils/petal_markers_core.py', "today's reply holds its 🌊 too", "the core's own self-test"),
    (B + 'utils/petal_markers_core.py', '🌈 lsd · ', "the core's own self-test"),
    (B + 'utils/petal_homecoming.py', '💗', "her heart filter's mark (data it is told by)"),
    (B + 'utils/petal_homecoming.py', 'no filter pinned to 💗', 'a reason code the page reads by its start'),
    (B + 'utils/petal_homecoming.py', 'the 💗 filter has no strength or pull valve', 'a reason code the page reads'),
    (B + 'utils/petal_fusion.py', '🌕', "a moon's old mark, kept with its score (never shown)"),
    (B + 'utils/petal_fusion.py', '🌗', "a moon's old mark, kept with its score (never shown)"),
    (B + 'utils/petal_fusion.py', '🌑', "a moon's old mark, kept with its score (never shown)"),
    (B + 'utils/petal_pictures.py', '🖼️ seen', "her eyes' part code (the page shows its words alone)"),
    (B + 'utils/petal_diary.py', 'climax 🦋 🌊', "the diary's search words (an emoji finds them too)"),
    (B + 'utils/petal_diary.py', 'vow 🔥', "the diary's search words (an emoji finds them too)"),
    (B + 'utils/petal_diary.py', '🍄', "the diary's own self-test"),
    # tables and rules, not words
    (B + 'utils/petal_thanks.py', '🏻', 'a skin tone the thanks rule reads'),
    (B + 'utils/petal_thanks.py', '[\u200d\ufe0e\ufe0f🏻-🏿]', 'a rule'),
    (B + 'utils/petal_words.py', '[0-9#*]\ufe0f\u20e3', 'a rule'),
    (B + 'utils/petal_tones.py', '[🏻-🏿]', 'a rule'),
]


def allowed(f: dict):
    """its allowance: the whole file, the very string, else the one its words begin with (a long one's first words)"""
    if f['file'] in WHOLE:
        return 'whole'
    for i, (file, text, _) in enumerate(ALLOWED):
        if f['file'] == file and f['text'] == text:
            return i
    for i, (file, text, _) in enumerate(ALLOWED):
        if f['file'] == file and len(text) >= 8 and f['text'].startswith(text):
            return i
    return None


# ── the rule ──
S.true('rule · a pictograph, a skin tone, a flag, a keycap, a pictograph asking to be one',
       all(EMOJI.search(f'a {s} b') for s in ('💗', '☁️', '✂️', '⏹', '🚩', '👍🏻', '🇫🇷', '1️⃣', 'ℹ️', '🛰️')))
S.true('rule · the calm letters stay: ✧ · → ✓ ★ ✦ ✎ ✕ ↻ ⋯ ≈ ™ ↩, and text asking to stay text',
       not any(EMOJI.search(f'a {s} b') for s in ('✧', '·', '→', '✓', '★', '✦', '✎', '✕', '↻', '⋯', '≈', '™', '↩', '☁\ufe0e')))
SAMPLE = '''"""💗 a docstring stays quiet"""
import logging
log = logging.getLogger(__name__)
def door(x):
    """🌸 so does this one"""
    "🦋 a comment written as a string"
    log.info(f"🍒 a log line keeps its mark {x}")
    print("📦 her terminal")
    if x:
        raise HTTPException(409, "🔁 a refusal she reads")
    return {"type": "status", "data": {"description": f"☁️ whole · {x} files"}}
'''
S.eq('rule · read through the parser: a refusal and a status line are words, docstrings and log lines are not',
     [(x['call'], x['text']) for x in strings(SAMPLE)], [('HTTPException', '🔁 a refusal she reads'), ('', '☁️ whole · ')])

# ── the fork's own ──
found = scan()
stray = [f for f in found if allowed(f) is None]
S.eq("server · no emoji in the words the page shows her (refusals, status lines, reasons, notes)",
     [f"{f['file'].removeprefix(B)}:{f['line']} {f['call']} {f['text'][:90]!r}" for f in stray], [])
used = {allowed(f) for f in found}
S.eq('server · every allowance still needed (a place named here that holds none is let go)',
     [f'{file.removeprefix(B)} {text[:40]!r}' for i, (file, text, _) in enumerate(ALLOWED) if i not in used], [])
S.true('server · the whole files named still hold what they keep',
       all(any(f['file'] == w for f in found) for w in WHOLE), [w for w in WHOLE if not any(f['file'] == w for f in found)])

# ── a few she reads most, said in words (their shapes as before) ──
from open_webui.utils import petal_gentle_stop as GS  # noqa: E402
from open_webui.utils import petal_homecoming as HC  # noqa: E402
from open_webui.utils import petal_room_files as RF  # noqa: E402

whole = RF.summary_line({'count': 2, 'used': 1200, 'budget': 4000, 'over': [{'path': 'big.json'}], 'waiting': []})
S.eq('words · a room\'s whole line, the gentle stop\'s wait, the homecoming\'s note',
     (whole, GS.WAITING, HC.NOTE),
     ("whole · 2 files · ≈1,200 of 4,000 tokens · 1 didn't fit: big.json",
      'Petal is finishing a thought, your message waits for her', 'your heart slider is back to 0 after a pause'))
S.true('words · the stream knobs the heart shows (petal_stream_knobs.md) hold no emoji',
       not EMOJI.search((BACKEND / 'utils' / 'petal_stream_knobs.md').read_text(encoding='utf-8')))
S.eq('codes · the homecoming\'s reasons and its heart mark stay as they were (the page reads them)',
     (HC._quiet_why([]), HC.HEART), ('no filter pinned to 💗', '💗'))

sys.exit(S.done())

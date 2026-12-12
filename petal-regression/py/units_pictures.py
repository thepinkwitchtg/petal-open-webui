"""🧪 py · pictures in long chats (A58): the steady start's moves, her notes' parsing and fading, the probe's reader
(where a request first changes, its pictures' tokens) · pure pieces on stand-ins, no server"""

import base64
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from env import isolate  # noqa: E402

ROOT = isolate('units-pictures')
from check import Suite  # noqa: E402
import turns  # noqa: E402

S = Suite('py · units-pictures')

from open_webui.utils import petal_pictures as PI  # noqa: E402
from open_webui.utils import petal_prefix as PX  # noqa: E402
from open_webui.utils import petal_steady as ST  # noqa: E402


class U:  # a stand-in user with her settings
    def __init__(self, **ui):
        self.settings = type('S', (), {'ui': ui})()


# ── 🧭 her setting ──
S.eq('setting · defaults', ST.prefs_of(None), {'steady': True, 'expire': False, 'after': 3})
S.eq('setting · hers, inside its range', ST.prefs_of(U(petalPictures={'steady': False, 'expire': True, 'after': 999})),
     {'steady': False, 'expire': True, 'after': 50})
S.eq('setting · anything unreadable keeps its default', ST.prefs_of(U(petalPictures={'steady': 'yes', 'after': 'x'})),
     {'steady': True, 'expire': False, 'after': 3})

# ── 🧭 the marker ──
CARD = 'You are Petal.\n\n{{petal_now}}\n## now\n{{readout}}\n'
S.eq('marker · split: the card up to it, her now-section', ST.split(CARD), ('You are Petal.', '## now\n{{readout}}'))
S.eq('marker · no marker, nothing moves', ST.split('You are Petal.'), ('You are Petal.', None))
S.eq('marker · let go: its line leaves, the section stays', ST.unmark(CARD), 'You are Petal.\n\n## now\n{{readout}}\n')
S.eq('marker · spaces around it are fine', ST.split('a\n  {{ petal_now }}  \nb')[1], 'b')
S.eq('marker · words around it on one line are not the marker', ST.split('a {{petal_now}} b'), ('a {{petal_now}} b', None))
S.eq('marker · a second marker is let go inside the section', ST.split('a\n{{petal_now}}\nb\n{{petal_now}}\nc')[1], 'b\nc')
md = {'chat_id': 'c1'}
S.eq('marker · a turn of hers with the steady start on', ST.split_card(CARD, md, None), ('You are Petal.', '## now\n{{readout}}'))
S.eq('marker · a task keeps the card whole', ST.split_card(CARD, {'task': 'petal_titles'}, None), (CARD, None))
S.eq('marker · the steady start off keeps the card whole', ST.split_card(CARD, md, U(petalPictures={'steady': False})), (CARD, None))

# ── 🧭 the send ──
PIC = {'type': 'image_url', 'image_url': {'url': 'data:image/png;base64,AAAA'}}


def payload():
    return {'messages': [
        {'role': 'system', 'content': 'You are Petal.\n[a filter line]\nquiet notes\nretention: day 4'},
        {'role': 'user', 'content': [{'type': 'text', 'text': 'an old one'}, PIC]},
        {'role': 'assistant', 'content': 'seen.'},
        {'role': 'user', 'content': [{'type': 'text', 'text': 'look at this\n<memory_context>m</memory_context>\n🪶 a note'}, PIC]},
    ]}


meta = {'petal_now': '## now\nthe hour is late', 'petal_her_words': 'look at this',
        'petal_state': {'system': 'quiet notes\nretention: day 4'}}
out = ST.at_send(payload(), dict(meta), None)
msgs = out['messages']
S.eq('send · the trail left the system message', msgs[0]['content'], 'You are Petal.\n[a filter line]')
last = msgs[-1]['content']
S.eq('send · her latest message: her words, her picture, the now-section, then what was set after her words',
     [p.get('type') for p in last], ['text', 'image_url', 'text', 'text'])
S.eq('send · her words alone before her picture', last[0]['text'], 'look at this')
S.eq('send · the now-section with the trail', last[2]['text'], '## now\nthe hour is late\nquiet notes\nretention: day 4')
S.eq('send · the 🪶 note stays her last words', last[3]['text'], '<memory_context>m</memory_context>\n🪶 a note')
S.eq('send · earlier messages untouched', msgs[1], payload()['messages'][1])
m2 = dict(meta)
out2 = ST.at_send(payload(), m2, U(petalPictures={'steady': False}))
S.eq('send · the steady start off sends it as it was', out2['messages'], payload()['messages'])
S.eq('send · …and the section kept aside never lingers', 'petal_now' in m2, False)
plain = ST.at_send({'messages': [{'role': 'system', 'content': 'card'}, {'role': 'user', 'content': 'hello\n🪶 note'}]},
                   {'petal_now': 'now', 'petal_her_words': 'hello'}, None)
S.eq('send · plain words: the now-section after her words, the 🪶 note last', plain['messages'][-1]['content'], 'hello\n\nnow\n🪶 note')
nomark = ST.at_send(payload(), {'petal_her_words': 'look at this', 'petal_state': {'system': 'quiet notes\nretention: day 4'}}, None)
S.eq('send · no marker: the trail stays in the system message', nomark['messages'][0]['content'], payload()['messages'][0]['content'])
S.eq('send · …but her notes still go after her picture', [p.get('type') for p in nomark['messages'][-1]['content']], ['text', 'image_url', 'text'])
woven = ST.at_send(payload(), {'petal_her_words': 'words a filter rewove'}, None)
S.eq('send · her words not found as she sent them: her message as it was', woven['messages'][-1], payload()['messages'][-1])
S.eq('send · a task is never touched', ST.at_send(payload(), {'task': 'petal_hush', 'petal_now': 'x'}, None), payload())

# ── 🖼️ her notes ──
S.eq('notes · numbered lines map to their pictures', PI.parse('1. a lotus\n2. the moon', 2), (['a lotus', 'the moon'], False))
S.eq('notes · one picture takes the whole answer (numbering let go)', PI.parse('1. a lotus on dark water', 1), (['a lotus on dark water'], False))
S.eq('notes · a list that misses a picture is shared by all', PI.parse('a lotus and a moon', 2), (['a lotus and a moon'] * 2, True))
S.eq('notes · thinking never kept', PI.parse('<think>hm</think>1. a lotus', 1)[0], ['a lotus'])
S.eq('notes · nothing written, no note', PI.parse('  ', 1), ([], False))
long = PI.parse('word ' * 200, 1)[0][0]
S.true('notes · a long note cut at a word', len(long) <= PI.NOTE_CHARS + 1 and long.endswith('…'), len(long))
S.eq('notes · keyed by the picture itself', PI.notes_of({'petal_seen': {'notes': [{'n': 1, 'pic': 'abc', 'note': 'a lotus'}]}}), {'abc': 'a lotus'})

# ── 🖼️ fading ──
u1, u2 = 'data:image/png;base64,ONE', 'data:image/png;base64,TWO'
conv = [
    {'role': 'system', 'content': 'card'},
    {'id': 'm1', 'role': 'user', 'content': [{'type': 'text', 'text': 'a lotus'}, {'type': 'image_url', 'image_url': {'url': u1}}]},
    {'role': 'assistant', 'content': 'r1'},
    {'id': 'm2', 'role': 'user', 'content': [{'type': 'text', 'text': 'a moon'}, {'type': 'image_url', 'image_url': {'url': u2}}]},
    {'role': 'assistant', 'content': 'r2'},
    {'id': 'm3', 'role': 'user', 'content': 'and now?'},
]
notes = {'m1': {PI.sha12(u1): 'a pink lotus'}, 'm2': {PI.sha12(u2): 'a silver moon'}}
c = [dict(m) for m in conv]
got = PI.fade(c, notes, 2)
S.eq('fade · two replies after it: the lotus becomes her note', (got['faded'], got['kept']), (1, 1))
S.true('fade · …in her in-place line', 'a pink lotus' in c[1]['content'][1]['text'] and c[1]['content'][1]['type'] == 'text', c[1])
S.eq('fade · one reply after it: the moon stays a picture', c[3]['content'][1]['type'], 'image_url')
c = [dict(m) for m in conv]
S.eq('fade · without her note a picture keeps its place', PI.fade(c, {}, 1)['waiting'], 2)
c = [dict(m) for m in conv]
c[-1] = {'id': 'm3', 'role': 'user', 'content': [{'type': 'text', 'text': 'x'}, {'type': 'image_url', 'image_url': {'url': u1}}]}
S.eq('fade · her latest message never fades', PI.fade(c, {'m3': {PI.sha12(u1): 'n'}, **notes}, 1)['kept'], 1)
S.eq('fade · a picture that changed keeps its place', PI.fade([dict(m) for m in conv], {'m1': {'other': 'x'}}, 1)['waiting'], 2)

# ── 🖼️ the pin ──
S.eq('pin · none at first', PI.pinned('chat-a'), False)
PI.set_pin('chat-a', True)
S.eq('pin · kept', PI.pinned('chat-a'), True)
pins = PI.petal_md.home() / 'pictures' / 'chats.json'
S.eq('pin · 600 in a 700 folder', (oct(pins.stat().st_mode & 0o777), oct(pins.parent.stat().st_mode & 0o777)), ('0o600', '0o700'))
PI.set_pin('chat-a', False)
S.eq('pin · let go', PI.pinned('chat-a'), False)

# ── 🧭 the probe's reader ──
S.eq("probe · a PNG's size", PX._dims(turns.png(640, 480, 1)), (640, 480))
S.eq('probe · its tokens (one per 32 × 32 pixels)', PX.picture_tokens(turns.picture(1, 640, 480)), (300, True))
big = 'data:image/png;base64,' + base64.b64encode(turns.png(8, 8, 1)[:16] + (20000).to_bytes(4, 'big') + (20000).to_bytes(4, 'big')).decode()
S.true('probe · a huge picture is resized into the cap', PX.picture_tokens(big)[0] <= PX.MAX_PIXELS // PX.PIXELS_PER_TOKEN + 200, PX.picture_tokens(big))
S.eq('probe · a link: estimated', PX.picture_tokens('https://example.test/a.png'), (PX.UNKNOWN_PICTURE_TOKENS, False))
jpeg = bytes.fromhex('ffd8ffe000104a46494600010100000100010000ffc0001108012c01900301220002110103110100')
S.eq("probe · a JPEG's size", PX._dims(jpeg), (400, 300))
a = [{'role': 'system', 'content': 'card at 10:01'}, {'role': 'user', 'content': [{'type': 'text', 'text': 'hi'},
     {'type': 'image_url', 'image_url': {'url': turns.picture(1, 512, 512)}}]}]
b = [{'role': 'system', 'content': 'card at 10:02'}, *a[1:], {'role': 'assistant', 'content': 'hello'}, {'role': 'user', 'content': 'more'}]
ch = PX.first_change(a, b)
S.eq('probe · a change in the system message', (ch['where'], ch['message'], ch['offset']), ('system', 0, 12))
S.eq('probe · …every earlier picture after it is read again', (ch['pictures_kept'], ch['pictures_again']), (0, 1))
S.eq('probe · …and the part it belongs to', PX.source_at(b, ch, [{'source': '🕰 the hour', 'text': '10:02'}]), '🕰 the hour')
a2 = [dict(m) for m in a]
a2[0] = {'role': 'system', 'content': 'card'}
b2 = [{'role': 'system', 'content': 'card'}, *a[1:], {'role': 'assistant', 'content': 'hello'}, {'role': 'user', 'content': 'more'}]
ch2 = PX.first_change(a2, b2)
S.eq('probe · a steady start: the first change is the new reply', (ch2['where'], ch2['pictures_kept'], ch2['pictures_again']), ('reply', 1, 0))
S.true('probe · …and most of it could be kept', ch2['reuse'] > 0.5, ch2)
S.eq('probe · the very same request', PX.first_change(b2, b2)['same'], True)
S.eq("probe · vLLM's own count", (PX.cached_of({'prompt_tokens_details': {'cached_tokens': 96}}), PX.prompt_of({'prompt_tokens': 120})), (96, 120))
S.eq('probe · no count when vLLM gave none', PX.cached_of({'prompt_tokens': 3}), None)
S.true('probe · the verdict names a changing system message',
       'inside the system message' in PX.verdict([{}, {}], {'turns': 2, 'where': {'system': 1}, 'sources': {'🕰 the hour': 1}}))
S.done()

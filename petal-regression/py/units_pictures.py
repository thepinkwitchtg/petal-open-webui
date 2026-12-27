"""🧪 py · pictures in long chats (A58 · A58b · A59 · A-PICS-b): her setting (A59: v2, fading after her reply by default,
the A58-era read · A-PICS-b: what a faded picture becomes), each picture's name at the send (A58b), her notes' parsing
(A-PICS-b: never shared, one numbered line per picture or none), one picture alone in its ask, where a picture's note
stands, the probe's reader (where a request first changes, its pictures' tokens and names) · pure pieces on stand-ins,
no server (her hands: units_hands.py)"""

import base64
import copy
import hashlib
import json
import os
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


class U:  # a stand-in user with her settings
    def __init__(self, **ui):
        self.settings = type('S', (), {'ui': ui})()


# ── 🖼️ her setting ──
DEF = {'expire': True, 'after': 1, 'becomes': 'note', 'pin_art': False, 'art_cards': [], 'art_modes': []}
S.eq('setting · defaults (A59): pictures fade after her reply, art chats never pinned unless she says', PI.prefs_of(None), DEF)
S.eq('setting · hers (v2), inside its range', PI.prefs_of(U(petalPictures={'v': 2, 'expire': True, 'after': 999})), {**DEF, 'after': 50})
S.eq('setting · hers (v2): fading off, kept off', PI.prefs_of(U(petalPictures={'v': 2, 'expire': False, 'after': 3})),
     {**DEF, 'expire': False, 'after': 3})
S.eq("setting · an A58-era save that never turned fading on (A58 shipped it off) reads as today's defaults",
     PI.prefs_of(U(petalPictures={'expire': False, 'after': 3})), DEF)
S.eq('setting · an A58-era save that turned it on keeps her count of replies', PI.prefs_of(U(petalPictures={'expire': True, 'after': 4})),
     {**DEF, 'after': 4})
S.eq('setting · anything unreadable keeps its default', PI.prefs_of(U(petalPictures={'v': 2, 'expire': 'yes', 'after': 'x'})), DEF)
S.eq('setting · an old steady key is let go', PI.prefs_of(U(petalPictures={'steady': True, 'expire': True})), DEF)
S.eq('setting · the steady start is gone from the fork', (Path(PI.__file__).with_name('petal_steady.py')).exists(), False)
S.eq('setting · a faded picture becomes her note by default (as before)', PI.prefs_of(None)['becomes'], 'note')
S.eq('setting · …or nothing, when she says so', PI.prefs_of(U(petalPictures={'v': 2, 'becomes': 'nothing'}))['becomes'], 'nothing')
S.eq('setting · …her word kept even on a save without v2 (a new key is only ever hers)',
     PI.prefs_of(U(petalPictures={'becomes': 'nothing'}))['becomes'], 'nothing')
S.eq('setting · …anything else keeps her note', [PI.prefs_of(U(petalPictures={'v': 2, 'becomes': b}))['becomes']
                                                 for b in ('none', 'Nothing', None, 3, '')], ['note'] * 5)
S.eq('setting · art: her cards and modes, words only, trimmed, capped',
     PI.prefs_of(U(petalPictures={'v': 2, 'pin_art': True, 'art_cards': [' petal-art ', '', 3, *[f'c{i}' for i in range(60)]],
                                  'art_modes': ['canvas', None]})),
     {**DEF, 'pin_art': True, 'art_cards': ['petal-art', *[f'c{i}' for i in range(49)]], 'art_modes': ['canvas']})

# ── 🖼️ each picture's name (A58b) ──
png1, png2 = turns.png(64, 48, 1), turns.png(64, 48, 2)
url1 = 'data:image/png;base64,' + base64.b64encode(png1).decode()
url2 = 'data:image/png;base64,' + base64.b64encode(png2).decode()
S.eq("ids · a picture's name is the sha256 of its bytes", PI.picture_id(url1), hashlib.sha256(png1).hexdigest())
S.eq('ids · two pictures, two names', PI.picture_id(url1) != PI.picture_id(url2), True)
S.eq('ids · the same bytes, the same name, whatever its type says',
     PI.picture_id('data:image/x-anything;base64,' + url1.split(',', 1)[1]), PI.picture_id(url1))
S.eq('ids · line breaks inside the data never change it', PI.picture_id(url1[:40] + '\n' + url1[40:]), PI.picture_id(url1))
S.eq('ids · a link has no name here (vLLM names it from its bytes)', PI.picture_id('https://example.test/a.png'), None)
S.eq('ids · broken data has none', (PI.picture_id('data:image/png;base64,A'), PI.picture_id('data:image/png,raw'), PI.picture_id(None)),
     (None, None, None))
for url, want in (('http://127.0.0.1:8010/v1/chat/completions', True), ('http://localhost:8000/v1', True),
                  ('http://[::1]:8000/v1', True), ('http://10.0.0.5:8000/v1', True), ('http://192.168.1.20/v1', True),
                  ('http://100.101.102.103:8000/v1', True), ('http://petal.localhost/v1', True),
                  ('https://api.openai.com/v1/chat/completions', False), ('https://example.test/v1', False),
                  ('http://8.8.8.8/v1', False), ('not a url', False), (None, False)):
    S.eq(f'ids · local? {url}', PI.is_local(url), want)


def req(*pics, words='look'):
    return {'model': 'm', 'stream': True, 'messages': [
        {'role': 'system', 'content': 'card'},
        {'role': 'user', 'content': [{'type': 'text', 'text': words}, *[{'type': 'image_url', 'image_url': {'url': u}} for u in pics]]},
        {'role': 'assistant', 'content': 'seen'},
        {'role': 'user', 'content': 'and now?'}]}


LOCAL = 'http://127.0.0.1:8010/v1/chat/completions'
os.environ.pop(PI.IDS_ENV, None)
before = req(url1, url2)
frozen = copy.deepcopy(before)
out = PI.stamp_ids(before, LOCAL)
parts = out['messages'][1]['content']
S.eq('ids · every picture part carries its name', [p.get('uuid') for p in parts[1:]], [PI.picture_id(url1), PI.picture_id(url2)])
S.eq('ids · only `uuid` was added: words, order and every other key as they were',
     [{k: v for k, v in p.items() if k != 'uuid'} for p in parts], frozen['messages'][1]['content'])
S.eq('ids · the other messages are the very same', [out['messages'][i] for i in (0, 2, 3)], [frozen['messages'][i] for i in (0, 2, 3)])
S.eq('ids · the request it was given is never changed (copied where it changes)', before, frozen)
S.eq('ids · twice is the same as once', PI.stamp_ids(out, LOCAL), out)
plain = req(words='no pictures here')
plain['messages'][1]['content'] = 'no pictures here'
S.true('ids · a request without pictures comes back as the very same object', PI.stamp_ids(plain, LOCAL) is plain)
S.eq('ids · …byte for byte', json.dumps(PI.stamp_ids(copy.deepcopy(plain), LOCAL)), json.dumps(plain))
S.true('ids · a model outside her machine or network: untouched (local, the default)',
       PI.stamp_ids(req(url1), 'https://api.openai.com/v1/chat/completions') == req(url1))
os.environ[PI.IDS_ENV] = 'all'
S.eq('ids · all: every model gets them', PI.stamp_ids(req(url1), 'https://example.test/v1')['messages'][1]['content'][1].get('uuid'),
     PI.picture_id(url1))
os.environ[PI.IDS_ENV] = 'off'
S.eq('ids · off: sent exactly as before, even to her own vLLM', PI.stamp_ids(req(url1), LOCAL), req(url1))
os.environ[PI.IDS_ENV] = 'sideways'
S.eq('ids · an unknown mode reads as local', PI.ids_mode(), 'local')
os.environ.pop(PI.IDS_ENV, None)
link = req('https://example.test/a.png', url1)
got = PI.stamp_ids(link, LOCAL)['messages'][1]['content']
S.eq('ids · a link is left as it came, the data beside it is named', ['uuid' in got[1], got[2].get('uuid')], [False, PI.picture_id(url1)])
told = req(url1)
told['messages'][1]['content'][1]['uuid'] = 'someone-else'
S.eq("ids · a name that isn't its bytes' is set right", PI.stamp_ids(told, LOCAL)['messages'][1]['content'][1]['uuid'], PI.picture_id(url1))
str_form = {'messages': [{'role': 'user', 'content': [{'type': 'image_url', 'image_url': url1}]}]}
S.eq('ids · the short form (image_url as a string) too', PI.stamp_ids(str_form, LOCAL)['messages'][0]['content'][0].get('uuid'),
     PI.picture_id(url1))
S.eq('ids · counted for her status', PI.status()['named'] >= 6 and PI.status()['ids'] == 'local', True)
S.true('ids · never raises on odd shapes', PI.stamp_ids({'messages': [None, 3, {'content': [None, 'x']}]}, LOCAL) is not None)

# ── 🖼️ her notes: a note is never shared (A-PICS-b) ──
S.eq('notes · numbered lines map to their pictures', PI.parse('1. a lotus\n2. the moon', 2), ['a lotus', 'the moon'])
S.eq('notes · one picture takes the whole answer (numbering let go)', PI.parse('1. a lotus on dark water', 1), ['a lotus on dark water'])
S.eq('notes · …a few lines about one picture, said together', PI.parse('a lotus\non dark water', 1), ['a lotus on dark water'])
S.eq('notes · an answer about several pictures that is not numbered gives no note (never shared by all)',
     PI.parse('a lotus and a moon', 2), [])
S.eq('notes · a list that misses a picture gives none', PI.parse('1. a lotus\n3. a star', 3), [])
S.eq('notes · a number said twice gives none', PI.parse('1. a lotus\n1. a moon\n2. a star', 2), [])
S.eq('notes · a number past her pictures gives none', PI.parse('1. a lotus\n2. a moon\n3. a star', 2), [])
S.eq('notes · a line before the numbered ones is let go', PI.parse('what I saw:\n**1.** a lotus\n2) a moon', 2), ['a lotus', 'a moon'])
S.eq('notes · thinking never kept', PI.parse('<think>hm</think>1. a lotus', 1), ['a lotus'])
S.eq('notes · nothing written, no note', (PI.parse('  ', 1), PI.parse(None, 2), PI.parse('1.', 1)), ([], [], []))
long = PI.parse('word ' * 200, 1)[0]
S.true('notes · a long note cut at a word', len(long) <= PI.NOTE_CHARS + 1 and long.endswith('…'), len(long))
S.eq('notes · keyed by the picture itself', PI.notes_of({'petal_seen': {'notes': [{'n': 1, 'pic': 'abc', 'note': 'a lotus'}]}}), {'abc': 'a lotus'})
OLD_SHARED = {'notes': [{'n': 1, 'pic': 'abc', 'note': 'a lotus and a moon'}, {'n': 2, 'pic': 'def', 'note': 'a lotus and a moon'}],
              'at': 1, 'by': 'r', 'model': 'm', 'ms': 1, 'how': 'eyes', 'shared': True, 'words': 'shipped'}
S.eq("notes · an older note shared by every picture is no one's note (kept on her message, never used)",
     PI.notes_of({'petal_seen': OLD_SHARED}), {})
S.eq('notes · where each note stands', [PI.seen_of({'petal_seen': OLD_SHARED}, 'abc'), PI.seen_of({}, 'abc'),
                                         PI.seen_of({'petal_seen': {'v': 2, 'notes': [{'n': 1, 'pic': 'abc', 'note': 'x'}], 'missing': [2]}}, 'abc'),
                                         PI.seen_of({'petal_seen': {'v': 2, 'notes': [{'n': 1, 'pic': 'abc', 'note': 'x'}], 'missing': [2]}}, 'def')],
     ['shared', 'pending', 'hers', 'missing'])

# ── 🖼️ one picture alone in its ask (A-PICS-b) ──
A1, A2, A3, E1 = (turns.picture(s_, 32, 24) for s_ in (71, 72, 73, 74))
asked = [{'role': 'system', 'content': 'card'},
         {'role': 'user', 'content': [{'type': 'text', 'text': 'an earlier one'}, {'type': 'image_url', 'image_url': {'url': E1}}]},
         {'role': 'assistant', 'content': 'seen'},
         {'role': 'user', 'content': [{'type': 'text', 'text': 'three for you'},
                                      *[{'type': 'image_url', 'image_url': {'url': u}, 'uuid': f'id{i}'} for i, u in enumerate((A1, A2, A3), 1)]]}]
frozen_asked = copy.deepcopy(asked)
S.eq('alone · her message as it was sent holds three', PI._sent_pictures(asked), 3)
two = PI._alone(asked, 2, 3)
S.eq('alone · picture 2 alone in her message, with its name, her words kept',
     two[3]['content'], [{'type': 'text', 'text': 'three for you'}, {'type': 'image_url', 'image_url': {'url': A2}, 'uuid': 'id2'}])
S.eq('alone · every other picture let go, in every message (all the words stay)',
     (two[1]['content'], two[0], two[2]), ([{'type': 'text', 'text': 'an earlier one'}], asked[0], asked[2]))
S.eq('alone · one picture in sight, nothing else', sum(1 for m in two for p_ in (m['content'] if isinstance(m['content'], list) else [])
                                                      if p_.get('type') == 'image_url'), 1)
S.eq('alone · the request she answered is never changed', asked, frozen_asked)
S.eq('alone · each picture its own ask', [PI._picture_url(PI._alone(asked, k, 3)[3]['content'][1]) for k in (1, 2, 3)], [A1, A2, A3])
S.eq("alone · her message not there as it was sent: no ask built", (PI._alone(asked, 1, 2), PI._alone(asked, 4, 3), PI._alone([], 1, 1)),
     (None, None, None))
S.eq('alone · her words, shipped', [n for n in ('ask', 'in place', 'alone') if PI.WORDS.words()[n][0].strip()], ['ask', 'in place', 'alone'])
from open_webui.utils.petal_lounge import render  # noqa: E402
one, _ = render(PI.WORDS.words()['alone'][0], {'user': 'her', 'pictures': '3', 'n': '2'}, PI.SLOTS)
S.true('alone · the ask names which picture it is, and how many she shared', 'picture 2 of the 3' in one and '{{' not in one, one)

# ── 🖼️ one picture's form, as the send makes it and the page shows it ──
PF = dict(hand=None, newest=False, replies_after=1, note='a pink lotus', n=1, prefs=PI.prefs_of(None), pinned=False)
S.eq('form · faded into her note: her in-place line', PI.picture_form(**PF)[:2], ('note', 'faded'))
S.true('form · …the line carries her note', 'a pink lotus' in PI.picture_form(**PF)[2])
S.eq('form · her eye off: nothing, even with a note of its own', PI.picture_form(**{**PF, 'hand': 'forget'}), ('none', 'forgot', ''))
S.eq('form · a faded picture becomes nothing when she says so', PI.picture_form(**{**PF, 'prefs': {**PF['prefs'], 'becomes': 'nothing'}}),
     ('none', 'faded', ''))
S.eq('form · no note of its own: whole, waiting', PI.picture_form(**{**PF, 'note': None})[:2], ('whole', 'waiting'))
real_line = PI.in_place
PI.in_place = lambda note, n: ''
try:
    S.eq('form · her in-place words silenced: the picture keeps its place, said so', PI.picture_form(**PF), ('whole', 'silent', ''))
finally:
    PI.in_place = real_line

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
S.eq('probe · the same start: the first change is the new reply', (ch2['where'], ch2['pictures_kept'], ch2['pictures_again']), ('reply', 1, 0))
S.true('probe · …and most of it could be kept', ch2['reuse'] > 0.5, ch2)
S.eq('probe · the very same request', PX.first_change(b2, b2)['same'], True)
S.eq("probe · vLLM's own count", (PX.cached_of({'prompt_tokens_details': {'cached_tokens': 96}}), PX.prompt_of({'prompt_tokens': 120})), (96, 120))
S.eq('probe · no count when vLLM gave none', PX.cached_of({'prompt_tokens': 3}), None)
S.true('probe · the verdict names a changing system message',
       'inside the system message' in PX.verdict([{}, {}], {'turns': 2, 'where': {'system': 1}, 'sources': {'🕰 the hour': 1}}))
named = PI.stamp_ids({'messages': b}, LOCAL)['messages']
S.eq("probe · each picture's name, in order", PX.picture_ids(named), [PI.picture_id(turns.picture(1, 512, 512))])
S.eq('probe · a picture sent without one', PX.picture_ids(b), [None])
S.eq('probe · the same picture kept its name from turn to turn', PX._same_picture_ids(named, named), (1, 0))
S.eq('probe · …and a name that changed is seen', PX._same_picture_ids(b, named), (1, 1))
v = PX.verdict([{}, {}], {'turns': 2, 'where': {'system': 1}, 'sources': {}, 'pictures': 3, 'named': 3, 'ids_stable': True})
S.true('probe · the verdict says the pictures carried their names', '3 of 3 picture parts carried their id' in v and 'once' in v, v)
S.true('probe · …and never speaks of a steady start', 'steady' not in v, v)
S.done()

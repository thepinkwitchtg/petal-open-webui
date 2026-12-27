"""🧪 py · the fork's small pure pieces: kinds, chat ids, the temp counter, picks, the fusion check, the arms' search,
the fork's home, hush's version guard, voice tags, her words, the gentle stop (contracts 0 · 8 · §11.1–11.3 · A29–A54)"""

import json
import os
import random
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from env import FORK, isolate  # noqa: E402

ROOT = isolate('units-core')
from check import Suite, raises  # noqa: E402

S = Suite('py · units-core')

from open_webui.utils import chat_id as C  # noqa: E402
from open_webui.utils import petal_kind as K  # noqa: E402

# ── 🏷️ A51 · the kind a call names at the wellspring ──
for meta, want in [({'task': 'petal_hush'}, 'whisper'), ({'task': 'petal_titles'}, 'task'), ({'task': 'petal_seen'}, 'task'), ({'task': 'petal_fusion_read'}, 'task'),
                   ({'petal_stream': {'profile': 'x'}}, 'stream'), ({}, None), (None, None), ({'task': 'title_generation'}, None),
                   ({'petal_stream': 'not a dict'}, None)]:
    S.eq(f'kind · {meta!r} → {want}', K.kind_of(meta), want)
h = K.stamp({}, {'task': 'petal_hush'})
S.eq('kind · stamp names hush a whisper', h.get('X-Petal-Kind'), 'whisper')
S.eq('kind · stamp leaves her turn unnamed', K.stamp({'a': '1'}, {}), {'a': '1'})

# ── 🧪 contract 0 · saved chats only ──
for cid, saved in [('abc-123', True), ('temporary:x', False), ('local:x', False), ('channel:x', False),
                   ('folder:x', False), (None, False), ('', False)]:
    S.eq(f'chat id · {cid!r} saved={saved}', C.is_saved_chat_id(cid), saved)
S.eq('chat id · temporary prefix', C.is_temporary_chat_id('temporary:abc'), True)
S.eq('chat id · the legacy local prefix is temporary too', C.is_temporary_chat_id('local:abc'), True)

from open_webui.utils import petal_temp_chats as T  # noqa: E402


def _temp_counter():
    p = ROOT / 'app' / 'temp-chats' / 'opened.jsonl'
    assert T.note_opened('temporary:one', now=1000) is True
    assert T.note_opened('temporary:one', now=1001) is False  # once per process
    assert T.note_opened('saved-chat-id', now=1002) is False  # a saved chat is never counted
    lines = [json.loads(x) for x in p.read_text().splitlines()]
    assert lines == [{'at': 1000}], lines  # the time only: no id, no hash, no model, no title, no words
    assert oct(p.parent.stat().st_mode & 0o777) == '0o700'


S.check('temp counter · the time only, once per chat, never a saved chat (contract 0)', _temp_counter)

# ── 🍒 picks: the frame, the wire, the baseline (A29b · A30c · A54) ──
from open_webui.utils import petal_pick as P  # noqa: E402

base = {'model': 'm', 'messages': [{'role': 'user', 'content': 'hi'}], 'seed': 7,
        'vllm_xargs': {'petal_steer': {'strings': {'a': 0.2}, 'strength': 1}, 'petal_tag': 't'}}
twin = json.loads(json.dumps(base))
twin['seed'] = 99
twin['vllm_xargs']['petal_steer'] = {'strings': {'a': 0.4}, 'strength': 1}
S.eq('pick · frame_sha is blind to the seed and the pull (siblings share one frame)', P.frame_sha(base), P.frame_sha(twin))
other = json.loads(json.dumps(base))
other['messages'][0]['content'] = 'hello'
S.true('pick · frame_sha moves with the words', P.frame_sha(base) != P.frame_sha(other))
S.eq('pick · frame_sha is 64 hex', len(P.frame_sha(base)), 64)
only = {'model': 'm', 'messages': [], 'vllm_xargs': {'petal_steer': '{}'}}
S.eq('pick · an emptied vllm_xargs drops out of the frame', P.frame_sha(only), P.frame_sha({'model': 'm', 'messages': []}))
w = P.wire_steer(json.loads(json.dumps(base)))
S.true('pick · wire_steer sends the steer as a JSON string (vLLM refuses an object)', isinstance(w['vllm_xargs']['petal_steer'], str))
S.eq('pick · wire_steer keeps the steer readable', json.loads(w['vllm_xargs']['petal_steer']), base['vllm_xargs']['petal_steer'])
S.eq('pick · wire_steer leaves a string alone', P.wire_steer({'vllm_xargs': {'petal_steer': '{"x":1}'}})['vllm_xargs']['petal_steer'], '{"x":1}')
for xargs, want in [
    (None, {'strength': 0}),
    ({}, {'strength': 0}),
    ({'petal_steer': {'blend': 'daemon', 'strength': 0.3}}, {'blend': 'daemon', 'strength': 0.3}),
    ({'petal_steer': '{"blend": "daemon", "strength": 0.25}'}, {'blend': 'daemon', 'strength': 0.25}),
    ({'petal_steer': {'strings': {'a': 0.5}, 'strength': 0.4}}, {'string': 'a', 'strength': 0.2}),
    ({'petal_steer': {'strings': {'a': 0.5, 'b': -0.8}, 'strength': 0.5}},
     {'string': 'a+b', 'strength': -0.4, 'strings': {'a': 0.25, 'b': -0.4}}),
    ({'petal_steer': 'not json'}, {'strength': None, 'unread': 'petal_steer'}),
    ({'petal_steer': {'blend': 'daemon'}}, {'blend': 'daemon', 'strength': None, 'unread': 'strength'}),
    ({'petal_blend': 'daemon', 'petal_strength': '0.2'}, {'blend': 'daemon', 'strength': 0.2}),
    ({'petal_steer': {'strings': {'a': 'x'}, 'strength': 1}}, {'strength': None, 'unread': 'strength'}),
]:
    S.eq(f'pick · baseline_of {json.dumps(xargs)[:70]}', P.baseline_of(xargs), want)
S.eq('pick · under an arm a steered side played no baseline', P.played_baseline({'arm': {'steered': True}}, {'vllm_xargs': {'petal_steer': {'blend': 'x', 'strength': 0.3}}}), {'strength': 0})
S.eq('pick · what an arm replaced rides beside it', P.played_baseline({'arm': {'steered': True}, 'baseline': {'strength': 0, 'replaced': {'blend': 'x', 'strength': 0.3}}}, {}),
     {'strength': 0, 'replaced': {'blend': 'x', 'strength': 0.3}})
S.eq('pick · nothing asks for a pick by itself', P.should_offer({'user_id': 'u'}), (False, 'nothing asks for a pick yet'))


def _offer_trigger():
    P.OFFERS.append(lambda ctx: (True, 'a stand-in trigger'))
    try:
        assert P.should_offer({}) == (True, 'a stand-in trigger')
    finally:
        P.OFFERS.pop()


S.check('pick · a registered trigger arms the next reply', _offer_trigger)


def _offer_trigger_fails():
    def boom(ctx):
        raise RuntimeError('x')
    P.OFFERS.append(boom)
    try:
        assert P.should_offer({})[0] is False  # a trigger never costs her the turn
    finally:
        P.OFFERS.pop()


S.check('pick · a failing trigger never costs her the turn', _offer_trigger_fails)

# ── 🌕 the fusion check (A34) ──
from open_webui.utils import petal_fusion as F  # noqa: E402

S.eq('fusion · rules default', F.rules(None), {'on': True, 'start': F.START, 'floor': F.FLOOR})
S.eq('fusion · out-of-range settings fall back', F.rules({'start': 0, 'floor': 9999}), {'on': True, 'start': F.START, 'floor': F.FLOOR})
S.eq('fusion · the floor never asks more often than the start', F.rules({'start': 50, 'floor': 10})['floor'], 50)
S.eq('fusion · off is off', F.rules({'on': False})['on'], False)
# A58 · it learns from results (her moon against Petal's read), never from a count
S.true('fusion · nothing learned yet: 1 in her start', abs(F.rate(F.learned([])) - 1 / F.START) < 1e-9)
S.true('fusion · a count of answers alone moves nothing (no read, no result)', abs(F.rate(F.learned([{'at': 0}] * 50)) - 1 / F.START) < 1e-9)
now = time.time()
hits = [{'hit': True, 'at': now}] * 10
S.true('fusion · hits ask less', F.rate(F.learned(hits, now)) < F.rate(F.learned(hits[:2], now)) < F.rate(F.learned([], now)))
S.true('fusion · a miss asks sooner', F.rate(F.learned(hits + [{'hit': False, 'at': now}], now)) > F.rate(F.learned(hits, now)))
S.true('fusion · never past her floor, never above her start',
       F.spacing(5.0) == F.FLOOR and F.spacing(-1) == F.START and F.rate(F.learned([{'hit': True, 'at': now}] * 10_000, now)) >= 1 / F.FLOOR - 1e-12)
S.eq('fusion · trust is earned, never assumed (a first hit, two unproven reads beside it)', F.learned([{'hit': True, 'at': now}], now)['trust'],
     round(1 / 3, 4))
S.eq('fusion · a result weighs 1 new, ½ at 30 days, never below 0.2', (F.weight(0), F.weight(30 * 86400), F.weight(10_000 * 86400)),
     (1.0, 0.5, F.W_FLOOR))
old_hit, new_miss = {'hit': True, 'at': now - 400 * 86400}, {'hit': False, 'at': now}
S.true('fusion · an old result fades but still counts (the floor)', 0 < F.learned([old_hit, new_miss], now)['weighted'] < 0.5,
       F.learned([old_hit, new_miss], now))
S.eq('fusion · her moon against Petal\'s read', [F.hit_of({'score': a}, b) for a, b in
                                                [('flowing', 'flowing'), ('off', 'flowing'), ('mixed', 'off'), ('flowing', 'mixed'), (None, 'off')]],
     [True, False, False, None, None])
S.eq('fusion · her read: the first moon word', F.parse_read('Off, I think.')['score'], 'off')
S.eq('fusion · no moon word, no read', F.parse_read('it is lovely'), None)
lp = {'content': [{'token': 'Flow', 'top_logprobs': [{'token': 'Flow', 'logprob': -0.1}, {'token': ' off', 'logprob': -2.5},
                                                     {'token': 'Mixed', 'logprob': -3.0}, {'token': 'The', 'logprob': -4.0}]}]}
pr = F.parse_read('Flowing', lp)['p']
S.true('fusion · her read\'s chances from the first token', pr['flowing'] > 0.8 and pr['off'] > pr['mixed'] > 0 and abs(sum(pr.values()) - 1) < 1e-3, pr)
S.eq('fusion · every(0.2) reads 1 in 5', F.every(0.2), 5)
S.eq('fusion · a chance of zero reads 0', F.every(0), 0)
young = {'saved': True, 'reply': {'role': 'assistant', 'done': True}, 'stretch': {'replies': 1}}
for ctx, part in [({'saved': False}, 'temporary'), ({'saved': True, 'internal': True}, 'internal'),
                  ({'saved': True, 'reply': {'role': 'user'}}, 'only a reply'),
                  ({'saved': True, 'reply': {'role': 'assistant', 'done': False}}, 'finished'),
                  ({'saved': True, 'reply': {'role': 'assistant', 'done': True, 'petal_pick': {}}}, 'pick'),
                  (young, 'young'),
                  ({**young, 'stretch': {'replies': 5}, 'asked_in_stretch': True}, 'already asked')]:
    S.true(f'fusion · rails: {part}', part in (F.rails(ctx) or ''), F.rails(ctx))
ready = {**young, 'stretch': {'replies': 5}, 'answers': 0, 'rules': F.rules(None), 'learner': F.learned([])}
S.eq('fusion · inside the rails, a lucky draw asks', F.fusion_should_ask({**ready, 'rng': random.Random(1) if False else type('R', (), {'random': lambda s: 0.0})()})[0], True)
S.eq('fusion · an unlucky draw waits', F.fusion_should_ask({**ready, 'rng': type('R', (), {'random': lambda s: 0.999})()})[0], False)
S.eq('fusion · the check off never asks', F.fusion_should_ask({**ready, 'rules': {'on': False}}), (False, 'the fusion check is off'))
S.eq('fusion · ask_fusion holds the rails over any decider', P.ask_fusion({'saved': False})[0], False)
said = F.fusion_should_ask({**ready, 'learner': F.learned(hits, now), 'rng': type('R', (), {'random': lambda s: 0.0})()})[1]
S.true('fusion · an ask says her read so far, never a count of turns', 'her read 10 of 10' in said, said)

# ── 🍒 the arms' search (A30b) ──
from open_webui.utils import petal_arms as A  # noqa: E402

S.eq('arms · the cap is 0.5 and the grid 0.001', (A.CAP, A.GRID), (0.5, 0.001))


def _arms_point():
    rng = random.Random(7)
    pts = [A.point('pull:a', 0.3, rng) for _ in range(40)]
    assert all(0 <= p <= 0.3 + 1e-9 for p in pts), pts  # inside the card's end
    assert all(abs(round(p / A.GRID) * A.GRID - p) < 1e-9 for p in pts)  # on the grid


S.check('arms · a pull stays inside the cap, on the grid', _arms_point)


def _arms_learn():
    A.tried('pull:b', 0.3, 0.2, ['m1', 'm2'], 1, now=time.time())
    before = A.view('pull:b')
    got = A.learn('m2', True)
    assert got is not None and A.view('pull:b') != before
    home = A.home()
    assert home.exists() and oct(home.stat().st_mode & 0o777) in ('0o600', '0o700'), home


S.check('arms · her 💗 teaches the search, kept 600 in her app data', _arms_learn)

# ── 🏡 the fork's home moves once (A42) ──
from open_webui.utils import petal_home as H  # noqa: E402


def _home_moves():
    base = ROOT / 'homecase'
    (base / 'open-webui' / 'stream').mkdir(parents=True)
    (base / 'open-webui' / 'stream' / 'a.md').write_text('a')
    (base / 'open-webui' / 'thanks.json').write_text('{}')
    (base / 'petal-open-webui').mkdir()
    (base / 'petal-open-webui' / 'thanks.json').write_text('{"mine": 1}')
    out = H.settle(base)
    assert out == {'moved': 2, 'clashes': 1}, out
    assert (base / 'petal-open-webui' / 'thanks.json').read_text() == '{"mine": 1}'  # never overwritten
    assert any(p.name.startswith('thanks') and 'open-webui' in p.name for p in (base / 'petal-open-webui').iterdir())
    assert (base / 'open-webui' / 'README.md').exists()
    assert H.settle(base) == {'moved': 0, 'clashes': 0}  # once


S.check('home · open-webui → petal-open-webui once, a clash keeps both, never overwrites', _home_moves)

# ── 🌸 hush's version guard (A49) ──
from open_webui.utils import petal_hush_guard as G  # noqa: E402

S.eq('hush guard · the block names its newest changelog line', G.block_version('# >>> petal · hush · begin >>>\n# v0.3 · a\n# v0.21 · b\n# v0.9 · c\n# <<< petal · hush · end <<<\n'), (0, 21))
S.eq('hush guard · no end marker, no block', G.block_version('# >>> petal · hush · begin >>>\n# v0.21 · words\n'), None)
S.eq("hush guard · the fork's own tasks.py carries block v0.28 (A-HUSH-b: her dials honoured as she set them, never mid listening)", G.block_version((FORK / 'backend/open_webui/routers/tasks.py').read_text()), (0, 28))
S.eq("hush guard · the fork's own hush.js needs a block ≥ 0.28 (her dials' notes, the listening answer)", G.page_needs((FORK / 'static/static/petal/hush.js').read_text()), (0, 28))
S.eq('hush guard · the page names what it needs', G.page_needs("needs the server's hush block ≥ 0.21"), (0, 21))
S.eq('hush guard · no version line, no version', G.block_version('nothing'), None)


def _hush_guard_check():
    tp = ROOT / 'tasks.py'
    tp.write_text('# >>> petal · hush · begin >>>\n# v0.21 · x\n# v0.20 · y\n# <<< petal · hush · end <<<\n')
    js = ROOT / 'hush.js'
    js.write_text("/* petal · hush · v0.21 · needs the server's hush block ≥ 0.22 */")
    out = G.check(tp, [js])
    assert isinstance(out, dict) and out, out
    assert json.dumps(out).count('0.2') >= 1


S.check('hush guard · an older block than the page needs is named', _hush_guard_check)

# ── 🎙️ A51 · voice tags ──
from open_webui.utils import petal_voice_tags as V  # noqa: E402

rs, c = V.runs('Hi. <voice name="nova">Deep.</voice> Back.')
S.eq('tags · runs: home, nova, home', [r['voice'] for r in rs], [None, 'nova', None])
S.eq('tags · runs keep the words', ''.join(r['text'] for r in rs), 'Hi. Deep. Back.')
S.eq('tags · counts', c, {'tags': 1, 'unclosed': 0, 'stray': 0, 'partial': 0})
_, c2 = V.runs('Hi. <voice name="nova">never closed')
S.eq('tags · an unclosed tag is counted', c2['unclosed'], 1)
_, c3 = V.runs('a stray </voice> close')
S.eq('tags · a stray close is counted', c3['stray'], 1)
S.eq('tags · a half-written tag at the end of a finished reply is stray', V.tag_counts('Hi <voi', True)['stray'], 1)
S.eq('tags · …while she still writes it is not', V.tag_counts('Hi <voi', False)['stray'], 0)
S.eq('tags · names in one form', [V.voice_key(n) for n in ('Rose Quartz', 'rose-quartz', 'rose_quartz', 'RoseQuartz')], ['rosequartz'] * 4)
S.eq('tags · code is words, whatever voice it sits in', [r['voice'] for r in V.runs('`<voice name="x">` plain')[0]], [None])
for attrs, want in [(' name="nova"', 'nova'), (" name='nova'", 'nova'), (' name=nova', 'nova'), ('="nova"', 'nova'), ('', '')]:
    S.eq(f'tags · tag_name({attrs!r})', V.tag_name(attrs), want)

# ── 🗣️ A45 · her words (the page's sentences) ──
from open_webui.utils import petal_words as W  # noqa: E402

LONG1 = 'The garden wakes slowly in a soft pink light this morning.'
LONG2 = 'Every petal turns toward the window where the warm glow pours in!'
LONG3 = 'A new paragraph opens here with its own quiet little thought.'
ps = W.parts(f'{LONG1} {LONG2}\n\n{LONG3}')
S.eq('words · sentences in order', [p['text'] for p in ps], [LONG1, LONG2, LONG3])
S.eq('words · a paragraph ends on its last sentence', [p['para_end'] for p in ps], [False, True, True])
S.eq("words · short sentences merge the page's way (under 4 words or 50 letters)", [p['text'] for p in W.parts('One. Two sentence!')], ['One. Two sentence!'])
S.eq('words · while she writes, the last part waits', [p['text'] for p in W.whole(f'{LONG1} {LONG2}', False)], [LONG1])
S.eq('words · once she is done, every part', len(W.whole(f'{LONG1} {LONG2}', True)), 2)
S.eq('words · pictures never enter her voice', W.without_pictures('See ![a](b.png) this <img src="x"> too').split(), ['See', 'this', 'too'])
vp = W.parts('Hi there. <voice name="nova">Deep line.</voice> Back home.')
S.eq('words · a tagged passage carries its voice', [p.get('voice') for p in vp], [None, 'nova', None])
S.eq('words · emoji fall away from what she says', W.clean_text('Hi 💗 there'), 'Hi  there')
S.true('words · js_len counts UTF-16 units', W.js_len('💗') == 2)
S.eq('words · details never speak', W.remove_all_details('a <details><summary>x</summary>y</details> b').split(), ['a', 'b'])

# ── 🌙 contract 8 · the gentle stop ──
from open_webui.utils import petal_gentle_stop as GS  # noqa: E402


def _gentle_stop():
    f = GS.stop_file()
    assert str(f).startswith(str(ROOT)), f  # inside the stand-in app data
    assert GS.read_stop() is None
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps({'service': 'vllm', 'reason': 'a stand-in restart', 'since': 1}))
    got = GS.read_stop()
    assert got and got.get('service') == 'vllm', got
    f.unlink()


S.check('gentle stop · the launcher file is read, absent means awake', _gentle_stop)

sys.exit(S.done())

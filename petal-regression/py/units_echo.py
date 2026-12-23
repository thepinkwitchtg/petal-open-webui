"""🧪 py · A-ECHO (dec 22) · the server's pieces: picks without heartstrings (a bare pick draws no arm, takes every pull
off both sides at the dress, says `bare: true` and what it set down, a side written again stays bare; her setting's
word: only an explicit false lets a pick wear a pull) · whose voice a reply is (`petal_persona` read on the card, one
line, at most 64 characters, a page's save never drops it) · on stand-ins and her throwaway app data"""

import asyncio
import copy
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from env import isolate  # noqa: E402

ROOT = isolate('units-echo')
from check import Suite  # noqa: E402

S = Suite('py · units-echo')

from open_webui.utils import petal_persona as PE  # noqa: E402
from open_webui.utils import petal_pick as P  # noqa: E402

STEER = {'strings': {'rose-thread': 0.2}, 'strength': 1}

# ── her setting's word ──────────────────────────────────────────────────────────────────────────────────────────────
S.eq('bare · an older page that never says: bare', P.bare_asked(None), True)
S.eq('bare · her setting on: bare', P.bare_asked(True), True)
S.eq('bare · only an explicit false wears a pull', P.bare_asked(False), False)
S.eq('bare · a word that is not false stays bare', [P.bare_asked(x) for x in ('false', 0, '', [])], [True] * 4)


# ── the frame ───────────────────────────────────────────────────────────────────────────────────────────────────────
def frame_bare():
    async def go():
        arm = {'side': 0, 'steer': {'strings': {'rose-thread': 0.1}, 'strength': 1},
               'what': {'name': 'rose thread', 'kind': 'string', 'id': 'rose-thread', 'strength': 0.1}, 'by': P.BY_SEARCH}
        f = P.Frame(['ba', 'bb'], arm=arm, bare=True)
        assert f.bare is True and f.arm is None, 'a bare pick holds no arm, even one handed to it'
        assert f.record_for(0) == {'bare': True} and f.record_for(1) == {'bare': True}, (f.record_for(0), f.record_for(1))
        assert f.steer_for({'petal_pick': {'slot': 0}}) is None and f.steer_for({'petal_pick': {'slot': 1}}) is None
        plain = P.Frame(['pa', 'pb'])
        assert plain.bare is False and plain.record_for(0) == {} and plain.steer_for({'petal_pick': {'slot': 0}}) is P._KEEP
        return 'bare'

    return asyncio.run(go())


S.check('frame · a bare pick: no arm, {bare: true} on both, no pull on either side', frame_bare)


def dress_bare():
    for slot in (0, 1):
        form = {'messages': [], 'seed': 7, 'vllm_xargs': {'petal_steer': copy.deepcopy(STEER), 'petal_strength': 0.3,
                                                           'petal_blend': 'x', 'other': 1}}
        meta = {'petal_pick': {'pair': ['ba', 'bb'], 'slot': slot, 'bare': True}}
        out = P.dress(form, meta, steer=None)
        assert out['vllm_xargs'] == {'other': 1}, out['vllm_xargs']
        rec = meta['petal_pick']
        assert rec['bare'] is True and rec['pull'] is None, rec
        # what was set down, read the way vLLM would have played it: the short way's strength is k, s × k = 0.06
        assert rec['baseline'] == {'strength': 0, 'set_down': {'string': 'rose-thread', 'strength': 0.06}}, rec['baseline']
    # nothing set: nothing to set down
    form = {'messages': [], 'seed': 7}
    meta = {'petal_pick': {'pair': ['ba', 'bb'], 'slot': 0, 'bare': True}}
    P.dress(form, meta, steer=None)
    assert meta['petal_pick']['baseline'] == {'strength': 0} and 'vllm_xargs' not in form, meta
    return 'dressed'


S.check('dress · a bare side: every pull and short-way key taken off, baseline 0 and what it set down', dress_bare)


def serve_bare():
    async def go():
        f = P.Frame(['sa', 'sb'], bare=True)
        metas = []
        for slot in (0, 1):
            form = {'messages': [{'role': 'user', 'content': 'hi'}], 'seed': 3, 'vllm_xargs': {'petal_steer': copy.deepcopy(STEER)}}
            meta = {'petal_pick': {'pair': ['sa', 'sb'], 'slot': slot, **f.record_for(slot)}, P.WORE: {}}
            form = P.dress(form, meta, steer=f.steer_for(meta))
            metas.append((form, meta))
        first = await P.serve(metas[0][1], {k: v for k, v in metas[0][0].items() if k != 'metadata'})
        second = await P.serve(metas[1][1], {k: v for k, v in metas[1][0].items() if k != 'metadata'})
        for payload, (_form, meta) in zip((first, second), metas):
            assert 'petal_steer' not in (payload.get('vllm_xargs') or {}), payload
            rec = meta['petal_pick']
            assert rec['baseline'] == {'strength': 0, 'set_down': {'string': 'rose-thread', 'strength': 0.2}}, rec
            assert rec['bare'] is True and rec['pull'] is None, rec
            P.wore(meta, payload)
            assert meta[P.WORE] == {'strength': 0, 'by': 'none'}, meta[P.WORE]
        assert metas[0][1]['petal_pick']['frame_sha'] == metas[1][1]['petal_pick']['frame_sha'], 'one frame'
        return 'served'

    return asyncio.run(go())


S.check('serve · both sides go bare: no pull sent, one frame, 0 on both, what it wore says none', serve_bare)


def plain_pick_unchanged():
    form = {'messages': [], 'seed': 7, 'vllm_xargs': {'petal_steer': copy.deepcopy(STEER)}}
    meta = {'petal_pick': {'pair': ['ua', 'ub'], 'slot': 0}}
    P.dress(form, meta)  # a plain pick keeps its frame's pull (her switch off: today's picks)
    assert form['vllm_xargs']['petal_steer'] == STEER and meta['petal_pick']['baseline'] == {'string': 'rose-thread', 'strength': 0.2}
    assert 'bare' not in meta['petal_pick']
    return 'kept'


S.check('dress · her switch off: a plain pick keeps the pull it was built with (today\'s picks)', plain_pick_unchanged)


def again_keeps_bare():
    import inspect

    src = inspect.getsource(P.again)
    assert "'bare')" in src and 'frame.bare = True' in src, 'a side written again keeps the record word and goes bare'
    return 'again'


S.check('again · a bare pick\'s side written again stays bare (its record keeps the word)', again_keeps_bare)


# ── whose voice ─────────────────────────────────────────────────────────────────────────────────────────────────────
CARD = {'id': 'stand-card', 'info': {'meta': {'persona': '  Moth  Lantern  '}}}
S.eq('persona · read on the card, one line, spaces folded', PE.persona_of(CARD), 'Moth Lantern')
S.eq('persona · a bare card (meta at its top)', PE.persona_of({'meta': {'persona': 'moth'}}), 'moth')
S.eq('persona · none, empty or not a string: no stamp', [PE.stamp(x) for x in (
    {'info': {'meta': {}}}, {'info': {'meta': {'persona': '   '}}}, {'info': {'meta': {'persona': 7}}}, None, 'x')], [{}] * 5)
S.eq('persona · at most 64 characters', len(PE.persona_of({'info': {'meta': {'persona': 'm' * 200}}})), 64)
S.eq('persona · the stamp', PE.stamp(CARD), {'petal_persona': 'Moth Lantern'})
S.eq('persona · an entry\'s own stamp', (PE.stamp_of({'petal_persona': 'moth'}), PE.stamp_of({'petal_persona': ''}), PE.stamp_of(None)),
     ({'petal_persona': 'moth'}, {}, {}))


def page_save_keeps_it():
    from open_webui.models.chats import ChatTable

    assert 'petal_persona' in ChatTable.PETAL_STAMPS
    old = {'messages': {'r': {'id': 'r', 'role': 'assistant', 'content': 'hi', 'petal_persona': 'moth'}}, 'currentId': 'r'}
    page = {'messages': {'r': {'id': 'r', 'role': 'assistant', 'content': 'hi'}}, 'currentId': 'r'}
    merged = ChatTable.merge_history(old, page)
    assert merged['messages']['r'].get('petal_persona') == 'moth', merged
    forged = {'messages': {'r': {'id': 'r', 'role': 'assistant', 'content': 'hi', 'petal_persona': 'someone else'}}, 'currentId': 'r'}
    assert ChatTable.merge_history(old, forged)['messages']['r']['petal_persona'] == 'moth', 'the rig\'s copy wins'
    return 'kept'


S.check('persona · a page\'s save never drops it, nor writes another', page_save_keeps_it)

sys.exit(S.done())

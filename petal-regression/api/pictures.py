"""🧪 api · pictures in long chats (A58): a chat with three pictures, turn by turn, as Petal receives it

her card as it is (a live slot inside the system prompt) against the same card with her now-marker: where each turn
first differs from the one before, which part that is, how many earlier pictures the vision tower would read again,
and what a vLLM-like prefix cache (the stand-in model's, blocks of 16) really kept. the probe's door (her eyes) says
the same from what her eyes kept. one `@@petal-measure` line per card carries the numbers (the landing's report)"""

import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
import standins  # noqa: E402
import turns as T  # noqa: E402
from api import Api  # noqa: E402
from check import Suite  # noqa: E402

S = Suite('api · pictures in long chats')
A = Api()
standins.install(A)
standins.install_pictures(A)
A.get('/api/models')
A.model_knobs(prefix_cache=True)


def chat_for(card: str, title: str) -> str:
    return T.chat_for(A, card, title)


def turn(card: str, chat_id: str, parent, text: str, pictures=()):
    return T.turn(A, card, chat_id, parent, text, pictures)


picture = T.picture


def sitting(card: str, title: str, words=('look at this [[single]]', 'and this one [[single]]', 'the last one [[single]]',
                                          'what do you feel now [[single]]')):
    """four turns: a picture on each of the first three, words alone on the fourth"""
    cid = chat_for(card, title)
    parent, turns = None, []
    for i, text in enumerate(words):
        pics = (picture(100 + i + (0 if card == standins.PICTURES_CARD else 50)),) if i < 3 else ()
        aid, body, usage = turn(card, cid, parent, text, pics)
        turns.append({'reply': aid, 'body': body, 'usage': usage})
        parent = aid
        time.sleep(0.05)
    return cid, turns


def probe(cid: str) -> dict:
    r = A.get(f'/api/v1/petal/eyes/prefix?chat_id={cid}')
    assert r.status == 200, r
    return r.json


def cached(u: dict):
    d = (u or {}).get('prompt_tokens_details') or {}
    return d.get('cached_tokens'), (u or {}).get('prompt_tokens')


measures = {}
for card, title in ((standins.PICTURES_CARD, 'pictures · her card as it is'), (standins.STEADY_CARD, 'pictures · the steady start')):
    cid, turns = sitting(card, title)
    out = probe(cid)
    rows = out['rows']
    S.eq(f'{card} · her eyes kept every turn', len(rows), 4)
    hits = []
    for t in turns:
        c, p = cached(t['usage'])
        hits.append(round(c / p, 3) if c is not None and p else None)
    measures[card] = {
        'where': [((r.get('change') or {}).get('where'), (r.get('change') or {}).get('source'),
                   (r.get('change') or {}).get('after_pictures')) for r in rows],
        'pictures_again': [(r.get('change') or {}).get('pictures_again') for r in rows],
        'est_keep': [(r.get('change') or {}).get('reuse') for r in rows],
        'stand_in_kept': hits,
        'probe_vllm': [r.get('vllm_hit') for r in rows],
        'verdict': out['verdict'],
    }
    print('@@petal-measure ' + json.dumps({'card': card, **measures[card]}, ensure_ascii=False))

plain, steady = measures[standins.PICTURES_CARD], measures[standins.STEADY_CARD]
# her card as it is: the live slot changes the system message every turn, so every earlier picture is read again
S.true('as it is · every later turn changes inside the system message', all(w[0] == 'system' for w in plain['where'][1:]),
       plain['where'])
S.true('as it is · …and her eyes name the live slot as the part', all(w[1] == '🌙 stand-in readout' for w in plain['where'][1:]),
       plain['where'])
S.eq('as it is · every earlier picture is read again (1 · 2 · 3)', plain['pictures_again'][1:], [1, 2, 3])
S.true('as it is · the stand-in cache keeps almost nothing after the first turn',
       all(h is not None and h < 0.2 for h in plain['stand_in_kept'][1:]), plain['stand_in_kept'])
# the steady start: the slot rides after the history, the start never changes, no picture is read twice
S.true('steady · no turn changes inside the system message', all(w[0] != 'system' for w in steady['where'][1:]), steady['where'])
S.eq('steady · no earlier picture is read again', steady['pictures_again'][1:], [0, 0, 0])
S.true('steady · the words-only turn keeps nearly all of it', (steady['stand_in_kept'][3] or 0) > 0.85, steady['stand_in_kept'])
S.true('steady · it keeps more with every turn as the chat grows',
       all(a < b for a, b in zip(steady['stand_in_kept'][1:], steady['stand_in_kept'][2:])), steady['stand_in_kept'])
S.true("steady · the probe reads vLLM's own count from her replies", all(v is not None for v in steady['probe_vllm'][1:]),
       steady['probe_vllm'])
S.true('steady · it keeps far more than her card as it is, every turn',
       all(b > 20 * max(a, 0.001) for a, b in zip(plain['stand_in_kept'][1:], steady['stand_in_kept'][1:])),
       (plain['stand_in_kept'], steady['stand_in_kept']))


# ── what the steady start sends ──
def system_of(body):
    m = (body.get('messages') or [{}])[0]
    return m.get('content') if m.get('role') == 'system' and isinstance(m.get('content'), str) else ''


def last_user(body):
    for m in reversed(body.get('messages') or []):
        if m.get('role') == 'user':
            return m
    return {}


cid, turns = sitting(standins.STEADY_CARD, 'pictures · the marker', words=('one more [[single]]',))
sent = turns[0]['body']
S.true('marker · never reaches the model', '{{petal_now}}' not in json.dumps(sent), system_of(sent)[-200:])
S.true("marker · her now-section left the system message", standins.NOW_SLOT_LINE not in system_of(sent), system_of(sent)[-200:])
parts = last_user(sent).get('content') or []
kinds = [p.get('type') for p in parts] if isinstance(parts, list) else []
S.eq('marker · her latest message: her words, her picture, then the now-section', kinds, ['text', 'image_url', 'text'])
S.true('marker · …the now-section filled like her card (the live slot)',
       isinstance(parts, list) and standins.NOW_SLOT_LINE in (parts[-1].get('text') or '') and 'the garden clock reads' in (parts[-1].get('text') or ''),
       parts[-1] if parts else None)
eyes = A.get(f"/api/v1/petal/eyes?chat_id={cid}&message_id={turns[0]['reply']}").json or {}
srcs = [x.get('source') for x in (eyes.get('rounds') or [{}])[0].get('parts') or []]
S.true("marker · her eyes name where it landed (🧭 now)", '🧭 now' in srcs, srcs)

A.ui(petalPictures={'steady': False})
cid_off, turns_off = sitting(standins.STEADY_CARD, 'pictures · steady off', words=('steady off [[single]]',))
off = turns_off[0]['body']
S.true('steady off · the marker still never reaches the model', '{{petal_now}}' not in json.dumps(off), system_of(off)[-200:])
S.true('steady off · her now-section stays where she wrote it (the system message)',
       standins.NOW_SLOT_LINE in system_of(off) and 'the garden clock reads' in system_of(off), system_of(off)[-200:])
A.ui(petalPictures={'steady': True})


# ── her notes of what she saw ──
NOTE = 'a pink lotus opening on dark water'
A.model_knobs(prefix_cache=True, task=f'1. {NOTE}')
mark = A.model_mark()
cid, turns = sitting(standins.STEADY_CARD, 'pictures · her notes', words=('a lotus for you [[single]]', 'and a moon [[single]]',
                                                                          'tell me more [[single]]', 'and now? [[single]]'))
time.sleep(2.5)


def note_asks(since):
    return T.asks_by(A, since, 'petal-open-webui/seen')


asks = note_asks(mark)
S.eq('notes · one note ask per message with pictures (three here)', len(asks), 3)
first = asks[0]['body'] if asks else {}
S.eq('notes · the ask carries the very request she answered, then her reply, then the ask',
     (first.get('messages') or [])[:-2], (turns[0]['body'].get('messages') or []))
S.eq("notes · …her reply as she wrote it", ((first.get('messages') or [{}, {}])[-2]).get('role'), 'assistant')
S.true('notes · thinking off', (first.get('chat_template_kwargs') or {}).get('enable_thinking') is False, first.get('chat_template_kwargs'))
hist = ((A.get(f'/api/v1/chats/{cid}').json or {}).get('chat') or {}).get('history', {}).get('messages', {})
stamped = [m for m in hist.values() if m.get('role') == 'user' and isinstance(m.get('petal_seen'), dict)]
S.eq('notes · kept on her three picture messages', len(stamped), 3)
S.true("notes · her note, numbering let go", all((m['petal_seen'].get('notes') or [{}])[0].get('note') == NOTE for m in stamped),
       [m['petal_seen'] for m in stamped])
S.eq('notes · the words-only turn asked for no note', len(asks), 3)

# ── pictures fade into her notes, as her choice ──
A.ui(petalPictures={'steady': True, 'expire': True, 'after': 2})
parent = turns[-1]['reply']
aid, body, _u = turn(standins.STEADY_CARD, cid, parent, 'one more turn [[single]]')
users = [m for m in body.get('messages') or [] if m.get('role') == 'user']
pics_left = sum(1 for m in users if isinstance(m.get('content'), list) for p in m['content'] if p.get('type') == 'image_url')
S.eq('fade · all three pictures (2+ replies after each) reach her as her notes', pics_left, 0)
lines = [p.get('text') for m in users if isinstance(m.get('content'), list) for p in m['content']
         if p.get('type') == 'text' and NOTE in (p.get('text') or '')]
S.eq('fade · …in the in-place line, once per picture', len(lines), 3)
S.true("fade · …framed by her md's in-place words", all(l.startswith('‹ a picture ') for l in lines), lines)
again = ((A.get(f'/api/v1/chats/{cid}').json or {}).get('chat') or {}).get('history', {}).get('messages', {})
S.eq('fade · the chat she keeps still holds every picture', sum(len(m.get('files') or []) for m in again.values()), 3)
S.eq('fade · …and the reply after the fade wrote no note again', len(note_asks(mark)), 3)
eyes = A.get(f'/api/v1/petal/eyes?chat_id={cid}&message_id={aid}').json or {}
S.eq('fade · her eyes tint each note where its picture was', [x.get('source') for x in (eyes.get('rounds') or [{}])[0].get('parts') or []].count('🖼️ seen'), 3)
st = A.get(f'/api/v1/petal/pictures/chat/{cid}').json or {}
S.eq("fade · the heart row's numbers", {k: st.get(k) for k in ('keep', 'expire', 'after', 'pictures', 'noted', 'fading', 'waiting')},
     {'keep': False, 'expire': True, 'after': 2, 'pictures': 3, 'noted': 3, 'fading': 3, 'waiting': 0})

# ── the pin keeps every picture of the chat ──
r = A.post(f'/api/v1/petal/pictures/chat/{cid}', {'keep': True})
S.eq('pin · kept for this chat', (r.json or {}).get('keep'), True)
aid2, body2, _u = turn(standins.STEADY_CARD, cid, aid, 'pinned now [[single]]')
pics2 = sum(1 for m in body2.get('messages') or [] if m.get('role') == 'user' and isinstance(m.get('content'), list)
            for p in m['content'] if p.get('type') == 'image_url')
S.eq('pin · every picture reaches her again', pics2, 3)
S.eq('pin · nothing fades in a pinned chat', (A.get(f'/api/v1/petal/pictures/chat/{cid}').json or {}).get('fading'), 0)
pins = A.app() / 'petal-open-webui' / 'pictures' / 'chats.json'
S.eq('pin · kept as 600 beside the chat ids', oct(pins.stat().st_mode & 0o777) if pins.exists() else None, '0o600')
S.true('pin · holds chat ids and a time only', set(json.loads(pins.read_text())['chats'][cid]) == {'keep', 'at'})
r = A.post(f'/api/v1/petal/pictures/chat/{cid}', {'keep': False})
S.eq('pin · let go', (r.json or {}).get('keep'), False)
other = A.second_user()
S.eq("pin · someone else's chat reads as not found", A.get(f'/api/v1/petal/pictures/chat/{cid}', token=other).status, 404)
S.eq('pin · a temporary chat keeps nothing', A.get('/api/v1/petal/pictures/chat/temporary:123').status, 400)
A.ui(petalPictures={'steady': True, 'expire': False, 'after': 3})
A.model_knobs(prefix_cache=False)
S.done()

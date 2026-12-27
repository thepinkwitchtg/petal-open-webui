"""🧪 page · what Petal sees is what she sees (A-PICS-b): a mark on every picture, her note on a tap, her fade setting

desktop and phone: a saved chat holding three pictures of hers in one message, Petal's reply, and her notes of them
(the stand-in answers the ask for all three without numbers: she is asked again one picture at a time, so each note is
that picture's own) · after her reply every picture wears "her note", a tap on a mark shows that very picture's note,
the same tap closes it · her eye on one: whole, then off: its mark says nothing (and why), the rig's state says the same · her
setting "a faded picture becomes: nothing" saved from Settings → 🌸 Petal → 🖼️, and the marks follow it"""

import hashlib
import json
import sys
import time
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from check import Suite  # noqa: E402
from page import B, call, model_knobs, run, settings  # noqa: E402
import turns  # noqa: E402

S = Suite('page · what Petal sees')
HEART = '[data-petal-heart]'
FADE = {'v': 2, 'expire': True, 'after': 1, 'pin_art': False}
TOGETHER = 'a lotus, a moon and a star, all three at once'
OWN = 'only this one: {pic}'


def sha12(url: str) -> str:
    return hashlib.sha256(url.encode('utf-8', 'surrogatepass')).hexdigest()[:12]


def turn(cid: str, parent, text: str, pictures=()) -> tuple[str, str]:
    um = {'id': str(uuid.uuid4()), 'parentId': parent, 'childrenIds': [], 'role': 'user', 'content': text,
          'files': [{'type': 'image', 'url': u} for u in pictures], 'timestamp': int(time.time()), 'models': ['stub']}
    rid = str(uuid.uuid4())
    call('POST', '/api/chat/completions', {'model': 'stub', 'chat_id': cid, 'id': rid, 'parent_id': parent, 'user_message': um,
                                           'messages': [{'role': 'user', 'content': text}], 'stream': False})
    return um['id'], rid


def history(cid: str) -> dict:
    return ((call('GET', f'/api/v1/chats/{cid}') or {}).get('chat') or {}).get('history', {}).get('messages', {})


def chat_with_pictures(title: str, pictures: list) -> dict:
    """her pictures in one message, Petal's reply and her notes of them, then her words and Petal's reply"""
    cid = call('POST', '/api/v1/chats/new', {'chat': {'title': title, 'models': ['stub'], 'history': {'messages': {}, 'currentId': None},
                                                      'messages': []}})['id']
    u1, r1 = turn(cid, None, 'three for you [[single]]', pictures)
    end = time.time() + 40
    while time.time() < end and not isinstance((history(cid).get(u1) or {}).get('petal_seen'), dict):
        time.sleep(0.25)
    u2, r2 = turn(cid, r1, 'and my words after them [[single]]')
    return {'cid': cid, 'u1': u1, 'r1': r1, 'u2': u2, 'r2': r2, 'seen': (history(cid).get(u1) or {}).get('petal_seen')}


async def tap(p, sel):
    if p.device == 'phone':
        await p.p.tap(sel)
    else:
        await p.p.click(sel)


async def open_chat(p, cid: str):
    await p.p.goto(f'{B}/c/{cid}', wait_until='domcontentloaded')
    await p.p.wait_for_selector('#chat-input', timeout=60000)


def hand(mid: str, pic: str) -> str:
    return f'#message-{mid} [data-petal-picture="{pic}"]'


def attr(sel: str, name: str) -> str:
    return f"document.querySelector('{sel}')?.getAttribute('{name}')"


def text(sel: str) -> str:
    return f"(document.querySelector('{sel}')?.textContent ?? '').trim()"


async def marks_on_every_picture(p):
    settings(petalPictures=FADE)
    model_knobs(task=TOGETHER, task_one=OWN)
    pics = [turns.picture(51 + i, 192, 144) for i in range(3)]
    ps = [sha12(u) for u in pics]
    c = chat_with_pictures('what petal sees · three marks', pics)
    seen = c['seen'] or {}
    assert [n['note'] for n in seen.get('notes') or []] == [OWN.replace('{pic}', s) for s in ps], seen
    assert seen.get('shared') is False and seen.get('alone') is True, seen
    await open_chat(p, c['cid'])
    for s in ps:
        await p.until(f"{attr(hand(c['u1'], s), 'data-petal-picture-sends')} === 'note'", 20, what=f'picture {s} reaches her as her note')
    words = [await p.js(text(f"{hand(c['u1'], s)} [data-petal-picture-mark]")) for s in ps]
    assert words == ['her note'] * 3, words
    for s in ps:  # a tap on each mark: that very picture's own note
        await tap(p, f"{hand(c['u1'], s)} [data-petal-picture-mark]")
        told = await p.until(f"(() => {{ const t = {text(hand(c['u1'], s) + ' [data-petal-picture-tell]')}; return t.length > 0 && t }})()", 5,
                             what=f'the note of picture {s}')
        assert OWN.replace('{pic}', s) in told and 'her note stands in its place' in told, told
        assert not any(OWN.replace('{pic}', o) in told for o in ps if o != s), f'one note per picture: {told!r}'
        await tap(p, f"{hand(c['u1'], s)} [data-petal-picture-mark]")
        await p.until(f"!document.querySelector('{hand(c['u1'], s)} [data-petal-picture-tell]')", 5, what='the same tap closes it')
    await tap(p, f"{hand(c['u1'], ps[0])} [data-petal-picture-mark]")  # one note open, then her tap on another mark
    await p.p.wait_for_selector(f"{hand(c['u1'], ps[0])} [data-petal-picture-tell]", timeout=5000)
    await tap(p, f"{hand(c['u1'], ps[2])} [data-petal-picture-mark]")
    await p.until(f"!document.querySelector('{hand(c['u1'], ps[0])} [data-petal-picture-tell]')"
                  f" && !!document.querySelector('{hand(c['u1'], ps[2])} [data-petal-picture-tell]')", 5,
                  what='her tap on another mark: that one opens, the first closes (nothing moved under her finger first)')
    await tap(p, f"{hand(c['u1'], ps[2])} [data-petal-picture-mark]")
    eye = f"{hand(c['u1'], ps[1])} [data-petal-picture-eye]"
    await p.p.hover(hand(c['u1'], ps[1]))  # the eye shows on her picture (a hover; on her phone it stays in sight)
    await tap(p, eye)  # a picture resting as her note: the eye brings it back whole first
    await p.until(f"{attr(hand(c['u1'], ps[1]), 'data-petal-picture-sends')} === 'whole'", 10, what='brought back whole')
    assert await p.js(text(f"{hand(c['u1'], ps[1])} [data-petal-picture-mark]")) == 'whole'
    await tap(p, eye)  # …the same eye again: forgotten now
    await p.until(f"{attr(hand(c['u1'], ps[1]), 'data-petal-picture-sends')} === 'none'", 10, what='eye off: nothing')
    assert await p.js(text(f"{hand(c['u1'], ps[1])} [data-petal-picture-mark]")) == 'nothing'
    await tap(p, f"{hand(c['u1'], ps[1])} [data-petal-picture-mark]")
    told = await p.until(f"(() => {{ const t = {text(hand(c['u1'], ps[1]) + ' [data-petal-picture-tell]')}; return t.length > 0 && t }})()", 5,
                         what='why nothing')
    assert 'its eye is off' in told and OWN.replace('{pic}', ps[1]) in told, told
    st = call('GET', f"/api/v1/petal/hands/chat/{c['cid']}")
    shown = [await p.js(attr(hand(c['u1'], s), 'data-petal-picture-sends')) for s in ps]
    assert shown == [x['as'] for x in st['messages'][c['u1']]['pictures']] == ['note', 'none', 'note'], (shown, st['messages'][c['u1']])
    await tap(p, f"#message-{c['u2']} >> text=and my words after them")
    await p.until(f"!document.querySelector('{hand(c['u1'], ps[1])} [data-petal-picture-tell]')", 5, what='a tap outside closes it')
    return f"{' · '.join(words)} → eye off on 2: {shown}"


async def settings_becomes_nothing(p):
    settings(petalPictures=FADE)
    try:
        return await _settings_becomes_nothing(p)
    finally:
        settings(petalPictures=FADE)


async def _settings_becomes_nothing(p):
    model_knobs(task='1. a pink lotus on dark water')
    pic = turns.picture(61, 192, 144)
    c = chat_with_pictures('what petal sees · fade into nothing', [pic])
    await p.new_chat()
    if not await p.p.query_selector('.phh-sheet'):
        await tap(p, HEART)
    await p.p.wait_for_selector('.phh-sheet', state='visible', timeout=5000)
    await tap(p, '.phh-foot')
    await p.p.wait_for_selector('[data-pictures-becomes]', timeout=15000)
    row = await p.js("document.querySelector('[data-pictures-becomes]')?.closest('div.justify-between')?.textContent ?? ''")
    assert 'A faded picture becomes' in row and 'her note (the default)' in row, f'named on the setting: {row[:200]!r}'
    trigger = '[data-petal-select="petal-pictures-becomes"] button'
    await p.p.locator(trigger).first.scroll_into_view_if_needed()
    await tap(p, trigger)
    await p.p.wait_for_selector('[data-petal-option="nothing"]', state='visible', timeout=5000)
    await tap(p, '[data-petal-option="nothing"]')
    saved = """(async () => { const r = await fetch('/api/v1/users/user/settings', {credentials: 'same-origin'});
        const ui = (await r.json()).ui || {}; return ui.petalPictures && JSON.stringify(ui.petalPictures) })()"""
    got = await p.until(f"{saved}.then((s) => s && JSON.parse(s).becomes === 'nothing' && s)", 10, what='saved: nothing')
    assert '"v":2' in got, got
    await p.p.keyboard.press('Escape')
    await open_chat(p, c['cid'])
    await p.until(f"{attr(hand(c['u1'], sha12(pic)), 'data-petal-picture-sends')} === 'none'", 20, what='faded into nothing')
    word = await p.js(text(f"{hand(c['u1'], sha12(pic))} [data-petal-picture-mark]"))
    assert word == 'nothing', word
    await tap(p, f"{hand(c['u1'], sha12(pic))} [data-petal-picture-mark]")
    told = await p.until(f"(() => {{ const t = {text(hand(c['u1'], sha12(pic)) + ' [data-petal-picture-tell]')}; return t.length > 0 && t }})()",
                         5, what='why nothing')
    assert 'faded pictures become nothing (your setting)' in told and 'a pink lotus on dark water' in told, told
    st = call('GET', f"/api/v1/petal/hands/chat/{c['cid']}")
    assert (st.get('becomes'), [x['as'] for x in st['messages'][c['u1']]['pictures']]) == ('nothing', ['none']), st
    return f'saved nothing · the mark says {word}'


SCENARIOS = [
    ('a mark on every picture, her note on a tap, the eye off says nothing', marks_on_every_picture),
    ('her settings: a faded picture becomes nothing, the marks follow', settings_becomes_nothing),
]

try:
    run(S, SCENARIOS, fresh_chat=False)
finally:
    model_knobs()
    settings(petalPictures=None)
sys.exit(S.done())

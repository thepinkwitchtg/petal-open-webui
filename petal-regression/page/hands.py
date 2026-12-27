"""🧪 page · her hands (A59 · A-PICS-b): the eye on her picture (forget now: nothing reaches her · bring back, no
confirm), the mark on every picture (what Petal receives right now) and her note on a tap, the eye on any message
(set aside · brought back, the quiet mark), the key e on a focused message (desktop), the count of what she holds
near the heart, a reply sent from her page (streamed) stamped with what it held, her settings' art pin

desktop and phone: a saved chat holding her picture, Petal's reply and her note of it, then her words and a reply ·
the picture rests as her note after Petal's reply · one tap brings it back whole, the same tap forgets it again
(nothing reaches her) · a message's eye sets it aside (its box quiet, one small mark), the same eye brings it back ·
nothing is ever deleted"""

import asyncio
import json
import sys
import time
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from check import Skip, Suite  # noqa: E402
from page import B, call, model_knobs, run, settings  # noqa: E402
import turns  # noqa: E402

S = Suite('page · her hands')
NOTE = 'a pink lotus on dark water'
HEART = '[data-petal-heart]'


def turn(cid: str, parent, text: str, pictures=()) -> tuple[str, str]:
    um = {'id': str(uuid.uuid4()), 'parentId': parent, 'childrenIds': [], 'role': 'user', 'content': text,
          'files': [{'type': 'image', 'url': u} for u in pictures], 'timestamp': int(time.time()), 'models': ['stub']}
    rid = str(uuid.uuid4())
    call('POST', '/api/chat/completions', {'model': 'stub', 'chat_id': cid, 'id': rid, 'parent_id': parent, 'user_message': um,
                                           'messages': [{'role': 'user', 'content': text}], 'stream': False})
    return um['id'], rid


def history(cid: str) -> dict:
    return ((call('GET', f'/api/v1/chats/{cid}') or {}).get('chat') or {}).get('history', {}).get('messages', {})


FADE = {'v': 2, 'expire': True, 'after': 1, 'pin_art': False}  # her default, said as her own (no art pin from a scenario before)


def chat_with_a_picture(title: str) -> dict:
    """her picture, Petal's reply and her note of it, then her words and Petal's reply"""
    settings(petalPictures=FADE)
    cid = call('POST', '/api/v1/chats/new', {'chat': {'title': title, 'models': ['stub'], 'history': {'messages': {}, 'currentId': None},
                                                      'messages': []}})['id']
    u1, r1 = turn(cid, None, 'a lotus for you [[single]]', (turns.picture(31, 256, 192),))
    end = time.time() + 20
    while time.time() < end and not isinstance((history(cid).get(u1) or {}).get('petal_seen'), dict):
        time.sleep(0.25)
    u2, r2 = turn(cid, r1, 'and my words after it [[single]]')
    return {'cid': cid, 'u1': u1, 'r1': r1, 'u2': u2, 'r2': r2}


async def tap(p, sel):
    if p.device == 'phone':
        await p.p.tap(sel)
    else:
        await p.p.click(sel)


async def open_chat(p, cid: str):
    await p.p.goto(f'{B}/c/{cid}', wait_until='domcontentloaded')
    await p.p.wait_for_selector('#chat-input', timeout=60000)


def item(mid: str) -> str:
    return f"document.getElementById('message-{mid}')?.closest('.message-listitem')"


def picture_as(mid: str) -> str:
    return f"document.querySelector('#message-{mid} [data-petal-picture-as]')?.getAttribute('data-petal-picture-as')"


async def eye_on_her_picture(p):
    c = chat_with_a_picture('hands · the eye on her picture')
    await open_chat(p, c['cid'])
    await p.until(f"{picture_as(c['u1'])} === 'note'", 20, what='her picture resting as her note after Petal replied')
    mark = await p.js(f"document.querySelector('#message-{c['u1']} [data-petal-picture-mark]')?.textContent.trim()")
    assert mark == 'her note', mark
    # the resting picture is quieter: read once its 0.2 s fade has begun (a read at the flip's first frame still says 1)
    await p.until(f"getComputedStyle(document.querySelector('#message-{c['u1']} img')).opacity !== '1'", 3,
                  what='the resting picture is quieter')
    eye = f"#message-{c['u1']} [data-petal-picture-eye]"
    await tap(p, eye)
    await p.until(f"{picture_as(c['u1'])} === 'whole'", 10, what='brought back whole')
    whole = await p.js(f"document.querySelector('#message-{c['u1']} [data-petal-picture-mark]')?.textContent.trim()")
    assert whole == 'whole', f'a whole picture says so: {whole!r}'
    st = call('GET', f"/api/v1/petal/hands/chat/{c['cid']}")
    assert [(x['as'], x['why']) for x in st['messages'][c['u1']]['pictures']] == [('whole', 'back')], st['messages']
    await tap(p, eye)
    await p.until(f"{picture_as(c['u1'])} === 'none'", 10, what='forgotten again (the same tap): nothing reaches her')
    mark2 = await p.js(f"document.querySelector('#message-{c['u1']} [data-petal-picture-mark]')?.textContent.trim()")
    assert mark2 == 'nothing', mark2
    ev = [e['did'] for e in ((call('GET', f"/api/v1/chats/{c['cid']}") or {}).get('chat') or {}).get('petal_hands') or []]
    assert ev[-2:] == ['bring_back', 'forget'], ev
    assert len((history(c['cid']).get(c['u1']) or {}).get('files') or []) == 1, 'her chat keeps the picture'
    await tap(p, f"#message-{c['u1']} [data-petal-picture-mark]")  # her note, on a tap of the mark (never sent now)
    told = await p.until(f"(() => {{ const t = document.querySelector('#message-{c['u1']} [data-petal-picture-tell]')?.textContent ?? '';"
                         f" return t.includes('{NOTE}') && t.includes('its eye is off') && t }})()", 5, what='her note on a tap')
    await tap(p, f"#message-{c['u1']} [data-petal-picture-mark]")
    await p.until(f"!document.querySelector('#message-{c['u1']} [data-petal-picture-tell]')", 5, what='the same tap closes it')
    return f"{mark} → {whole} → {mark2} · a tap: {' '.join(told.split())[:60]}"


async def eye_on_a_message(p):
    c = chat_with_a_picture('hands · the eye on a message')
    await open_chat(p, c['cid'])
    eye = f"[data-petal-eye=\"{c['u2']}\"]"
    await p.p.wait_for_selector(eye, state='attached', timeout=20000)
    await p.p.hover(f"#message-{c['u2']}")  # the row shows on her message (a hover; on her phone, her tap on it)
    await tap(p, eye)
    await p.until(f"{item(c['u2'])}?.getAttribute('data-petal-aside') === 'true'", 10, what='set aside')
    label = await p.js(f"{item(c['u2'])}.getAttribute('data-petal-aside-label')")
    assert 'set aside' in label, label
    word = await p.js(f"document.querySelector('#message-{c['u2']} [data-petal-eye-word]')?.textContent.trim()")
    assert word == 'set aside', f'the mark beside her eye: {word!r}'
    assert call('GET', f"/api/v1/petal/hands/chat/{c['cid']}")['messages'][c['u2']]['aside'] is True
    assert await p.js(f"document.querySelector('{eye}').getAttribute('aria-pressed')") == 'true'
    await tap(p, eye)  # while aside the eye stays in sight
    await p.until(f"!{item(c['u2'])}?.hasAttribute('data-petal-aside')", 10, what='brought back')
    assert not await p.p.query_selector(f"#message-{c['u2']} [data-petal-eye-word]"), 'no mark once back'
    reye = f"[data-petal-eye=\"{c['r2']}\"]"  # Petal's own reply has its eye too (her newest reply: always in sight)
    await tap(p, reye)
    await p.until(f"{item(c['r2'])}?.getAttribute('data-petal-aside') === 'true'", 10, what="Petal's reply set aside")
    await tap(p, reye)
    await p.until(f"!{item(c['r2'])}?.hasAttribute('data-petal-aside')", 10, what="Petal's reply back")
    ev = [(e['did'], e['by']) for e in ((call('GET', f"/api/v1/chats/{c['cid']}") or {}).get('chat') or {}).get('petal_hands') or []]
    assert ev[-4:] == [('forget', 'lily'), ('bring_back', 'lily')] * 2, ev
    assert history(c['cid']).get(c['u2'], {}).get('content') == 'and my words after it [[single]]', 'nothing deleted'
    return f'set aside ({label}) · back · her reply too'


async def key_e_on_a_focused_message(p):
    if p.device == 'phone':
        raise Skip('her phone has no keyboard here: the eye does it')
    c = chat_with_a_picture('hands · the key e')
    await open_chat(p, c['cid'])
    await p.until(f"{picture_as(c['u1'])} === 'note'", 20, what='resting as her note')
    await p.p.click(f"#message-{c['u2']} >> text=and my words after it")
    assert await p.js("document.activeElement?.classList.contains('message-listitem')"), 'a click focuses her message'
    await p.p.keyboard.press('e')
    await p.until(f"{item(c['u2'])}?.getAttribute('data-petal-aside') === 'true'", 10, what='e: set aside')
    await p.p.keyboard.press('e')
    await p.until(f"!{item(c['u2'])}?.hasAttribute('data-petal-aside')", 10, what='e again: back')
    await p.p.click(f"#message-{c['u1']} >> text=a lotus for you")
    await p.p.keyboard.press('e')
    await p.until(f"{picture_as(c['u1'])} === 'whole'", 10, what="e on her picture message: its picture back")
    await p.p.keyboard.press('Shift+E')
    await p.until(f"{item(c['u1'])}?.getAttribute('data-petal-aside') === 'true'", 10, what='shift+e: the whole message aside')
    await p.p.keyboard.press('Shift+E')
    await p.until(f"!{item(c['u1'])}?.hasAttribute('data-petal-aside')", 10, what='shift+e again: back')
    left = await p.js("(document.querySelector('#chat-input')?.textContent ?? '').trim()")
    assert left == '', f'the key never reached her field: {left!r}'
    return 'e · e · e (picture) · shift+e · shift+e'


async def heart_says_what_she_holds(p):
    c = chat_with_a_picture('hands · what she holds')
    await open_chat(p, c['cid'])
    if not await p.p.query_selector('.phh-sheet'):
        await tap(p, HEART)
    await p.p.wait_for_selector('.phh-sheet', state='visible', timeout=5000)
    line = await p.until("(() => { const t = document.querySelector('[data-petal-holds-line]')?.textContent ?? '';"
                         " return /messages/.test(t) && /as her note/.test(t) && t })()", 15, what='the count near the heart')
    st = call('GET', f"/api/v1/petal/hands/chat/{c['cid']}")
    h = st['holds']
    assert line.startswith(f"{h['messages']} messages · {h['pictures']} pictures · 1 as her note · ~"), (line, h)
    name = await p.js("document.querySelector('[data-petal-heart-row=holds] .phh-name')?.textContent.trim()")
    assert name == 'what she holds', name
    assert h['messages'] == 4 and h['notes'] == 1, h
    return line


async def a_reply_from_her_page_is_stamped(p):
    c = chat_with_a_picture('hands · from her page')
    await open_chat(p, c['cid'])
    await p.until(f"{picture_as(c['u1'])} === 'note'", 20, what='resting as her note')
    await p.send('one more from her page [[single]]')
    held, end = None, time.time() + 45
    while time.time() < end and not held:
        hist = history(c['cid'])
        fresh = [m for m in hist.values() if m.get('role') == 'assistant' and m.get('done') and m['id'] not in (c['r1'], c['r2'])]
        held = fresh[0].get('petal_held') if fresh else None
        await asyncio.sleep(0.4)
    assert held, 'the streamed reply carries its stamp'
    assert [(x['msg'], x['as']) for x in held['pictures']] == [(c['u1'], 'note')], held
    assert held['aside'] == [] and held['pinned'] is False, held
    return 'streamed · held: her picture as her note'


async def settings_art_pin(p):
    settings(petalPictures=FADE)
    try:
        return await _settings_art_pin(p)
    finally:
        settings(petalPictures=FADE)  # an art pin on a stand-in card would pin every chat after it


async def _settings_art_pin(p):
    await p.new_chat()
    if not await p.p.query_selector('.phh-sheet'):
        await tap(p, HEART)
    await p.p.wait_for_selector('.phh-sheet', state='visible', timeout=5000)
    await tap(p, '.phh-foot')
    await p.p.wait_for_selector('[data-pictures-line]', timeout=15000)
    fade = await p.p.query_selector('[aria-label="Pictures fade after her reply"]')
    assert fade, 'her fading switch, named as it now works'
    sw = await p.p.query_selector('[aria-label="Art chats start pinned"]')
    assert sw, 'the art pin switch'
    await sw.scroll_into_view_if_needed()
    await sw.click()
    saved = """(async () => { const r = await fetch('/api/v1/users/user/settings', {credentials: 'same-origin'});
        const ui = (await r.json()).ui || {}; return ui.petalPictures && JSON.stringify(ui.petalPictures) })()"""
    got = await p.until(f"{saved}.then((s) => s && JSON.parse(s).pin_art === true && s)", 10, what='saved on')
    chip = '[data-pictures-art-cards] button.petal-chip'
    await p.p.wait_for_selector(chip, timeout=5000)
    first = await p.p.query_selector(chip)
    name = (await first.text_content() or '').strip()
    await first.scroll_into_view_if_needed()
    await first.click()
    got = await p.until(f"{saved}.then((s) => s && JSON.parse(s).art_cards.length === 1 && s)", 10, what='her art card saved')
    assert '"v":2' in got, got
    return f'art pin on · {name}'


SCENARIOS = [
    ('the eye on her picture: forget now · bring back · the mark and her note', eye_on_her_picture),
    ('the eye on a message: set aside · brought back', eye_on_a_message),
    ('the key e on a focused message', key_e_on_a_focused_message),
    ('the quiet count of what she holds, near the heart', heart_says_what_she_holds),
    ('a reply sent from her page carries what it held', a_reply_from_her_page_is_stamped),
    ("her settings: art chats start pinned", settings_art_pin),
]

model_knobs(task=f'1. {NOTE}')
try:
    run(S, SCENARIOS, fresh_chat=False, storage={'petal-row-places': json.dumps({'aside': 'row'})})  # ROW-TIDY: her eye on the row here
finally:
    model_knobs()
    settings(petalPictures=None)
sys.exit(S.done())

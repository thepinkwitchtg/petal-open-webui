"""🧪 api · A-CLOUD · cloud rooms: a swappable brain that never touches Petal

  the sides     every model says local or cloud from its connection (a loopback URL is local; the cloud stand-in is
                reached at 0.0.0.0, never loopback by its URL) · a workspace model goes with its base
  the tick      a room is a folder with `data.petal_cloud {on, at, functions, tools, skills}`: the admin's alone, `at`
                the server's, a list's {on, at} beside each folder
  outside       a cloud model is refused before anything is written, 403 {code: cloud_outside_room}, however the
                request is shaped (no folder, a plain folder, a forged folder on a stored chat, a temporary chat, the
                raw provider door, a card on a cloud base, a side-by-side) · the cloud receives nothing
  what leaves   exactly the room's prompt and the chat's own messages: never the page's system message (a whisper's
                pin), a Petal filter, a card's own prompt, a seed, a pick, a user header, a cookie, a Petal name
  the stamps    the chat `petal_cloud_touched` (sticky), every message `petal_cloud {room, model, connection}`, the
                cloud's reply `turn: true` · no replay, no eyes, no pick
  Petal in it   her request reads each cloud turn under its label · her turn becomes a pair hidden from every cloud
                request until Lily shows it (one door, both halves) · a cloud answering her summons ends the pair
  thumbs        none on a cloud reply (both doors) · Petal's in a room: shelved (`cloud_touched`), a check there told to
                no one (a room teaches no arm)
  tasks         a room's titles, tags and follow-ups ask its own model, reading what its cloud reads · a normal chat's
                never go to a cloud, even when the system model is one
  hush          stays local: a whisper asked with a cloud model is written by hers · a room keeps no pin, no pulse
  moves         a Petal chat moving into a room asks once (409 cloud_room_ask) · out, it stays cloud-touched · the
                tick going off leaves its chats marked
  attached      a chat attached by reference never rides to a cloud (Petal's own included), and a room's chat never
                rides into Petal's request
  page asks     her page's own asks at the task doors (titles, tags, follow-ups, queries, image prompts, autocomplete,
                emoji) step aside for a room's chat · merging there is refused (409)
  her doors     the ask door refuses a cloud model · her Stream stays out of a room · her marks there keep no link to
                the room's chat
  attachments   ☁️ A-CLOUD-b · a cloud reads the attachments stored on its own branch: a file a page lists but no
                message holds never rides (chunks or whole)
  whole         a room set to `files: whole` sends its files in full under its prompt, each under its path, and each
                attachment in its own message, up to its budget: what didn't fit is named, never cut · Petal's own
                request in the room is untouched
  zips          a zip into a room (or its chat) opens into files that keep their paths, its junk and binaries left in
                it · a path that climbs out refuses it whole (nothing unpacked) · rooms only, hers only"""

import hashlib
import io
import json
import os
import sys
import time
import urllib.error
import urllib.request
import uuid
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from api import Api, Resp  # noqa: E402
from check import Suite  # noqa: E402

S = Suite('api · cloud rooms')
A = Api()
ST = A.state
CLOUD_LOG = Path(ST['cloud_log'])
ROOM_PROMPT = 'You are the room. Speak plainly.'
CARD = 'standin-cloud-card'
CARD_SYSTEM = 'CARD-PROMPT never for a cloud'
ENRICHER = 'standin_cloud_enricher'
PAGE_SYSTEM = 'PAGE-SYSTEM and a whisper she answered: PIN-LINE'
LABEL = '[☁️ {name} wrote this turn, not you]'

_ENRICHER = '''"""
title: Stand-in Enricher
description: petal-regression's stand-in for her enrichers (a replica only)
"""


class Filter:
    def inlet(self, body: dict, __metadata__: dict = None) -> dict:
        msgs = body.get("messages") or []
        line = "ENRICHER-LINE from the rig"
        if msgs and msgs[0].get("role") == "system" and isinstance(msgs[0].get("content"), str):
            msgs[0]["content"] = msgs[0]["content"] + "\\n" + line
        else:
            msgs.insert(0, {"role": "system", "content": line})
        body["messages"] = msgs
        body["vllm_xargs"] = {"petal_soft": "SOFT-TOKENS"}
        body["prompt_embeds"] = "EMBEDS"
        return body
'''


def cloud_mark() -> int:
    return len(CLOUD_LOG.read_text().splitlines()) if CLOUD_LOG.exists() else 0


def cloud_log(since: int) -> list:
    if not CLOUD_LOG.exists():
        return []
    return [json.loads(x) for x in CLOUD_LOG.read_text().splitlines()[since:] if x.strip()]


def um_for(text: str, parent, model: str) -> dict:
    return {'id': str(uuid.uuid4()), 'parentId': parent, 'childrenIds': [], 'role': 'user', 'content': text,
            'timestamp': int(time.time()), 'models': [model]}


def send(model: str, chat_id: str, parent, text: str, um: dict | None = None, extra: dict | None = None,
         timeout: float = 120) -> dict:
    """one turn the way her page sends it (her page's own system message rides along, as it does on her rig)"""
    um = um or um_for(text, parent, model)
    aid = str(uuid.uuid4())
    body = {'model': model, 'chat_id': chat_id, 'id': aid, 'parent_id': um.get('parentId'), 'user_message': um,
            'messages': [{'role': 'system', 'content': PAGE_SYSTEM}, {'role': 'user', 'content': um['content']}],
            'stream': False, **(extra or {})}
    r = A.post('/api/chat/completions', body, timeout=timeout)
    return {'r': r, 'reply': aid, 'user': um['id'], 'um': um}


def code_of(r: Resp):
    detail = (r.json or {}).get('detail') if isinstance(r.json, dict) else None
    return detail.get('code') if isinstance(detail, dict) else None


def new_chat(model: str, folder: str | None, title: str) -> str:
    r = A.post('/api/v1/chats/new', {'chat': {'title': title, 'models': [model], 'history': {'messages': {}, 'currentId': None},
                                              'messages': []}, **({'folder_id': folder} if folder else {})})
    assert r.status == 200, r
    return r.json['id']


def chat_of(cid: str) -> dict:
    r = A.get(f'/api/v1/chats/{cid}')
    assert r.status == 200, r
    return r.json['chat']


def msgs_of(cid: str) -> dict:
    return chat_of(cid)['history']['messages']


def wait_for(fn, timeout: float = 20, step: float = 0.25):
    end = time.monotonic() + timeout
    got = fn()
    while not got and time.monotonic() < end:
        time.sleep(step)
        got = fn()
    return got


# ── connect the cloud stand-in (her local connection stays first), and a Petal-like enricher, global ──
CFG = A.get('/openai/config').json
SYS_CFG = A.get('/api/v1/system_model/config').json
r = A.post('/openai/config/update', {
    'ENABLE_OPENAI_API': True, 'OPENAI_API_BASE_URLS': CFG['OPENAI_API_BASE_URLS'] + [ST['cloud_url']],
    'OPENAI_API_KEYS': CFG['OPENAI_API_KEYS'] + ['cloud-key'], 'OPENAI_API_CONFIGS': CFG.get('OPENAI_API_CONFIGS') or {}})
assert r.status == 200, r
if A.get(f'/api/v1/functions/id/{ENRICHER}').status != 200:
    assert A.post('/api/v1/functions/create', {'id': ENRICHER, 'name': 'Stand-in Enricher', 'content': _ENRICHER,
                                                'meta': {'description': 'petal-regression stand-in'}}).status == 200
fn = A.get(f'/api/v1/functions/id/{ENRICHER}').json
if not fn.get('is_active'):
    A.post(f'/api/v1/functions/id/{ENRICHER}/toggle')
if not A.get(f'/api/v1/functions/id/{ENRICHER}').json.get('is_global'):
    A.post(f'/api/v1/functions/id/{ENRICHER}/toggle/global')
if A.get(f'/api/v1/models/model?id={CARD}').status != 200 or not A.get(f'/api/v1/models/model?id={CARD}').json:
    assert A.post('/api/v1/models/create', {'id': CARD, 'base_model_id': 'cloud-stub', 'name': 'Stand-in Cloud Card',
                                             'meta': {'description': 'petal-regression stand-in'},
                                             'params': {'system': CARD_SYSTEM, 'temperature': 0.4}}).status == 200

try:
    # ── the sides ──
    models = {m['id']: m for m in A.get('/api/models?refresh=true').json['data']}
    S.eq('sides · a loopback connection is local, the cloud stand-in (0.0.0.0) cloud, a card goes with its base', (
        models['stub'].get('petal_side'), models['stub-b'].get('petal_side'), models['cloud-stub'].get('petal_side'),
        models[CARD].get('petal_side')), ('local', 'local', 'cloud', 'cloud'))
    status = A.get('/api/v1/petal/cloud/status').json
    S.eq('sides · her status door says each one and its connection (no path, no key)', (
        status['models']['cloud-stub'], status['connections']['cloud-stub'], status['models']['stub']),
        ('cloud', 'http://0.0.0.0:18600', 'local'))
    S.true('sides · the status door is hers alone', A.get('/api/v1/petal/cloud/status', token=A.second_user()).status in (401, 403))

    # ── the tick ──
    stamp_ = time.time_ns()
    room_r = A.post('/api/v1/folders/', {'name': f'a cloud room {stamp_}', 'data': {
        'system_prompt': ROOM_PROMPT, 'petal_cloud': {'on': True, 'at': 1, 'functions': [], 'tools': [], 'skills': []}}})
    ROOM = room_r.json['id']
    tick = (room_r.json.get('data') or {}).get('petal_cloud') or {}
    S.true('tick · a room: on, `at` the server\'s (the page\'s 1 ignored), its lists empty',
           tick.get('on') is True and isinstance(tick.get('at'), int) and tick['at'] > 1_700_000_000
           and tick.get('functions') == [] and tick.get('tools') == [], tick)
    PLAIN = A.post('/api/v1/folders/', {'name': f'a plain folder {stamp_}', 'data': {'system_prompt': 'You are plain.'}}).json['id']
    listed = {f['id']: f for f in A.get('/api/v1/folders/').json}
    S.eq('tick · the folder list says {on, at} beside a room, nothing beside a plain folder', (
        listed[ROOM].get('petal_cloud'), listed[PLAIN].get('petal_cloud')), ({'on': True, 'at': tick.get('at')}, None))
    B = A.second_user()
    b_room = A.post('/api/v1/folders/', {'name': f'hers? {stamp_}', 'data': {'petal_cloud': {'on': True}}}, token=B)
    b_plain = A.post('/api/v1/folders/', {'name': f'a plain one of hers {stamp_}'}, token=B)
    b_tick = A.post(f"/api/v1/folders/{(b_plain.json or {}).get('id')}/update", {'data': {'petal_cloud': {'on': True}}}, token=B)
    b_name = A.post(f"/api/v1/folders/{(b_plain.json or {}).get('id')}/update", {'name': f'renamed {stamp_}'}, token=B)
    S.eq('tick · the admin\'s alone: anyone else ticking (on create or on update) is refused, their own edits pass', (
        b_room.status, b_plain.status, b_tick.status, b_name.status), (403, 200, 403, 200))
    again = A.post(f'/api/v1/folders/{ROOM}/update', {'data': {'petal_cloud': {'on': True}}})
    S.eq('tick · ticked again, its first `at` stays', (again.json.get('data') or {}).get('petal_cloud', {}).get('at'), tick.get('at'))

    # ── outside a room: refused before anything is written, however it is shaped ──
    mark = cloud_mark()
    plain_chat = new_chat('stub', None, 'a petal chat')
    in_plain = new_chat('stub', PLAIN, 'a chat in a plain folder')
    forged = {
        'no folder': send('cloud-stub', plain_chat, None, 'hi'),
        'a plain folder': send('cloud-stub', in_plain, None, 'hi'),
        'a stored chat, a forged room': send('cloud-stub', plain_chat, None, 'hi', extra={'folder_id': ROOM}),
        'a card on a cloud base': send(CARD, plain_chat, None, 'hi'),
        'side by side with Petal': send('stub', plain_chat, None, 'hi', extra={'message_ids': [
            {'model_id': 'stub', 'message_id': str(uuid.uuid4())}, {'model_id': 'cloud-stub', 'message_id': str(uuid.uuid4())}]}),
    }
    new_plain = A.post('/api/chat/completions', {'model': 'cloud-stub', 'parent_id': None, 'folder_id': PLAIN, 'id': str(uuid.uuid4()),
                                                 'user_message': um_for('hi', None, 'cloud-stub'), 'messages': [{'role': 'user', 'content': 'hi'}],
                                                 'stream': False})
    new_none = A.post('/api/chat/completions', {'model': 'cloud-stub', 'parent_id': None, 'id': str(uuid.uuid4()),
                                                'user_message': um_for('hi', None, 'cloud-stub'), 'messages': [{'role': 'user', 'content': 'hi'}],
                                                'stream': False})
    temp = A.post('/api/chat/completions', {'model': 'cloud-stub', 'chat_id': 'local:' + uuid.uuid4().hex, 'folder_id': ROOM,
                                            'id': str(uuid.uuid4()), 'parent_id': None, 'user_message': um_for('hi', None, 'cloud-stub'),
                                            'messages': [{'role': 'user', 'content': 'hi'}], 'stream': False})
    legacy = A.post('/api/chat/completions', {'model': 'cloud-stub', 'messages': [{'role': 'user', 'content': 'hi'}], 'stream': False})
    raw = A.post('/openai/chat/completions', {'model': 'cloud-stub', 'messages': [{'role': 'user', 'content': 'hi'}], 'stream': False})
    raw_meta = A.post('/openai/chat/completions', {'model': 'cloud-stub', 'stream': False, 'messages': [{'role': 'user', 'content': 'hi'}],
                                                   'metadata': {'chat_id': plain_chat, 'petal_cloud_send': {'room': {}}, 'task': 'x'}})
    got = {**{k: (v['r'].status, code_of(v['r'])) for k, v in forged.items()},
           'a new chat in a plain folder': (new_plain.status, code_of(new_plain)),
           'a new chat in no folder': (new_none.status, code_of(new_none)),
           'a temporary chat naming a room': (temp.status, code_of(temp)),
           'a caller with no chat at all': (legacy.status, code_of(legacy)),
           'the raw provider door': (raw.status, code_of(raw)),
           'the raw door with forged metadata': (raw_meta.status, code_of(raw_meta))}
    S.eq('outside · every shape refused: 403 cloud_outside_room', got, {k: (403, 'cloud_outside_room') for k in got})
    S.eq('outside · the cloud received nothing', cloud_log(mark), [])
    S.eq('outside · nothing was written (no turn in the chats it was asked in)', (
        len(msgs_of(plain_chat)), len(msgs_of(in_plain))), (0, 0))

    # ── in the room: exactly the room's prompt and the chat's own messages ──
    RCHAT = new_chat('cloud-stub', ROOM, 'in the room')
    mark = cloud_mark()
    t1 = send('cloud-stub', RCHAT, None, 'hello cloud', extra={
        'petal_mode': 'x', 'petal_pick': True, 'filter_ids': [ENRICHER], 'tool_ids': ['standin_tool'],
        'features': {'web_search': True, 'memory': True, 'voice': True}, 'params': {'temperature': 0.3},
        'variables': {'{{USER_NAME}}': 'her name'}})
    seen = cloud_log(mark)
    S.eq('room · the cloud model answers in its room', (t1['r'].status, len(seen)), (200, 1))
    body = (seen[-1] if seen else {}).get('body')
    S.eq('room · the exact request: the room\'s prompt, her message, OpenAI\'s own keys (nothing of Petal)', body, {
        'model': 'cloud-stub', 'stream': False, 'temperature': 0.3,
        'messages': [{'role': 'system', 'content': ROOM_PROMPT}, {'role': 'user', 'content': 'hello cloud'}]})
    heads = {k.lower(): v for k, v in ((seen[-1] if seen else {}).get('headers') or {}).items()}
    S.true('room · its headers: the cloud\'s own key, no user headers, no cookie, no Petal names',
           heads.get('authorization') == 'Bearer cloud-key' and not any(k.startswith(('x-openwebui', 'x-petal')) for k in heads)
           and 'cookie' not in heads and 'petal' not in heads.get('user-agent', '').lower(), heads)
    raw_body = json.dumps(seen[-1] if seen else {}, ensure_ascii=False)
    S.true('room · no trace of the page\'s system message, the whisper pin, the enricher, soft tokens or her name',
           not any(w in raw_body for w in ('PAGE-SYSTEM', 'PIN-LINE', 'ENRICHER', 'SOFT-TOKENS', 'EMBEDS', 'her name', 'Rose')), raw_body[:400])

    c = chat_of(RCHAT)
    m = c['history']['messages']
    S.eq('stamps · the chat: cloud-touched, its newest cloud turn kept', (
        c.get('petal_cloud_touched'), {k: v for k, v in (c.get('petal_cloud') or {}).items() if k != 'at'}),
        (True, {'room': ROOM, 'model': 'cloud-stub', 'connection': 'http://0.0.0.0:18600'}))
    S.eq('stamps · her message and the cloud\'s reply (turn: true)', (m[t1['user']].get('petal_cloud'), m[t1['reply']].get('petal_cloud')), (
        {'room': ROOM, 'model': 'cloud-stub', 'connection': 'http://0.0.0.0:18600'},
        {'room': ROOM, 'model': 'cloud-stub', 'connection': 'http://0.0.0.0:18600', 'turn': True}))
    S.eq('stamps · a cloud reply is never picked, never kept for a replay, never seen by her eyes', (
        len(m[t1['user']].get('childrenIds') or []), 'petal_pick' in m[t1['reply']], 'petal_replay' in m[t1['reply']],
        A.get(f"/api/v1/petal/eyes?chat_id={RCHAT}&message_id={t1['reply']}").status), (1, False, False, 404))

    mark = cloud_mark()
    t2 = send(CARD, RCHAT, t1['reply'], 'and the card')
    seen = cloud_log(mark)
    S.eq('room · a card on a cloud base: sent as its base, with the room\'s prompt alone (never the card\'s)', (
        t2['r'].status, (seen[-1]['body'] if seen else {}).get('model'),
        [x for x in (seen[-1]['body'] if seen else {}).get('messages', []) if x['role'] == 'system']),
        (200, 'cloud-stub', [{'role': 'system', 'content': ROOM_PROMPT}]))

    # ── Petal summoned in the room ──
    pmark = A.model_mark()
    t3 = send('stub', RCHAT, t2['reply'], 'petal, come here')
    asked = [x for x in A.model_log(pmark) if not (x.get('headers') or {}).get('X-Petal-Kind')]
    pmsgs = (asked[-1]['body'] if asked else {}).get('messages') or []
    card_name = models[CARD].get('name')
    S.eq('petal · summoned in the room, her request built on the rig: each cloud turn under its label', (
        t3['r'].status, [x['content'].split('\n')[0] for x in pmsgs if x['role'] == 'assistant']),
        (200, [LABEL.format(name=models['cloud-stub'].get('name') or 'cloud-stub'), LABEL.format(name=card_name)]))
    m = msgs_of(RCHAT)
    S.eq('petal · her summons and Petal\'s reply: a pair hidden from the cloud, both cloud-stamped', (
        m[t3['user']].get('petal_cloud_pair'), m[t3['reply']].get('petal_cloud_pair'),
        bool(m[t3['user']].get('petal_cloud')), bool(m[t3['reply']].get('petal_cloud')), (m[t3['reply']].get('petal_cloud') or {}).get('turn')),
        ({'reply': t3['reply'], 'shown': False}, {'of': t3['user'], 'shown': False}, True, True, None))
    S.eq('petal · her turn in a room keeps no replay, her eyes nothing', (
        'petal_replay' in m[t3['reply']], A.get(f"/api/v1/petal/eyes?chat_id={RCHAT}&message_id={t3['reply']}").status), (False, 404))

    mark = cloud_mark()
    t4 = send('cloud-stub', RCHAT, t3['reply'], 'back to the cloud')
    seen = cloud_log(mark)
    S.eq('pair · the next cloud request leaves the pair out', [x['content'] for x in (seen[-1]['body'] if seen else {}).get('messages', [])], [
        ROOM_PROMPT, 'hello cloud', 'A small answer from the stand-in. It has two sentences.', 'and the card',
        'A small answer from the stand-in. It has two sentences.', 'back to the cloud'])
    shown = A.post('/api/v1/petal/cloud/pair', {'chat_id': RCHAT, 'message_id': t3['user'], 'shown': True})
    S.eq('pair · one door shows both halves', (shown.status, sorted((shown.json or {}).get('changed') or [])), (200, sorted([t3['user'], t3['reply']])))
    mark = cloud_mark()
    t5 = send('cloud-stub', RCHAT, t4['reply'], 'now with the pair')
    seen = cloud_log(mark)
    contents = [x['content'] for x in (seen[-1]['body'] if seen else {}).get('messages', [])]
    S.true('pair · shown, the cloud reads it', 'petal, come here' in contents and contents[-1] == 'now with the pair', contents)
    hidden = A.post('/api/v1/petal/cloud/pair', {'chat_id': RCHAT, 'message_id': t3['reply'], 'shown': False})
    S.eq('pair · hidden again (from either half) · never by anyone else\'s hand', (
        hidden.status, len((hidden.json or {}).get('changed') or []),
        A.post('/api/v1/petal/cloud/pair', {'chat_id': RCHAT, 'message_id': t3['user'], 'shown': True}, token=B).status), (200, 2, 404))
    page_save = A.post(f'/api/v1/chats/{RCHAT}', {'chat': {'history': {'messages': {
        t3['user']: {**msgs_of(RCHAT)[t3['user']], 'petal_cloud_pair': {'reply': t3['reply'], 'shown': True}, 'petal_cloud': None}}}}})
    m = msgs_of(RCHAT)
    S.eq('pair · a page\'s save can neither show a pair nor take a stamp off', (
        page_save.status, m[t3['user']].get('petal_cloud_pair', {}).get('shown'), bool(m[t3['user']].get('petal_cloud'))), (200, False, True))

    # her summons answered by a cloud too: no longer a pair (Petal's reply stays hidden)
    mark = cloud_mark()
    t6 = send('cloud-stub', RCHAT, t2['reply'], 'petal, come here', um=msgs_of(RCHAT)[t3['user']])
    seen = cloud_log(mark)
    m = msgs_of(RCHAT)
    S.eq('pair · a cloud answering her summons: her message goes to it, it is no pair any more, Petal\'s reply stays hidden', (
        t6['r'].status, [x['content'] for x in (seen[-1]['body'] if seen else {}).get('messages', [])][-1],
        m[t3['user']].get('petal_cloud_pair'), m[t3['reply']].get('petal_cloud_pair', {}).get('shown')),
        (200, 'petal, come here', None, False))

    # ── thumbs ──
    cloud_thumb = A.post('/api/v1/petal/thumbs', {'chat_id': RCHAT, 'message_id': t1['reply'], 'annotation': {'rating': 1},
                                                 'model_id': 'cloud-stub', 'meta': {'chat_id': RCHAT, 'message_id': t1['reply']}})
    petal_thumb = A.post('/api/v1/petal/thumbs', {'chat_id': RCHAT, 'message_id': t3['reply'], 'annotation': {'rating': 1},
                                                 'model_id': 'stub', 'meta': {'chat_id': RCHAT, 'message_id': t3['reply']}})
    row = A.get(f"/api/v1/evaluations/feedback/{(petal_thumb.json or {}).get('feedback_id')}").json or {}
    owui_cloud = A.post('/api/v1/evaluations/feedback', {'type': 'rating', 'data': {'rating': 1, 'model_id': 'cloud-stub'},
                                                         'meta': {'chat_id': RCHAT, 'message_id': t1['reply']}})
    owui_petal = A.post('/api/v1/evaluations/feedback', {'type': 'rating', 'data': {'rating': -1, 'model_id': 'stub'},
                                                         'meta': {'chat_id': RCHAT, 'message_id': t3['reply']}})
    S.eq('thumbs · a cloud reply keeps none (both doors) · Petal\'s in a room: shelved, cloud_touched', (
        cloud_thumb.status, petal_thumb.status, (row.get('data') or {}).get('cloud_touched'), (row.get('meta') or {}).get('cloud_touched'),
        owui_cloud.status, ((owui_petal.json or {}).get('data') or {}).get('cloud_touched')), (409, 200, True, True, 409, True))
    tags = A.post('/api/v1/petal/thumbs/tags', {'chat_id': RCHAT, 'message_id': t3['reply']})
    S.eq('thumbs · a room\'s thumb is never tagged by a model', (tags.status, (tags.json or {}).get('skipped')), (200, True))

    # a check on Petal's pick in a room (as the rig records one): her 💗 lands, shelved, and nothing is told
    did = f'stand-check-{uuid.uuid4().hex[:8]}'
    pu, pa, pb = (str(uuid.uuid4()) for _ in range(3))
    pnow = int(time.time())
    phist = {pu: {'id': pu, 'parentId': None, 'childrenIds': [pa, pb], 'role': 'user', 'content': 'two little stories', 'timestamp': pnow}}
    for slot, mid in enumerate((pa, pb)):
        arm = {'name': 'a stand-in thread', 'kind': 'string', 'id': 'standin-pull', 'strength': 0.1 if slot == 0 else 0,
               'steered': slot == 0, 'by': 'moment', 'decision_id': did, 'check': True, **({'tag': mid} if slot == 0 else {})}
        phist[mid] = {'id': mid, 'parentId': pu, 'childrenIds': [], 'role': 'assistant', 'content': f'side {slot} words', 'model': 'stub',
                      'done': True, 'timestamp': pnow, 'petal_pick': {'pair': [pa, pb], 'slot': slot, 'seed': 7 + slot, 'arm': arm,
                                                                     'pull': {'strings': {'standin-pull': 0.1}, 'strength': 1, 'tag': pa} if slot == 0 else None,
                                                                     'frame_sha': 'f' * 64, 'baseline': {'strength': 0}}}
    pchat_r = A.post('/api/v1/chats/new', {'folder_id': ROOM, 'chat': {'title': 'a pick in the room', 'models': ['stub'],
                                                                       'history': {'messages': phist, 'currentId': pa}, 'messages': [phist[pu], phist[pa]]}})
    A.decide_knobs(mode='value', tell='renewed')
    dmark = A.decide_mark()
    picked = A.post('/api/v1/petal/thumbs', {'chat_id': pchat_r.json['id'], 'message_id': pb, 'model_id': 'stub', 'annotation': {
        'rating': 1, 'petal_pick': True, 'pick_of': pa}, 'meta': {'chat_id': pchat_r.json['id'], 'message_id': pb, 'model_id': 'stub'}})
    prow = A.get(f"/api/v1/evaluations/feedback/{(picked.json or {}).get('feedback_id')}").json or {}
    S.eq('thumbs · her 💗 on a check in a room: shelved, and the decision service hears nothing (a room teaches no arm)', (
        pchat_r.status, picked.status, 'told' in (picked.json or {}), (prow.get('data') or {}).get('cloud_touched'),
        [x for x in A.decide_log(dmark) if x.get('path') == '/tell']), (200, 200, False, True, []))
    A.decide_knobs()

    # ── her marks (voided again after: the diary's other suites read every mark) ──
    t0 = int(time.time())
    home_chat = new_chat('stub', None, 'a petal chat with a mark')
    th = send('stub', home_chat, None, 'a moment at home')
    room_mark = A.post('/api/v1/petal/markers', {'kind': 'orbit', 'via': 'owui', 'chat_id': RCHAT, 'message_id': t3['reply']})
    home_mark = A.post('/api/v1/petal/markers', {'kind': 'orbit', 'via': 'owui', 'chat_id': home_chat, 'message_id': th['reply']})
    marks = A.get(f'/api/v1/petal/markers?from={t0 - 5}&kind=orbit').json
    marks = marks if isinstance(marks, list) else (marks or {}).get('events') or []
    by_id = {e.get('id'): e for e in marks if isinstance(e, dict)}
    rm, hm = by_id.get((room_mark.json or {}).get('id')) or {}, by_id.get((home_mark.json or {}).get('id')) or {}
    S.eq('marks · hers in a room too, kept with no link to the room\'s chat (as a temporary chat\'s) · at home, linked', (
        room_mark.status, rm.get('chat_id'), rm.get('message_id'), rm.get('temp'), hm.get('chat_id')),
        (200, None, None, True, home_chat))
    for made in (room_mark, home_mark):
        if (made.json or {}).get('id'):
            A.post('/api/v1/petal/markers', {'kind': 'void', 'via': 'owui', 'ref': made.json['id'], 'reason': 'a stand-in'})

    # ── tasks ──
    A.post('/api/v1/system_model/config/update', {**SYS_CFG, 'SYSTEM_MODEL': 'cloud-stub', 'SYSTEM_MODEL_EXTERNAL': 'cloud-stub',
                                                  'ENABLE_TITLE_GENERATION': True, 'ENABLE_FOLLOW_UP_GENERATION': True,
                                                  'ENABLE_TAGS_GENERATION': True})
    tasks = {'title_generation': True, 'follow_up_generation': True, 'tags_generation': True}
    mark, pmark = cloud_mark(), A.model_mark()
    pchat = new_chat('stub', None, 'a petal chat with tasks')
    tp = send('stub', pchat, None, 'hello petal', extra={'background_tasks': tasks})
    petal_tasks = wait_for(lambda: [x for x in A.model_log(pmark) if 'Task' in json.dumps((x.get('body') or {}).get('messages'))], 30)
    S.eq('tasks · a normal chat\'s tasks never reach a cloud, even with a cloud system model (hers answer)', (
        tp['r'].status, bool(petal_tasks), [x for x in cloud_log(mark)]), (200, True, []))
    mark, pmark = cloud_mark(), A.model_mark()
    tr = send('cloud-stub', RCHAT, t5['reply'], 'tasks please', extra={'background_tasks': tasks})
    room_tasks = wait_for(lambda: [x for x in cloud_log(mark) if 'Task' in json.dumps((x.get('body') or {}).get('messages'))], 30)
    S.true('tasks · a room\'s tasks ask its own cloud model, reading what it reads (never her pair)',
           tr['r'].status == 200 and room_tasks and all(x['body'].get('model') == 'cloud-stub' for x in room_tasks)
           and not any('petal, come here' in json.dumps(x['body']) or 'PAGE-SYSTEM' in json.dumps(x['body']) for x in room_tasks)
           and not [x for x in A.model_log(pmark) if 'Task' in json.dumps((x.get('body') or {}).get('messages'))],
           [x['body'].get('model') for x in room_tasks])
    A.post('/api/v1/system_model/config/update', SYS_CFG)

    # ── hush ──
    pin = A.post('/api/v1/tasks/petal_hush/pin', {'whisper': 'a soft line', 'chat_id': RCHAT, 'message_ids': ['x']})
    pin_new = A.post('/api/v1/tasks/petal_hush/pin', {'whisper': 'a soft line', 'chat_id': '', 'folder_id': ROOM, 'message_ids': ['x']})
    pulse = A.post('/api/v1/tasks/petal_hush/pulse', {'chat_id': RCHAT, 'message_ids': ['x'], 'typed_chars': 5, 'sent_chars': 5})
    S.eq('hush · a room keeps no pin and no pulse (a new chat\'s first send says its folder)', (
        pin.status, (pin.json or {}).get('recorded'), (pin.json or {}).get('note'), (pin_new.json or {}).get('recorded'),
        (pulse.json or {}).get('recorded')), (200, False, None, False, False))
    mark, pmark = cloud_mark(), A.model_mark()
    w = A.post('/api/v1/tasks/petal_hush/completions', {'mode': 'open', 'model': 'cloud-stub'})
    whispered = [x for x in A.model_log(pmark) if (x.get('headers') or {}).get('X-Petal-Kind') == 'whisper']
    S.eq('hush · stays on and local: a whisper asked with a cloud model is written by hers', (
        w.status, (w.json or {}).get('model') in ('stub', 'stub-b'), bool(whispered), cloud_log(mark)), (200, True, True, []))

    # ── moves ──
    petal_chat = new_chat('stub', None, 'a petal chat to move')
    tm = send('stub', petal_chat, None, 'hello from petal')
    ask_in = A.post(f'/api/v1/chats/{petal_chat}/folder', {'folder_id': ROOM})
    yes_in = A.post(f'/api/v1/chats/{petal_chat}/folder', {'folder_id': ROOM, 'petal_cloud_ok': True})
    empty_chat = new_chat('stub', None, 'an empty chat')
    empty_in = A.post(f'/api/v1/chats/{empty_chat}/folder', {'folder_id': ROOM})
    S.eq('moves · a Petal chat moving into a room asks once first (409 cloud_room_ask) · yes moves it · an empty one moves', (
        tm['r'].status, ask_in.status, code_of(ask_in), yes_in.status, chat_of(petal_chat).get('petal_cloud_touched'), empty_in.status),
        (200, 409, 'cloud_room_ask', 200, None, 200))
    out = A.post(f'/api/v1/chats/{RCHAT}/folder', {'folder_id': None})
    outside = send('cloud-stub', RCHAT, tr['reply'], 'out here?')
    back = A.post(f'/api/v1/chats/{RCHAT}/folder', {'folder_id': ROOM})
    S.eq('moves · out of the room it stays cloud-touched (no cloud there) · back in, no question', (
        out.status, chat_of(RCHAT).get('petal_cloud_touched'), outside['r'].status, code_of(outside['r']), back.status),
        (200, True, 403, 'cloud_outside_room', 200))
    off = A.post(f'/api/v1/folders/{ROOM}/update', {'data': {'petal_cloud': {'on': False}}})
    while_off = send('cloud-stub', RCHAT, tr['reply'], 'tick off?')
    pmark = A.model_mark()
    petal_off = send('stub', RCHAT, tr['reply'], 'petal while the tick is off')
    m = msgs_of(RCHAT)
    S.eq('moves · the tick off: no cloud there, the chat stays marked, Petal\'s turn still a hidden pair', (
        off.status, while_off['r'].status, chat_of(RCHAT).get('petal_cloud_touched'), petal_off['r'].status,
        (m.get(petal_off['reply']) or {}).get('petal_cloud_pair', {}).get('shown'), bool((m.get(petal_off['reply']) or {}).get('petal_cloud'))),
        (200, 403, True, 200, False, True))
    A.post(f'/api/v1/folders/{ROOM}/update', {'data': {'petal_cloud': {'on': True}}})

    # ── a room with ticks: what she ticked runs ──
    TICKED = A.post('/api/v1/folders/', {'name': f'a ticked room {stamp_}', 'data': {
        'system_prompt': ROOM_PROMPT, 'petal_cloud': {'on': True, 'functions': [ENRICHER]}}}).json['id']
    tchat = new_chat('cloud-stub', TICKED, 'a ticked room')
    mark = cloud_mark()
    tt = send('cloud-stub', tchat, None, 'with its function')
    seen = cloud_log(mark)
    tbody = (seen[-1] if seen else {}).get('body') or {}
    S.true('ticks · a function she ticked for a room runs there (what leaves stays OpenAI\'s own keys)',
           tt['r'].status == 200 and 'ENRICHER-LINE' in json.dumps(tbody) and 'vllm_xargs' not in tbody
           and 'prompt_embeds' not in tbody, tbody)

    # ── a chat attached by reference ──
    home2 = new_chat('stub', None, 'a petal chat to attach')
    send('stub', home2, None, 'HOME-WORDS of a petal chat')

    def attach(cid: str) -> dict:
        return {'files': [{'type': 'chat', 'id': cid, 'context': 'full'}]}

    mark = cloud_mark()
    ta = send('cloud-stub', RCHAT, petal_off['reply'], 'with a petal chat attached', extra=attach(home2))
    seen = cloud_log(mark)
    S.true('attached · a Petal chat attached to a cloud turn never rides to the cloud',
           ta['r'].status == 200 and bool(seen) and 'HOME-WORDS' not in json.dumps(seen[-1], ensure_ascii=False),
           json.dumps(seen[-1] if seen else {}, ensure_ascii=False)[:400])
    pmark = A.model_mark()
    reader = new_chat('stub', None, 'a petal chat reading others')
    tl = send('stub', reader, None, 'ONE with a petal chat attached', extra=attach(home2))
    send('stub', reader, tl['reply'], 'TWO with the room attached', extra=attach(RCHAT))
    asked = [json.dumps(x.get('body') or {}, ensure_ascii=False) for x in A.model_log(pmark)]
    one = [b for b in asked if 'ONE with a petal chat attached' in b and 'TWO with' not in b]
    two = [b for b in asked if 'TWO with the room attached' in b]
    S.eq('attached · into Petal\'s request: a Petal chat rides (its words arrive) · a room\'s chat never does', (
        bool(one) and all('HOME-WORDS' in b for b in one), bool(two) and not any('hello cloud' in b or 'back to the cloud' in b for b in two)),
        (True, True))

    # ── her page's own asks at the task doors ──
    door_word = 'DOOR-ASK-' + uuid.uuid4().hex[:8]
    ask = {'model': 'stub', 'messages': [{'role': 'user', 'content': door_word}], 'chat_id': RCHAT}
    pmark, mark = A.model_mark(), cloud_mark()
    doors = {
        'title': A.post('/api/v1/system_model/title/completions', ask),
        'tags': A.post('/api/v1/system_model/tags/completions', ask),
        'follow-ups': A.post('/api/v1/system_model/follow_up/completions', ask),
        'queries': A.post('/api/v1/system_model/queries/completions', {**ask, 'type': 'retrieval'}),
        'image prompt': A.post('/api/v1/system_model/image_prompt/completions', ask),
        'autocomplete': A.post('/api/v1/system_model/auto/completions', {'model': 'stub', 'prompt': door_word, 'messages': [],
                                                                         'type': 'general', 'chat_id': RCHAT}),
        'emoji': A.post('/api/v1/system_model/emoji/completions', {'model': 'stub', 'prompt': door_word, 'chat_id': RCHAT}),
    }
    moa = A.post('/api/v1/system_model/moa/completions', {'model': 'stub', 'prompt': door_word, 'responses': ['a', 'b'],
                                                          'chat_id': RCHAT, 'stream': False})
    time.sleep(1)
    heard = [x for x in A.model_log(pmark) + cloud_log(mark) if door_word in json.dumps(x, ensure_ascii=False)]
    S.eq('page asks · every task door steps aside for a room\'s chat (an empty answer) · merging: 409 · no model hears it', (
        {k: (v.status, (v.json or {}).get('petal_cloud')) for k, v in doors.items()}, moa.status, heard),
        ({k: (200, 'aside') for k in doors}, 409, []))
    ctl = A.post('/api/v1/system_model/emoji/completions', {'model': 'stub', 'prompt': 'hi', 'chat_id': home2})
    S.eq('page asks · for Petal\'s chat the door answers as before', (ctl.status, 'petal_cloud' in (ctl.json or {})), (200, False))

    # ── her doors ──
    keyf = Path(ST['app']) / '_secrets' / 'petal-ask.key'
    had = keyf.read_text() if keyf.exists() else None
    key = 'stand-in-ask-key-' + hashlib.sha256(str(time.time()).encode()).hexdigest()[:24]
    keyf.parent.mkdir(parents=True, exist_ok=True)
    keyf.write_text(key + '\n')
    os.chmod(keyf, 0o600)
    rq = urllib.request.Request(A.base + '/api/v1/petal/ask', method='POST', data=json.dumps({
        'from': 'petal-standin/whisper', 'model': 'cloud-stub', 'messages': [{'role': 'user', 'content': 'hi'}]}).encode(),
        headers={'Content-Type': 'application/json', 'X-Petal-Ask-Key': key})
    try:
        with urllib.request.urlopen(rq, timeout=60) as resp:
            ask_r = Resp(resp.status, resp.read(), dict(resp.headers))
    except urllib.error.HTTPError as e:
        ask_r = Resp(e.code, e.read(), dict(e.headers or {}))
    if had is None:
        keyf.unlink()
    else:
        keyf.write_text(had)
    stream_on = A.post('/api/v1/petal/stream/on', {'chat_id': RCHAT, 'profile': 'any'})
    S.eq('doors · the ask door refuses a cloud model · her Stream never opens in a room', (
        ask_r.status, (ask_r.json or {}).get('code'), stream_on.status), (403, 'cloud', 409))

    # ── ☁️ A-CLOUD-b · a coding room: whole files in, whole files out ──
    def multipart(fields: dict, files: list) -> tuple[bytes, str]:
        boundary = 'petal-' + uuid.uuid4().hex
        out = io.BytesIO()
        for k, v in fields.items():
            out.write(f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode())
        for name, filename, data, ctype in files:
            out.write(f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"; filename="{filename}"\r\n'
                      f'Content-Type: {ctype}\r\n\r\n'.encode())
            out.write(data + b'\r\n')
        out.write(f'--{boundary}--\r\n'.encode())
        return out.getvalue(), f'multipart/form-data; boundary={boundary}'

    def upload(name: str, text: str) -> dict:
        body, ctype = multipart({}, [('file', name, text.encode(), 'text/plain')])
        r = A.req('POST', '/api/v1/files/', raw=body, headers={'Content-Type': ctype}, timeout=60)
        assert r.status == 200, r
        fid = r.json['id']
        wait_for(lambda: ((A.get(f'/api/v1/files/{fid}/data/content').json or {}).get('content') or '').strip(), 60)
        return {'type': 'file', 'id': fid, 'name': name, 'size': len(text), 'status': 'uploaded', 'url': fid}

    def zipped(entries: list) -> bytes:
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as zf:
            for path, data in entries:
                zf.writestr(path, data)
        return buf.getvalue()

    def zip_door(data: bytes, folder: str, to: str, token: str | None = '', name: str = 'proj.zip') -> Resp:
        body, ctype = multipart({'folder_id': folder, 'to': to}, [('file', name, data, 'application/zip')])
        return A.req('POST', '/api/v1/petal/cloud/zip', raw=body, token=token, headers={'Content-Type': ctype}, timeout=120)

    def files_of(folder: str) -> list:
        return ((A.get(f'/api/v1/folders/{folder}').json or {}).get('data') or {}).get('files') or []

    WHOLE = A.post('/api/v1/folders/', {'name': f'a coding room {stamp_}', 'data': {
        'system_prompt': ROOM_PROMPT, 'petal_cloud': {'on': True, 'files': 'whole', 'budget': 4000}}}).json['id']
    rules = upload('room-rules.md', 'ROOM-RULES-WORDS: tabs, never spaces\n')
    big = upload('big-data.txt', 'BIG-WORDS ' * 3000)
    A.post(f'/api/v1/folders/{WHOLE}/update', {'data': {'files': [rules, big]}})
    tick_w = (A.get(f'/api/v1/folders/{WHOLE}').json or {}).get('data', {}).get('petal_cloud') or {}
    S.eq('whole · the tick keeps how its files reach a cloud, and its budget', (tick_w.get('files'), tick_w.get('budget')), ('whole', 4000))

    zip_r = zip_door(zipped([('proj/src/app.py', 'print("ZIP-APP-WORDS")\n'), ('proj/node_modules/x/i.js', 'JUNK-WORDS'),
                             ('proj/.git/HEAD', 'JUNK-WORDS'), ('proj/venv/pyvenv.cfg', 'home'), ('proj/logo.png', b'\x89PNG\x00'),
                             ('proj/README.md', '# ZIP-README-WORDS\n')]), WHOLE, 'room')
    zj = zip_r.json or {}
    room_paths = sorted(f.get('petal_path') or f.get('name') for f in files_of(WHOLE))
    S.eq('zips · into a room: its text opens into files keeping their paths, its junk and binaries stay in the zip', (
        zip_r.status, zj.get('zip', {}).get('files'), sorted(i['petal_path'] for i in zj.get('items') or []), zj.get('skipped'),
        room_paths), (200, 2, ['proj/README.md', 'proj/src/app.py'], {'junk': 3, 'binary': 1},
                      ['big-data.txt', 'proj/README.md', 'proj/src/app.py', 'room-rules.md']))
    before = len(files_of(WHOLE))
    escape = zip_door(zipped([('fine.py', 'FINE'), ('../../outside.py', 'ESCAPE-WORDS')]), WHOLE, 'room')
    plain_zip = zip_door(zipped([('a.py', 'x')]), PLAIN, 'room')
    theirs_zip = zip_door(zipped([('a.py', 'x')]), WHOLE, 'room', token=B)
    not_zip = zip_door(b'not a zip at all', WHOLE, 'room')
    S.eq('zips · refused whole, nothing unpacked: a path that climbs out (400), not a zip (400), a plain folder (404), '
         'someone else (404)', (escape.status, 'climbs out' in json.dumps(escape.json), not_zip.status, plain_zip.status,
                                theirs_zip.status, len(files_of(WHOLE))), (400, True, 400, 404, 404, before))
    budget = A.get(f'/api/v1/petal/cloud/room/{WHOLE}/budget').json or {}
    S.eq('whole · her room\'s line: what a cloud reply takes of its files, and what didn\'t fit (by name)', (
        budget.get('mode'), budget.get('count'), sorted(r['path'] for r in budget.get('files') or []),
        [r['path'] for r in budget.get('over') or []], 0 < budget.get('used', 0) <= 4000), (
        'whole', 3, ['proj/README.md', 'proj/src/app.py', 'room-rules.md'], ['big-data.txt'], True))
    S.eq('whole · the line is hers to read (someone else: 404)', A.get(f'/api/v1/petal/cloud/room/{WHOLE}/budget', token=B).status, 404)

    chat_zip = zip_door(zipped([('lib/util.py', 'def util():\n    return "CHAT-ZIP-WORDS"\n'), ('lib/__pycache__/u.pyc', b'\x00')]),
                        WHOLE, 'chat', name='lib.zip')
    cz = chat_zip.json or {}
    S.eq('zips · into a room\'s chat: its files come back for her message (the room\'s own list untouched)', (
        chat_zip.status, [i['petal_path'] for i in cz.get('items') or []], cz.get('skipped'), len(files_of(WHOLE))),
        (200, ['lib/util.py'], {'junk': 1}, before))
    note = upload('notes.md', 'ATTACHED-NOTE-WORDS\n')
    secret = upload('secret.md', 'SECRET-PAGE-WORDS\n')
    forged = {'files': [{'type': 'file', 'id': secret['id'], 'context': 'full'}]}

    WCHAT = new_chat('cloud-stub', WHOLE, 'a coding room')
    um = {**um_for('read my code', None, 'cloud-stub'), 'files': [note, *[{**i, 'url': i['id']} for i in cz.get('items') or []]]}
    mark = cloud_mark()
    tw = send('cloud-stub', WCHAT, None, 'read my code', um=um, extra=forged)
    seen = cloud_log(mark)
    wbody = (seen[-1] if seen else {}).get('body') or {}
    wmsgs = wbody.get('messages') or []
    wsys = wmsgs[0].get('content') if wmsgs and wmsgs[0].get('role') == 'system' else ''
    wuser = json.dumps([x for x in wmsgs if x.get('role') == 'user'], ensure_ascii=False)
    wraw = json.dumps(seen[-1] if seen else {}, ensure_ascii=False)
    S.eq('whole · the exact shape: the room\'s prompt with its files, then her message with its attachments', (
        tw['r'].status, [x.get('role') for x in wmsgs], wsys.split('\n\n')[0], wsys.split('\n\n')[1].split(' · ')[:2]),
        (200, ['system', 'user'], ROOM_PROMPT, ['## Room files (whole)', '3 files']))
    S.true('whole · each room file in full under its path (a zip\'s kept), what didn\'t fit named, never cut',
           '### proj/src/app.py\n```python\nprint("ZIP-APP-WORDS")' in wsys and '### proj/README.md' in wsys
           and '### room-rules.md\n```markdown\nROOM-RULES-WORDS' in wsys and 'BIG-WORDS' not in wraw
           and "Not included (over the room's budget): big-data.txt (≈" in wsys, wsys[:600])
    S.true('whole · her attachments in her own message, in full under their paths (a zip\'s too), before her words',
           '## Attached files · 2 files' in wuser and '### notes.md' in wuser and 'ATTACHED-NOTE-WORDS' in wuser
           and '### lib/util.py' in wuser and 'CHAT-ZIP-WORDS' in wuser and wuser.rstrip('"}]').endswith('read my code'), wuser[:600])
    S.true('whole · nothing else rides: no file a page listed but no message holds, no zip junk, nothing of Petal',
           not any(w in wraw for w in ('SECRET-PAGE-WORDS', 'JUNK-WORDS', 'PAGE-SYSTEM', 'PIN-LINE', 'ENRICHER', 'SOFT-TOKENS')), wraw[:400])
    wm = msgs_of(WCHAT)
    said = json.dumps(wm.get(tw['reply'], {}).get('statusHistory') or wm.get(tw['reply'], {}).get('statuses') or [], ensure_ascii=False)
    S.true('whole · her reply\'s status says what went whole and what didn\'t fit', 'whole · 5 files' in said and '☁️' not in said
           and "1 didn't fit: big-data.txt" in said, said[:300])

    pmark = A.model_mark()
    tpw = send('stub', WCHAT, tw['reply'], 'petal, what do you see', extra=forged)
    pasked = [json.dumps(x.get('body') or {}, ensure_ascii=False) for x in A.model_log(pmark)
              if not (x.get('headers') or {}).get('X-Petal-Kind')]
    S.true('whole · Petal\'s own request in a whole room is untouched (no room files block, no attachment block)',
           tpw['r'].status == 200 and pasked and not any('## Room files (whole)' in b or '## Attached files' in b for b in pasked),
           (pasked[-1] if pasked else '')[:300])

    CCHAT = new_chat('cloud-stub', ROOM, 'a chunks room with an attachment')
    um2 = {**um_for('read the notes', None, 'cloud-stub'), 'files': [{**note, 'context': 'full'}]}
    mark = cloud_mark()
    tc = send('cloud-stub', CCHAT, None, 'read the notes', um=um2, extra=forged)
    seen = cloud_log(mark)
    craw = json.dumps(seen[-1] if seen else {}, ensure_ascii=False)
    S.true('attachments · in chunks too: her own attachment reaches the cloud, a file only a page listed never does',
           tc['r'].status == 200 and 'ATTACHED-NOTE-WORDS' in craw and 'SECRET-PAGE-WORDS' not in craw
           and '## Room files (whole)' not in craw, craw[:500])
finally:
    A.post('/openai/config/update', CFG)
    A.post('/api/v1/system_model/config/update', SYS_CFG)
    A.delete(f'/api/v1/functions/id/{ENRICHER}/delete')
    A.get('/api/models?refresh=true')

sys.exit(S.done())

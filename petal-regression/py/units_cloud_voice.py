"""🧪 py · B-CLOUD · a room's voice keeps nothing, piece by piece: how an ask is known for a room's (its header, else the
chat it names, a state that can't be read taken for one), counted by number alone · a killed take of a room's leaves no
pair, no audit folder, no held audio, a row of counts and reasons · a plain chat's keeps all it kept before · what her
gate is told · a 🚩 of a room's planted on this side with no link, never sent to the gate. stand-in sounds and words."""

import asyncio
import json
import sys
import time
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from env import isolate  # noqa: E402

ROOT = isolate('units-cloud-voice')
from check import Suite  # noqa: E402

S = Suite('py · units-cloud-voice')

from open_webui.routers.audio import voice_cloud as vcl, voice_events as ve, voice_trace as vt, voice_welfare as vw  # noqa: E402
from open_webui.utils import petal_cloud  # noqa: E402

WORDS = 'the lantern moth hums quietly'

# ── how an ask is known ──
ASKED: list = []


async def standin_state(cid):
    ASKED.append(cid)
    if cid == 'breaks':
        raise RuntimeError('a stand-in failure')
    return {'touched': cid == 'touched', 'folder_id': None, 'room': None, 'in_room': cid == 'room'}


petal_cloud.chat_state = standin_state


def ask(door, chats=(), **headers):
    ASKED.clear()
    return asyncio.run(vcl.touched(SimpleNamespace(headers=headers), door, chats))


zero = {'header': 0, 'missed': 0, 'unreadable': 0}
S.eq('status · nothing yet', vcl.status(), {'stream': zero, 'speech': zero})
S.eq('known · by its header, the chat never read', (ask('stream', ['plain'], **{'X-Petal-Cloud': 'touched'}), ASKED[:]), (True, []))
S.eq('known · a room\'s chat with no header', ask('stream', ['room']), True)
S.eq('known · a touched chat with no header', ask('speech', ['touched']), True)
S.eq('known · any chat it names (a followed reply\'s), each read once', (ask('stream', ['plain', None, 'plain', 'touched']), ASKED[:]),
     (True, ['plain', 'touched']))
S.eq('known · a state that can\'t be read keeps nothing', ask('stream', ['breaks']), True)
S.eq('plain · a plain chat, no chat at all, an empty header', (ask('stream', ['plain']), ask('speech', [None]),
                                                              ask('stream', [], **{'X-Petal-Cloud': ' '})), (False, False, False))
S.eq('status · each known ask counted once, by door and by how', vcl.status(), {
    'stream': {'header': 1, 'missed': 2, 'unreadable': 1}, 'speech': {'header': 0, 'missed': 1, 'unreadable': 0}})

body, asked = ve.take_petal(json.dumps({'input': WORDS, 'petal': {'message_id': 'm', 'idx': 1, 'chat_id': 'room'}}).encode())
S.eq('clip · the chat it names is lifted out with the rest, never sent to the voice nor in the cache key', (
    asked.get('chat_id'), json.loads(body)), ('room', {'input': WORDS}))


# ── a killed take ──
def killed_line(cloud: bool, path: str = 'stream'):
    cfg = vw.load()
    s = vw.Sentence(cfg, path=path, text=WORDS, idx=4, chat_id='chat-1', message_id='message-1', temp=False,
                    speaker='petal', cloud=cloud)
    s.seed()
    pcm = b'\x01\x02' * 24000
    s.kill(s.watch(), pcm, broken='StandInError')
    s.seed()
    s.keep(s.watch(), pcm)
    held = len(s.killed_pcm), s.kept_pcm is not None
    folder = s.close()
    return folder, held, json.loads(vw.LOG_PATH.read_text().splitlines()[-1])


vw.VOICE.mkdir(parents=True, exist_ok=True)
vw.CONFIG_PATH.write_text(json.dumps({'enabled': True, 'enabled_at': 1, 'audit_until': time.time() + 86400}))
count = lambda d, name: len(list(d.rglob(name))) if d.exists() else 0  # noqa: E731

folder, held, row = killed_line(True)
S.eq('room · no audit folder, no pair, none of its audio held', (
    folder, count(vw.PAIRS_DIR, '*'), count(vw.AUDIT_DIR, '*'), held), (None, 0, 0, (0, False)))
S.eq('room · its row says no chat, message, place, pair or audit', [row.get(k) for k in (
    'chat_id', 'message_id', 'sentence_idx', 'pair', 'audit')], [None] * 5)
S.true('room · counts and reasons stay: the guard still learns how often it had to act', (
    row['cloud'], row['tries'], row['recovered'], row['kills']) == (True, 2, True, ['broken']), row)
S.true('room · no seed (nothing can make the take again), no measures, no words',
       row['numbers'] == [] and 'seed' not in json.dumps(row) and 'lantern' not in json.dumps(row), row)

folder, held, row = killed_line(False)
S.true('plain · unchanged: an audit folder, a pair with its takes, its row linked with its seeds', (
    folder and count(vw.PAIRS_DIR, 'pair.json') == 1 and count(vw.PAIRS_DIR, '*.wav') == 2 and held == (1, True)
    and row['chat_id'] == 'chat-1' and row['message_id'] == 'message-1' and row['sentence_idx'] == 4
    and row['pair'] and row['audit'] and all('seed' in n for n in row['numbers']) and 'cloud' not in row), row)
vw.log_reply(temp=False, sentences=2, kills=1, skipped=0, heard_s=0.0, cloud=True)
vw.log_reply(temp=False, sentences=2, kills=1, skipped=0, heard_s=0.0)
S.eq('replies · a room\'s line says cloud, a plain one is as it was', [
    json.loads(x).get('cloud') for x in vw.LOG_PATH.read_text().splitlines()[-2:]], [True, None])

# ── what her gate is told, and a 🚩 ──
META = {'chat_id': 'chat-1', 'message_id': 'message-1', 'model': 'stub', 'source': WORDS}
PARTS = [{'text': WORDS, 'para_end': True}]
SENT: list = []
vt._voice = lambda method, path, *a, **k: (SENT.append((method, path)), (200, {'ok': True, 'incident': 'gate-1'}))[1]
vt.analyse_incident = lambda folder: None

plain = vt.open_trace('lily-standin', PARTS, 'petal', META)
room = vt.open_trace('lily-standin', PARTS, 'petal', META, cloud=True)
hp, hr = plain.headers(0, 'strict'), room.headers(0, 'strict')
S.eq('gate · a plain chat\'s take is named as before', (
    hp.get('X-Petal-Chat'), hp.get('X-Petal-Message'), hp.get('X-Petal-Model'), 'X-Petal-Cloud' in hp),
    ('chat-1', 'message-1', 'stub', False))
S.eq('gate · a room\'s says touched and names nobody (its random group stays, for the floor and the reading count)', (
    hr.get('X-Petal-Cloud'), [k for k in hr if k in ('X-Petal-Chat', 'X-Petal-Message', 'X-Petal-Model')], hr.get('X-Petal-Group')),
    ('touched', [], room.id))
room.takes[0].pcm += b'\x01\x02' * 2400
f = vt.flag(room, 0.1, None, 'button')
room.done = True
S.eq('🚩 · a room\'s never reaches the gate\'s flag door (it opens a voice pair)', (vt.to_voice(room, f), SENT), (None, []))
kept = vt.plant_here(room)
doc = json.loads((kept / 'trace.json').read_text())
S.true('🚩 · her tap is honoured on this side: no chat, message or page of words, and it says cloud_touched', (
    doc['cloud_touched'] is True and doc['chat_id'] is None and doc['message_id'] is None and doc['chat_url'] is None
    and doc['source'] is None and doc['temp'] is False and 'message' not in kept.name), doc)
f = vt.flag(plain, 0.1, None, 'button')
plain.done = True
S.eq('🚩 · a plain chat\'s goes to the gate as before', ((vt.to_voice(plain, f) or {}).get('incident'), SENT[0]),
     ('gate-1', ('POST', '/v1/petal/flag')))

sys.exit(S.done())

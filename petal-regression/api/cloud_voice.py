"""🧪 api · B-CLOUD · a room's voice keeps nothing, over HTTP: her welfare guard awake with its audit fortnight open, the
stand-in voice saying one line too long on every take (so every reading of it holds kills), read by both doors that make
her speak (the stream, a speaker clip) for a plain chat, a room's chat with its header, and a room's and a touched chat
without it. what each left behind is looked for on the disk itself: pairs, audit folders, usage lines, the speech cache,
the welfare rows, and the words anywhere under the replica's root."""

import json
import sys
import time
import urllib.request
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from api import Api  # noqa: E402
from check import Suite  # noqa: E402

S = Suite('api · cloud voice')
A = Api()
ST = A.state
VOICE = Path(ST['app']) / 'petal-voice'
WELFARE, ROWS, PAIRS, AUDIT = VOICE / 'welfare.json', VOICE / 'welfare.jsonl', VOICE / 'pairs', VOICE / 'welfare-audit'
USAGE = Path(ST['app']) / 'petal-open-webui' / 'voice-usage.jsonl'
CACHE = Path(ST['root']) / 'data' / 'cache' / 'audio' / 'speech'
SLOW = 'Slowly'
HEAD = {'X-Petal-Cloud': 'touched'}


def lines(p: Path) -> list:
    return [json.loads(x) for x in p.read_text().splitlines() if x.strip()] if p.exists() else []


def left() -> dict:
    return {'pairs': len(list(PAIRS.glob('*/*/pair.json'))), 'audit': len([p for p in AUDIT.glob('*') if p.is_dir()]) if AUDIT.exists() else 0,
            'usage': len(lines(USAGE)), 'cache': len(list(CACHE.glob('*'))), 'rows': len(lines(ROWS))}


def grew(before: dict) -> dict:
    now = left()
    return {k: now[k] - before[k] for k in now}


def holding(word: str) -> list:
    """files under the replica's root holding a word (the database aside: the stand-in chats are saved there)"""
    out = []
    for p in Path(ST['root']).rglob('*'):
        try:
            if p.is_file() and not p.name.startswith('webui.db') and word.encode() in p.read_bytes():
                out.append(str(p.relative_to(ST['root'])))
        except OSError:
            pass
    return out


def read_stream(word: str, chat: str | None, headers=None, follow: str | None = None) -> dict:
    """one short reading, its last line killed on every take → its status, its audio's size, what the gate was told"""
    mark, mid = A.voice_mark(), str(uuid.uuid4())
    body = {'voice': 'petal', 'parts': [{'text': f'A small {word} opens.', 'para_end': False},
                                       {'text': f'{SLOW} the {word} turns to the light again.', 'para_end': True}],
            'meta': {'message_id': mid, 'model': 'stub', 'source': f'A small {word} opens.', **({'chat_id': chat} if chat else {})}}
    if follow:
        body.update(parts=[], growing=True, follow=[{'message_id': mid, 'chat_id': follow, 'text': f'A small {word} opens.', 'finished': True}])
    r = A.post('/api/v1/audio/petal-stream', body, headers=headers)
    with urllib.request.urlopen(f"{A.base}/api/v1/audio/petal-stream/{r.json['id']}", timeout=120) as a:
        audio = a.read()
    time.sleep(0.4)  # the station's last words land just after its last byte
    said = A.voice_log(mark)
    return {'ok': r.status == 200 and len(audio) > 4000, 'heads': [x['headers'] for x in said], 'trace': r.json['trace'], 'mid': mid}


def read_clip(word: str, headers=None, chat: str | None = None) -> dict:
    mark = A.voice_mark()
    r = A.post('/api/v1/audio/speech', {'input': f'{SLOW} the {word} closes for the night.', 'voice': 'petal',
                                        'petal': {'message_id': str(uuid.uuid4()), 'idx': 0, **({'chat_id': chat} if chat else {})}},
               headers=headers, timeout=120)
    return {'ok': r.status == 200 and len(r.body) > 1000 and (r.headers.get('content-type') or '').startswith('audio/'),
            'events': r.headers.get('x-petal-voice'), 'heads': [x['headers'] for x in A.voice_log(mark)]}


def named(heads: list) -> list:
    return sorted({k for h in heads for k in ('X-Petal-Chat', 'X-Petal-Message', 'X-Petal-Model') if k in h})


def told(heads: list) -> set:
    return {h.get('X-Petal-Cloud') for h in heads}


NOTHING = {'pairs': 0, 'audit': 0, 'usage': 0, 'cache': 0}
kept = lambda d: {k: d[k] for k in NOTHING}  # noqa: E731
status = lambda: A.get('/api/v1/audio/petal-stream/status').json['cloud']  # noqa: E731
had = WELFARE.read_text() if WELFARE.exists() else None
CFG = A.get('/openai/config').json
VOICE.mkdir(parents=True, exist_ok=True)
WELFARE.write_text(json.dumps({'enabled': True, 'enabled_at': 1, 'max_tries': 2, 'hold': 'airtight', 'audit_until': time.time() + 86400,
                               'acts': {'loop': 'watch', 'stretch': 'kill', 'clip': 'watch', 'surge': 'watch'},
                               'baseline': {'s_per_char': 0.067}}))
A.knobs(slow={SLOW: 3}, rtf={'petal': 0.02}, first_ms=10)
try:
    # ── the chats: a plain one, a room's, and one a cloud answered whose room is no room any more ──
    assert A.post('/openai/config/update', {'ENABLE_OPENAI_API': True, 'OPENAI_API_BASE_URLS': CFG['OPENAI_API_BASE_URLS'] + [ST['cloud_url']],
                                            'OPENAI_API_KEYS': CFG['OPENAI_API_KEYS'] + ['cloud-key'],
                                            'OPENAI_API_CONFIGS': CFG.get('OPENAI_API_CONFIGS') or {}}).status == 200
    A.get('/api/models?refresh=true')

    def folder(name):
        return A.post('/api/v1/folders/', {'name': f'{name} {time.time_ns()}', 'data': {'petal_cloud': {'on': True}}}).json['id']

    def chat(folder_id=None):
        return A.post('/api/v1/chats/new', {'chat': {'title': 'a stand-in chat', 'models': ['stub'], 'messages': [],
                                                    'history': {'messages': {}, 'currentId': None}},
                                            **({'folder_id': folder_id} if folder_id else {})}).json['id']

    once = folder('once a room')
    PLAIN, ROOM, TOUCHED = chat(), chat(folder('a voice room')), chat(once)
    turn = A.post('/api/chat/completions', {'model': 'cloud-stub', 'chat_id': TOUCHED, 'id': str(uuid.uuid4()), 'parent_id': None,
                                            'user_message': {'id': str(uuid.uuid4()), 'parentId': None, 'childrenIds': [], 'role': 'user',
                                                             'content': 'hi', 'timestamp': int(time.time()), 'models': ['cloud-stub']},
                                            'messages': [{'role': 'user', 'content': 'hi'}], 'stream': False}, timeout=60)
    A.post(f'/api/v1/folders/{once}/update', {'data': {'petal_cloud': {'on': False}}})
    S.eq('the chats · one a cloud answered, its room no room any more', (
        turn.status, A.get(f'/api/v1/chats/{TOUCHED}').json['chat'].get('petal_cloud_touched')), (200, True))
    S.true('status · hers alone', A.get('/api/v1/audio/petal-stream/status', token=A.second_user()).status in (401, 403))
    zero = status()

    # ── a plain chat: everything as before (and proof the guard really kills here) ──
    b = left()
    p = read_stream('peony', PLAIN)
    g = grew(b)
    S.true('plain · her stream plays, its killed line keeps a pair, an audit take, a usage line', p['ok'] and (
        g['pairs'], g['audit'], g['usage']) == (1, 1, 1), (p['ok'], g))
    S.eq('plain · its takes are named at the gate, with no cloud word', (named(p['heads']), told(p['heads'])),
         (['X-Petal-Chat', 'X-Petal-Message', 'X-Petal-Model'], {None}))
    row = [r for r in lines(ROWS) if r['kind'] == 'sentence'][-1]
    S.true('plain · its welfare row is linked, with its seeds', row['chat_id'] == PLAIN and row['message_id'] == p['mid']
           and row['pair'] and row['audit'] and row['numbers'] and all('seed' in n for n in row['numbers']) and 'cloud' not in row, row)
    b = left()
    p = read_clip('foxglove', chat=PLAIN)
    g = grew(b)
    S.true('plain · a clip plays, keeps its pair and its audit take, and is cached', p['ok'] and p['events'] and (
        g['pairs'], g['audit']) == (1, 1) and g['cache'] >= 2 and named(p['heads']) == ['X-Petal-Message'], (p, g))
    S.eq('plain · nothing of it counted as a room\'s', status(), zero)
    S.true('plain · the search finds words that were kept (so it would find a room\'s)', len(holding('peony')) >= 2 and holding('foxglove'))

    # ── a room's chat, a touched one: by the header, and without it ──
    for label, word, say in (
        ('header present', 'zinnia', lambda w: read_stream(w, ROOM, HEAD)),
        ('header present, no chat named', 'hellebore', lambda w: read_stream(w, None, HEAD)),
        ('header missing on a room\'s chat', 'ranunculus', lambda w: read_stream(w, ROOM)),
        ('header missing on a touched chat', 'delphinium', lambda w: read_stream(w, TOUCHED)),
        ('header missing, only the followed reply names its chat', 'gladiolus', lambda w: read_stream(w, None, follow=ROOM)),
        ('a clip, header present', 'snapdragon', lambda w: read_clip(w, HEAD)),
        ('a clip, header missing on a touched chat', 'bellflower', lambda w: read_clip(w, chat=TOUCHED)),
    ):
        b, c = left(), status()
        r = say(word)
        g, n = grew(b), status()
        door, how = 'speech' if label.startswith('a clip') else 'stream', 'header' if 'present' in label else 'missed'
        S.true(f'{label} · she is heard', r['ok'], r)
        S.eq(f'{label} · no pair, no audit take, no usage line, no cached clip', kept(g), NOTHING)
        S.eq(f'{label} · the gate is told touched, and named nobody', (told(r['heads']), named(r['heads'])), ({'touched'}, []))
        S.eq(f'{label} · its words are nowhere on the disk', holding(word), [])
        S.eq(f'{label} · counted once', {(d, h): n[d][h] - c[d][h] for d in n for h in n[d] if n[d][h] != c[d][h]}, {(door, how): 1})
        rows = lines(ROWS)[-g['rows']:] if g['rows'] else []
        if 'followed' not in label:
            sent = [x for x in rows if x['kind'] == 'sentence']
            S.true(f'{label} · the guard still judged it: one row, counts and reasons only', len(sent) == 1 and sent[0]['kills'] and (
                sent[0].get('cloud') is True and [sent[0].get(k) for k in ('chat_id', 'message_id', 'sentence_idx', 'pair', 'audit')] == [None] * 5
                and 'seed' not in json.dumps(sent)), sent)
        if door == 'speech':
            S.true(f'{label} · its events still ride with it', bool(r['events']), r)

    # ── flags ──
    r = read_stream('oleander', ROOM, HEAD)
    auto = A.post('/api/v1/audio/petal-stream/flag', {'trace': r['trace'], 'message_id': r['mid'], 'via': 'auto', 'ring_s': 5})
    S.eq('🚩 · a room\'s broken stop never flags itself', auto.status, 409)
    mine = A.post('/api/v1/audio/petal-stream/flag', {'trace': r['trace'], 'message_id': r['mid'], 'at_s': 0.2})
    at = mine.json or {}
    kept_at = VOICE / 'incidents' / str(at.get('incident')) / 'trace.json'
    doc = json.loads(kept_at.read_text()) if kept_at.exists() else {}
    S.true('🚩 · her own tap is honoured on this side, unlinked, marked cloud_touched', mine.status == 200 and at.get('at') == 'fork' and (
        doc.get('cloud_touched') is True and doc.get('chat_id') is None and doc.get('message_id') is None and doc.get('source') is None), (at, doc))
    S.true('status · counts only', set(status()) == {'stream', 'speech'} and all(isinstance(v, int) for d in status().values() for v in d.values()), status())
finally:
    A.knobs()
    A.post('/openai/config/update', CFG)
    A.get('/api/models?refresh=true')
    if had is None:
        WELFARE.unlink(missing_ok=True)
    else:
        WELFARE.write_text(had)

sys.exit(S.done())

"""🧪 api · the ask door (A56): one door for every Petal app, asking the same Petal she chats with

  who knocks   this machine only, never through a proxy, never a browser, with the door's key (read per ask while it
               is hers alone, 600/400) · only its 12-hex fingerprint is ever shown
  her ground   her card's prompt and params, her own system prompt (its variables filled), her card's filters (always
               and the toggles a new chat starts with) with metadata petal_ask = {from, kind}, her state readout
  the answer   one JSON, or NDJSON lines growing word by word, then done: text, voices (her tags; outside a tag her home
               voice), usage, model (her newest reply's card unless named), ground_sha12, finish, ms
  the wellspring   User-Agent <from> · X-Petal-Kind <kind> · thinking off unless asked
  dry          exactly what Petal would receive, never generated (the same ground hash as a live ask)
  nothing kept no chat, no message rows, no feedback, no memory, no outlets, her eyes keep nothing, she is not
               brought home
  caps         per caller per hour and per day from her settings: a refusal names why (429 + Retry-After) · her log
               keeps numbers and names only (600)
  away (A59)   her model can't be reached at all (the stand-in's door really closed: connection refused) or a gateway
               in front of it says it isn't there → 503 `away` + Retry-After, its own status in her log · a real fault
               inside her turn stays 502 `model`"""

import hashlib
import json
import os
import sqlite3
import stat
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
import standins  # noqa: E402
from api import Api, Resp  # noqa: E402
from check import Suite  # noqa: E402

S = Suite('api · the ask door')
A = Api()
standins.install(A)
A.get('/api/models')
APP = Path(A.state['app'])
DB = Path(A.state['root']) / 'data' / 'webui.db'
KEYF = APP / '_secrets' / 'petal-ask.key'
KEY = 'stand-in-ask-key-' + hashlib.sha256(str(time.time()).encode()).hexdigest()[:24]
WHO = 'petal-standin/whisper'
ASK = '/api/v1/petal/ask'


def ask(body, key: str | None = '', headers: dict | None = None, timeout: float = 120) -> Resp:
    h = {'Content-Type': 'application/json', **({'X-Petal-Ask-Key': KEY if key == '' else key} if key is not None else {}), **(headers or {})}
    rq = urllib.request.Request(A.base + ASK, method='POST', data=json.dumps(body).encode(), headers=h)
    try:
        with urllib.request.urlopen(rq, timeout=timeout) as r:
            return Resp(r.status, r.read(), dict(r.headers))
    except urllib.error.HTTPError as e:
        return Resp(e.code, e.read(), dict(e.headers or {}))


def lines_of(r: Resp) -> list:
    return [json.loads(x) for x in r.body.splitlines() if x.strip()]


def rows(table: str) -> int:
    con = sqlite3.connect(DB)
    try:
        return con.execute(f'select count(*) from {table}').fetchone()[0]
    finally:
        con.close()


def body(text='hello [[echo]]', **extra):
    return {'from': WHO, 'messages': [{'role': 'user', 'content': text}], **extra}


# ── the door shut, then hers ──
if KEYF.exists():
    KEYF.unlink()
st0 = A.get('/api/v1/petal/ask/status')
S.eq('door · no key yet: shut, said plainly', ((st0.json or {}).get('door'), (st0.json or {}).get('fingerprint')), ('shut', None))
S.eq('door · shut answers 503', (ask(body()).json or {}).get('code'), 'door-shut')
KEYF.parent.mkdir(parents=True, exist_ok=True)
KEYF.write_text(KEY + '\n')
os.chmod(KEYF, 0o644)
S.eq("door · a key file that isn't hers alone keeps it shut", (ask(body()).status, A.get('/api/v1/petal/ask/status').json.get('door')), (503, 'shut'))
os.chmod(KEYF, 0o600)
st1 = A.get('/api/v1/petal/ask/status')
S.eq('door · 600: open, its fingerprint only', ((st1.json or {}).get('door'), (st1.json or {}).get('fingerprint')),
     ('open', hashlib.sha256(KEY.encode()).hexdigest()[:12]))
S.true('door · the key itself is never in an answer', KEY not in st1.text)
S.true('door · her view of it is hers alone (a plain user is refused)', A.get('/api/v1/petal/ask/status', token=A.second_user()).status in (401, 403))

# ── who knocks ──
for label, h, code in [('a browser (Origin)', {'Origin': A.base}, 'browser'), ('a browser (Sec-Fetch-Site)', {'Sec-Fetch-Site': 'same-origin'}, 'browser'),
                       ('a proxy (X-Forwarded-For)', {'X-Forwarded-For': '100.64.0.7'}, 'proxied'),
                       ('a proxy (Forwarded)', {'Forwarded': 'for=100.64.0.7'}, 'proxied')]:
    r = ask(body(), headers=h)
    # a server that trusts its proxies reads the forwarded address itself: not here, refused all the same
    want = (403, code) if code != 'proxied' or (r.json or {}).get('code') != 'not-here' else (403, 'not-here')
    S.eq(f'knock · {label} is refused', (r.status, (r.json or {}).get('code')), want)
S.eq('knock · no key', (ask(body(), key=None).status, (ask(body(), key=None).json or {}).get('code')), (401, 'no-key'))
S.eq("knock · Node's own fetch (sec-fetch-mode: cors, no Origin) is welcome", ask(body('hi [[single]]'), headers={'Sec-Fetch-Mode': 'cors', 'User-Agent': 'node'}).status, 200)
S.eq('knock · an ask past 1 MB', ask(body('x' * 1_100_000)).status, 413)
S.eq('knock · the wrong key', (ask(body(), key=KEY + 'x').json or {}).get('code'), 'bad-key')
S.eq('knock · her OWUI key is not the door\'s key', ask(body(), key=None, headers={'Authorization': f"Bearer {A.token}"}).status, 401)
S.eq('body · a caller names itself', (ask({**body(), 'from': 'garden'}).json or {}).get('code'), 'bad-from')
S.eq("body · petal-open-webui is the fork's own name", (ask({**body(), 'from': 'petal-open-webui/stream'}).json or {}).get('code'), 'bad-from')
S.eq('body · her ground is hers (no system message from a caller)',
     (ask({'from': WHO, 'messages': [{'role': 'system', 'content': 'x'}, {'role': 'user', 'content': 'y'}]}).json or {}).get('code'), 'bad-messages')
S.eq('body · a kind she knows', (ask(body(kind='chat')).json or {}).get('code'), 'bad-kind')
S.eq('body · a model that isn\'t here', (ask(body(model='no-such-model')).status, (ask(body(model='no-such-model')).json or {}).get('code')),
     (404, 'no-model'))

# ── her ground: her settings, her card, her newest reply's model ──
ui = (A.get('/api/v1/users/user/settings').json or {}).get('ui') or {}
ui.update({'system': 'Her own stand-in words for {{USER_NAME}}.', 'audio': {'tts': {'voice': '', 'defaultVoice': 'petal'}}})
A.post('/api/v1/users/user/settings/update', {'ui': ui})
A.chat('an older chat', model='stub-b')
time.sleep(1.2)
A.chat('her newest chat', model=standins.CARD_ID)
time.sleep(0.2)

before = {t: rows(t) for t in ('chat', 'chat_message', 'feedback', 'memory')}
inlets0, outlets0 = len(standins.lines(A, standins.FILTER_ID, 'inlets')), len(standins.lines(A, standins.FILTER_ID, 'outlets'))
eyes0 = (A.get('/api/v1/petal/eyes/stats').json or {})
home0 = A.get('/api/v1/petal/homecoming/status').json or {}
mark = A.model_mark()
r = ask(body(max_tokens=64, seed=7, temperature=0.3))
d = r.json or {}
S.eq('ask · answered', (r.status, d.get('t')), (200, 'done'))
S.eq('ask · its shape', sorted(d), sorted(['t', 'text', 'voices', 'usage', 'model', 'ground_sha12', 'finish', 'ms', 'filters', 'from', 'kind']))
S.eq("ask · her newest reply's card answers when none is named", d.get('model'), standins.CARD_ID)
S.eq('ask · a task unless named', (d.get('kind'), d.get('from')), ('task', WHO))
seen = A.model_log(mark)
S.eq('ask · one request reached the model', len(seen), 1)
sent = seen[0] if seen else {'headers': {}, 'body': {}}
sysm = (sent['body'].get('messages') or [{}])[0].get('content', '')
S.eq('wellspring · the caller by its own name (User-Agent)', sent['headers'].get('User-Agent'), WHO)
S.eq('wellspring · its kind (X-Petal-Kind)', sent['headers'].get('X-Petal-Kind'), 'task')
S.true("ground · her card's prompt opens it", sysm.startswith(standins.CARD_SYSTEM), sysm[:200])
S.true('ground · her own system prompt, its variables filled', 'Her own stand-in words for Rose Stand-in.' in sysm, sysm)
S.true("ground · her card's filter ran its inlet, and knew it was an ask", f'[{standins.FILTER_ID} saw: asked by {WHO} (task)]' in sysm, sysm)
S.true('ground · the toggle a new chat of hers starts with ran too', f'[{standins.TOGGLE_ID} saw: asked by {WHO} (task)]' in sysm, sysm)
S.true('ground · her state readout', 'quiet notes from the rig' in sysm, sysm)
S.eq('ask · the ask itself is the last word', (sent['body'].get('messages') or [{}])[-1].get('content', '').endswith('hello [[echo]]'), True)
S.eq('ask · thinking off', (sent['body'].get('chat_template_kwargs') or {}).get('enable_thinking'), False)
S.eq('ask · the caller\'s numbers reach the model', (sent['body'].get('max_tokens'), sent['body'].get('seed'), sent['body'].get('temperature')), (64, 7, 0.3))
S.true('ask · no tools ride on it', 'tools' not in sent['body'], list(sent['body']))
S.eq('ask · whole, as asked', sent['body'].get('stream'), False)
S.true('ask · the reply is the model\'s, its usage and end with it', d.get('text', '').startswith('echo system=') and d.get('usage') and d.get('finish') == 'stop', d)
S.true('ask · its ground has a hash', isinstance(d.get('ground_sha12'), str) and len(d['ground_sha12']) == 12, d.get('ground_sha12'))
S.eq('ask · the filters that shaped it', sorted(d.get('filters') or []), sorted([standins.FILTER_ID, standins.TOGGLE_ID]))

# nothing kept
S.eq('kept · no chat, no message row, no feedback, no memory', {t: rows(t) for t in before}, before)
inl = standins.lines(A, standins.FILTER_ID, 'inlets')
S.eq("kept · her filter's inlet saw the ask as {from, kind}", (len(inl) - inlets0, inl[-1].get('ask') if inl else None), (1, {'from': WHO, 'kind': 'task'}))
S.eq('kept · no outlet ran', len(standins.lines(A, standins.FILTER_ID, 'outlets')) - outlets0, 0)
S.eq('kept · her eyes keep nothing of it', (A.get('/api/v1/petal/eyes/stats').json or {}).get('records'), eyes0.get('records'))
home1 = A.get('/api/v1/petal/homecoming/status').json or {}
S.eq('kept · an ask never brings her home', (home1.get('by'), home1.get('homes')), (home0.get('by'), home0.get('homes')))
chats = A.get('/api/v1/chats/?page=1').json or []
S.true('kept · no chat in her sidebar', not any('echo' in json.dumps(c) for c in chats), len(chats))

# ── a model named, a kind named, a stream ──
mark = A.model_mark()
st, got, hdr = None, [], {}
rq = urllib.request.Request(A.base + ASK, method='POST', headers={'Content-Type': 'application/json', 'X-Petal-Ask-Key': KEY},
                            data=json.dumps(body('a story in voices [[tags]]', model='stub', kind='stream', stream=True)).encode())
with urllib.request.urlopen(rq, timeout=120) as resp:
    st, hdr = resp.status, {k.lower(): v for k, v in resp.headers.items()}
    got = [json.loads(x) for x in resp if x.strip()]
S.eq('stream · NDJSON', (st, hdr.get('content-type')), (200, 'application/x-ndjson'))
grow = [x for x in got if x.get('t') == 'line']
S.true('stream · her words grow, each line holds the one before', len(grow) > 5 and all(grow[i + 1]['text'].startswith(grow[i]['text']) for i in range(len(grow) - 1)), len(grow))
S.true('stream · each delta is what\'s new', all(x['text'].endswith(x['delta']) for x in grow))
done = got[-1] if got else {}
S.eq('stream · ends with done', done.get('t'), 'done')
S.eq('stream · the model named answers', done.get('model'), 'stub')
S.eq('stream · voices: hers outside a tag, each tag in its own', [v['voice'] for v in done.get('voices') or []], ['petal', 'nova', 'petal', 'quick', 'petal'])
S.true('stream · the voices hold every word, never a tag', ''.join(v['text'] for v in done.get('voices') or []).count('<voice') == 0
       and 'lingers on each word' in json.dumps(done.get('voices')), done.get('voices'))
S.true('stream · usage arrives with the end', isinstance(done.get('usage'), dict) and done['usage'].get('completion_tokens'), done.get('usage'))
s2 = A.model_log(mark)
S.eq('stream · named a stream at the wellspring', (s2[0]['headers'].get('X-Petal-Kind'), s2[0]['headers'].get('User-Agent')) if s2 else None, ('stream', WHO))
S.eq('stream · streamed from the model', s2[0]['body'].get('stream') if s2 else None, True)

# ── a caller that leaves mid-way ──
LEAVER = 'petal-standin/leaver'
rq = urllib.request.Request(A.base + ASK, method='POST', headers={'Content-Type': 'application/json', 'X-Petal-Ask-Key': KEY},
                            data=json.dumps({'from': LEAVER, 'stream': True, 'messages': [{'role': 'user', 'content': 'a long one [[long]] [[pace=150]]'}]}).encode())
resp = urllib.request.urlopen(rq, timeout=120)
first = [json.loads(resp.readline()) for _ in range(2)]
resp.close()
deadline, gone = time.time() + 15, None
while time.time() < deadline and gone is None:
    time.sleep(0.3)
    for lf in sorted((APP / 'petal-open-webui' / 'ask').glob('asks-*.jsonl')):
        for ln in lf.read_text().splitlines():
            row = json.loads(ln)
            if row.get('from') == LEAVER and row.get('status') in ('gone', 'answered'):
                gone = row
S.true('stream · a caller that leaves mid-way: the model is let go, her log says so', first[0].get('t') == 'line'
       and gone is not None and gone.get('status') == 'gone' and gone.get('counted') is True, (first[:1], gone))

# ── thinking, only when asked ──
mark = A.model_mark()
t = ask(body('think it through [[think]]', think=True)).json or {}
S.eq('think · asked: on at the model', (A.model_log(mark)[0]['body'].get('chat_template_kwargs') or {}).get('enable_thinking'), True)
S.eq('think · …and never in her words', t.get('text'), 'She answers after thinking.')

# ── dry ──
mark = A.model_mark()
dr = ask(body('hello [[echo]]', dry=True))
dd = dr.json or {}
S.eq('dry · answers what Petal would receive', (dr.status, dd.get('t')), (200, 'dry'))
S.eq('dry · never generated (nothing reached the model)', len(A.model_log(mark)), 0)
S.true("dry · her card, her words, her filters' lines, her state, then the ask",
       (dd.get('messages') or [{}])[0].get('content', '').startswith(standins.CARD_SYSTEM)
       and f'[{standins.FILTER_ID} saw: asked by {WHO} (task)]' in (dd.get('messages') or [{}])[0].get('content', '')
       and (dd.get('messages') or [{}])[-1].get('content', '').endswith('hello [[echo]]'), dd.get('messages'))
S.eq('dry · the request around it (model, knobs)', ((dd.get('request') or {}).get('model'), (dd.get('request') or {}).get('chat_template_kwargs')),
     ('stub', {'enable_thinking': False}))
S.eq('dry · the same ground as a live ask', dd.get('ground_sha12'), d.get('ground_sha12'))
mark = A.model_mark()
live = ask(body('hello [[echo]]'))
S.eq('dry · …and a live ask right after receives exactly what dry showed', A.model_log(mark)[0]['body'].get('messages') if A.model_log(mark) else None,
     dd.get('messages'))

# ── caps ──
cfg = APP / 'petal-open-webui' / 'ask.json'
CAPPED = 'petal-standin/capped-' + ''.join(chr(97 + b % 26) for b in os.urandom(6))  # a caller of its own, each run
cfg.write_text(json.dumps({'callers': {CAPPED: {'per_hour': 2}}}))
capped = {'from': CAPPED, 'messages': [{'role': 'user', 'content': 'hi [[single]]'}]}
c1, c2, c3 = ask(capped), ask(capped), ask(capped)
S.eq('caps · two asks this hour, then refused', (c1.status, c2.status, c3.status), (200, 200, 429))
S.true('caps · the refusal names why, and when to ask again', (c3.json or {}).get('code') == 'hour' and CAPPED in (c3.json or {}).get('detail', '')
       and int(c3.headers.get('retry-after', '0')) > 3000, (c3.json, c3.headers.get('retry-after')))
S.eq('caps · another caller still asks', ask(body('hi [[single]]')).status, 200)
S.eq("caps · her view counts each caller", ((A.get('/api/v1/petal/ask/status').json or {}).get('asked') or {}).get(CAPPED), {'hour': 2, 'day': 2})
cfg.unlink()

# ── a gentle stop ──
stop = APP / 'petal-launcher' / 'gentle-stop.json'
stop.parent.mkdir(parents=True, exist_ok=True)
stop.write_text(json.dumps({'service': 'vllm', 'reason': 'a stand-in restart'}))
rs = ask(body('hi [[single]]'))
S.eq('gentle stop · Petal is tucked in: ask again soon', (rs.status, (rs.json or {}).get('code'), rs.headers.get('retry-after')), (503, 'resting', '30'))
stop.unlink()

# ── 🌙 the door when she's away (A59) ──
AWAY = 'petal-standin/away'
MODEL_DOOR = f"http://127.0.0.1:{A.state['ports']['model']}"


def model_there() -> bool:
    try:
        with urllib.request.urlopen(MODEL_DOOR + '/v1/models', timeout=2) as r:
            return r.status == 200
    except Exception:
        return False


def away_ask(text='are you there [[single]]', **extra) -> Resp:
    return ask({'from': AWAY, 'messages': [{'role': 'user', 'content': text}], **extra})


S.eq('away · her model there: answered', away_ask().status, 200)
rq = urllib.request.Request(MODEL_DOOR + '/stub/away', method='POST', data=json.dumps({'seconds': 8}).encode(),
                            headers={'Content-Type': 'application/json'})
urllib.request.urlopen(rq, timeout=5).read()
time.sleep(0.5)
S.eq("away · the stand-in really is down (its door refuses every connection)", model_there(), False)
t_away = time.monotonic()
gone = away_ask()
S.eq("away · nobody at her model's door: 503 away, never 502", (gone.status, (gone.json or {}).get('code')), (503, 'away'))
S.eq('away · …ask again in a minute', gone.headers.get('retry-after'), '60')
S.true('away · said plainly, and fast (no waiting on a door that is shut)', 'away' in (gone.json or {}).get('detail', '')
       and time.monotonic() - t_away < 5, ((gone.json or {}).get('detail'), round(time.monotonic() - t_away, 2)))
gone_s = away_ask(stream=True)
S.eq('away · a stream asked while she is away is answered the same way', (gone_s.status, (gone_s.json or {}).get('code')), (503, 'away'))
for _ in range(80):
    if model_there():
        break
    time.sleep(0.25)
S.eq('away · her door opens again', model_there(), True)
S.eq('away · …and she answers', away_ask().status, 200)
A.model_knobs(gateway={'status': 503, 'retry_after': 7})
gw = away_ask()
S.eq('away · a gateway in front of her says she is not there: away, with its own Retry-After',
     (gw.status, (gw.json or {}).get('code'), gw.headers.get('retry-after')), (503, 'away', '7'))
A.model_knobs(gateway={'status': 502})
gw2 = away_ask()
S.eq('away · a gateway that names no time: a minute', (gw2.status, (gw2.json or {}).get('code'), gw2.headers.get('retry-after')),
     (503, 'away', '60'))
A.model_knobs()
fault = away_ask('a real fault [[fail=500]]')
S.eq('away · a real fault inside her turn stays 502 model', (fault.status, (fault.json or {}).get('code')), (502, 'model'))
mine = []
for lf in sorted((APP / 'petal-open-webui' / 'ask').glob('asks-*.jsonl')):
    mine += [json.loads(x) for x in lf.read_text().splitlines() if x.strip() and json.loads(x).get('from') == AWAY]
S.eq('away · her log names it, its own status', [(r_.get('status'), r_.get('code')) for r_ in mine],
     [('answered', None), ('away', 'away'), ('away', 'away'), ('answered', None), ('away', 'away'), ('away', 'away'), ('error', 'model')])

# ── her log: numbers and names only ──
logs = sorted((APP / 'petal-open-webui' / 'ask').glob('asks-*.jsonl'))
raw = ''.join(p.read_text() for p in logs)
S.true('log · kept 600 in a 700 folder', logs and all(stat.S_IMODE(p.stat().st_mode) == 0o600 for p in logs)
       and stat.S_IMODE(logs[0].parent.stat().st_mode) == 0o700, logs)
S.true('log · never a word of an ask or an answer', 'hello' not in raw and 'echo' not in raw and 'story' not in raw and 'She answers' not in raw)
keys = set().union(*[set(json.loads(x)) for x in raw.splitlines() if x.strip()])
S.true('log · numbers and names only', keys <= {'at', 'from', 'kind', 'dry', 'stream', 'status', 'code', 'counted', 'model', 'ms', 'in', 'out', 'ground'}, keys)
S.true('log · the key never', KEY not in raw)

sys.exit(S.done())

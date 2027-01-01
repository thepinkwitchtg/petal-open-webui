"""🧪 petal-regression · a stand-in for her voice gate (never her voice, never her data)

  GET  /health · /v1/models · /v1/audio/voices (each voice with a measured pace)
  POST /v1/audio/speech            → 24 kHz int16 pcm (streamed), or wav / mp3 when asked
  GET  /v1/petal/moods · /v1/petal/recent
  POST /v1/petal/flag · /v1/petal/groups/{g}/station · PUT /v1/petal/groups/{g}/heard
  POST /v1/petal/floor/open · /v1/petal/floor/close            (the veil's door: any key of 12+ characters)
  GET/POST /v1/petal/incidents · GET /v1/petal/incidents/{id} · PUT …/notes (If-Match) · POST …/clip ·
  PUT …/clip/{name}/timeline · POST …/upload · GET …/audio/{name}
  GET  /v1/petal/tail              (A-BLOOM · VOICE-TAIL's knobs: knob "tail" {…} is its answer; absent: 404, an older gate)

each voice speaks at its own pace (letters a second) and is made at its own speed (rtf); a knob file (JSON, read on
every ask) changes them live: {"pace": {"petal": 15}, "rtf": {"petal": 0.25}, "first_ms": 120, "chunk_ms": 40,
"jitter": 0, "zero_rate_once": "<line start>", "nonce": …, "fail_once": "<line start>", "slow": {"<line start>": x}}
(a line spoken x times too long, every take: what her welfare guard kills). every speech ask is logged
as one JSON line (voice, letters, seconds, user agent, petal headers) for the suites to read · 🌀 A-LOOP: and when it
was asked (asked_at: the ask's arrival, beside `at`, its end), so a suite can tell how far behind her words it asked

🎧 A62b · /health counts the readings in flight, by this voice's own clock: `reading: {now, since}`. a reading is one
`X-Petal-Group`, in flight from its first take until the audio it gave has been heard end to end (its takes laid one
after another from their first bytes) and `reading_margin_s` more, or until its `heard` lands; a take with no group
is a reading of its own. knobs: "reading": "absent" (a gate that doesn't count readings) · "reading_now": n (readings
held in flight by hand, on top of the real ones) · "reading_margin_s": 1.0 · 🤫 A-HUSH-b: POST /__readings/clear lets
go of the readings left by pages already closed (a fresh page, a hush suite: her voice quiet at the start)
"""

from __future__ import annotations

import asyncio
import hashlib
import io
import json
import os
import random
import sys
import time
import wave
from pathlib import Path

import numpy as np
from aiohttp import web

RATE = 24000
ROOT = Path(os.environ.get('FAKE_VOICE_HOME', '/tmp/petal-regression-voice'))
KNOBS = Path(os.environ.get('FAKE_VOICE_KNOBS', str(ROOT / 'knobs.json')))
LOG = Path(os.environ.get('FAKE_VOICE_LOG', str(ROOT / 'speech.jsonl')))
DEFAULTS = {'pace': {'petal': 15.0, 'nova': 9.0, 'quick': 22.0}, 'rtf': {'petal': 0.25, 'nova': 0.25, 'quick': 0.25},
            'first_ms': 120, 'chunk_ms': 40, 'jitter': 0.0, 'pitch': {'petal': 330, 'nova': 196, 'quick': 440}}
VOICES = [
    {'id': 'petal', 'name': 'petal', 'hers': True, 'profile': {'pace': {'syllables_per_s': 4.5}}},
    {'id': 'nova', 'name': 'nova', 'hers': True, 'profile': {'pace': {'syllables_per_s': 2.7}}},
    {'id': 'quick', 'name': 'quick', 'hers': True, 'profile': {'pace': {'syllables_per_s': 6.6}}},
]
FLOOR = {'state': 'closed', 'why': None, 'via': None, 'left_s': 0, 'scope': 'anywhere', 'groups': [], 'until': None}
INCIDENTS: dict[str, dict] = {}
READINGS: dict[str, dict] = {}  # 🎧 A62b · group → {since, live, heard_end}
_once: set[str] = set()
_n = 0


def _reading_opens(key: str) -> dict:
    r = READINGS.setdefault(key, {'since': time.time(), 'live': 0, 'heard_end': 0.0})
    r['live'] += 1
    return r


def _reading_took(key: str, first_at: float | None, audio_s: float) -> None:
    """a take is over: its audio is laid after the reading's last one (or from its first byte, if that came later)"""
    r = READINGS.get(key)
    if r is None:
        return
    r['live'] = max(0, r['live'] - 1)
    if audio_s > 0:
        r['heard_end'] = max(r['heard_end'], first_at or time.time()) + audio_s


def reading_now(k: dict) -> dict:
    now = time.time()
    margin = k.get('reading_margin_s')
    margin = float(margin) if isinstance(margin, (int, float)) and not isinstance(margin, bool) else 1.0
    for key in [key for key, r in READINGS.items() if r['live'] <= 0 and now >= r['heard_end'] + margin]:
        READINGS.pop(key, None)
    held = k.get('reading_now')
    held = held if isinstance(held, int) and not isinstance(held, bool) and held > 0 else 0
    since = min((r['since'] for r in READINGS.values()), default=None)
    return {'now': len(READINGS) + held, 'since': round(since, 3) if since else (round(now, 3) if held else None)}


def knobs() -> dict:
    k = json.loads(json.dumps(DEFAULTS))
    try:
        for key, val in json.loads(KNOBS.read_text()).items():
            if isinstance(val, dict) and isinstance(k.get(key), dict):
                k[key].update(val)
            else:
                k[key] = val
    except (OSError, ValueError):
        pass
    return k


def take(text: str, voice: str, k: dict) -> np.ndarray:
    pace = float(k['pace'].get(voice, k['pace']['petal']))
    secs = max(0.35, len(text) / pace)
    slow = k.get('slow') if isinstance(k.get('slow'), dict) else {}  # 🔊 {"<line start>": x}: that line runs x times long
    for start, x in slow.items():
        if isinstance(start, str) and start and text.startswith(start) and isinstance(x, (int, float)) and 1 <= x <= 10:
            secs *= float(x)
            break
    n = int(secs * RATE)
    t = np.arange(n) / RATE
    words = max(1, len(text.split()))
    env = 0.55 + 0.45 * np.abs(np.sin(np.pi * t * words / secs))
    pcm = 0.18 * env * np.sin(2 * np.pi * float(k['pitch'].get(voice, 300)) * t)
    return (pcm * 32767).astype(np.int16)


def _wav(pcm: np.ndarray) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(pcm.tobytes())
    return buf.getvalue()


def _log(row: dict) -> None:
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with LOG.open('a') as f:
        f.write(json.dumps(row) + '\n')


async def speech(req: web.Request) -> web.StreamResponse:
    global _n
    asked_at = time.time()  # 🌀 A-LOOP · the ask's arrival
    body = await req.json()
    text = str(body.get('input') or '')
    voice = str(body.get('voice') or 'petal')
    fmt = str(body.get('response_format') or 'pcm')
    k = knobs()
    known = {v['id'] for v in VOICES}
    headers = {h: req.headers.get(h) for h in ('User-Agent', 'X-Petal-Audience', 'X-Petal-Voice-Strict', 'X-Petal-Group',
                                               'X-Petal-Message', 'X-Petal-Idx', 'X-Petal-Chat', 'X-Petal-Model',
                                               'X-Petal-Cloud') if req.headers.get(h)}
    asked = voice
    if voice not in known:
        if req.headers.get('X-Petal-Voice-Strict') == '1':
            return web.json_response({'detail': f'unknown voice {voice}'}, status=404)
        voice = 'petal'
    _n += 1
    nonce = f"{k.get('nonce')}"
    fail = k.get('fail_once')
    if isinstance(fail, str) and fail and text.startswith(fail) and f'f|{fail}|{nonce}' not in _once:
        _once.add(f'f|{fail}|{nonce}')
        return web.json_response({'detail': 'a stand-in failure'}, status=500)
    group = req.headers.get('X-Petal-Group') or f'take-{_n}'
    _reading_opens(group)
    gave = {'first': None, 'audio_s': 0.0, 'asked_at': round(asked_at, 4)}  # when its first audio left, how much (so far)
    try:
        return await _speak(req, text, voice, asked, fmt, k, headers, gave)
    finally:
        _reading_took(group, gave['first'], gave['audio_s'])


async def _speak(req: web.Request, text: str, voice: str, asked: str, fmt: str, k: dict, headers: dict, gave: dict):
    pcm = take(text, voice, k)
    nonce = f"{k.get('nonce')}"
    out_headers = {'X-Petal-Voice': voice, 'X-Petal-Floor': FLOOR['state'], 'X-Petal-Floor-Version': 'floor-2'}
    if asked != voice:
        out_headers['X-Petal-Voice-Fallback'] = asked
    zero = k.get('zero_rate_once')
    if isinstance(zero, str) and zero and text.startswith(zero) and f'z|{zero}|{nonce}' not in _once:
        _once.add(f'z|{zero}|{nonce}')
        resp = web.StreamResponse(status=200, headers={'Content-Type': 'audio/pcm', 'X-Audio-Sample-Rate': '0', **out_headers})
        await resp.prepare(req)
        gave['first'] = time.time()
        await resp.write(pcm[:2400].tobytes())
        gave['audio_s'] = 2400 / RATE
        await resp.write_eof()
        return resp
    if fmt in ('wav', 'mp3'):
        data = _wav(pcm)
        ctype = 'audio/wav'
        if fmt == 'mp3':
            try:
                import lameenc

                enc = lameenc.Encoder()
                enc.set_bit_rate(64)
                enc.set_in_sample_rate(RATE)
                enc.set_channels(1)
                enc.set_quality(7)
                data = enc.encode(pcm.tobytes()) + enc.flush()
                ctype = 'audio/mpeg'
            except ImportError:
                pass
        _log({'at': time.time(), 'asked_at': gave['asked_at'], 'voice': voice, 'letters': len(text),
              'audio_s': round(len(pcm) / RATE, 3), 'format': fmt, 'headers': headers})
        gave['first'], gave['audio_s'] = time.time(), len(pcm) / RATE
        return web.Response(body=data, headers={'Content-Type': ctype, **out_headers})
    rtf = float(k['rtf'].get(voice, k['rtf']['petal']))
    chunk = max(1, int(RATE * float(k['chunk_ms']) / 1000))
    resp = web.StreamResponse(status=200, headers={'Content-Type': f'audio/pcm; rate={RATE}',
                                                    'X-Audio-Sample-Rate': str(RATE), **out_headers})
    await resp.prepare(req)
    t0 = time.monotonic()
    await asyncio.sleep(float(k['first_ms']) / 1000)
    sent = 0
    for i in range(0, len(pcm), chunk):
        piece = pcm[i:i + chunk]
        made = len(piece) / RATE * rtf * (1 + random.uniform(-1, 1) * float(k.get('jitter') or 0))
        await asyncio.sleep(max(0.0, made))
        try:
            await resp.write(piece.tobytes())
        except (ConnectionResetError, RuntimeError):
            break
        gave['first'] = gave['first'] or time.time()
        sent += len(piece)
        gave['audio_s'] = sent / RATE
    _log({'at': time.time(), 'asked_at': gave['asked_at'], 'voice': voice, 'letters': len(text),
          'audio_s': round(sent / RATE, 3), 'wall_s': round(time.monotonic() - t0, 3), 'format': 'pcm', 'headers': headers})
    await resp.write_eof()
    return resp


async def health(_req):
    k = knobs()
    out = {'ok': True, 'floor': FLOOR, 'version': 'stand-in'}
    if k.get('reading') != 'absent':  # 🎧 A62b · the readings in flight, as the voice counts them
        out['reading'] = reading_now(k)
    return web.json_response(out)


async def models(_req):
    return web.json_response({'object': 'list', 'data': [{'id': 'petal', 'object': 'model'}]})


async def voices(_req):
    return web.json_response({'voices': VOICES, 'default': 'petal'})


async def moods(_req):
    return web.json_response({'moods': [{'name': 'strict', 'alias_of': None}], 'allow': [], 'strict': True,
                              'floor': FLOOR})


async def recent(_req):
    return web.json_response({'items': []})


async def flag(req: web.Request):
    body = await req.json()
    iid = _new_incident({'kind': 'flag', 'via': body.get('via') or 'button', 'note': body.get('note')})
    # 🚩 A-VOICE-REPORT · a gate that keeps her report's kinds (and the take) on the incident, as V is asked to
    for k in ('kinds', 'take', 'part'):
        if k in body:
            INCIDENTS[iid][k] = body[k]
    return web.json_response({'ok': True, 'incident': iid, 'pending': False})


async def tail(_req: web.Request):
    """🎙️ A-BLOOM · VOICE-TAIL's GET /v1/petal/tail: the knob "tail" is its answer · none: an older gate (404)"""
    t = knobs().get('tail')
    if not isinstance(t, dict):
        return web.json_response({'detail': 'Not Found'}, status=404)
    return web.json_response(t)


async def group_ok(_req):
    return web.json_response({'ok': True})


async def heard(req: web.Request):
    """what reached her ears: the reading is over (🎧 A62b)"""
    r = READINGS.get(req.match_info['g'])
    if r is not None and r['live'] <= 0:
        READINGS.pop(req.match_info['g'], None)
    return web.json_response({'ok': True})


async def readings_clear(req: web.Request):
    """🤫 A-HUSH-b · the readings still counted from pages already closed (a test's page never says `heard` when it
    closes mid-reading) are let go: a suite or a fresh page starts with her voice quiet · the stand-in's own door"""
    n = len(READINGS)
    READINGS.clear()
    return web.json_response({'cleared': n})


async def floor_open(req: web.Request):
    if len(req.headers.get('X-Petal-Veil-Key') or '') < 12:
        return web.json_response({'detail': 'bad key'}, status=401)
    body = await req.json()
    for_s = body.get('for_s')
    if for_s not in (900, 3600, 7200):
        return web.json_response({'detail': 'bad duration'}, status=400)
    FLOOR.update(state='open', why='veil', via='owui', left_s=for_s, until=time.time() + for_s)
    return web.json_response({'ok': True, 'floor': FLOOR, 'renewed': False, 'opens_today': 1, 'opens_left': 3})


async def floor_close(req: web.Request):
    if len(req.headers.get('X-Petal-Veil-Key') or '') < 12:
        return web.json_response({'detail': 'bad key'}, status=401)
    was = FLOOR['state'] == 'open'
    FLOOR.update(state='closed', why=None, via=None, left_s=0, until=None)
    return web.json_response({'ok': True, 'floor': FLOOR, 'was_open': was, 'opens_today': 1})


def _new_incident(fields: dict) -> str:
    iid = f'2026-12-10-stand-in-{len(INCIDENTS) + 1:03d}'
    INCIDENTS[iid] = {'id': iid, 'at': time.time(), 'kind': fields.get('kind') or 'diary', 'valence': fields.get('valence'),
                      'tags': fields.get('tags') or [], 'notes': fields.get('notes') or '', 'clips': {}, 'files': []}
    INCIDENTS[iid]['etag'] = hashlib.sha1(json.dumps(INCIDENTS[iid], sort_keys=True, default=str).encode()).hexdigest()[:12]
    return iid


async def incidents(req: web.Request):
    if req.method == 'POST':
        fields = await req.json()
        iid = _new_incident(fields)
        return web.json_response({'ok': True, 'incident': INCIDENTS[iid]}, status=201)
    cats = sorted({t for i in INCIDENTS.values() for t in i['tags']})
    return web.json_response({'incidents': [{k: v for k, v in i.items() if k != 'notes'} for i in INCIDENTS.values()],
                              'categories': cats})


async def incident(req: web.Request):
    i = INCIDENTS.get(req.match_info['iid'])
    if not i:
        return web.json_response({'detail': 'no such incident'}, status=404)
    return web.json_response(i)


async def notes(req: web.Request):
    i = INCIDENTS.get(req.match_info['iid'])
    if not i:
        return web.json_response({'detail': 'no such incident'}, status=404)
    if req.headers.get('If-Match') and req.headers['If-Match'] != i['etag']:
        return web.json_response({'detail': 'changed', 'etag': i['etag']}, status=409)
    raw = await req.read()
    try:
        fields = json.loads(raw)
        if isinstance(fields, dict):
            i.update({k: v for k, v in fields.items() if k in ('valence', 'tags', 'notes')})
    except ValueError:
        i['notes'] = raw.decode('utf-8', 'replace')
    i['etag'] = hashlib.sha1(json.dumps(i, sort_keys=True, default=str).encode()).hexdigest()[:12]
    return web.json_response({'ok': True, 'etag': i['etag']})


async def clip(req: web.Request):
    i = INCIDENTS.get(req.match_info['iid'])
    if not i:
        return web.json_response({'detail': 'no such incident'}, status=404)
    data = await req.read()
    name = f'clip-{len(i["clips"]) + 1}.wav'
    i['clips'][name] = {'bytes': len(data), 'timeline': None}
    return web.json_response({'ok': True, 'name': name, 'bytes': len(data)}, status=201)


async def timeline(req: web.Request):
    i = INCIDENTS.get(req.match_info['iid'])
    name = req.match_info['name']
    if not i or name not in i['clips']:
        return web.json_response({'detail': 'no such clip'}, status=404)
    i['clips'][name]['timeline'] = await req.json()
    return web.json_response({'ok': True})


async def upload(req: web.Request):
    i = INCIDENTS.get(req.match_info['iid'])
    if not i:
        return web.json_response({'detail': 'no such incident'}, status=404)
    data = await req.read()
    name = f'upload-{len(i["files"]) + 1}'
    i['files'].append({'name': name, 'bytes': len(data)})
    return web.json_response({'ok': True, 'name': name}, status=201)


async def audio(req: web.Request):
    i = INCIDENTS.get(req.match_info['iid'])
    if not i:
        return web.json_response({'detail': 'not found'}, status=404)
    return web.Response(body=_wav(take('a stand-in clip', 'petal', knobs())), headers={'Content-Type': 'audio/wav'})


def main(port: int) -> None:
    app = web.Application(client_max_size=64 * 1024 * 1024)
    app.router.add_get('/health', health)
    app.router.add_get('/v1/models', models)
    app.router.add_get('/v1/audio/voices', voices)
    app.router.add_post('/v1/audio/speech', speech)
    app.router.add_get('/v1/petal/moods', moods)
    app.router.add_get('/v1/petal/recent', recent)
    app.router.add_post('/v1/petal/flag', flag)
    app.router.add_get('/v1/petal/tail', tail)
    app.router.add_post('/v1/petal/groups/{g}/station', group_ok)
    app.router.add_put('/v1/petal/groups/{g}/heard', heard)
    app.router.add_post('/__readings/clear', readings_clear)  # 🤫 A-HUSH-b · a quiet start
    app.router.add_post('/v1/petal/floor/open', floor_open)
    app.router.add_post('/v1/petal/floor/close', floor_close)
    app.router.add_route('*', '/v1/petal/incidents', incidents)
    app.router.add_get('/v1/petal/incidents/{iid}', incident)
    app.router.add_put('/v1/petal/incidents/{iid}/notes', notes)
    app.router.add_post('/v1/petal/incidents/{iid}/clip', clip)
    app.router.add_put('/v1/petal/incidents/{iid}/clip/{name}/timeline', timeline)
    app.router.add_post('/v1/petal/incidents/{iid}/upload', upload)
    app.router.add_get('/v1/petal/incidents/{iid}/audio/{name:.*}', audio)
    web.run_app(app, host='127.0.0.1', port=port, print=None)


if __name__ == '__main__':
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 18100)

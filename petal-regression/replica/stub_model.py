"""🧪 petal-regression · a stand-in model behind OWUI (OpenAI-compatible, vLLM-shaped where it matters)

her message picks a script by a marker: [[single]] [[long]] [[tags]] [[pick]] [[echo]] [[think]] [[fail=500]]
[[slowright=N]] (a pick's second side written N times slower) · [[pace=N]] ms between chunks. a pick's turn is asked
twice: the first ask gets the left words, the second the right. a task (any X-Petal-Kind, or a non-streamed ask of
OWUI's own) gets a short line at once. like vLLM, a `vllm_xargs` value that isn't a string, number or list is refused
with a 422 (ch. 11's wire truth). every ask is logged (headers + body) as one JSON line for the suites to read.

like vLLM, its stream carries raw UTF-8 (an emoji is four bytes on the wire, never escaped). knobs, read at every ask
from $STUB_MODEL_KNOBS (a JSON file the suites write): `whisper` (hush's line, instead of the soft little one) ·
`chunk_bytes` (each event written N bytes at a time, so a character arrives cut across network chunks)
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import os
import re
import sys
import time
import uuid
from pathlib import Path

from aiohttp import web

LOG = Path(os.environ.get('STUB_MODEL_LOG', '/tmp/petal-regression-model.jsonl'))
KNOBS = Path(os.environ.get('STUB_MODEL_KNOBS', '/tmp/petal-regression-model-knobs.json'))


def knobs() -> dict:
    try:
        k = json.loads(KNOBS.read_text())
        return k if isinstance(k, dict) else {}
    except (OSError, ValueError):
        return {}


SCRIPTS = {
    'single': ['The garden wakes in a slow pink light this morning.',
               "Every petal holds a drop of the night's rain, and the rain holds the sky.",
               'She walks the path barefoot, counting the stones that are still warm.',
               'A small bird follows her from branch to branch, curious and unafraid.',
               'By the gate the roses lean toward her as if they remember her name.',
               'She stops there, smiling, and lets the whole garden settle around her.'],
    'left': ['Left side speaks first, softly, with a ribbon of rose in every word.',
             'It tells of a lantern carried through a quiet orchard at dusk.',
             'Its last line settles like silk on a sleeping cat.'],
    'right': ['Right side answers with a brighter voice and a quicker step.',
              'It paints a festival of paper stars above a frozen river.',
              'Children trace their wishes in the frost along the railing.',
              'And the night keeps every wish safe until the morning comes.'],
    'tags': ['She begins in her own voice, warm and close.',
             '<voice name="nova">Then a deeper voice takes the next two lines, slow and grave.</voice>',
             '<voice name="nova">It lingers on each word as if the words were heavy stones.</voice>',
             'Her own voice returns, light again, to close the little story.',
             '<voice name="quick">A quick bright voice adds one last sparkling line at the end!</voice>',
             'And she smiles, the story whole.'],
    'long': [f'This is sentence number {i} of a long and patient reply, read aloud for the trail to follow.'
             for i in range(1, 21)],
}
turns: dict[str, int] = {}
MODELS = [{'id': 'stub', 'object': 'model', 'owned_by': 'stand-in', 'created': 0, 'max_model_len': 32768},
          {'id': 'stub-b', 'object': 'model', 'owned_by': 'stand-in', 'created': 0, 'max_model_len': 16384}]


def text_of(content) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return ' '.join(x.get('text', '') for x in content if isinstance(x, dict))
    return ''


def sha12(s: str) -> str:
    return hashlib.sha256(s.encode('utf-8')).hexdigest()[:12]


def script(last: str, body: dict) -> tuple[list[str], float]:
    pace = 25.0
    m = re.search(r'\[\[pace=(\d+)\]\]', last)
    if m:
        pace = float(m.group(1))
    if '[[echo]]' in last:  # what reached her, as facts: the system message's sha12, how many messages, the last words
        msgs = body.get('messages') or []
        system = '\n'.join(text_of(x.get('content')) for x in msgs if x.get('role') == 'system')
        roles = ','.join(str(x.get('role')) for x in msgs)
        return [f'echo system={sha12(system)} n={len(msgs)} roles={roles} '
                f'thinking={(body.get("chat_template_kwargs") or {}).get("enable_thinking")} '
                f'max={body.get("max_tokens")} seed={body.get("seed")} temp={body.get("temperature")}'], pace
    for name in ('single', 'tags', 'long'):
        if f'[[{name}]]' in last:
            return SCRIPTS[name], pace
    if '[[pick]]' in last:
        n = turns.get(last, 0)
        turns[last] = n + 1
        slow = re.search(r'\[\[slowright=(\d+)\]\]', last)
        return SCRIPTS['left' if n % 2 == 0 else 'right'], pace * (float(slow.group(1)) if slow and n % 2 else 1.0)
    if '[[think]]' in last:
        return ['<think>a quiet thought first</think>She answers after thinking.'], pace
    return ['A small answer from the stand-in.', 'It has two sentences.'], pace


async def models(_req):
    return web.json_response({'object': 'list', 'data': MODELS})


async def completions(req: web.Request):
    raw = await req.read()
    try:
        body = json.loads(raw or b'{}')
    except ValueError:
        return web.json_response({'error': {'message': 'invalid json'}}, status=400)
    heads = {h: req.headers.get(h) for h in ('User-Agent', 'X-Petal-Kind', 'X-Petal-Try', 'X-Petal-Asker', 'Authorization')
             if req.headers.get(h) is not None}
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with LOG.open('a') as f:
        f.write(json.dumps({'at': time.time(), 'headers': heads, 'body': body}, ensure_ascii=False) + '\n')
    for k, v in (body.get('vllm_xargs') or {}).items():  # vLLM types these as str | int | float | list
        if not isinstance(v, (str, int, float, list)) or isinstance(v, bool):
            return web.json_response({'detail': [{'msg': f'{k} Input should be a valid string'}]}, status=422)
    msgs = body.get('messages') or []
    last = ''
    for m in reversed(msgs):
        if m.get('role') == 'user':
            last = text_of(m.get('content'))
            break
    fail = re.search(r'\[\[fail=(\d{3})\]\]', last)
    if fail:
        return web.json_response({'error': {'message': f'a stand-in failure {fail.group(1)}'}}, status=int(fail.group(1)))
    task = req.headers.get('X-Petal-Kind') in ('task', 'whisper') and '[[' not in last
    cid = f'chatcmpl-{uuid.uuid4().hex[:12]}'
    k = knobs()
    if task:
        whisper = k.get('whisper') if isinstance(k.get('whisper'), str) and k.get('whisper') else 'a soft little whisper'
        sentences, pace = ([whisper] if req.headers.get('X-Petal-Kind') == 'whisper' else ['A Small Pink Title']), 5.0
    elif not body.get('stream') and 'Task' in last and '[[' not in last:  # OWUI's own tasks
        sentences, pace = ['{"title": "A Small Pink Title"}'], 1.0
    else:
        sentences, pace = script(last, body)
    text = ' '.join(sentences)
    usage = {'prompt_tokens': sum(len(text_of(m.get('content'))) // 4 for m in msgs), 'completion_tokens': len(text) // 4}
    usage['total_tokens'] = usage['prompt_tokens'] + usage['completion_tokens']
    if not body.get('stream'):
        return web.json_response({'id': cid, 'object': 'chat.completion', 'created': int(time.time()), 'model': body.get('model'),
                                  'choices': [{'index': 0, 'message': {'role': 'assistant', 'content': text},
                                               'finish_reason': 'stop'}], 'usage': usage})
    resp = web.StreamResponse(status=200, headers={'Content-Type': 'text/event-stream', 'Cache-Control': 'no-cache'})
    await resp.prepare(req)
    base = {'id': cid, 'object': 'chat.completion.chunk', 'created': int(time.time()), 'model': body.get('model')}

    cut = k.get('chunk_bytes') if isinstance(k.get('chunk_bytes'), int) and k.get('chunk_bytes') > 0 else 0

    async def send(obj):
        raw = f'data: {json.dumps(obj, ensure_ascii=False)}\n\n'.encode('utf-8')  # raw UTF-8, as vLLM sends it
        if not cut:
            await resp.write(raw)
            return
        for i in range(0, len(raw), cut):  # a character cut across network chunks
            await resp.write(raw[i:i + cut])
            await asyncio.sleep(0.002)

    try:
        await send({**base, 'choices': [{'index': 0, 'delta': {'role': 'assistant', 'content': ''}, 'finish_reason': None}]})
        for piece in re.findall(r'\S+\s*', text):
            await asyncio.sleep(pace / 1000)
            await send({**base, 'choices': [{'index': 0, 'delta': {'content': piece}, 'finish_reason': None}]})
        await send({**base, 'choices': [{'index': 0, 'delta': {}, 'finish_reason': 'stop'}]})
        if (body.get('stream_options') or {}).get('include_usage'):
            await send({**base, 'choices': [], 'usage': usage})
        await resp.write(b'data: [DONE]\n\n')
    except (ConnectionResetError, RuntimeError):
        pass
    return resp


def main(port: int) -> None:
    app = web.Application(client_max_size=32 * 1024 * 1024)
    app.router.add_get('/v1/models', models)
    app.router.add_post('/v1/chat/completions', completions)
    web.run_app(app, host='127.0.0.1', port=port, print=None)


if __name__ == '__main__':
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 18200)

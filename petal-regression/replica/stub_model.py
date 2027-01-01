"""🧪 petal-regression · a stand-in model behind OWUI (OpenAI-compatible, vLLM-shaped where it matters)

her message picks a script by a marker: [[single]] [[long]] [[rich]] [[tags]] [[pick]] [[echo]] [[think]] [[fail=500]]
[[broken]] (A-BLOOM: marks left open, for the ✂️) · [[tilde]] (A-BLOOM: lines opening with a lone ~)
[[storm=N]] (A-ECHO: about N characters of a synonym + emoji storm, bold and italics between, no sentences: the dec 21
collapse's shape, written fast) · [[stormy]] (A-ECHO: a few prose sentences, then the storm, as a reply that collapses)
[[brokenlong]] (A-ECHO: her marks left open in a reply of a few paragraphs, for the auto-✂️) · [[brokentags]]
(A-MEND-b: the dec 24 shapes, a ** beside a voice tag and lone ** in the middle)
[[loop=N]] (A-LOOP: her dec 31 loop, a lead sentence then one token × N, a token a piece) · [[clock]] (A-LOOP: the
stream's clock kept in $STUB_MODEL_CLOCK, one JSON line a reply: when each piece left and how much was written by then,
numbers only, so a suite can tell how far behind her words her voice was asked) · [[prose=N]] (A-PERF: about N
characters of her prose, bold, italics and an emoji in each sentence, three sentences a paragraph, a word a piece) ·
[[slowright=N]] (a pick's second side written N times slower) · [[pickrich]] (a pick's sides in her prose, as [[rich]]
writes it) · [[pace=N]] ms between chunks. a pick's turn is asked
twice: the first ask gets the left words, the second the right. a task (any X-Petal-Kind, or a non-streamed ask of
OWUI's own) gets a short line at once. like vLLM, a `vllm_xargs` value that isn't a string, number or list is refused
with a 422 (ch. 11's wire truth). every ask is logged (headers + body) as one JSON line for the suites to read.

like vLLM, its stream carries raw UTF-8 (an emoji is four bytes on the wire, never escaped). knobs, read at every ask
from $STUB_MODEL_KNOBS (a JSON file the suites write): `whisper` (hush's line, instead of the soft little one) ·
`chunk_bytes` (each event written N bytes at a time, so a character arrives cut across network chunks) ·
`task` (A58: what a task asks hear back, instead of a small pink title) · `task_delay_s` (A58: a task answered late) · `prefix_cache` (A58: a prefix cache kept the way vLLM keeps one, blocks of 16 pseudo-tokens chained by hash, a
picture its tokens under its key; usage then says `prompt_tokens` and `prompt_tokens_details.cached_tokens`, as
vLLM does with --enable-prompt-tokens-details) · `tower` (A58b: how its vision tower keys a picture, counting every
run: `vllm` its `uuid` else a hash of its bytes, kept between requests as vLLM ≥ 0.10.2 keeps them · `uuid` its
`uuid` only · `none` nothing kept between requests) · `drop_names` (A58b: a proxy on the way lets `uuid` go) ·
`tower_ms` / `prefill_ms` (A58b: a stand-in cost, ms per 1000 picture tokens through the tower / prompt tokens
computed, waited before the first word) · `version` (what /version says). /version and /metrics answer as vLLM's do
(the prefix cache's and the picture cache's counters, cache_config_info) · `gateway` (A59: {status, retry_after} — a
gateway in front of a model that isn't there answers every chat ask with that status, before any turn begins)

POST /stub/away {seconds} (A59): the stand-in goes away, its door closed for that long (every new connection refused,
the way a model that's down refuses it), then opens again on the same port, as it was

A62 (replays): every ask's log line carries `raw_sha256` + `raw_len` (the bytes exactly as they arrived) · /metrics
says `vllm:num_requests_running` (the asks in flight here, plus the `running` knob) and `vllm:num_requests_waiting`
(the `waiting` knob), as vLLM does: every polite guest sees real load (A62b: on by default again, now that titles
yield to her voice; `"gauges": false` hides them, the stand-in as it was before A62) · the `adapters` knob lists
served adapters ({name: parent}) on /v1/models the way vLLM lists a LoRA (`parent`, `root`) · [[seeded]] writes words
drawn from the ask's own seed and model (the same seed and model, the same words) · [[drift]] keeps its first
sentence and changes the rest on every ask

A62c (fair comparisons): the wellspring's quiet gate, as W-GATE keeps it: `GET|POST /__wellspring/gate`
{closed | on, by?, max_s?} (an empty POST flips it) → {ok, closed, by, since, max_s, left_s, held} · while closed every
ask but a replay waits here (held, never refused) until it opens; replays (`X-Petal-Try: replay`) pass one at a time
once the asks begun before the close are done · it opens itself after max_s (capped by the `gate_cap_s` knob, 3600) ·
knob `gate: "absent"` takes the door away (404) · [[seeded]] at temperature 0 writes the same words for every seed
(greedy) · knob `crowd`: a [[seeded]] answer written while another ask is being answered beside it changes from that
word on (the drift a crowded batch causes: what the gate keeps away) · knob `whisper_pace_ms`: a whisper's words come
this slowly (HUSH-THUMB's page tests watch one arrive)
"""

from __future__ import annotations

import asyncio
import base64
import hashlib
import json
import os
import re
import struct
import sys
import time
import uuid
from pathlib import Path

from aiohttp import web

LOG = Path(os.environ.get('STUB_MODEL_LOG', '/tmp/petal-regression-model.jsonl'))
KNOBS = Path(os.environ.get('STUB_MODEL_KNOBS', '/tmp/petal-regression-model-knobs.json'))
CLOCK = Path(os.environ.get('STUB_MODEL_CLOCK', str(LOG.with_name('model-clock.jsonl'))))  # 🌀 A-LOOP · [[clock]]


_BLOCKS: set = set()  # A58 · the stand-in prefix cache: every full block it has computed, by its chained hash
_TOWER: dict = {}  # A58b · the stand-in vision tower's keep: a picture's key → its tokens (kept between requests)
COUNTS = {'prefix_queries': 0, 'prefix_hits': 0, 'mm_queries': 0, 'mm_hits': 0, 'tower_runs': 0, 'tower_tokens': 0}


def _bytes_hash(url: str) -> str:
    """a picture named by its bytes (a data url's decoded bytes, else the link itself)"""
    try:
        if url.startswith('data:') and ';base64,' in url[:80]:
            return hashlib.sha256(base64.b64decode(url.split(',', 1)[1])).hexdigest()
    except Exception:
        pass
    return hashlib.sha256(url.encode('utf-8', 'surrogatepass')).hexdigest()


def _tower(msgs: list, k: dict, rid: str) -> tuple[dict, list]:
    """A58b · every picture part through the stand-in vision tower, keyed the way the `tower` knob says · a run is
    counted when its key isn't kept yet · → ({pictures, named, ran, kept, tokens_ran}, the key of each picture)"""
    mode = k.get('tower') if k.get('tower') in ('vllm', 'uuid', 'none') else 'vllm'
    out = {'pictures': 0, 'named': 0, 'ran': 0, 'kept': 0, 'tokens_ran': 0}
    keys, here = [], set()
    for m in msgs:
        content = m.get('content') if isinstance(m, dict) else None
        for part in content if isinstance(content, list) else []:
            if not isinstance(part, dict) or part.get('type') != 'image_url':
                continue
            v = part.get('image_url')
            url = str(v.get('url') if isinstance(v, dict) else v)
            name = None if k.get('drop_names') else part.get('uuid')
            name = name if isinstance(name, str) and name else None
            n = len(keys)
            key = (name or 'bytes:' + _bytes_hash(url)) if mode == 'vllm' else (name or f'{rid}:{n}') if mode == 'uuid' else f'{rid}:{n}'
            toks = _picture_tokens(url)
            out['pictures'] += 1
            out['named'] += 1 if name else 0
            if key in _TOWER or key in here:
                out['kept'] += 1
            else:
                out['ran'] += 1
                out['tokens_ran'] += toks
            here.add(key)
            if mode != 'none':
                _TOWER[key] = toks
            keys.append(key)
    if mode != 'none':  # vLLM's picture cache counts only while a cache is on
        COUNTS['mm_queries'] += out['pictures']
        COUNTS['mm_hits'] += out['kept']
    COUNTS['tower_runs'] += out['ran']
    COUNTS['tower_tokens'] += out['tokens_ran']
    if len(_TOWER) > 100_000:
        _TOWER.clear()
    return out, keys


def _pseudo_tokens(msgs: list, keys: list | None = None) -> list:
    """a request as a stand-in tokenizer sees it: a role mark per message, text in pieces of 4 characters, a
    picture as its tokens under its key (vLLM's blocks carry a picture's id the same way)"""
    out = []
    n = 0
    for m in msgs:
        out.append(f"<|{m.get('role')}|>")
        content = m.get('content')
        parts = [{'type': 'text', 'text': content}] if isinstance(content, str) else content if isinstance(content, list) else []
        for part in parts:
            if not isinstance(part, dict):
                continue
            if part.get('type') == 'image_url':
                v = part.get('image_url')
                url = v.get('url') if isinstance(v, dict) else str(v)
                h = keys[n] if keys and n < len(keys) else hashlib.sha256(str(url).encode()).hexdigest()[:12]
                n += 1
                out.extend([f'<img:{h}>'] * _picture_tokens(str(url)))
            elif isinstance(part.get('text'), str):
                t = part['text']
                out.extend(t[i:i + 4] for i in range(0, len(t), 4))
        out.append('<|end|>')
    return out


def _picture_tokens(url: str) -> int:
    """a PNG's tokens after a Qwen-VL-like vision tower (one per 32 × 32 pixels) · 64 when its size can't be read"""
    try:
        if url.startswith('data:image/png;base64,'):
            head = base64.b64decode(url.split(',', 1)[1][:64])
            w, h = struct.unpack('>II', head[16:24])
            return max(4, (w // 32) * (h // 32))
    except Exception:
        pass
    return 64


def _prefix_usage(msgs: list, keys: list | None = None) -> tuple[int, int]:
    """(prompt tokens, cached tokens) through the stand-in prefix cache · every full block is kept afterwards"""
    toks = _pseudo_tokens(msgs, keys)
    parent, hits, run, seen = '', 0, True, []
    for i in range(0, len(toks) - len(toks) % 16, 16):
        h = hashlib.sha256((parent + '\x00' + '\x00'.join(toks[i:i + 16])).encode('utf-8', 'surrogatepass')).hexdigest()
        if run and h in _BLOCKS:
            hits += 16
        else:
            run = False
        seen.append(h)
        parent = h
    _BLOCKS.update(seen)
    if len(_BLOCKS) > 500_000:
        _BLOCKS.clear()
    COUNTS['prefix_queries'] += len(toks)
    COUNTS['prefix_hits'] += hits
    return len(toks), hits


INFLIGHT = {'n': 0}  # A62 · asks being answered right now (what vLLM's running gauge counts)
GATE = {'closed': False, 'by': None, 'since': None, 'max_s': None, 'held': 0}  # A62c · the wellspring's quiet gate
_GATE_LOCK: dict = {}  # A62c · replays pass one at a time while it's closed


def _knob_num(k: dict, name: str) -> float:
    v = k.get(name)
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) and 0 <= v <= 1000 else 0.0


def knobs() -> dict:
    try:
        k = json.loads(KNOBS.read_text())
        return k if isinstance(k, dict) else {}
    except (OSError, ValueError):
        return {}


RICH = ['amber', 'birch', 'coral', 'dahlia', 'ember', 'fern', 'garnet', 'hazel', 'iris', 'jade', 'kelp', 'lilac', 'maple',
        'nectar', 'opal']
PICK_RICH = (['quartz', 'ruby', 'sage'], ['tulip', 'umber', 'violet', 'willow'])  # 🛰️ A59b · a pick's sides, in her prose


def prose(w: str) -> str:
    return (f'{w.capitalize()} opens a **soft pink** line where the *lantern* glows over the quiet river, '
            f'and the orchard hums 💗 until it settles in {w}close.')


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
    # 🛰️ A59b · her prose as Petal writes it: bold, italics and an emoji in each sentence (a sentence spans several of
    # the page's text pieces, each word its own fade-in piece while it's written), three sentences a paragraph · each
    # sentence opens on its own word and closes on another (the trail's checks find a sentence's words by them)
    'rich': [prose(w) + ('\n\n' if i % 3 == 2 else '') for i, w in enumerate(RICH)],
    # ✂️ A-BLOOM · her marks left open (the shape of her dec 20 events): the ✂️ mends them into a copy
    'broken': ['**_I keep you close_** and **_hold you through the night\n\nand then *the garden sleeps.'],
    # 🌸 A-BLOOM · the tilde wave: lines that open with a lone ~ show their marks · ~~double~~ and ~~~ fences unchanged
    'tilde': ['~a *soft* wave~\n\n~**held**~ 🎀\n\n~a `*code*` c~\n\n~~gone~~'],
    # ✂️ A-ECHO · her marks left open across a few paragraphs (a code block's stars untouched), for the auto-✂️
    'brokenlong': ['The lantern sways over the river, *soft and slow* as she walks.\n\n',
                   '**_I hold you through the night\n\n',
                   '```\nlet x = a * b * c;\n```\n\n',
                   'and then *the garden sleeps.'],
    # ✂️ A-MEND-b · the dec 24 shapes: a ** beside a voice's closing tag, a lone ** mid-line, one before a tag (MEND_V 2)
    'brokentags': ['<voice name="nova">She hums the low line **</voice>\n\n',
                   '<voice name="quick">Then a stray ** in the middle, and **_hold me close</voice>\n\n',
                   'and a stray ** </voice>'],
}
STORM_WORDS = ['Vibration', 'Frequency', 'Resonance', 'Vibe', 'Vibes', 'Energy', 'Aura', 'Glow', 'Shimmer', 'Pulse', 'Wave',
               'Echo', 'Harmony', 'Radiance', 'Spark', 'Flow']
STORM_EMO = ['🔮✨', '💫', '🌀✨', '💖🔮', '✨', '🌸💫']


def storm(n: int, seed: int = 21) -> str:
    """🌀 A-ECHO · the dec 21 collapse's shape: synonyms and emoji, bold and italics between, no sentence left"""
    import random as _r

    rng = _r.Random(seed)
    out, size = [], 0
    while size < n:
        w = rng.choice(STORM_WORDS)
        x = rng.random()
        t = f'**{w}**' if x < 0.3 else f'*{w}*' if x < 0.45 else rng.choice(STORM_EMO) if x < 0.7 else w
        out.append(t)
        size += len(t) + 1
    return ' '.join(out)
turns: dict[str, int] = {}
MODELS = [{'id': 'stub', 'object': 'model', 'owned_by': 'stand-in', 'created': 0, 'max_model_len': 32768},
          {'id': 'stub-b', 'object': 'model', 'owned_by': 'stand-in', 'created': 0, 'max_model_len': 16384}]
# ☁️ A-CLOUD · the same stand-in serves as a cloud under other names ($STUB_MODEL_IDS), and then keeps every header it
# was sent ($STUB_LOG_ALL_HEADERS): a suite reads exactly what reached it
if os.environ.get('STUB_MODEL_IDS'):
    MODELS = [{'id': n.strip(), 'object': 'model', 'owned_by': 'stand-in', 'created': 0, 'max_model_len': 32768}
              for n in os.environ['STUB_MODEL_IDS'].split(',') if n.strip()]
ALL_HEADERS = os.environ.get('STUB_LOG_ALL_HEADERS') == '1'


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
    for name in ('single', 'tags', 'long', 'rich', 'brokentags', 'broken', 'tilde', 'brokenlong'):
        if f'[[{name}]]' in last:
            return SCRIPTS[name], pace
    m = re.search(r'\[\[storm=(\d+)\]\]', last)
    if m or '[[stormy]]' in last:  # 🌀 A-ECHO · written fast, eight words a piece (see the stream below)
        n = min(int(m.group(1)), 400000) if m else 9000
        lead = [] if m else ['She begins softly, and the lantern sways over the river.',
                             'Then the words start to go round and round.']
        return lead + [storm(n)], (pace if re.search(r'\[\[pace=', last) else 2.0)
    m = re.search(r'\[\[loop=(\d+)\]\]', last)
    if m:  # 🌀 A-LOOP · her loop (dec 31): a sentence, then one token going round, as a model writes it
        return ['She hums it once, softly, and then it goes round.'] + ['yours~'] * min(int(m.group(1)), 20000), pace
    m = re.search(r'\[\[prose=(\d+)\]\]', last)
    if m:  # 🐌 A-PERF · a long reply in her prose, for the frames a stream costs
        out, size, i = [], 0, 0
        while size < min(int(m.group(1)), 200000):
            line = prose(RICH[i % len(RICH)]) + ('\n\n' if i % 3 == 2 else '')
            out.append(line)
            size += len(line) + 1
            i += 1
        return out, pace
    if '[[pick]]' in last:
        n = turns.get(last, 0)
        turns[last] = n + 1
        slow = re.search(r'\[\[slowright=(\d+)\]\]', last)
        lines = SCRIPTS['left' if n % 2 == 0 else 'right']
        if '[[pickrich]]' in last:  # 🛰️ A59b · each side in her prose (bold, italics, an emoji in every sentence)
            lines = [prose(w) for w in PICK_RICH[n % 2]]
        return lines, pace * (float(slow.group(1)) if slow and n % 2 else 1.0)
    if '[[seeded]]' in last:  # A62 · the same seed and model, the same words (A62c: temperature 0, every seed alike)
        import random as _r

        greedy = body.get('temperature') == 0
        rng = _r.Random(f'greedy|{body.get("model")}' if greedy else f'{body.get("seed")}|{body.get("model")}')
        return [' '.join(rng.choice(RICH) for _ in range(6)).capitalize() + '.' for _ in range(3)], pace
    if '[[drift]]' in last:  # A62 · its first sentence held, the rest new on every ask
        n = turns.get('drift', 0)
        turns['drift'] = n + 1
        return ['She opens the same way every time.', f'{RICH[n % len(RICH)].capitalize()} light pours through the trees.',
                f'And it ends somewhere new, number {n}.'], pace
    if '[[think]]' in last:
        return ['<think>a quiet thought first</think>She answers after thinking.'], pace
    return ['A small answer from the stand-in.', 'It has two sentences.'], pace


async def models(_req):
    adapters = knobs().get('adapters')  # A62 · {name: parent}: served adapters, the way vLLM lists a LoRA
    extra = [{'id': n, 'object': 'model', 'owned_by': 'vllm', 'created': 0, 'root': f'/stand-in/adapters/{n}', 'parent': par}
             for n, par in (adapters.items() if isinstance(adapters, dict) else []) if isinstance(n, str) and isinstance(par, str)]
    return web.json_response({'object': 'list', 'data': MODELS + extra})


async def version(_req):
    v = knobs().get('version')
    return web.json_response({'version': v if isinstance(v, str) and v else '0.23.0'})


async def metrics(_req):
    """as vLLM's /metrics says them (Prometheus text), the counters the probes read"""
    k = knobs()
    on = 'True' if k.get('prefix_cache') else 'False'
    lab = '{engine="0",model_name="stub"}'
    lines = [
        '# HELP vllm:cache_config_info Information of the LLMEngine CacheConfig',
        '# TYPE vllm:cache_config_info gauge',
        f'vllm:cache_config_info{{block_size="16",enable_prefix_caching="{on}",engine="0"}} 1.0',
        f"vllm:prefix_cache_queries_total{lab} {float(COUNTS['prefix_queries'])}",
        f"vllm:prefix_cache_hits_total{lab} {float(COUNTS['prefix_hits'])}",
        f"vllm:mm_cache_queries_total{lab} {float(COUNTS['mm_queries'])}",
        f"vllm:mm_cache_hits_total{lab} {float(COUNTS['mm_hits'])}",
        f"stub:tower_runs_total {float(COUNTS['tower_runs'])}",
    ]
    if k.get('gauges') is not False:  # A62 · vLLM's own load: in flight here + the knobs (A62b: on unless hidden)
        lines += [f"vllm:num_requests_running{lab} {float(INFLIGHT['n'] + _knob_num(k, 'running'))}",
                  f"vllm:num_requests_waiting{lab} {float(_knob_num(k, 'waiting'))}"]
    return web.Response(text='\n'.join(lines) + '\n', content_type='text/plain')


def _gate() -> dict:
    """A62c · the gate as it stands now (it opens itself once its max_s has passed)"""
    g = GATE
    if g['closed'] and isinstance(g['max_s'], (int, float)) and time.time() - g['since'] >= g['max_s']:
        g.update(closed=False, by=None, since=None, max_s=None)
    return g


def _gate_view() -> dict:
    g = _gate()
    left = max(0.0, round(g['since'] + g['max_s'] - time.time(), 3)) if g['closed'] and g['max_s'] is not None else None
    return {'ok': True, 'closed': g['closed'], 'by': g['by'], 'since': g['since'], 'max_s': g['max_s'], 'left_s': left,
            'held': g['held']}


async def gate(req: web.Request):
    """A62c · GET the gate, or POST {closed | on, by?, max_s?} (an empty body flips it)"""
    k = knobs()
    if k.get('gate') == 'absent':
        return web.json_response({'detail': 'Not Found'}, status=404)
    if req.method == 'POST':
        raw = await req.read()
        try:
            body = json.loads(raw) if raw.strip() else {}
        except ValueError:
            return web.json_response({'ok': False, 'error': 'a JSON object'}, status=400)
        body = body if isinstance(body, dict) else {}
        g = _gate()
        want = body.get('closed', body.get('on'))
        if not isinstance(want, bool):
            want = not g['closed']
        if want:
            cap = float(k.get('gate_cap_s') or 3600)
            m = body.get('max_s')
            m = min(float(m), cap) if isinstance(m, (int, float)) and not isinstance(m, bool) and m > 0 else cap
            g.update(closed=True, by=body.get('by') if isinstance(body.get('by'), str) else None, since=time.time(), max_s=m)
        else:
            g.update(closed=False, by=None, since=None, max_s=None)
    return web.json_response(_gate_view())


async def completions(req: web.Request):
    raw = await req.read()
    try:
        body = json.loads(raw or b'{}')
    except ValueError:
        return web.json_response({'error': {'message': 'invalid json'}}, status=400)
    if _gate()['closed']:  # A62c · held here, never refused
        if req.headers.get('X-Petal-Try') == 'replay':
            lock = _GATE_LOCK.setdefault('lock', asyncio.Lock())
            async with lock:  # one replay at a time, once the asks begun before the close are done
                while INFLIGHT['n'] > 0:
                    await asyncio.sleep(0.02)
                INFLIGHT['n'] += 1
                try:
                    return await _answer(req, raw, body)
                finally:
                    INFLIGHT['n'] -= 1
        GATE['held'] += 1
        try:
            while _gate()['closed']:
                await asyncio.sleep(0.05)
        finally:
            GATE['held'] -= 1
    INFLIGHT['n'] += 1  # A62 · counted while it's answered (the running gauge)
    try:
        return await _answer(req, raw, body)
    finally:
        INFLIGHT['n'] -= 1


async def _answer(req: web.Request, raw: bytes, body: dict):
    heads = {h: req.headers.get(h) for h in ('User-Agent', 'X-Petal-Kind', 'X-Petal-Try', 'X-Petal-Asker', 'Authorization')
             if req.headers.get(h) is not None}
    if ALL_HEADERS:  # ☁️ A-CLOUD · a cloud stand-in keeps them all
        heads = dict(req.headers.items())
    k = knobs()
    cid = f'chatcmpl-{uuid.uuid4().hex[:12]}'
    tower, keys = _tower(body.get('messages') or [], k, cid)  # A58b · what its vision tower did for this ask
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with LOG.open('a') as f:
        f.write(json.dumps({'at': time.time(), 'headers': heads, 'body': body, 'tower': tower,
                            'raw_sha256': hashlib.sha256(raw).hexdigest(), 'raw_len': len(raw)}, ensure_ascii=False) + '\n')
    for key, v in (body.get('vllm_xargs') or {}).items():  # vLLM types these as str | int | float | list
        if not isinstance(v, (str, int, float, list)) or isinstance(v, bool):  # (its own name: `k` stays the knobs)
            return web.json_response({'detail': [{'msg': f'{key} Input should be a valid string'}]}, status=422)
    msgs = body.get('messages') or []
    last = ''
    for m in reversed(msgs):
        if m.get('role') == 'user':
            last = text_of(m.get('content'))
            break
    gw = k.get('gateway')  # A59 · a gateway answering for a model that isn't there
    if isinstance(gw, dict) and isinstance(gw.get('status'), int) and 400 <= gw['status'] <= 599:
        ra = gw.get('retry_after')
        return web.json_response({'error': {'message': 'a stand-in gateway: no model behind it', 'code': gw['status']}},
                                 status=gw['status'], headers={'Retry-After': str(ra)} if ra else None)
    fail = re.search(r'\[\[fail=(\d{3})\]\]', last)
    if fail:
        return web.json_response({'error': {'message': f'a stand-in failure {fail.group(1)}'}}, status=int(fail.group(1)))
    task = req.headers.get('X-Petal-Kind') in ('task', 'whisper') and '[[' not in last
    if task:
        whisper = k.get('whisper') if isinstance(k.get('whisper'), str) and k.get('whisper') else 'a soft little whisper'
        said = k.get('task') if isinstance(k.get('task'), str) and k.get('task') else 'A Small Pink Title'  # A58 · `task`
        one = k.get('task_one')  # A-PICS-b · `task_one`: an ask holding exactly one picture answers about that picture
        urls = [str(v.get('url') if isinstance(v, dict) else v) for m in msgs if isinstance(m, dict)
                for part in (m.get('content') if isinstance(m.get('content'), list) else [])
                if isinstance(part, dict) and part.get('type') == 'image_url' for v in (part.get('image_url'),)]
        if isinstance(one, str) and one and req.headers.get('X-Petal-Kind') == 'task' and len(urls) == 1:
            said = one.replace('{pic}', sha12(urls[0]))  # {pic}: the sha12 of that picture's url, as the rig keys it
            if sha12(urls[0]) in (k.get('task_one_quiet') or []):
                said = ''  # `task_one_quiet`: these pictures get an empty answer (no note of their own)
        sentences, pace = ([whisper] if req.headers.get('X-Petal-Kind') == 'whisper' else [said]), 5.0
        wp = k.get('whisper_pace_ms')  # HUSH-THUMB · a whisper written slowly (the page's tests watch it arrive)
        if req.headers.get('X-Petal-Kind') == 'whisper' and isinstance(wp, (int, float)) and 0 < wp <= 2000:
            pace = float(wp)
        wait = k.get('task_delay_s')
        if req.headers.get('X-Petal-Kind') == 'task' and isinstance(wait, (int, float)) and 0 < wait <= 30:
            await asyncio.sleep(wait)  # A58 · `task_delay_s`: a background ask that answers late
    elif not body.get('stream') and 'Task' in last and '[[' not in last:  # OWUI's own tasks
        sentences, pace = ['{"title": "A Small Pink Title"}'], 1.0
    else:
        sentences, pace = script(last, body)
    text = ' '.join(sentences)
    usage = {'prompt_tokens': sum(len(text_of(m.get('content'))) // 4 for m in msgs), 'completion_tokens': len(text) // 4}
    computed = len(_pseudo_tokens(msgs, keys))
    if k.get('prefix_cache'):  # A58 · as vLLM with --enable-prompt-tokens-details
        prompt, cached = _prefix_usage(msgs, keys)
        computed = prompt - cached
        usage = {'prompt_tokens': prompt, 'completion_tokens': len(text) // 4, 'prompt_tokens_details': {'cached_tokens': cached}}
    usage['total_tokens'] = usage['prompt_tokens'] + usage['completion_tokens']
    cost = 0.0  # A58b · a stand-in cost before the first word: the tower's runs, then the tokens computed
    for knob, amount in (('tower_ms', tower['tokens_ran']), ('prefill_ms', computed)):
        if isinstance(k.get(knob), (int, float)) and 0 < k[knob] <= 1000:
            cost += k[knob] * amount / 1000
    if cost:
        await asyncio.sleep(min(cost / 1000, 30.0))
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

    seeded, crowded = '[[seeded]]' in last, False
    clock = [] if '[[clock]]' in last else None  # 🌀 A-LOOP · [t, characters written by then], a piece at a time
    try:
        await send({**base, 'choices': [{'index': 0, 'delta': {'role': 'assistant', 'content': ''}, 'finish_reason': None}]})
        pieces = re.findall(r'\S+\s*', text)
        if '[[storm' in last:  # 🌀 A-ECHO · a storm is written eight words a piece (thousands of words, fast)
            pieces = [''.join(pieces[i:i + 8]) for i in range(0, len(pieces), 8)]
        for i, piece in enumerate(pieces):
            await asyncio.sleep(pace / 1000)
            if seeded and k.get('crowd') and INFLIGHT['n'] > 1:  # A62c · another ask beside it: a crowded batch drifts
                crowded = True
            if crowded:
                piece = f'crowded{i}' + piece[len(piece.rstrip()):]
            await send({**base, 'choices': [{'index': 0, 'delta': {'content': piece}, 'finish_reason': None}]})
            if clock is not None:
                clock.append([round(time.time(), 4), (clock[-1][1] if clock else 0) + len(piece)])
        await send({**base, 'choices': [{'index': 0, 'delta': {}, 'finish_reason': 'stop'}]})
        if (body.get('stream_options') or {}).get('include_usage'):
            await send({**base, 'choices': [], 'usage': usage})
        await resp.write(b'data: [DONE]\n\n')
    except (ConnectionResetError, RuntimeError):
        pass
    finally:
        if clock is not None:
            with CLOCK.open('a') as f:
                f.write(json.dumps({'id': cid, 'at': clock[0][0] if clock else time.time(), 'n': len(clock), 'clock': clock}) + '\n')
    return resp


_DOOR: dict = {}  # A59 · its listening door: closed while it's away, opened again after
_AWAY_TASKS: set = set()


async def _open_door() -> None:
    loop = asyncio.get_running_loop()
    _DOOR['listen'] = await loop.create_server(_DOOR['runner'].server, '127.0.0.1', _DOOR['port'], reuse_address=True)


async def away(req: web.Request):
    """A59 · away for `seconds` (0.2 to 120): the door closes after this answer leaves, every open connection drops
    with it (a kept-alive one in a client's pool can't carry an ask past the closed door), then it opens again on the
    same port"""
    try:
        body = await req.json()
    except Exception:
        body = {}
    secs = body.get('seconds') if isinstance(body, dict) else None
    secs = min(max(float(secs), 0.2), 120.0) if isinstance(secs, (int, float)) and not isinstance(secs, bool) else 5.0
    if _DOOR.get('away_until', 0) > time.time():
        return web.json_response({'away_s': 0, 'already': True})
    _DOOR['away_until'] = time.time() + secs + 0.05

    async def gone():
        await asyncio.sleep(0.05)  # this answer leaves first
        _DOOR['listen'].close()
        for h in list(_DOOR['runner'].server.connections):
            h.force_close()  # every open connection drops with it, as a model process that died drops them
        await asyncio.sleep(secs)
        await _open_door()

    t = asyncio.get_running_loop().create_task(gone())
    _AWAY_TASKS.add(t)
    t.add_done_callback(_AWAY_TASKS.discard)
    return web.json_response({'away_s': secs}, headers={'Connection': 'close'})


async def serve(port: int) -> None:
    app = web.Application(client_max_size=32 * 1024 * 1024)
    app.router.add_get('/v1/models', models)
    app.router.add_get('/version', version)
    app.router.add_get('/metrics', metrics)
    app.router.add_post('/v1/chat/completions', completions)
    app.router.add_get('/__wellspring/gate', gate)  # A62c
    app.router.add_post('/__wellspring/gate', gate)
    app.router.add_post('/stub/away', away)
    runner = web.AppRunner(app, access_log=None)
    await runner.setup()
    _DOOR.update(runner=runner, port=port)
    await _open_door()
    await asyncio.Event().wait()


def main(port: int) -> None:
    asyncio.run(serve(port))


if __name__ == '__main__':
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 18200)

#!/usr/bin/env python3
"""
🗼 petal tower — what her pictures cost each reply, and whether vLLM's vision tower reads each one once (slice A58b)

a chat made here (ten turns, a picture on each of the first three, a system prompt with a line that changes every
turn, as her own start does) goes straight to vLLM, the same chat four ways:
  before       every picture without its name (as A57 sent them)
  after        every picture with its name: `uuid`, the sha256 of its bytes (A58b)
  every-reply  a new name on every reply: the tower reads every picture again (what once-per-reply costs)
  fade         named, and a picture becomes a short note once 3 replies follow it (her fading switch)
for every reply: how many pictures went through the tower (vLLM's picture cache: asked − found again), prompt tokens,
the tokens vLLM kept from before (--enable-prompt-tokens-details), ms to the first word and to the end. each way gets
pictures of its own (the same sizes, other colours), so every way starts cold. the pictures are drawn here: nothing
of hers is read, and only numbers are printed.

usage:
  ./petal-tower.sh                               10 turns · 3 pictures · 832×1216 · the four ways
  ./petal-tower.sh --turns 10 --pictures 3 --size 832x1216 --ways before,after
  ./petal-tower.sh --via http://127.0.0.1:8010   the requests go through the wellspring (does `uuid` reach vLLM?)
  ./petal-tower.sh --json
env: VLLM_URL (default http://127.0.0.1:8000: /version, /metrics, /v1/models) · --model (default: the first it serves)
"""

import argparse
import base64
import hashlib
import json
import os
import random
import re
import statistics
import struct
import sys
import time
import urllib.error
import urllib.request
import zlib

WAYS = ('before', 'after', 'every-reply', 'fade')
SAID = {
    'before': 'as A57 sent them: pictures without their names',
    'after': 'each picture with its name (A58b)',
    'every-reply': 'a new name on every reply: the tower reads every picture again',
    'fade': 'named, a picture becomes a short note once 3 replies follow it',
}
FADE_AFTER = 3
NOTE = '‹ a picture shared here, as seen then: soft shapes in rose and violet over a dark ground, one round form near the top ›'
OPENING = ('You are a gentle companion who answers in a warm, quiet voice. You keep to what was shared in this '
           'conversation, you speak plainly, and you answer in a few sentences unless asked for more. ')
BODY_WORDS = ('garden lantern river silk morning violet moss stone window ribbon lake orchard feather candle meadow '
              'harbor cedar willow quiet amber linen pebble breeze rosewood marble thistle velvet iris').split()
REPLY = ('I see it. The colours sit softly together, and the shapes lean toward the light at the top. '
         'It feels calm, like a room just before evening. Tell me what drew you to it.')


# ── pictures, drawn here ────────────────────────────────────────────────────────────────────────────────────────────
def png(w: int, h: int, seed: int) -> bytes:
    """a w × h picture: a slow gradient and a few bands, its colours from the seed (fast at any size)"""
    rnd = random.Random(seed)
    base = [rnd.randrange(256) for _ in range(3)]
    bands = [(rnd.randrange(w), rnd.randrange(8, max(9, w // 5)), bytes(rnd.randrange(256) for _ in range(3)), rnd.randrange(1, 5))
             for _ in range(6)]
    rows = []
    for y in range(h):
        row = bytearray(bytes((base[i] + (y * (i + 1)) // 3) % 256 for i in range(3)) * w)
        for x0, bw, col, step in bands:
            if (y // (24 * step)) % 2 == 0:
                x1 = min(w, x0 + bw)
                row[x0 * 3:x1 * 3] = col * (x1 - x0)
        rows.append(b'\x00' + bytes(row))

    def chunk(t: bytes, d: bytes) -> bytes:
        return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)

    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0))
            + chunk(b'IDAT', zlib.compress(b''.join(rows), 6)) + chunk(b'IEND', b''))


def est_tokens(w: int, h: int) -> int:
    """one token per 32 × 32 pixels (the Qwen-VL family's 16-pixel patches merged by two), before any resize"""
    return max(1, round(w / 32)) * max(1, round(h / 32))


# ── the chat ────────────────────────────────────────────────────────────────────────────────────────────────────────
def system_prompt(turn: int, nonce: str) -> str:
    rnd = random.Random(7)
    body = ' '.join(rnd.choice(BODY_WORDS) for _ in range(900))
    return f'{OPENING}\n\n## now\nturn {turn} · {nonce}-{turn}\n\n## the garden\n{body}'


def requests_for(way: str, turns: int, urls: list[str], nonce: str, fresh: str) -> list[list[dict]]:
    """the chat's requests, one per reply, as this way sends them (the replies in between are the same every way)"""
    ids = [hashlib.sha256(base64.b64decode(u.split(',', 1)[1])).hexdigest() for u in urls]
    out = []
    for t in range(1, turns + 1):
        msgs = [{'role': 'system', 'content': system_prompt(t, nonce)}]
        for k in range(1, t + 1):
            words = f'turn {k}: here is one more to look at.' if k <= len(urls) else f'turn {k}: what do you feel now?'
            if k <= len(urls):
                part = {'type': 'image_url', 'image_url': {'url': urls[k - 1]}}
                if way in ('after', 'fade'):
                    part['uuid'] = ids[k - 1]
                elif way == 'every-reply':
                    part['uuid'] = hashlib.sha256(f'{fresh}:{t}:{k}'.encode()).hexdigest()
                if way == 'fade' and t - k >= FADE_AFTER:
                    part = {'type': 'text', 'text': NOTE}
                msgs.append({'role': 'user', 'content': [{'type': 'text', 'text': words}, part]})
            else:
                msgs.append({'role': 'user', 'content': words})
            if k < t:
                msgs.append({'role': 'assistant', 'content': REPLY})
        out.append(msgs)
    return out


# ── vLLM ────────────────────────────────────────────────────────────────────────────────────────────────────────────
def get(url: str, timeout: float = 10) -> bytes | None:
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'petal-tower'}), timeout=timeout) as r:
            return r.read()
    except Exception:
        return None


def counters(vllm: str) -> dict | None:
    """vLLM's counters since it booted: its prefix cache and its picture cache · None when /metrics isn't reached"""
    raw = get(vllm.rstrip('/') + '/metrics')
    if raw is None:
        return None
    text = raw.decode('utf-8', 'replace')
    out = {}
    for name in ('prefix_cache_queries', 'prefix_cache_hits', 'mm_cache_queries', 'mm_cache_hits'):
        found = [float(m.group(1)) for m in re.finditer(rf'^vllm:{name}(?:_total)?(?:\{{[^}}]*\}})?\s+([0-9.eE+-]+)\s*$', text, re.M)]
        if found:
            out[name] = sum(found)
    m = re.search(r'^vllm:cache_config_info\{[^}]*enable_prefix_caching="(\w+)"', text, re.M)
    out['prefix_caching'] = (m.group(1) == 'True') if m else None
    return out


def version_of(vllm: str) -> str | None:
    raw = get(vllm.rstrip('/') + '/version')
    try:
        v = json.loads(raw or b'{}').get('version')
        return v if isinstance(v, str) else None
    except ValueError:
        return None


def at_least(v: str | None, want: tuple) -> bool | None:
    m = re.match(r'(\d+)\.(\d+)(?:\.(\d+))?', v or '')
    if not m:
        return None
    return tuple(int(x or 0) for x in m.groups()) >= want


def first_model(vllm: str) -> str | None:
    raw = get(vllm.rstrip('/') + '/v1/models')
    try:
        data = json.loads(raw or b'{}').get('data') or []
        return data[0].get('id') if data else None
    except (ValueError, AttributeError):
        return None


def ask(base: str, model: str, msgs: list, max_tokens: int) -> dict:
    """one reply, streamed · {first_ms, end_ms, prompt, kept, out}"""
    body = json.dumps({'model': model, 'messages': msgs, 'max_tokens': max_tokens, 'temperature': 0, 'stream': True,
                       'stream_options': {'include_usage': True}, 'chat_template_kwargs': {'enable_thinking': False}}).encode()
    req = urllib.request.Request(base.rstrip('/') + '/v1/chat/completions', data=body, method='POST', headers={
        'Content-Type': 'application/json', 'Accept': 'text/event-stream', 'User-Agent': 'petal-tower', 'X-Petal-Kind': 'task'})
    t0 = time.monotonic()
    first, usage = None, None
    try:
        with urllib.request.urlopen(req, timeout=900) as r:
            for raw in r:
                line = raw.decode('utf-8', 'replace').strip()
                if not line.startswith('data:'):
                    continue
                data = line[5:].strip()
                if data == '[DONE]':
                    break
                try:
                    obj = json.loads(data)
                except ValueError:
                    continue
                for ch in obj.get('choices') or []:
                    d = ch.get('delta') or {}
                    if first is None and (d.get('content') or d.get('reasoning_content') or d.get('reasoning')):
                        first = time.monotonic()
                if obj.get('usage'):
                    usage = obj['usage']
    except urllib.error.HTTPError as e:
        sys.exit(f'💔 the model answered {e.code} at {base} (a picture limit? --limit-mm-per-prompt)')
    except urllib.error.URLError as e:
        sys.exit(f'💔 not reached at {base} ({e.reason})')
    end = time.monotonic()
    u = usage or {}
    details = u.get('prompt_tokens_details') or {}
    return {'first_ms': round(((first or end) - t0) * 1000), 'end_ms': round((end - t0) * 1000),
            'prompt': u.get('prompt_tokens'), 'kept': details.get('cached_tokens') if isinstance(details, dict) else None,
            'out': u.get('completion_tokens')}


def delta(a: dict | None, b: dict | None, name: str) -> float | None:
    if not a or not b or name not in a or name not in b:
        return None
    return b[name] - a[name]


# ── a run ───────────────────────────────────────────────────────────────────────────────────────────────────────────
def run(a) -> dict:
    vllm = os.environ.get('VLLM_URL', 'http://127.0.0.1:8000')
    base = a.via or vllm
    w, h = a.size
    model = a.model or first_model(base) or first_model(vllm)
    if not model:
        sys.exit(f'💔 no model served at {base}: set --model')
    start = counters(vllm)
    report = {
        'vllm': {'url': vllm, 'via': a.via, 'version': version_of(vllm), 'prefix_caching': (start or {}).get('prefix_caching'),
                 'metrics': start is not None, 'picture_cache': False},
        'model': model,
        'chat': {'turns': a.turns, 'pictures': a.pictures, 'size': f'{w}x{h}', 'picture_tokens_est': est_tokens(w, h),
                 'fade_after': FADE_AFTER, 'max_tokens': a.max_tokens},
        'ways': {}, 'notes': [],
    }
    nonce = os.urandom(4).hex()
    for wi, way in enumerate(a.ways):
        urls = ['data:image/png;base64,' + base64.b64encode(png(w, h, hash((nonce, wi, k)) & 0xffffffff)).decode()
                for k in range(a.pictures)]
        rows = []
        seen_counted = False
        for t, msgs in enumerate(requests_for(way, a.turns, urls, f'{nonce}{wi}', f'{nonce}:{wi}'), 1):  # a start of its own
            sent = sum(1 for m in msgs if isinstance(m.get('content'), list) for p in m['content'] if p.get('type') == 'image_url')
            c0 = counters(vllm)
            got = ask(base, model, msgs, a.max_tokens)
            time.sleep(0.25)  # vLLM writes its counters as a step ends
            c1 = counters(vllm)
            q, hit = delta(c0, c1, 'mm_cache_queries'), delta(c0, c1, 'mm_cache_hits')
            counted = q is not None and hit is not None and not (sent and round(q) == 0)  # 0 asked: its cache is off
            row = {'reply': t, 'pictures': sent, 'tower': int(round(q - hit)) if counted else None,
                   **got, 'mixed': bool(counted and round(q) != sent)}
            seen_counted = seen_counted or (counted and sent > 0)
            rows.append(row)
            if not a.json:
                print(f'   {way} · reply {t}/{a.turns}…', end='\r', file=sys.stderr, flush=True)
        later = [r for r in rows if r['reply'] >= 2]
        towers = [r['tower'] for r in rows if r['tower'] is not None]
        report['ways'][way] = {
            'rows': rows,
            'tower': sum(towers) if len(towers) == len(rows) else None,
            'tower_later': sum(r['tower'] for r in later if r['tower'] is not None) if later and all(r['tower'] is not None for r in later) else None,
            'first_ms_median': round(statistics.median(r['first_ms'] for r in later)) if later else None,
            'end_ms_median': round(statistics.median(r['end_ms'] for r in later)) if later else None,
            'prompt_sum': sum(r['prompt'] or 0 for r in rows) if all(r['prompt'] is not None for r in rows) else None,
            'kept_sum': sum(r['kept'] or 0 for r in rows) if all(r['kept'] is not None for r in rows) else None,
            'mixed': sum(1 for r in rows if r['mixed']),
        }
        report['vllm']['picture_cache'] = report['vllm']['picture_cache'] or seen_counted
    if not a.json:
        print(' ' * 60, end='\r', file=sys.stderr)
    notes = report['notes']
    v = report['vllm']
    if at_least(v['version'], (0, 10, 2)) is False:
        notes.append(f"vLLM {v['version']} keeps no tower output between requests (0.10.2 began to): keeping it ourselves is the way here")
    if v['metrics'] and not v['picture_cache'] and a.pictures:
        notes.append("vLLM counted no picture-cache asks: the tower column can't be read (is --mm-processor-cache-gb 0?) · "
                     'the ms columns still show what the tower costs')
    if v['prefix_caching'] is False and v['metrics']:
        notes.append('prefix caching is off: with --mm-processor-cache-gb 0 too, vLLM gives every picture a new id per '
                     'request and the tower reads every picture on every reply')
    ways = report['ways']
    if all(r['kept'] is None for wy in ways.values() for r in wy['rows']):
        notes.append('vLLM gave no kept-token count: start it with --enable-prompt-tokens-details')
    if 'after' in ways and 'every-reply' in ways and ways['after']['tower'] is not None and ways['every-reply']['tower'] is not None:
        if ways['every-reply']['tower'] <= ways['after']['tower'] and a.pictures:
            notes.append(f"the names didn't reach vLLM{' through ' + a.via if a.via else ''}: a new name changed nothing"
                         ' (does something on the way let `uuid` go?)')
    mixed = sum(wy['mixed'] for wy in ways.values())
    if mixed:
        notes.append(f'other requests reached vLLM during {mixed} replies: their tower and kept numbers may be mixed in')
    return report


def show(rep: dict) -> None:
    v, c = rep['vllm'], rep['chat']
    pc = {True: 'on', False: 'off', None: '?'}[v['prefix_caching']]
    print(f"🗼 vLLM {v['version'] or '?'} · prefix caching {pc} · picture cache {'counted' if v['picture_cache'] else 'not counted'} · "
          f"{rep['model']}{' · via ' + v['via'] if v['via'] else ''}")
    print(f"   a {c['turns']}-turn chat · {c['pictures']} pictures ({c['size']}, ~{c['picture_tokens_est']} tokens each before any resize) · "
          'a line of its system prompt changes every turn')
    for way, wy in rep['ways'].items():
        print(f'\n {way} · {SAID[way]}')
        print(' reply  pics  tower  prompt    kept  first ms  end ms')
        for r in wy['rows']:
            tw = '—' if r['tower'] is None else str(r['tower'])
            pr = '—' if r['prompt'] is None else str(r['prompt'])
            kp = '—' if r['kept'] is None else str(r['kept'])
            print(f" {r['reply']:5d}  {r['pictures']:4d}  {tw:>5s}  {pr:>6s}  {kp:>6s}  {r['first_ms']:8d}  {r['end_ms']:6d}{'  *' if r['mixed'] else ''}")
    ways = rep['ways']
    print()
    print('🌸 tower runs: ' + ' · '.join(f"{w} {'—' if wy['tower'] is None else wy['tower']}" for w, wy in ways.items()))
    print('🌸 first word, median of replies 2–: ' + ' · '.join(f"{w} {wy['first_ms_median']} ms" for w, wy in ways.items()))
    print('🌸 prompt tokens, all replies: ' + ' · '.join(f"{w} {'—' if wy['prompt_sum'] is None else wy['prompt_sum']}"
                                                         for w, wy in ways.items()))
    if 'after' in ways and 'every-reply' in ways:
        d = ways['every-reply']['first_ms_median'] - ways['after']['first_ms_median']
        print(f'🌸 the tower reading every picture again: {d:+d} ms to the first word per reply (every-reply − after)')
    if 'after' in ways and 'before' in ways:
        d = ways['before']['first_ms_median'] - ways['after']['first_ms_median']
        print(f'🌸 the names themselves: {d:+d} ms (before − after)')
    if 'after' in ways and 'fade' in ways and ways['after']['prompt_sum'] is not None and ways['fade']['prompt_sum'] is not None:
        d = ways['fade']['first_ms_median'] - ways['after']['first_ms_median']
        print(f"🌸 fading: {ways['fade']['prompt_sum'] - ways['after']['prompt_sum']:+d} prompt tokens over the chat, {d:+d} ms to the first word (fade − after)")
    for n in rep['notes']:
        print(f'💗 {n}')


def size(s: str) -> tuple[int, int]:
    m = re.fullmatch(r'(\d{2,5})[x×](\d{2,5})', s.strip())
    if not m:
        raise argparse.ArgumentTypeError('a size like 832x1216')
    return int(m.group(1)), int(m.group(2))


def main() -> None:
    ap = argparse.ArgumentParser(description="what her pictures cost each reply, and whether vLLM's tower reads each once")
    ap.add_argument('--turns', type=int, default=10)
    ap.add_argument('--pictures', type=int, default=3)
    ap.add_argument('--size', type=size, default=(832, 1216))
    ap.add_argument('--ways', default=','.join(WAYS), help='before,after,every-reply,fade')
    ap.add_argument('--via', help="send the replies through this address (her wellspring), read vLLM's counters at VLLM_URL")
    ap.add_argument('--model')
    ap.add_argument('--max-tokens', type=int, default=8)
    ap.add_argument('--json', action='store_true')
    a = ap.parse_args()
    a.ways = [w.strip() for w in a.ways.split(',') if w.strip()]
    bad = [w for w in a.ways if w not in WAYS]
    if bad or not a.ways:
        sys.exit(f"💔 ways: {', '.join(WAYS)}")
    if not 1 <= a.turns <= 60 or not 0 <= a.pictures <= a.turns or not 1 <= a.max_tokens <= 256:
        sys.exit('💔 turns 1–60 · pictures 0–turns · max tokens 1–256')
    rep = run(a)
    if a.json:
        print(json.dumps(rep, ensure_ascii=False, indent=1))
    else:
        show(rep)


if __name__ == '__main__':
    main()

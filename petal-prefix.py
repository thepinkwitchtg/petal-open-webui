#!/usr/bin/env python3
"""
🧭 petal prefix — how much of each turn vLLM could keep, and where her prompt first changed (slices A58 · A58b)

reads one chat turn by turn through her eyes (the exact request Petal received for each reply) and says, for every
turn: where the request first differs from the turn before (her system message · an earlier message · her previous
message, before or after its pictures · Petal's previous reply · her new message), which part of her prompt that
spot belongs to (her eyes' sources: a filter's slot, the state trail, her card's own words…), how many earlier
pictures sit after it (the model reads their tokens again), how many pictures carried their id (A58b: then the
vision tower reads each picture once), an estimate of what vLLM could keep, and vLLM's own count when it gives one
(start vLLM with --enable-prompt-tokens-details: every reply's usage then carries its cached tokens). then vLLM's
prefix-cache and picture-cache counters since it booted.

numbers and source names only: her words appear only with --words (for her eyes, never for a thread).

usage:
  ./petal-prefix.sh                 her newest chat
  ./petal-prefix.sh <chat id>       that chat
  ./petal-prefix.sh <chat id> --words · --json · --limit 30
env: OWUI_URL (default http://127.0.0.1:3000) · VLLM_URL (default http://127.0.0.1:8000, its /metrics)
the key: PETAL_OWUI_KEY · OWUI_TOKEN · then Petal-App-Data/_secrets/owui.key (the one home for it), never printed
"""

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path


def key() -> str:
    for name in ('PETAL_OWUI_KEY', 'OWUI_TOKEN'):
        v = os.environ.get(name, '').strip()
        if v:
            return v
    root = Path(os.environ.get('PETAL_APP_DATA') or '~/Gardens/Documents/Petal-App-Data').expanduser()
    p = root / '_secrets' / 'owui.key'
    try:
        v = p.read_text(encoding='utf-8').strip()
    except OSError:
        v = ''
    if not v:
        sys.exit('💔 no key: set PETAL_OWUI_KEY, or keep it in Petal-App-Data/_secrets/owui.key')
    return v


def get(base: str, path: str, token: str) -> dict:
    req = urllib.request.Request(base.rstrip('/') + path, headers={'Authorization': f'Bearer {token}', 'Accept': 'application/json'})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read().decode('utf-8'))
    except urllib.error.HTTPError as e:
        try:
            detail = json.loads(e.read().decode('utf-8')).get('detail')
        except Exception:
            detail = None
        sys.exit(f'💔 {path.split("?")[0]} answered {e.code}{": " + str(detail) if detail else ""}')
    except urllib.error.URLError as e:
        sys.exit(f'💔 OWUI not reached at {base} ({e.reason})')


def newest_chat(base: str, token: str) -> str:
    out = get(base, '/api/v1/chats/?page=1', token)
    items = out if isinstance(out, list) else (out.get('items') or out.get('chats') or [])
    for c in items:
        if isinstance(c, dict) and c.get('id'):
            return c['id']
    sys.exit('💔 no chat found')


def vllm_counters(url: str) -> dict | None:
    try:
        with urllib.request.urlopen(url.rstrip('/') + '/metrics', timeout=5) as r:
            text = r.read().decode('utf-8', 'replace')
    except Exception:
        return None
    got = {}
    for name in ('prefix_cache_queries', 'prefix_cache_hits', 'gpu_prefix_cache_queries', 'gpu_prefix_cache_hits',
                 'mm_cache_queries', 'mm_cache_hits'):
        total = 0.0
        found = False
        for m in re.finditer(rf'^vllm:{name}(?:_total)?(?:\{{[^}}]*\}})?\s+([0-9.eE+-]+)\s*$', text, re.M):
            total += float(m.group(1))
            found = True
        if found:
            got[name] = total
    q = got.get('prefix_cache_queries', got.get('gpu_prefix_cache_queries'))
    h = got.get('prefix_cache_hits', got.get('gpu_prefix_cache_hits'))
    out = {'queries': q, 'hits': h, 'rate': (h / q) if q and h is not None else None} if q is not None else {}
    if 'mm_cache_queries' in got:
        out['pictures'] = {'queries': got['mm_cache_queries'], 'hits': got.get('mm_cache_hits', 0.0)}
    return out


def pct(v) -> str:
    return '  —' if v is None else f'{round(v * 100):3d}%'


def main() -> None:
    ap = argparse.ArgumentParser(description='how much of each turn vLLM could keep, and where her prompt first changed')
    ap.add_argument('chat', nargs='?', help='a chat id (default: her newest chat)')
    ap.add_argument('--words', action='store_true', help='show a few of her words around each change (her eyes only)')
    ap.add_argument('--json', action='store_true')
    ap.add_argument('--limit', type=int, default=60)
    a = ap.parse_args()
    base = os.environ.get('OWUI_URL', 'http://127.0.0.1:3000')
    token = key()
    chat = a.chat or newest_chat(base, token)
    q = urllib.parse.urlencode({'chat_id': chat, 'limit': max(2, min(a.limit, 500)), **({'words': 'true'} if a.words else {})})
    out = get(base, f'/api/v1/petal/eyes/prefix?{q}', token)
    vllm = vllm_counters(os.environ.get('VLLM_URL', 'http://127.0.0.1:8000'))
    if a.json:
        print(json.dumps({**out, 'vllm_since_boot': vllm}, ensure_ascii=False, indent=1))
        return
    print(f"🧭 chat {out['chat']} · {out['summary']['turns']} turns her eyes kept")
    print(' turn  reply     tokens  pics  ids  first change                         again  est.keep  vLLM')
    for n, r in enumerate(out['rows'], 1):
        ch = r.get('change')
        if not ch:
            where = '(the first turn kept)'
        elif ch['where'] is None:
            where = 'nothing changed'
        else:
            where = ch['where'] + (' · after its pictures' if ch.get('where') == 'last' and ch.get('after_pictures') else '')
            if ch.get('source'):
                where += f" · {ch['source']}"
        again = '' if not ch else str(ch.get('pictures_again') or 0)
        keep = '' if not ch else pct(ch.get('reuse'))
        ids = f"{r.get('named') or 0}" if r['pictures'] else '—'
        print(f" {n:4d}  {r['reply']:8s}  {r['tokens']:6d}  {r['pictures']:4d}  {ids:>3s}  {where[:36]:36s}  {again:>5s}  {keep:>8s}  {pct(r.get('vllm_hit'))}")
        if a.words and ch and ch.get('words'):
            w = ch['words']
            print(f"        before: {w.get('before', '')!r}\n        now:    {w.get('now', '')!r}")
    print(f"\n🌸 {out['verdict']}")
    if vllm:
        if vllm.get('rate') is not None:
            print(f"🌸 vLLM since it booted: {round(vllm['rate'] * 100)} % of the prompt tokens it was asked found in its prefix cache "
                  f"({int(vllm['hits'])} of {int(vllm['queries'])})")
        else:
            print('🌸 vLLM answers /metrics but counts no prefix-cache queries: its prefix cache may be off for this model')
        pics = vllm.get('pictures')
        if pics and pics.get('queries'):
            print(f"🌸 vLLM's picture cache since it booted: {int(pics['hits'])} of {int(pics['queries'])} pictures found again "
                  'by their id (./petal-tower.sh times what the tower itself does)')
    elif vllm is None:
        print('🌸 vLLM\'s /metrics not reached (VLLM_URL): its own counters are not in this report')


if __name__ == '__main__':
    main()

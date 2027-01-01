"""🧪 petal-regression · the trail on its own words (A59b), for the page suites

her voice reads her prose (the stand-in model's [[rich]] and [[pickrich]]: bold, italics and an emoji in every
sentence, each sentence opening on its own word and closing on another). every few frames the page is read: the lead's
road (its keyframes, where it will travel) and its sentence's own words on the page. the road has to lie under its
sentence (it starts at the sentence's first word, ends at its last, never on another line), the lead never steps back
inside a sentence, and it glides between her clock's looks (it never sits still while she speaks)
"""

from __future__ import annotations

import ast
import asyncio
import json
import time
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]


def _words() -> dict:
    """the stand-in model's own words for her prose (read from its file: one source)"""
    tree = ast.parse((HERE / 'replica' / 'stub_model.py').read_text())
    out = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            if node.targets[0].id in ('RICH', 'PICK_RICH'):
                out[node.targets[0].id] = ast.literal_eval(node.value)
    return out


W = _words()
LISTS = [W['RICH'], *W['PICK_RICH']]

SAMPLE = r"""((LISTS) => {
  const t = window.petalVoice ? window.petalVoice.thread : null;
  const l = document.querySelector('.pv-lead'); const a = l && l.getAnimations ? l.getAnimations()[0] : null;
  const host = l ? (l.closest('.pv-layer')?.parentElement ?? l.parentElement) : null; // 🐌 A-PERF · the marks' own layer lies over her words, at their size
  const out = { now: performance.now(), state: t ? t.state : null, part: t ? t.part : null, mid: t ? t.message_id : null,
    on: !!(l && l.classList.contains('pv-on')), at: a ? a.currentTime : null, ps: a ? a.playState : null,
    fading: host ? host.querySelectorAll('.fade-in-token').length : null };
  if (!a || !host || !t || t.part === null || t.part < 0) return out;
  const text = host.textContent || '';
  const list = LISTS.find((L) => text.includes(L[0].charAt(0).toUpperCase() + L[0].slice(1)));
  const w = list && list[t.part]; if (!w) return out;
  const rectOf = (word) => { const tw = document.createTreeWalker(host, NodeFilter.SHOW_TEXT);
    for (let n = tw.nextNode(); n; n = tw.nextNode()) { const i = n.data.indexOf(word);
      if (i >= 0) { const g = document.createRange(); g.setStart(n, i); g.setEnd(n, i + word.length); return g.getBoundingClientRect(); } }
    return null; };
  const s = rectOf(w.charAt(0).toUpperCase() + w.slice(1)); const e = rectOf(w + 'close');
  if (!s || !e) return out;
  const hb = host.getBoundingClientRect();
  out.word = w;
  out.band = { top: s.top - hb.top, bottom: e.bottom - hb.top, line: s.height, x0: s.left - hb.left, y0: s.bottom - hb.top,
    x1: e.right - hb.left, y1: e.bottom - hb.top };
  out.road = a.effect.getKeyframes().map((k) => { const m = /translate\(([-\d.]+)px, ([-\d.]+)px\)/.exec(k.transform || '');
    return m ? [+m[1], +m[2]] : null; }).filter(Boolean);
  out.ms = a.effect.getTiming().duration;
  return out; })"""


def sample_js() -> str:
    return SAMPLE + '(' + json.dumps(LISTS) + ')'


async def sample(p, secs: float, every: float = 0.05, until=None) -> list[dict]:
    """the page read every `every` s for `secs` (or until `until(row)` says enough)"""
    rows, t0 = [], time.monotonic()
    js = sample_js()
    while time.monotonic() - t0 < secs:
        try:
            r = await p.js(js)
        except Exception:  # noqa: BLE001 · a navigation or a frame in between: the next read
            r = None
        if r:
            rows.append(r)
            if until and until(r):
                break
        await asyncio.sleep(every)
    return rows


def judge(rows: list[dict]) -> dict:
    """what the samples say: roads off their sentence, steps back, still stretches · numbers only"""
    off, back, still, judged, moving = [], [], 0, 0, 0
    sentences = set()
    finishing = {'writing': 0, 'written': 0}
    prev = None
    for r in rows:
        if r.get('state') != 'playing' or not r.get('on') or not r.get('road') or not r.get('band'):
            prev = None
            continue
        judged += 1
        sentences.add((r['mid'], r['part']))
        finishing['writing' if r.get('fading') else 'written'] += 1
        b, road = r['band'], r['road']
        line = max(8.0, b['line'])
        # the road under its sentence: every point between the sentence's first and last line, its first point at the
        # first word's start, its last at the last word's end
        ys = [y for _, y in road]
        bad = [y for y in ys if y < b['top'] - 2 or y > b['bottom'] + line * 0.25]
        x0, y0 = road[0]
        x1, y1 = road[-1]
        if bad or abs(x0 - b['x0']) > 14 or abs(y0 - b['y0']) > line * 0.6 or abs(x1 - b['x1']) > 14 or abs(y1 - b['y1']) > line * 0.6:
            off.append({'part': r['part'], 'word': r.get('word'), 'road': [[round(x), round(y)] for x, y in road][:8],
                        'band': {k: round(v) for k, v in b.items()}, 'writing': bool(r.get('fading'))})
        if prev and prev['mid'] == r['mid'] and prev['part'] == r['part'] and prev.get('at') is not None and r.get('at') is not None:
            dt = r['now'] - prev['now']
            da = r['at'] - prev['at']
            if da < -30:
                back.append({'part': r['part'], 'from': round(prev['at']), 'to': round(r['at'])})
            elif dt >= 40 and r['at'] < (r.get('ms') or 0) - 5:
                if da >= dt * 0.3:
                    moving += 1
                else:
                    still += 1
        prev = r
    return {'judged': judged, 'sentences': len(sentences), 'off': off, 'back': back, 'still': still, 'moving': moving,
            'finishing': finishing}


async def redrawn(p) -> int:
    """how many times the follower found her sentence again because her words were drawn again under it (its own
    recorder says so: why 'redrawn')"""
    try:
        return int(await p.js("(window.petalVoice.trailMoves() || []).filter((m) => m.why === 'redrawn').length"))
    except Exception:  # noqa: BLE001
        return -1

"""🧪 petal-regression · A-PERF · how her page moves, read two ways at once (numbers only, never her words)

  the page's own frames   a requestAnimationFrame clock and the browser's long tasks, kept in the page while a scene
                          plays (frames(p) … frames_end(p)): the gaps between two frames her eyes would see
  Chrome's own trace      what each frame cost on the page's main thread (script · style · layout · paint · commit ·
                          gc · other, each event's own time, the way DevTools sums it), the raster threads' paint, and
                          the long tasks, with the heaviest event names and script files (trace(browser, page, fn))

her phone is Chrome's emulation of it (393 × 851 css px at 2.75: 1080 px wide) with its CPU slowed 4× (throttle(p, 4)):
the numbers compare one build with another on this machine, not with her phone itself
"""

from __future__ import annotations

import json
import statistics

FRAMES_ON = """(() => {
  const pf = window.__pf = { t: [], long: [], on: true };
  const tick = (ts) => { if (!pf.on) return; pf.t.push(ts); requestAnimationFrame(tick); };
  requestAnimationFrame(tick);
  try {
    pf.obs = new PerformanceObserver((l) => { for (const e of l.getEntries()) pf.long.push([e.startTime, e.duration]); });
    pf.obs.observe({ type: 'longtask' });
  } catch (e) {}
})()"""
FRAMES_OFF = """(() => {
  const pf = window.__pf; if (!pf) return null; pf.on = false; try { pf.obs.disconnect(); } catch (e) {}
  return { t: pf.t, long: pf.long };
})()"""

CATS = 'devtools.timeline,disabled-by-default-devtools.timeline,disabled-by-default-devtools.timeline.frame,toplevel,v8.execute,blink.user_timing'.split(',')

SCRIPT = {'FunctionCall', 'EvaluateScript', 'v8.compile', 'v8.compileModule', 'v8.evaluateModule', 'TimerFire',
          'FireAnimationFrame', 'EventDispatch', 'XHRReadyStateChange', 'XHRLoad', 'FireIdleCallback', 'v8.run',
          'RunMicrotasks', 'V8.Execute', 'v8.callFunction', 'RunMicrotaskQueue', 'HandlePostMessage', 'V8Console::runTask'}
STYLE = {'UpdateLayoutTree', 'RecalculateStyles', 'ParseAuthorStyleSheet', 'ScheduleStyleRecalculation',
         'InvalidateLayout', 'StyleInvalidatorInvalidationTracking'}
LAYOUT = {'Layout', 'UpdateLayoutTreeAndLayout', 'IntersectionObserverController::computeIntersections',
          'ComputeIntersections', 'ResizeObserverController::deliverObservations'}
PAINT = {'Paint', 'PrePaint', 'PaintImage', 'PaintSetup', 'Decode Image', 'Decode LazyPixelRef', 'ImageDecodeTask'}
COMMIT = {'Layerize', 'UpdateLayer', 'UpdateLayerTree', 'CompositeLayers', 'Commit', 'ProxyMain::BeginMainFrame::commit',
          'Animation Frame Fired'}
GC = {'MinorGC', 'MajorGC', 'V8.GCScavenger', 'V8.GCFinalizeMC', 'V8.GCIncrementalMarking', 'V8.GC_MC_BACKGROUND_MARKING',
      'BlinkGC.AtomicPhase', 'V8.GCCompactor', 'ThreadState::performIdleLazySweep', 'BlinkGCMarking'}
RASTER = {'RasterDecoderImpl::DoRasterCHROMIUM', 'GpuImageDecodeCache::DecodeImage', 'ImageDecodeTask',
          'SkiaOutputSurfaceImplOnGpu::SwapBuffers', 'OOPR raster'}
TASK = {'RunTask', 'ThreadControllerImpl::RunTask', 'ThreadPool_RunTask'}


def cat_of(name: str) -> str:
    if name in SCRIPT or name.startswith('v8.') or name.startswith('V8.') and 'GC' not in name:
        return 'script'
    if name in STYLE:
        return 'style'
    if name in LAYOUT:
        return 'layout'
    if name in PAINT:
        return 'paint'
    if name in COMMIT:
        return 'commit'
    if name in GC or 'GC' in name:
        return 'gc'
    return 'other'


async def throttle(p, rate: float) -> None:
    """Chrome's own CPU throttling on this page (her phone: 4)"""
    cdp = await p.p.context.new_cdp_session(p.p)
    await cdp.send('Emulation.setCPUThrottlingRate', {'rate': rate})
    p.cdp = cdp


async def frames(p) -> None:
    await p.js(FRAMES_ON)


async def frames_end(p) -> dict:
    got = await p.js(FRAMES_OFF) or {'t': [], 'long': []}
    t = got['t']
    gaps = [b - a for a, b in zip(t, t[1:])]
    return frame_numbers(gaps, got['long'], (t[-1] - t[0]) if len(t) > 1 else 0.0)


def pct(xs: list[float], q: float) -> float:
    if not xs:
        return 0.0
    s = sorted(xs)
    k = min(len(s) - 1, max(0, round(q / 100 * (len(s) - 1))))
    return s[k]


def frame_numbers(gaps: list[float], long: list, span_ms: float) -> dict:
    return {
        'frames': len(gaps),
        'p50_ms': round(pct(gaps, 50), 1),
        'p95_ms': round(pct(gaps, 95), 1),
        'p99_ms': round(pct(gaps, 99), 1),
        'max_ms': round(max(gaps), 1) if gaps else 0.0,
        'over_33ms': sum(1 for g in gaps if g > 33.4),
        'fps': round(len(gaps) / (span_ms / 1000), 1) if span_ms > 0 else 0.0,
        'long_tasks': len(long),
        'long_ms': round(sum(d for _, d in long), 1),
        'longest_ms': round(max((d for _, d in long), default=0.0), 1),
    }


async def trace(browser, page, fn):
    """fn() played under Chrome's trace → (fn's answer, the trace's events)"""
    await browser.start_tracing(page=page, categories=CATS)
    try:
        said = await fn()
    finally:
        raw = await browser.stop_tracing()
    data = json.loads(raw)
    return said, (data.get('traceEvents') if isinstance(data, dict) else data) or []


def _threads(events: list) -> dict:
    names = {}
    for e in events:
        if e.get('ph') == 'M' and e.get('name') == 'thread_name':
            names[(e.get('pid'), e.get('tid'))] = (e.get('args') or {}).get('name', '')
    return names


def read_trace(events: list, frames_seen: int) -> dict:
    """the trace's costs on the page's renderer: each main-thread event's own time (its children's taken out), summed by
    kind and by name, the long tasks, the raster threads and the compositor's frames"""
    names = _threads(events)
    mains = [k for k, v in names.items() if v == 'CrRendererMain']
    count = {}
    for e in events:
        k = (e.get('pid'), e.get('tid'))
        if k in mains and e.get('ph') == 'X':
            count[k] = count.get(k, 0) + 1
    if not count:
        return {'error': 'no renderer main thread in the trace'}
    main = max(count, key=count.get)
    pid = main[0]
    xs = sorted((e for e in events if (e.get('pid'), e.get('tid')) == main and e.get('ph') == 'X' and 'dur' in e),
                key=lambda e: (e['ts'], -e['dur']))
    own_by_cat: dict[str, float] = {}
    own_by_name: dict[str, float] = {}
    by_url: dict[str, float] = {}
    stack: list[list] = []  # [end, event, child time]

    def close(until: float) -> None:
        while stack and stack[-1][0] <= until:
            end, ev, kids = stack.pop()
            own = max(0.0, ev['dur'] - kids)
            nm = ev.get('name', '?')
            if nm not in TASK:
                own_by_cat[cat_of(nm)] = own_by_cat.get(cat_of(nm), 0.0) + own
                own_by_name[nm] = own_by_name.get(nm, 0.0) + own
            else:
                own_by_cat['other'] = own_by_cat.get('other', 0.0) + own
            if nm in ('FunctionCall', 'EvaluateScript', 'TimerFire', 'FireAnimationFrame', 'EventDispatch'):
                d = (ev.get('args') or {}).get('data') or {}
                url = str(d.get('url') or d.get('scriptName') or '').rsplit('/', 1)[-1][:60]
                fn_ = str(d.get('functionName') or '')[:40]
                key = f"{nm}:{fn_}@{url}" if url or fn_ else nm
                by_url[key] = by_url.get(key, 0.0) + own
            if stack:
                stack[-1][2] += ev['dur']

    for e in xs:
        close(e['ts'])
        stack.append([e['ts'] + e['dur'], e, 0.0])
    close(float('inf'))
    tasks = [e['dur'] / 1000 for e in xs if e.get('name') in TASK]
    span = ((xs[-1]['ts'] + xs[-1]['dur']) - xs[0]['ts']) / 1000 if xs else 0.0
    # raster: the renderer's tile workers, or the GPU process's own raster (out of process, as Chrome paints now)
    raster = sum(e['dur'] for e in events if e.get('ph') == 'X' and 'dur' in e and (
        e.get('name') == 'RasterTask' or e.get('name') in RASTER)) / 1000  # tile workers: the renderer's or the pool's
    comp = [k for k, v in names.items() if v == 'Compositor' and k[0] == pid]
    drawn = sum(1 for e in events if (e.get('pid'), e.get('tid')) in comp and e.get('name') == 'DrawFrame')
    begun = sum(1 for e in events if (e.get('pid'), e.get('tid')) in comp and e.get('name') == 'BeginFrame')
    n = max(1, frames_seen)
    ms = {k: v / 1000 for k, v in own_by_cat.items()}
    return {
        'span_ms': round(span, 1),
        'busy_ms': round(sum(ms.values()), 1),
        'per_frame_ms': {k: round(v / n, 2) for k, v in sorted(ms.items(), key=lambda kv: -kv[1])},
        'style_per_frame_ms': round(ms.get('style', 0.0) / n, 2),
        'paint_per_frame_ms': round((ms.get('paint', 0.0)) / n, 2),
        'raster_per_frame_ms': round(raster / n, 2),
        'long_tasks': sum(1 for d in tasks if d > 50),
        'longest_task_ms': round(max(tasks, default=0.0), 1),
        'compositor': {'begun': begun, 'drawn': drawn},
        'viz_ms': round(sum(e['dur'] for e in events if e.get('ph') == 'X' and 'dur' in e and e.get('name') in TASK
                            and names.get((e.get('pid'), e.get('tid')), '') == 'VizCompositorThread') / 1000, 1),
        'top_events_ms': [[k, round(v / 1000, 1)] for k, v in sorted(own_by_name.items(), key=lambda kv: -kv[1])[:10]],
        'top_script_ms': [[k, round(v / 1000, 1)] for k, v in sorted(by_url.items(), key=lambda kv: -kv[1])[:8]],
    }


def median_of(runs: list[dict], key: str) -> float:
    vals = [r[key] for r in runs if isinstance(r.get(key), (int, float))]
    return round(statistics.median(vals), 1) if vals else 0.0

"""🧪 petal-regression · the whole suite, one command

    python3 petal-regression/run.py                    every layer: py · api · unit · page (desktop + phone)
    python3 petal-regression/run.py --layers py,api    some layers
    python3 petal-regression/run.py --only units-text  suites whose file name holds this
    python3 petal-regression/run.py --py <python>      the python that runs this fork's backend (default: --py ·
                                                       $PETAL_REGRESSION_PY · ~/.venvs/openwebui · backend/.venv)
    python3 petal-regression/run.py --keep-up          leave the replica running afterwards (then: replica/up.py down)

layers
  py    the fork's pieces on their own, on stand-ins (no server): python files under py/
  api   the replica's doors over HTTP: python files under api/ (stdlib only)
  unit  the page's pieces under vitest: unit/*.test.ts (the fork's own node_modules)
  page  the built page in headless chromium, desktop and phone: python files under page/ (needs playwright, and
        a built page in build/: ./petal-build.sh first)

the replica (replica/up.py) runs this fork's backend in a throwaway root on high ports, with a stand-in model and a
stand-in voice: her data, her services and her keys are never read. every suite prints one `@@petal-suite {json}`
line; this runner sums them, prints the table and writes out/last.json.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
FORK = HERE.parent
sys.path.insert(0, str(HERE / 'lib'))
sys.path.insert(0, str(HERE / 'replica'))

import up as replica  # noqa: E402

MARK = '@@petal-suite '
LAYERS = ('py', 'api', 'unit', 'page')


def _suites(layer: str, only: str | None) -> list[Path]:
    files = sorted((HERE / layer).glob('*.py')) if layer != 'unit' else []
    return [f for f in files if not f.name.startswith('_') and (not only or only in f.name)]


def _run_py(py: str, f: Path, timeout: int, extra_env: dict | None = None) -> dict:
    t0 = time.monotonic()
    try:
        p = subprocess.run([py, str(f), '--quiet'], cwd=str(FORK), capture_output=True, text=True, timeout=timeout,
                           env={**os.environ, **(extra_env or {})})
        out, code = p.stdout + p.stderr, p.returncode
    except subprocess.TimeoutExpired as e:
        out, code = ((e.stdout or b'').decode() if isinstance(e.stdout, bytes) else (e.stdout or '')), 'timeout'
    got = [json.loads(line[len(MARK):]) for line in out.splitlines() if line.startswith(MARK)]
    if got:
        r = got[-1]
        if code not in (0, 1) and not r.get('failed'):  # it reported, then broke
            r['failed'] = 1
            r.setdefault('failures', []).append({'check': f'{f.name} exited {code}', 'why': out.strip()[-600:]})
        return r
    tail = out.strip().splitlines()[-8:]
    return {'suite': f'{f.parent.name} · {f.stem}', 'passed': 0, 'failed': 1, 'skipped': 0,
            'seconds': round(time.monotonic() - t0, 2),
            'failures': [{'check': f'{f.name} never reported (exit {code})', 'why': ' | '.join(tail)[-600:]}]}


def _run_vitest(only: str | None) -> list[dict]:
    cfg = HERE / 'unit' / 'vitest.config.mjs'
    if not cfg.exists():
        return []
    report = HERE / 'out' / 'vitest.json'
    report.unlink(missing_ok=True)
    cmd = ['npx', '--no-install', 'vitest', 'run', '--config', str(cfg), '--reporter=json', f'--outputFile={report}']
    if only:
        cmd.append(only)
    t0 = time.monotonic()
    p = subprocess.run(cmd, cwd=str(FORK), capture_output=True, text=True, timeout=1800)
    if not report.exists():
        return [{'suite': 'unit · vitest', 'passed': 0, 'failed': 1, 'skipped': 0, 'seconds': round(time.monotonic() - t0, 2),
                 'failures': [{'check': 'vitest never reported', 'why': (p.stdout + p.stderr).strip()[-800:]}]}]
    doc = json.loads(report.read_text())
    out = []
    for tf in doc.get('testResults') or []:
        name = Path(tf.get('name') or '?').name.replace('.test.ts', '')
        rs = tf.get('assertionResults') or []
        fails = [{'check': ' › '.join([*(a.get('ancestorTitles') or []), a.get('title') or '']),
                  'why': ' '.join(a.get('failureMessages') or [])[:600]} for a in rs if a.get('status') == 'failed']
        if not rs and tf.get('status') == 'failed':
            fails = [{'check': f'{name} did not load', 'why': (tf.get('message') or '')[:600]}]
        out.append({'suite': f'unit · {name}', 'passed': sum(1 for a in rs if a.get('status') == 'passed'),
                    'failed': len(fails), 'skipped': sum(1 for a in rs if a.get('status') in ('skipped', 'pending', 'todo')),
                    'seconds': round(((tf.get('endTime') or 0) - (tf.get('startTime') or 0)) / 1000, 2), 'failures': fails})
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--layers', default=','.join(LAYERS))
    ap.add_argument('--only')
    ap.add_argument('--py')
    ap.add_argument('--page-py', help='the python with playwright (default: this one)')
    ap.add_argument('--keep-up', action='store_true')
    a = ap.parse_args()
    layers = [x.strip() for x in a.layers.split(',') if x.strip() in LAYERS]
    py = replica.find_python(a.py)
    page_py = a.page_py or sys.executable
    results: list[dict] = []
    t0 = time.monotonic()
    print(f'🧪 petal-regression · {", ".join(layers)} · backend python {py}')

    for f in _suites('py', a.only) if 'py' in layers else []:
        results.append(_run_py(py, f, 900))
        _say(results[-1])

    needs_replica = any(layer in layers and _suites(layer, a.only) for layer in ('api', 'page'))
    started = False
    if needs_replica:
        was = replica.state()
        st = replica.up(py)
        started = was is None or was.get('base') != st.get('base') or was.get('pids') != st.get('pids')
        print(f'🌸 replica on {st["base"]} (OWUI {st.get("version")}) · root {st["root"]}')
    try:
        for f in _suites('api', a.only) if 'api' in layers else []:
            results.append(_run_py(sys.executable, f, 900))
            _say(results[-1])
        if 'unit' in layers:
            for r in _run_vitest(a.only):
                results.append(r)
                _say(r)
        for f in _suites('page', a.only) if 'page' in layers else []:
            if not (FORK / 'build' / 'index.html').exists():
                results.append({'suite': f'page · {f.stem}', 'passed': 0, 'failed': 0, 'skipped': 1, 'seconds': 0,
                                'failures': [], 'note': 'no built page (./petal-build.sh first)'})
            else:
                results.append(_run_py(page_py, f, 1800))
            _say(results[-1])
    finally:
        if needs_replica and started and not a.keep_up:
            replica.down()

    tot = {k: sum(int(r.get(k) or 0) for r in results) for k in ('passed', 'failed', 'skipped')}
    total = tot['passed'] + tot['failed']
    by_layer: dict = {}
    for r in results:
        layer = r['suite'].split(' · ')[0]
        b = by_layer.setdefault(layer, {'passed': 0, 'failed': 0, 'skipped': 0})
        for k in b:
            b[k] += int(r.get(k) or 0)
    doc = {'at': int(time.time()), 'seconds': round(time.monotonic() - t0, 1), 'layers': layers, 'only': a.only,
           'totals': tot, 'by_layer': by_layer, 'suites': results,
           'fork': _git_head()}
    out = HERE / 'out'
    out.mkdir(exist_ok=True)
    (out / 'last.json').write_text(json.dumps(doc, indent=1, ensure_ascii=False))
    print('\n' + '─' * 64)
    for layer, b in by_layer.items():
        print(f'  {layer:<6} {b["passed"]}/{b["passed"] + b["failed"]}' + (f' · {b["skipped"]} skipped' if b['skipped'] else ''))
    word = 'none wilted 🌸' if not tot['failed'] else f'{tot["failed"]} wilted 🥀'
    print(f'🧪 regression {tot["passed"]}/{total} · {word}' + (f' · {tot["skipped"]} skipped' if tot['skipped'] else '')
          + f' · {doc["seconds"]} s')
    if tot['failed']:
        for r in results:
            for fl in r.get('failures') or []:
                print(f'   🥀 {r["suite"]} › {fl["check"]}: {str(fl.get("why"))[:200]}')
    return 1 if tot['failed'] else 0


def _say(r: dict) -> None:
    mark = '🌸' if not r.get('failed') else '🥀'
    sk = f' · {r["skipped"]} skipped' if r.get('skipped') else ''
    print(f'{mark} {r["suite"]:<44} {r.get("passed", 0)}/{(r.get("passed") or 0) + (r.get("failed") or 0)}{sk} · {r.get("seconds", 0)} s',
          flush=True)


def _git_head() -> str | None:
    try:
        return subprocess.run(['git', 'rev-parse', '--short=9', 'HEAD'], cwd=str(FORK), capture_output=True, text=True,
                              timeout=10).stdout.strip() or None
    except Exception:
        return None


if __name__ == '__main__':
    sys.exit(main())

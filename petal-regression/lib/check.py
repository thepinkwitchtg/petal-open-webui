"""🧪 petal-regression · the tiny runner every python suite speaks through (no pytest needed on her rig)

a suite is a python file: it makes a Suite, runs checks, and ends with suite.done(). each check prints one line
(✓ name · ✗ name: why · ○ name: skipped because …) and done() prints the summary the runner reads:

    @@petal-suite {"suite": "a46-thread", "passed": 12, "failed": 0, "skipped": 1, "failures": [...]}

checks never read her real files: suites call isolate() (lib/env.py) before anything of OWUI's is imported.
"""

from __future__ import annotations

import asyncio
import inspect
import json
import sys
import time
import traceback


class Skip(Exception):
    """a check that can't run here (a rig-only seam): counted apart, never a pass"""


class Suite:
    def __init__(self, name: str):
        self.name = name
        self.passed = 0
        self.failed = 0
        self.skipped = 0
        self.failures: list[dict] = []
        self.t0 = time.monotonic()
        self.quiet = '--quiet' in sys.argv
        self.only = next((a.split('=', 1)[1] for a in sys.argv if a.startswith('--only=')), None)

    def _line(self, s: str) -> None:
        if not self.quiet:
            print(s, flush=True)

    def check(self, label: str, fn, *args, **kw):
        """run fn(*args); a raised AssertionError (or anything) is a failure, Skip a skip · returns fn's value"""
        if self.only and self.only not in label:
            return None
        try:
            out = fn(*args, **kw)
            if inspect.isawaitable(out):
                out = asyncio.run(out)
        except Skip as e:
            self.skipped += 1
            self._line(f'  ○ {label}: {e}')
            return None
        except Exception as e:  # noqa: BLE001 · every failure is named, never swallowed
            self.failed += 1
            why = f'{type(e).__name__}: {e}'[:600]
            tb = traceback.format_exc().strip().splitlines()[-4:]
            self.failures.append({'check': label, 'why': why, 'where': tb})
            self._line(f'  ✗ {label}: {why}')
            return None
        self.passed += 1
        self._line(f'  ✓ {label}')
        return out

    def eq(self, label: str, got, want):
        def _eq():
            assert got == want, f'got {got!r}, want {want!r}'
        return self.check(label, _eq)

    def true(self, label: str, cond, why: str = ''):
        def _t():
            assert cond, why or 'not true'
        return self.check(label, _t)

    def tally(self, label: str, passed: int, failed: int = 0, why: str = '') -> None:
        """a self-test that counts its own checks (the fork's `… N checks bloomed, none wilted`): its numbers join ours"""
        if self.only and self.only not in label:
            return
        self.passed += max(0, passed)
        self.failed += max(0, failed)
        if failed:
            self.failures.append({'check': label, 'why': why[:600], 'where': []})
            self._line(f'  ✗ {label}: {why[:300]}')
        else:
            self._line(f'  ✓ {label} ({passed} checks)')

    def done(self) -> int:
        out = {
            'suite': self.name,
            'passed': self.passed,
            'failed': self.failed,
            'skipped': self.skipped,
            'seconds': round(time.monotonic() - self.t0, 2),
            'failures': self.failures[:60],
        }
        print('@@petal-suite ' + json.dumps(out, ensure_ascii=False), flush=True)
        return 1 if self.failed else 0


def raises(exc, fn, *a, **kw):
    """the call raises exc (or a subclass) · → the exception"""
    try:
        fn(*a, **kw)
    except exc as e:
        return e
    raise AssertionError(f'{getattr(fn, "__name__", fn)} did not raise {exc.__name__}')

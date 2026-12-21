"""🧪 py · A61b · the sleep check: the watcher's guess read plainly, the asleep rule, her window, the measured wrong
(and her tap outranking it), labels sent from the rig only (no Origin), kept when the watcher is away and sent again,
refused for good when it forgot the guess · a stand-in watcher in a thread, a throwaway home"""

import asyncio
import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'replica'))
from env import isolate  # noqa: E402

ROOT = isolate('units-sleep')
from check import Suite  # noqa: E402

S = Suite('py · units-sleep')

import stand_sleep  # noqa: E402

from open_webui.utils import petal_sleep as Z  # noqa: E402

PORT = 18491
KNOBS, LOG = ROOT / 'sleep-knobs.json', ROOT / 'sleep-log.jsonl'
srv = stand_sleep.serve(PORT, str(KNOBS), str(LOG))
os.environ['PETAL_SLEEP_URL'] = f'http://127.0.0.1:{PORT}'


def knobs(**k):
    KNOBS.write_text(json.dumps(k))


def posts() -> list:
    return [json.loads(x) for x in LOG.read_text().splitlines()] if LOG.exists() else []


def run(c):
    return asyncio.run(c)


class U:
    def __init__(self, ui=None, role='admin'):
        self.id, self.role = 'u-rose', role
        self.settings = type('S', (), {'ui': ui or {}})()


NOW = time.time()


def guess(gid='g1', said='asleep', p=0.82, ago_min=120.0, window=15):
    return {'id': gid, 'question': 'asleep', 'at': int(NOW - ago_min * 60), 'asked_at': int(NOW - ago_min * 60) + 3,
            'said': said, 'p': p, 'window_min': window}


# ── read plainly ──
S.eq('sleep · a guess read plainly', Z.guess_of({'watcher': {'guess': guess()}}),
     {'id': 'g1', 'question': 'asleep', 'at': float(int(NOW - 7200)), 'asked_at': float(int(NOW - 7200) + 3),
      'said': 'asleep', 'p': 0.82, 'window_min': 15.0})
S.eq('sleep · no guess, a broken one, a ms clock', (
    Z.guess_of({'watcher': {}}), Z.guess_of({'watcher': {'guess': {'id': '', 'at': 5}}}),
    Z.guess_of({'watcher': {'guess': {'id': 'x', 'at': 1_900_000_000_000, 'said': 'asleep', 'p': 0.9}}})['at']),
     (None, None, 1_900_000_000.0))
S.eq('sleep · asleep = said asleep and p ≥ 0.5', [Z.asleep(Z.guess_of({'watcher': {'guess': g}})) for g in (
    guess(), guess(p=0.5), guess(p=0.49), guess(said='awake', p=0.9), {**guess(), 'p': None}, {**guess(), 'said': None})],
     [True, True, False, False, False, False])
S.eq('sleep · her setting over the defaults', (
    Z.prefs_of(U()), Z.prefs_of(U({'petalSleepCheck': {'on': False, 'window_min': 22.4}})),
    Z.prefs_of(U({'petalSleepCheck': {'on': 'yes', 'window_min': 99999}}))),
     ({'on': True, 'window_min': None}, {'on': False, 'window_min': 22}, {'on': True, 'window_min': 1440}))
S.eq('sleep · the window: hers, else the watcher\'s, else 15', (
    Z.window_for({'window_min': 7}, Z.guess_of({'watcher': {'guess': guess(window=30)}})),
    Z.window_for({'window_min': None}, Z.guess_of({'watcher': {'guess': guess(window=30)}})),
    Z.window_for({'window_min': None}, None)), (7.0, 30.0, 15.0))
S.eq('sleep · loopback only, off turns it off', [
    (lambda v: (os.environ.__setitem__('PETAL_SLEEP_URL', v), Z.where()[0] is not None)[1])(v)
    for v in ('http://127.0.0.1:1', 'http://localhost:2', 'http://10.0.0.4:8794', 'off', 'nonsense')], [
    True, True, False, False, False])
os.environ['PETAL_SLEEP_URL'] = f'http://127.0.0.1:{PORT}'

# ── the measured wrong ──
g = Z.guess_of({'watcher': {'guess': guess(ago_min=3)}})
S.eq('sleep · she writes 3 min after: wrong, measured', Z.measured({}, g, NOW, 15.0), 3.0)
S.eq('sleep · …past the window, before the guess, awake said, or hers already: nothing', (
    Z.measured({}, Z.guess_of({'watcher': {'guess': guess(ago_min=40)}}), NOW, 15.0),
    Z.measured({}, Z.guess_of({'watcher': {'guess': guess(ago_min=-5)}}), NOW, 15.0),
    Z.measured({}, Z.guess_of({'watcher': {'guess': guess(ago_min=3, said='awake')}}), NOW, 15.0),
    Z.measured({'hers': {'verdict': 'right'}}, g, NOW, 15.0),
    Z.measured({'auto': {'verdict': 'wrong'}}, g, NOW, 15.0)), (None, None, None, None, None))

# ── a turn of hers, the watcher answering ──
knobs(guess=guess('g-near', ago_min=4))
out = run(Z.on_turn('u-rose', Z.prefs_of(U()), NOW))
sent = [p for p in posts() if p['path'] == '/sleep/label']
S.eq('sleep · her turn inside the window: the rig says wrong, measured', (out.get('measured'), len(sent)), (4.0, 1))
S.eq('sleep · …the label as the watcher reads it', {k: sent[0]['body'].get(k) for k in (
    'guess_id', 'verdict', 'auto', 'via', 'after_min', 'question')},
     {'guess_id': 'g-near', 'verdict': 'wrong', 'auto': True, 'via': 'petal-open-webui/sleep-check', 'after_min': 4.0,
      'question': 'asleep'})
S.eq('sleep · …never with an Origin (a browser\'s word)', sent[0]['origin'], None)
S.eq('sleep · …and only once per guess', (run(Z.on_turn('u-rose', Z.prefs_of(U()), NOW + 30)).get('measured'),
                                         len([p for p in posts() if p['path'] == '/sleep/label'])), (None, 1))
rec = Z._load()['users']['u-rose']['guesses']['g-near']
S.eq('sleep · its record keeps ids and numbers', (rec['said'], rec['auto']['verdict'], rec['auto']['sent'],
                                                 rec['auto']['after_min']), ('asleep', 'wrong', True, 4.0))

knobs(guess=guess('g-far', ago_min=300))
S.eq('sleep · a turn hours after the guess measures nothing (she may have slept)',
     run(Z.on_turn('u-rose', Z.prefs_of(U()), NOW)).get('measured'), None)

# ── away, then back · forgotten ──
knobs(guess=guess('g-away', ago_min=2), label='away')
n0 = len(posts())
run(Z.on_turn('u-rose', Z.prefs_of(U()), NOW))
rec = Z._load()['users']['u-rose']['guesses']['g-away']
S.eq('sleep · the watcher away: the label waits, kept', (rec['auto'].get('sent'), bool(rec['auto'].get('why'))), (None, True))
knobs(guess=guess('g-away', ago_min=2))
S.eq('sleep · …and goes at the next sign of her', (run(Z.flush('u-rose')) >= 1,
                                                  Z._load()['users']['u-rose']['guesses']['g-away']['auto'].get('sent')),
     (True, True))
knobs(guess=guess('g-lost', ago_min=2), label='forget')
run(Z.on_turn('u-rose', Z.prefs_of(U()), NOW))
rec = Z._load()['users']['u-rose']['guesses']['g-lost']
S.true('sleep · a guess the watcher forgot: refused, never sent again', bool(rec['auto'].get('refused')), rec)
n1 = len(posts())
run(Z.flush('u-rose'))
S.eq('sleep · …a flush leaves it be', len(posts()), n1)

# ── her tap outranks ──
knobs(guess=guess('g-tap', ago_min=2))
Z._mutate(lambda doc: Z.remember(doc, 'u-rose', Z.guess_of({'watcher': {'guess': guess('g-tap', ago_min=2)}}), NOW))
Z._mutate(lambda doc: Z.guesses_of(doc, 'u-rose')['g-tap'].__setitem__('hers', {'verdict': 'right', 'at': int(NOW)}))
run(Z._send('u-rose', 'g-tap', 'hers'))
m = len(posts())
run(Z.on_turn('u-rose', Z.prefs_of(U()), NOW + 10))
S.eq('sleep · her tap first: nothing measured is ever sent for that guess', (len(posts()), Z._load()['users']['u-rose'][
    'guesses']['g-tap'].get('auto')), (m, None))
tap = [p for p in posts() if p['body'] and p['body'].get('guess_id') == 'g-tap']
S.eq('sleep · …her tap went as hers', (len(tap), tap[0]['body']['auto'], tap[0]['body']['verdict']), (1, False, 'right'))

# ── the stamp a reply carries ──
st = Z.stamp_of({'question': 'asleep', 'at': 100.0, 'said': 'asleep', 'p': 0.8, 'window_min': 15.0, 'seen_at': 99,
                 'shown': {'chat_id': 'c', 'message_id': 'm', 'at': 120}, 'auto': {'verdict': 'wrong', 'after_min': 3.0,
                                                                                  'at': 110, 'sent': True, 'tries': 1}},
                'g9')
S.eq('sleep · the stamp: the guess, what stands, numbers only', st, {
    'guess_id': 'g9', 'question': 'asleep', 'at': 100.0, 'said': 'asleep', 'p': 0.8, 'window_min': 15.0,
    'shown_at': 120, 'auto': {'verdict': 'wrong', 'at': 110, 'after_min': 3.0, 'sent': True}})

# ── off, away, kept short ──
n = len(posts())
knobs(guess=guess('g-off', ago_min=1))
S.eq('sleep · her setting off: turn() starts nothing', Z.turn(U({'petalSleepCheck': {'on': False}}), {}) is None
     and len(posts()) == n, True)
knobs(health='away')
S.eq('sleep · the watcher away: unknown, never awake', run(Z.read_guess()), (None, 'answered 503'))
doc = {'v': 1, 'users': {}}
for i in range(Z.KEPT + 9):
    Z.remember(doc, 'u', {'id': f'k{i}', 'at': float(i), 'said': 'asleep', 'p': 0.9}, NOW)
S.eq('sleep · the guesses kept stay few', len(doc['users']['u']['guesses']), Z.KEPT)
S.eq('sleep · its files are hers alone', (oct(Z.state_path().stat().st_mode & 0o777), oct(Z.home().stat().st_mode & 0o777),
                                          oct(Z.labels_path().stat().st_mode & 0o777)), ('0o600', '0o700', '0o600'))
S.true('sleep · the label log holds ids and numbers, never words', all(
    set(json.loads(x)) <= {'at', 'guess_id', 'verdict', 'auto', 'after_min', 'sent', 'again', 'refused', 'status'}
    for x in Z.labels_path().read_text().splitlines()), Z.labels_path().read_text()[:200])

srv.shutdown()
sys.exit(S.done())

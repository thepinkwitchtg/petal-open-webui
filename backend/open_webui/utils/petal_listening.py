"""
🎧 petal listening (A62b) · her listening comes first

whether her voice is reading to her right now, as the voice itself says it, never guessed from timing. Lily's choice
(dec 15): while a reading is in flight, the polite workers that can wait (her titles first) wait, and go on one at a
time once it's over.

the voice says it on its own health door (the gate in front of her voice, `GET <voice>/health`):

    "reading": {"now": <readings in flight, ≥ 0>, "since": <unix s the oldest began | null>}

`now` is the voice's own count, by its own clock: a reading (one `X-Petal-Group`) is in flight from its first take
until the audio it gave has been heard end to end, or its `heard` lands; a take with no group counts while it plays.
this module reads only `now`:

- **True** · the voice says a reading is in flight (now > 0)
- **False** · the voice says none is
- **None** · the voice can't say: not on this machine, not answering, or answering without a count (a gate that
  doesn't count readings yet · studio wearing her voice, with no gate in front of it). a caller then goes on as it
  always did

the voice's address is the fork's one way to it (`routers/petal_voice.voice_url`: loopback only, nothing else is
ever called). logs carry the answer and numbers only, said once per change.
"""

from __future__ import annotations

import asyncio
import logging
import os
import time

import aiohttp

log = logging.getLogger(__name__)

USER_AGENT = 'petal-open-webui/listening'
TIMEOUT_S = float(os.getenv('PETAL_LISTENING_TIMEOUT_S') or 1.5)  # a voice slower than this can't say (None)

_SAID: dict = {'now': None, 'at': None, 'changed_at': None, 'since': None, 'readings': None, 'why': None}


def from_health(doc) -> tuple[bool | None, dict]:
    """the voice's health answer → (reading?, what it said) · anything but a whole number ≥ 0 at reading.now: None"""
    if not isinstance(doc, dict):
        return None, {'why': 'no answer'}
    reading = doc.get('reading')
    if not isinstance(reading, dict):
        return None, {'why': 'the voice does not count readings'}
    now = reading.get('now')
    if isinstance(now, bool) or not isinstance(now, int) or now < 0:
        return None, {'why': 'the voice said something else'}
    since = reading.get('since')
    since = float(since) if isinstance(since, (int, float)) and not isinstance(since, bool) else None
    return now > 0, {'readings': now, 'since': since}


async def reading(session: aiohttp.ClientSession | None = None) -> bool | None:
    """is her voice reading right now? True · False · None (it can't say: go on as before) · never raises"""
    try:
        from open_webui.routers.petal_voice import voice_url

        base = voice_url()
    except Exception:
        base = None
    if base is None:
        return _note(None, {'why': 'her voice is not on this machine'})
    own = session is None
    try:
        if own:
            session = aiohttp.ClientSession()
        async with session.get(f'{base}/health', headers={'User-Agent': USER_AGENT},
                               timeout=aiohttp.ClientTimeout(total=TIMEOUT_S)) as r:
            if r.status != 200:
                return _note(None, {'why': f'her voice answered {r.status}'})
            doc = await r.json(content_type=None)
    except (asyncio.TimeoutError, aiohttp.ClientError, OSError, ValueError):
        return _note(None, {'why': 'her voice is not answering'})
    except Exception as e:  # pragma: no cover · never a reason to hold anything
        return _note(None, {'why': type(e).__name__})
    finally:
        if own and session is not None:
            await session.close()
    now, said = from_health(doc)
    return _note(now, said)


def _note(now: bool | None, said: dict) -> bool | None:
    """keep what the voice said last (for status) · the log hears only a change"""
    t = time.time()
    if now != _SAID['now'] or (now is None and said.get('why') != _SAID['why']):
        if now is True:
            log.info('🎧 petal listening: her voice is reading (%s in flight) · the workers that can wait, wait',
                     said.get('readings'))
        elif now is False and _SAID['now'] is True:
            log.info('🎧 petal listening: her voice is done reading · the workers go on, one at a time')
        elif now is None:
            log.info('🎧 petal listening: her voice can\'t say whether it reads (%s) · workers go on as before',
                     said.get('why'))
        _SAID['changed_at'] = int(t)
    _SAID.update({'now': now, 'at': int(t), 'since': said.get('since'), 'readings': said.get('readings'),
                  'why': said.get('why')})
    return now


def status() -> dict:
    """what the voice said last: reading (True · False · None), how many, since when, why it couldn't say"""
    return {'reading': _SAID['now'], 'readings': _SAID['readings'], 'since': _SAID['since'], 'asked_at': _SAID['at'],
            'changed_at': _SAID['changed_at'], 'why': _SAID['why']}

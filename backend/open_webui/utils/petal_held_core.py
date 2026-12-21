"""
petal_held_core 🖐️ — what Petal held for a reply, the pure core (slice A59 · stdlib only, no OWUI imports).

her hands decide what Petal receives, reply by reply: a picture rides whole until Petal has replied to the message
that carried it, then her own note of it stands in its place (when she chose fading, and the chat isn't pinned) ·
any picture can be forgotten now or brought back · any message can be set aside (drafts forgotten, focus kept) and
brought back · nothing is ever deleted, only what Petal receives changes. this file holds the rules, so OWUI (the
send, the page's state) and the ledger (parity, training inputs) read one truth.

the shapes:
    the event, on the chat (`chat.petal_hands`, a list, append-only, written by the server alone)
        {at, msg, pic?, did: forget | bring_back | faded | pin | unpin, by: lily | auto}
        forget / bring_back with `pic` = one picture · without = the whole message (set aside / brought back)
        faded = the first reply that received a picture as her note (by auto) · pin / unpin = the chat's pin
    the stamp, on each reply (`message.petal_held`, written once at generation, never rewritten)
        {v, at, pictures: [{msg, sha12, as: whole | note | none[, line]}], aside: [message ids], pinned}
        sha12 = the picture's id (sha256 of its stored url, the key her notes use) · `line` = sha12 of the exact
        words that stood in its place (as note) · `none` = forgotten with no note to stand there (absent)

for petal-ledger · one core, never copied — load it by path from the fork:
    import importlib.util, os
    p = os.path.expanduser(os.environ.get('PETAL_OWUI_DIR', '~/Gardens/petal-open-webui'))
    spec = importlib.util.spec_from_file_location('petal_held_core', f'{p}/backend/open_webui/utils/petal_held_core.py')
    core = importlib.util.module_from_spec(spec); spec.loader.exec_module(core)
    core.parity(chosen_msg.get('petal_held'), rejected_msg.get('petal_held'))   # 'same' | 'held_mismatch' | None
    core.trains_by_default('held_mismatch')                                        # False: kept, flagged, left out
    core.received(branch, held, notes_by_msg, line=…)                              # her input as she received it

    self-test:  python3 backend/open_webui/utils/petal_held_core.py
"""

from __future__ import annotations

import hashlib
import json
from typing import Any, Callable, Iterable, Optional

VERSION = 1
FORMS = ('whole', 'note', 'none')
DIDS = ('forget', 'bring_back', 'faded', 'pin', 'unpin')
BY = ('lily', 'auto')
# the in-place line as shipped (utils/petal_seen.md `## in place`; her copy wins in OWUI, so a ledger that rebuilds
# words passes her own line, or reads the exact words from her eyes and checks them against `line`)
SHIPPED_LINE = '‹ a picture {user} shared here, as you saw it then: {note} ›'


def sha12(text: Any) -> str:
    return hashlib.sha256(str(text if text is not None else '').encode('utf-8', 'surrogatepass')).hexdigest()[:12]


# ── her events ──────────────────────────────────────────────────────────────────────────────────────────────────────
def event(msg: str, did: str, by: str = 'lily', pic: Optional[str] = None, at: Optional[float] = None) -> dict:
    """one event, checked · raises ValueError on a shape that isn't one"""
    if did not in DIDS or by not in BY:
        raise ValueError(f'an event is one of {DIDS} by {BY}')
    if did in ('forget', 'bring_back', 'faded') and not (isinstance(msg, str) and msg):
        raise ValueError(f'{did} names a message')
    out = {'at': round(float(at), 3) if at is not None else None, 'msg': msg or None, 'did': did, 'by': by}
    if pic:
        out['pic'] = str(pic)
    return out


def hands_of(events: Any) -> dict:
    """her events replayed in order → {pictures: {(msg, pic): forget | bring_back}, aside: {msg}, faded: {(msg, pic)},
    pinned: True | False | None (None: no pin event yet)} · the last word on each thing wins"""
    pictures: dict = {}
    aside: set = set()
    faded: set = set()
    pinned = None
    for e in events if isinstance(events, list) else []:
        if not isinstance(e, dict):
            continue
        did, msg, pic = e.get('did'), e.get('msg'), e.get('pic')
        if did in ('pin', 'unpin'):
            pinned = did == 'pin'
        elif not isinstance(msg, str) or not msg:
            continue
        elif did == 'faded' and pic:
            faded.add((msg, str(pic)))
        elif did in ('forget', 'bring_back') and pic:
            pictures[(msg, str(pic))] = did
        elif did == 'forget':
            aside.add(msg)
        elif did == 'bring_back':
            aside.discard(msg)
    return {'pictures': pictures, 'aside': aside, 'faded': faded, 'pinned': pinned}


# ── one picture's form for the next reply ───────────────────────────────────────────────────────────────────────────
def form_of(*, hand: Optional[str], newest: bool, replies_after: int, has_note: bool, expire: bool, after: int,
            pinned: bool) -> tuple[str, str]:
    """(form, why) · her hand first (forget → her note, or nothing when no note exists · bring_back → whole), then the
    chat's pin, then the newest message she sent (a picture rides until Petal has replied to it), then her setting:
    fading on and `after` replies of Petal's past it → her note, once the note is written"""
    if hand == 'forget':
        return ('note', 'forgot') if has_note else ('none', 'forgot')
    if hand == 'bring_back':
        return 'whole', 'back'
    if pinned:
        return 'whole', 'pinned'
    if newest:
        return 'whole', 'newest'
    if not expire:
        return 'whole', 'off'
    if replies_after < max(1, int(after)):
        return 'whole', 'riding'
    if not has_note:
        return 'whole', 'waiting'
    return 'note', 'faded'


# ── the stamp ───────────────────────────────────────────────────────────────────────────────────────────────────────
def stamp(pictures: Iterable[dict], aside: Iterable[str], pinned: bool, at: float) -> dict:
    """the reply's stamp, at generation (OWUI writes it once on the reply it answers)"""
    rows = []
    for p in pictures:
        row = {'msg': str(p['msg']), 'sha12': str(p['sha12']), 'as': p['as'] if p.get('as') in FORMS else 'whole'}
        if row['as'] == 'note' and p.get('line'):
            row['line'] = str(p['line'])
        rows.append(row)
    return {'v': VERSION, 'at': round(float(at), 3), 'pictures': rows, 'aside': sorted({str(m) for m in aside if m}),
            'pinned': bool(pinned)}


def core(held: Any) -> Optional[dict]:
    """what two replies must share to be compared: the same pictures in the same form, the same messages set aside
    (time, the pin and the in-place words left out) · None for a reply that holds no stamp"""
    if not isinstance(held, dict):
        return None
    pics = sorted(
        (str(p.get('msg')), str(p.get('sha12')), p.get('as') if p.get('as') in FORMS else 'whole')
        for p in held.get('pictures') or [] if isinstance(p, dict)
    )
    return {'pictures': [list(p) for p in pics], 'aside': sorted({str(m) for m in held.get('aside') or [] if m})}


def holds_anything(held: Any) -> bool:
    c = core(held)
    return bool(c and (c['pictures'] or c['aside']))


def held_sha(held: Any) -> Optional[str]:
    c = core(held)
    if c is None:
        return None
    return hashlib.sha256(json.dumps(c, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def parity(a: Any, b: Any) -> Optional[str]:
    """two siblings' stamps → 'same' (they held the same things) · 'held_mismatch' (a picture's form, a picture, or
    the set-aside messages differ: kept, flagged, left out of training by default) · None (a side holds no stamp:
    older than A59, this axis says nothing)"""
    ca, cb = core(a), core(b)
    if ca is None or cb is None:
        return None
    return 'same' if ca == cb else 'held_mismatch'


def trains_by_default(parity_value: Optional[str]) -> bool:
    """flags, never cuts: a held_mismatch pair is kept and named, and trains only when asked"""
    return parity_value != 'held_mismatch'


def counts(held: Any) -> dict:
    """numbers for the mirror: pictures whole · as notes · absent · messages set aside"""
    out = {'whole': 0, 'note': 0, 'none': 0, 'aside': 0}
    if isinstance(held, dict):
        for p in held.get('pictures') or []:
            if isinstance(p, dict) and p.get('as') in FORMS:
                out[p['as']] += 1
        out['aside'] = len(held.get('aside') or [])
    return out


# ── her input, as she received it (training rebuilds this, never the chat's present state) ─────────────────────────
def _raster(content_type: Any) -> bool:
    """a picture that decodes as a bitmap (an SVG is words: OWUI never sends it as a picture)"""
    base = str(content_type or '').split(';')[0].strip().lower()
    return base.startswith('image/') and base != 'image/svg+xml'


def _images(message: dict) -> list:
    """a stored message's pictures, in the order OWUI sends them"""
    return [f for f in message.get('files') or []
            if isinstance(f, dict) and f.get('url') and (f.get('type') == 'image' or _raster(f.get('content_type')))]


def default_line(note: str, n: int, user: str = 'her') -> str:
    return SHIPPED_LINE.replace('{user}', user).replace('{note}', note).replace('{n}', str(n))


def received(branch: list, held: Any, notes_by_msg: Optional[dict] = None,
             line: Optional[Callable[[str, int, str], str]] = None, answering: Optional[str] = None) -> tuple[list, dict]:
    """the reply's input rebuilt from the stored branch (oldest first, up to the message it answered) and its stamp:
    messages set aside are absent (never the one it answered), a picture held as her note becomes the in-place line,
    a whole picture stays a picture, a forgotten one with no note is absent · → (messages, report) · report names
    {pictures, notes, absent, aside, line_checked, line_mismatch, unknown}: a note missing from `notes_by_msg` or
    words that don't match the stamp's `line` are counted, never guessed (a ledger holds such an example back)"""
    notes_by_msg = notes_by_msg or {}
    line = line or (lambda note, n, msg_id: default_line(note, n))
    report = {'pictures': 0, 'notes': 0, 'absent': 0, 'aside': 0, 'line_checked': 0, 'line_mismatch': 0, 'unknown': 0}
    forms = {}
    aside = set()
    if isinstance(held, dict):
        for p in held.get('pictures') or []:
            if isinstance(p, dict):
                forms[(str(p.get('msg')), str(p.get('sha12')))] = p
        aside = {str(m) for m in held.get('aside') or []}
    last_user = answering or next((m.get('id') for m in reversed(branch) if isinstance(m, dict) and m.get('role') == 'user'), None)
    out = []
    for m in branch:
        if not isinstance(m, dict):
            continue
        mid = str(m.get('id'))
        if mid in aside and mid != str(last_user):
            report['aside'] += 1
            continue
        text = m.get('content') if isinstance(m.get('content'), str) else ''
        pics = _images(m) if m.get('role') == 'user' else []
        if not pics:
            out.append({'role': m.get('role'), 'content': text})
            continue
        parts = [{'type': 'text', 'text': text}]
        for n, f in enumerate(pics, 1):
            key = (mid, sha12(f['url']))
            p = forms.get(key)
            form = p.get('as') if isinstance(p, dict) else ('whole' if isinstance(held, dict) else None)
            if form is None:
                report['unknown'] += 1
                form = 'whole'
            if form == 'whole':
                report['pictures'] += 1
                parts.append({'type': 'image_url', 'image_url': {'url': f['url']}})
            elif form == 'note':
                note = (notes_by_msg.get(mid) or {}).get(key[1])
                if not note:
                    report['unknown'] += 1
                    continue
                words = line(note, n, mid)
                if p.get('line'):
                    report['line_checked'] += 1
                    if sha12(words) != p['line']:
                        report['line_mismatch'] += 1
                report['notes'] += 1
                parts.append({'type': 'text', 'text': words})
            else:
                report['absent'] += 1
        out.append({'role': 'user', 'content': parts})
    return out, report


# ── self-test ───────────────────────────────────────────────────────────────────────────────────────────────────────
def _selftest() -> int:
    ok = 0

    def check(cond, what):
        nonlocal ok
        if not cond:
            raise SystemExit(f'✗ {what}')
        ok += 1

    ev = [event('u1', 'forget', pic='aaa', at=1), event('u1', 'bring_back', pic='aaa', at=2), event('u2', 'forget', at=3),
          event('', 'pin', at=4), event('u3', 'forget', pic='bbb', at=5)]
    h = hands_of(ev)
    check(h['pictures'] == {('u1', 'aaa'): 'bring_back', ('u3', 'bbb'): 'forget'}, 'the last word on a picture wins')
    check(h['aside'] == {'u2'} and h['pinned'] is True, 'aside and pin replayed')
    check(form_of(hand=None, newest=True, replies_after=0, has_note=True, expire=True, after=1, pinned=False)[0] == 'whole',
          'the newest picture rides whole')
    check(form_of(hand=None, newest=False, replies_after=1, has_note=True, expire=True, after=1, pinned=False) == ('note', 'faded'),
          'after her reply, her note')
    check(form_of(hand=None, newest=False, replies_after=1, has_note=False, expire=True, after=1, pinned=False) == ('whole', 'waiting'),
          'no note yet: whole')
    check(form_of(hand='forget', newest=True, replies_after=0, has_note=False, expire=False, after=1, pinned=True) == ('none', 'forgot'),
          'her forget wins over everything')
    s1 = stamp([{'msg': 'u1', 'sha12': 'aaa', 'as': 'note', 'line': 'x'}], ['u2'], False, 10)
    s2 = stamp([{'msg': 'u1', 'sha12': 'aaa', 'as': 'note'}], ['u2'], True, 99)
    s3 = stamp([{'msg': 'u1', 'sha12': 'aaa', 'as': 'whole'}], ['u2'], False, 10)
    check(parity(s1, s2) == 'same', 'time, pin and words left out of parity')
    check(parity(s1, s3) == 'held_mismatch' and not trains_by_default('held_mismatch'), 'a different form is a mismatch')
    check(parity(s1, None) is None and trains_by_default(None), 'an unstamped side says nothing')
    branch = [{'id': 'u1', 'role': 'user', 'content': 'look', 'files': [{'type': 'image', 'url': 'f1'}]},
              {'id': 'a1', 'role': 'assistant', 'content': 'seen'},
              {'id': 'u2', 'role': 'user', 'content': 'draft'},
              {'id': 'a2', 'role': 'assistant', 'content': 'hm'},
              {'id': 'u3', 'role': 'user', 'content': 'now'}]
    held = stamp([{'msg': 'u1', 'sha12': sha12('f1'), 'as': 'note', 'line': sha12(default_line('a rose', 1))}], ['u2'], False, 1)
    check(_images({'files': [{'url': 'a', 'content_type': 'image/svg+xml'}, {'url': 'b', 'content_type': 'image/png; q=1'},
                             {'url': 'c', 'type': 'image'}, {'content_type': 'image/png'}]}) == [
        {'url': 'b', 'content_type': 'image/png; q=1'}, {'url': 'c', 'type': 'image'}], 'pictures as OWUI counts them (never an SVG)')
    msgs, rep = received(branch, held, {'u1': {sha12('f1'): 'a rose'}})
    check([m['role'] for m in msgs] == ['user', 'assistant', 'assistant', 'user'], 'set-aside messages are absent')
    check(msgs[0]['content'][1] == {'type': 'text', 'text': default_line('a rose', 1)}, 'her note stands in the picture')
    check(rep['line_checked'] == 1 and rep['line_mismatch'] == 0 and rep['aside'] == 1, 'the words match the stamp')
    print(f'✓ petal_held_core · {ok} checks')
    return 0


if __name__ == '__main__':
    raise SystemExit(_selftest())

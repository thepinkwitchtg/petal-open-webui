"""
🌸 petal hush words (A52) · hush's prompting lives in the Petal Hush filter's valves, so she writes it from her phone

the hush block (routers/tasks.py) asks here for the words of each moment:

  open · reply · linger · open_linger  the asks for her line (a new chat · after a reply · a quiet chat · a quiet new chat)
  thumb                                the whisper after her thumb (HUSH-THUMB): read only when her filter holds the valve,
                                       else her thanks-ask.md (utils/petal_hush_thumb.py)
  pin · pulse                          the notes that ride on her next message (the whisper she answered · how she wrote)
  facts                                her lines for what hush knows right now (her voice reading · a pick open)
  avoid · again                        the fresh-words tail · the second ask, shorter (the guard's ask mode only)
  length_guard                         off (the default since A53: never cut while it fits the grown field) · measure · ask (§11.10)

her md wins (§11.10):
  · the Petal Hush filter (known among her functions by `PETAL_HUSH_FILTER = True`): its saved valves over its own seed,
    and the seed reads her petal-lenses/ files first, so installing it changes no prompt until she edits one
  · "" (an emptied valve) stays silent: no line for that moment, no note, no tail, never a fallback to other words
  · no filter installed: her petal-lenses/ files, then the fork's old words (a bridge until Petal Hush is installed)

facts come only through slots, never a sentence of instruction:
  {{LISTENING}} (+ _STATE · _AT · _VOICE)   her voice reading one of Petal's replies to her, right now
  {{PICK}} (+ _STATE · _SIDE)               a pick open in front of her (on her phone: which side she's on)
  {{FACTS}}                                  where her facts lines go (else they join the end, when there's a fact)
  [[ … ]]                                    a part that disappears when a slot inside it is empty

nothing is written anywhere; logs and debug carry numbers and names only.
"""

from __future__ import annotations

import logging
import re
import time

log = logging.getLogger(__name__)

FILTER_MARK = 'PETAL_HUSH_FILTER = True'
WORDS = ('open', 'reply', 'linger', 'open_linger', 'pin', 'pulse', 'facts', 'avoid', 'again',
         'thumb')  # ✍🏻 HUSH-THUMB · her thumb's whisper, when her filter holds that valve (else her thanks-ask.md)
TTL_S = 10.0
_cache: dict = {'at': -1e9, 'got': None}

OPTIONAL = re.compile(r'\[\[(.*?)\]\]', re.S)
SLOT = re.compile(r'\{\{([A-Z_]+)\}\}')
FACT_SLOTS = ('LISTENING', 'LISTENING_STATE', 'LISTENING_AT', 'LISTENING_VOICE', 'PICK', 'PICK_STATE', 'PICK_SIDE')


async def words(app) -> dict:
    """{installed, values: {name: str | None}, from: {name: label}, length_guard} · values[name] is None when no filter
    holds that word (the hush block then reads her lens, then its bridge) · cached a few seconds"""
    now = time.monotonic()
    if _cache['got'] is not None and now - _cache['at'] < TTL_S:
        return _cache['got']
    got = {'installed': False, 'values': {w: None for w in WORDS}, 'from': {}, 'length_guard': None, 'id': None}
    try:
        from types import SimpleNamespace

        from open_webui.models.functions import Functions
        from open_webui.utils.plugin import get_function_module_from_cache

        for fn in await Functions.get_functions_by_type('filter'):
            if FILTER_MARK not in (fn.content or ''):
                continue
            module, _, _ = await get_function_module_from_cache(SimpleNamespace(app=app), fn.id, function=fn)
            saved = await Functions.get_function_valves_by_id(fn.id) or {}
            v = module.Valves(**saved)
            seeded = getattr(module, 'SEED_FROM', {}) or {}
            for w in WORDS:
                value = getattr(v, w, None)
                got['values'][w] = value if isinstance(value, str) else None
                got['from'][w] = (
                    'Petal Hush · yours'
                    if saved.get(w) is not None
                    else f'Petal Hush · seed ({seeded[w]})'
                    if seeded.get(w)
                    else 'Petal Hush · seed'
                )
            got.update(installed=True, length_guard=getattr(v, 'length_guard', None), id=fn.id)
            break
    except Exception as e:  # her functions unreadable: her lenses and the bridge carry hush, said in the log
        log.info('🌸 petal hush: the Petal Hush filter could not be read (%s)', e.__class__.__name__)
    _cache.update(at=now, got=got)
    return got


def forget() -> None:
    """the next ask reads her valves again (tests, or right after she saved them)"""
    _cache.update(at=-1e9, got=None)


# ── facts, by slot ──────────────────────────────────────────────────────────────────────────────────────────────────
def _int(value, lo=0, hi=10_000):
    try:
        n = int(float(value))
    except (TypeError, ValueError):
        return None
    return n if lo <= n <= hi else None


def _name(value) -> str:
    s = re.sub(r'[\x00-\x1f\x7f{}\[\]<>]+', ' ', str(value or '')).strip()
    return s[:40]


def facts(form_data: dict | None, leaf: str | None = None) -> tuple[dict, dict]:
    """(values, stats) · what hush knows right now, as facts (never a sentence of instruction):
    listening  her voice reading one of Petal's replies to her (the page reads its one voice thread)
    pick       two of Petal's replies open in front of her, waiting for her 💗 (on her phone: which side she's on)
    every value is "" when there's nothing to tell, so a [[part]] around it disappears"""
    fd = form_data if isinstance(form_data, dict) else {}
    values = {k: '' for k in FACT_SLOTS}
    stats: dict = {}
    hear = fd.get('listening') if isinstance(fd.get('listening'), dict) else None
    if hear and hear.get('state') in ('playing', 'paused', 'loading'):
        state = 'paused' if hear.get('state') == 'paused' else 'playing'
        idx, of = _int(hear.get('idx')), _int(hear.get('of'), 1)
        mid = str(hear.get('message_id') or '')
        which = 'your last reply' if leaf and mid == leaf else 'a reply of yours' if mid else 'your words'
        at = f'sentence {idx + 1} of {of}' if idx is not None and of and idx < of else ''
        voice = _name(hear.get('voice'))
        values.update(
            LISTENING_STATE=state,
            LISTENING_AT=at,
            LISTENING_VOICE=voice,
            LISTENING=' · '.join(
                p for p in (('your voice reading ' if state == 'playing' else 'your voice paused on ') + which, at,
                            f'in {voice}' if voice else '') if p
            ),
        )
        stats['listening'] = state
    pick = fd.get('pick') if isinstance(fd.get('pick'), dict) else None
    if pick and pick.get('open') is True:
        state = pick.get('state') if pick.get('state') in ('arriving', 'typing', 'ready', 'dead') else 'ready'
        side = _int(pick.get('side'), 1, 2) if pick.get('phone') is True else None
        side_word = {1: 'the first', 2: 'the second'}.get(side, '')
        said = {
            'arriving': 'two replies of yours on their way side by side',
            'typing': 'two replies of yours writing themselves side by side',
            'ready': 'two replies of yours side by side, waiting for her to pick one',
            'dead': 'two replies of yours side by side, one of them stopped before its end',
        }[state]
        values.update(
            PICK_STATE=state,
            PICK_SIDE=side_word,
            PICK=said + (f' · she is reading {side_word}' if side_word else ''),
        )
        stats['pick'] = state + (f'·side {side}' if side else '')
    return values, stats


# ── her words, composed ─────────────────────────────────────────────────────────────────────────────────────────────
def optional(template: str, values: dict) -> str:
    """[[ … ]]: a part that disappears when a slot inside it is empty (or unknown here), kept without its brackets
    otherwise · parts with no slot of ours are kept as written"""

    def one(m: re.Match) -> str:
        inner = m.group(1)
        slots = SLOT.findall(inner)
        ours = [s for s in slots if s in values]
        if ours and any(str(values.get(s) or '').strip() == '' for s in ours):
            return ''
        return inner

    return OPTIONAL.sub(one, template or '')


def with_facts(template: str, facts_words: str | None, values: dict) -> tuple[str, bool]:
    """her facts lines where she put {{FACTS}} (else at the end, after a blank line, when one of them has a fact) ·
    an emptied facts valve stays silent (her {{FACTS}} becomes nothing) · → (template, placed)"""
    text = optional(facts_words or '', values).strip() if isinstance(facts_words, str) else ''
    if text and not any(str(values.get(s) or '').strip() for s in SLOT.findall(text) if s in values):
        text = ''  # her lines name no fact that's true right now: nothing to tell
    if '{{FACTS}}' in (template or ''):
        return template.replace('{{FACTS}}', text), bool(text)
    if text:
        return f'{template.rstrip()}\n\n{text}', True
    return template, False


def compose(template: str, facts_words: str | None, values: dict) -> tuple[str, dict]:
    """her template with her facts placed and every [[part]] decided (the caller fills the slots, as before)"""
    template, placed = with_facts(template, facts_words, values)
    return optional(template, values), {'facts': 'placed' if placed else 'none'}

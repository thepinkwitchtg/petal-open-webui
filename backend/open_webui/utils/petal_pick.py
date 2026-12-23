"""
petal_pick 🍒 — two replies, one frame (slice A29 · the pair generator).

some of her turns ask her to pick between two replies, so preference pairs are born from real use. the page
asks (`"petal_pick": true` beside two `message_ids` for one model, both children of her message); this module
says whether the turn may be a pick, and serves it.

- **one frame.** the first reply's task builds the request once (filters, enrichers, states, the system
  prompt, her state lines) and hands a copy to the second's, so both siblings share the exact served stamp
  (L sees `same_frame: true`) and nothing upstream of the send runs twice
- **two sends, independent sampling.** both go to vLLM at once (it batches them). the first is sent exactly
  as built; the second samples on its own seed (hers + 1 when her params set one, else a fresh one), so the
  two requests never share a hash and the wellspring keeps them apart. `dress()` is the one place siblings
  differ: A30 makes them differ in `vllm_xargs.petal_steer` with one line (its `steer=`)
- **the second reply never acts.** its tool calls stay unrun (no memory, note, subagent or question twice);
  the page offers no pick when either reply reached for a tool
- each reply carries its pick record `petal_pick: {pair, slot, seed, pull, frame_sha, baseline[, arm]}` (pull = the
  `petal_steer` it was sent with, or null), on the message and in the 👁 record; downstream filters can read
  it in `__metadata__` (`slot` 0 is the first reply)
- **equal frames (A29b).** the frame is the first reply's *final* request, the bytes about to leave for vLLM
  (every inlet, enricher, state, file, variable and the rendered system prompt, its clock included): the
  second reply sends a deep copy of exactly that, with only its seed (and, for A30, its pull) its own.
  `frame_sha` is each request's sha256 minus those two; the page offers the pick only when both match
- **arms (A30).** 1 in her N picks (Settings → 🌸 Petal, 1 in 3 by default) is an arm: both siblings come from the
  one frame, one goes unsteered (chat's baseline, 0), the other under her pull, the side drawn. its strength
  (A30b) is no longer drawn from a set: the strength search finds it (utils/petal_arms.py: stochastic bisection on
  her picks, steered vs unsteered, inside [0, 0.5] and the card's range). the pull's name is read on her shelf
  (utils/petal_shelf.py, the 💗 filter's door): a ready blend → `{"blend": slug, "strength": s}`, a ♡'d string →
  `{"strings": {id: s}, "strength": 1}` inside its card's range, tagged with the steered reply's id (vLLM notes
  the pin at `<notes>/seen/<tag>.pin.json`). anything else → no arm, a plain pick, and the page's console says
  why. `frame_sha` stays equal (the pull is not part of the frame). each record carries
  `arm: {name, kind, id, strength, steered[, tag, asked]}` (strength 0 on the unsteered side), blind on the page
  until her 💗
- everything the first reply was shown while its frame was built is shown under the second one too, keyed to
  its own id: every chip and citation it received (any filter's, retrieval's), the 9.4 chips that ride in
  `metadata['petal_chips']`, its files, embeds and statuses. neither reply looks more attuned than the
  other before she reads them (a visible frame biases her pick)
- **refused** (the second placeholder is dropped before it exists; the page goes on with one reply): temp
  chats, internal and subagent turns, 🧪 tries, no live page, a continue or a guided regeneration, agents,
  direct connections, models served by anything but an OpenAI-style connection, code interpreter or image
  generation on, anything but two fresh ids for one model
- **🌕 the fusion check (A34)** asks through this module too: its one decider sits in `FUSION_ASK`, beside
  `OFFERS`, asked through `ask_fusion` (utils/petal_fusion.py holds the v1 rate and the rails)
- **a side that didn't finish (A52)** is written again from its own frame, so the pair stays fair: the frame stays in
  reach for `KEEP_S` after it was served (`KEPT`), and after that (an OWUI restart) her eyes keep the exact request
  each side was sent (petal-eyes): the dead side's own, or its sibling's with the dead side's seed and pull.
  `again()` says yes (and builds that frame) or why not; the side written again never acts (`holds_tools`) and its
  record says `again: true`. when nothing can rebuild its frame, she keeps the other side instead (no pair recorded)
- **the baseline each side played (A54)** rides beside its arm, on both sides: `baseline {blend|string, strength}`
  (a string's strength as played, s × k; `{strength: 0}` when nothing pulls). a plain pick plays its frame's pull,
  the same on both sides; an arm replaces it, so both read 0 and the pull it replaced rides as `replaced`. stamped at
  the dress from what every inlet built, then again at the send from the real request (`baseline_of`,
  `played_baseline`); the feedback row of each side carries the same object. records keep objects; the wire keeps
  `petal_steer` a JSON string (`wire_steer`)
- **the moment chooses what an arm tries (A60)**: the decision service on her rig (utils/petal_decide.py) is asked for
  the strength, with her latest message and the turns before it; the global search chooses only while it's away or
  slow (said once, in the log). **0 is a full answer**: home, both sides plain, the arm kept (its record says 0 on
  both sides, no tag: nothing pulled). every arm records who chose (`by`: the service's word, else `moment` ·
  `search`), and a check carries `decision_id` + `check: true` (her 💗 tells it, routers/petal_thumbs.py). the
  search still learns from every arm that pulled (≥ its smallest try, whoever chose), never from home
- **what every reply wore (A60)**: `petal_wore {strength, by[, string | blend, strings, unread]}`, read from the
  reply's first request at the send (`wore`, `baseline_of`'s shape), stamped once on the reply (a continued reply
  keeps its first), shown as a quiet mark under her name on the page · `by`: the arm's chooser on its pulled side ·
  `none` on its plain side · `filter` for a pull any filter set (the 💗 slider…) · `none` when nothing pulled.
  normal replies wear exactly what they wore before A60: the moment chooses only what an arm tries
- **picks without heartstrings (A-ECHO · her setting, on by default while she harvests)**: the page asks with
  `petal_pick_bare` (absent = bare). a bare pick draws no arm (the search, the moment and the shelf are never asked)
  and both sides go with no pull at all: every `petal_steer` and short-way key any inlet set (the 💗 slider, anything
  that sets chat's strength through a filter) is taken off at the dress, so every pick is a plain valid pair. each record says
  `bare: true`; its baseline reads `{strength: 0}`, and a pull it set down rides beside it as `set_down`. normal
  replies keep wearing what she wears (a switch, never a removal) · off: today's picks, the ledger's steered stamp
  keeps those out of DPO unless her heartstrings mode
"""

import asyncio
import copy
import hashlib
import json
import logging
import random
import time
import weakref
from typing import Any

from open_webui.utils import petal_arms, petal_decide, petal_fusion, petal_shelf
from open_webui.utils.chat_id import is_saved_chat_id

log = logging.getLogger(__name__)

# 🍒 A60 · who chose what a reply wore (an arm's `by`, a reply's `petal_wore.by`) · the decision service's own word
# (petal_decide.BY_ASKED, or the word its answer gives) stands beside these
BY_SEARCH, BY_FILTER, BY_NONE = 'search', 'filter', 'none'
WORE = 'petal_wore'  # each reply's stamp: the pull it wore, and who chose it

# what the second reply's tool call says instead of running
HELD = '🍒 a pick sibling never acts: this tool call was not run, so this reply stays a plain sibling'
OWN = ('message_id', 'run_id', 'petal_pick', 'chat_context', WORE,
       'petal_replay')  # what each sibling keeps of its own (A60: its stamp · A62: its seed and its request's sha)
# plain data in the metadata each sibling holds its own copy of (its rounds never reach the other's)
PLAIN = (
    'variables',
    'files',
    'features',
    'params',
    'chat_variables',
    'user_message',
    'petal_eyes_parts',
    'initial_output',
    'petal_footnote',
    'petal_state',
    'petal_chips',
    'petal_held',  # 🖐️ A59 · what she held for the turn: both siblings carry it, each its own copy
)
SHOWN = ('statusHistory', 'sources', 'files', 'embeds')  # what a reply is shown, as the chat keeps it
SERVE_WAIT_S = 120  # the second reply waits this long for the first one's request (it takes milliseconds)
# vLLM's short way to ask for a pull: merged into any `petal_steer`, so an arm clears them on both sides
SHORT_PULL = ('petal_blend', 'petal_strength', 'petal_layer', 'petal_tag')
FRAMES: 'weakref.WeakValueDictionary[str, Frame]' = weakref.WeakValueDictionary()  # live frames, by first id
_KEEP = object()
# 🍒 A52 · a served frame stays in reach this long (a side that didn't finish can be written again from it)
KEEP_S = 1800
KEEP_MAX = 32
KEPT: dict = {}  # first id → (served at, Frame): strong references, oldest first


def refusal(
    request: Any,
    *,
    message_ids: list,
    metadata: dict,
    form_data: dict,
    model_item: dict | None = None,
    agent_model: dict | None = None,
) -> str | None:
    """why this turn can't be a pick · None when it can (the page asked, and nothing here says no)."""
    try:
        return _shape_refusal(message_ids, metadata) or _turn_refusal(
            request, message_ids, metadata, form_data, model_item, agent_model
        )
    except Exception as e:  # a question about a pick never costs her the message
        log.warning(f'🍒 petal pick: refused on an error ({e!r})')
        return 'could not tell'


def _shape_refusal(message_ids: list, metadata: dict) -> str | None:
    """two fresh replies from one model, in a saved chat with a live page."""
    if not isinstance(message_ids, list) or len(message_ids) != 2:
        return 'a pick is two replies'
    ids = [entry.get('message_id') if isinstance(entry, dict) else None for entry in message_ids]
    if not all(isinstance(i, str) and i for i in ids) or ids[0] == ids[1]:
        return 'a pick needs two fresh reply ids'
    if message_ids[0].get('model_id') != message_ids[1].get('model_id'):
        return 'both replies come from one model'
    if not is_saved_chat_id(metadata.get('chat_id')):
        return 'temporary chats never pick'
    if not metadata.get('session_id'):
        return 'no live page to show the pair'
    return None


def _turn_refusal(
    request: Any,
    message_ids: list,
    metadata: dict,
    form_data: dict,
    model_item: dict | None,
    agent_model: dict | None,
) -> str | None:
    """her own fresh turn, nothing that would act twice."""
    if metadata.get('internal') or getattr(getattr(request, 'state', None), 'internal', False) is True:
        return 'internal turns never pick'
    user_message = metadata.get('user_message') or {}
    meta = user_message.get('meta') if isinstance(user_message, dict) else None
    if metadata.get('petal_turn') or (isinstance(meta, dict) and meta.get('internal') is True):
        return 'subagent and internal turns never pick'
    headers = getattr(request, 'headers', None) or {}
    if headers.get('x-petal-try') is not None or str(headers.get('user-agent') or '').startswith('petal-'):
        return '🧪 tries and workers never pick'
    if metadata.get('assistant_message_id') or metadata.get('regeneration_message_id'):
        return 'a continue or a guided regeneration never picks'
    if agent_model is not None or str(message_ids[0].get('model_id') or '').startswith('agent:'):
        return 'agents never pick'
    if (model_item or {}).get('direct'):
        return 'direct connections never pick'
    if (model_item or {}).get('pipe') or (model_item or {}).get('owned_by') in ('ollama', 'arena'):
        return 'only an OpenAI-style connection serves a pick'
    features = form_data.get('features') or {}
    if isinstance(features, dict) and (features.get('code_interpreter') or features.get('image_generation')):
        return 'code interpreter and image generation would act twice'
    return None


def holds_tools(metadata: dict | None) -> bool:
    """the second reply of a pick never acts: its tool calls stay unrun (A52: nor does a side written again)."""
    pick = metadata.get('petal_pick') if isinstance(metadata, dict) else None
    return isinstance(pick, dict) and (pick.get('slot') == 1 or pick.get('again') is True)


def takes_frame(metadata: dict | None) -> bool:
    """this reply is served a frame built before it (the pick's second reply, or a side written again: A52)"""
    return holds_tools(metadata)


async def keep_first(chat_id: str, pair: list) -> str:
    """the first reply stays active: inserting the turn made the last placeholder current."""
    from open_webui.models.chats import Chats

    try:
        await Chats.update_chat_by_id(chat_id, {'history': {'currentId': pair[0], 'messages': {}}}, touch=False)
    except Exception as e:
        log.warning(f'🍒 petal pick: the first reply could not be kept current ({e!r})')
    return pair[0]


def _quiet(future: asyncio.Future) -> None:
    if not future.cancelled():
        future.exception()  # read once, so a frame nobody waited on never warns


def _copied(value: Any) -> Any:
    try:
        return copy.deepcopy(value)
    except Exception:  # not plain data after all: shared as it is
        return value


def _own_copy(metadata: dict) -> dict:
    meta = {**metadata}
    for key in PLAIN:
        if key in meta:
            meta[key] = _copied(meta[key])
    return meta


class Frame:
    """what the first reply's task builds once, handed to the second's: its metadata and body after every
    inlet (`offer`), then its final request at the send (`sent`). an arm (A30) says which sibling is pulled."""

    def __init__(self, pair: list, arm: dict | None = None, bare: bool = False):
        self.pair = list(pair)
        self.bare = bare is True  # 🍒 A-ECHO · both sides go with no pull at all (no arm is ever drawn for it)
        # an arm pulls one side (its steer), or stays home at 0 (A60: the moment said 0, both sides plain)
        ok = isinstance(arm, dict) and arm.get('side') in (0, 1) and (arm.get('steer') or arm.get('home') is True)
        self.arm = arm if ok and not self.bare else None
        loop = asyncio.get_running_loop()
        self._ready: asyncio.Future = loop.create_future()
        self._served: asyncio.Future = loop.create_future()
        for future in (self._ready, self._served):
            future.add_done_callback(_quiet)
        FRAMES[self.pair[0]] = self

    @property
    def served(self) -> bool:
        return self._served.done()

    def record_for(self, slot: int) -> dict:
        """what a sibling's pick record says of the arm: its pull's name, kind and id, its own strength (0 on the
        unsteered side), whether it's the steered one, and (that one, when it pulled) its tag · who chose the strength
        (`by`, A60) and, for a check, its `decision_id` + `check: true`, on both sides · {} for a plain pick ·
        {bare: true} for a bare one (A-ECHO)."""
        if getattr(self, 'bare', False):
            return {'bare': True}
        if not self.arm:
            return {}
        what, steered = self.arm.get('what') or {}, slot == self.arm['side']
        rec = {
            'name': what.get('name'),
            'kind': what.get('kind'),
            'id': what.get('id'),
            'strength': what.get('strength') if steered else 0,
            'steered': steered,
            'by': self.arm.get('by') or BY_SEARCH,
        }
        if steered:
            if self.arm.get('steer'):  # home pulls nothing: no tag, no pin note to prove
                rec['tag'] = self.pair[slot]
            if 'asked' in what:
                rec['asked'] = what['asked']
        if self.arm.get('decision_id'):
            rec['decision_id'] = self.arm['decision_id']
        if self.arm.get('check') is True:
            rec['check'] = True
        return {'arm': rec}

    def steer_for(self, metadata: dict | None) -> Any:
        """a sibling's pull at the send: as its frame built it (a plain pick), the arm's (its steered side, tagged
        with its own id), or none at all (its other side: chat's baseline, 0 · both sides of an arm at home · both
        sides of a bare pick, A-ECHO: whatever any inlet set is taken off)."""
        pick = metadata.get('petal_pick') if isinstance(metadata, dict) else None
        if getattr(self, 'bare', False) and isinstance(pick, dict) and pick.get('slot') in (0, 1):
            return None
        if not self.arm or not isinstance(pick, dict) or pick.get('slot') not in (0, 1):
            return _KEEP
        if pick['slot'] != self.arm['side'] or not self.arm.get('steer'):
            return None
        return {**copy.deepcopy(self.arm['steer']), 'tag': self.pair[pick['slot']]}

    async def offer(self, form_data: dict, metadata: dict, events: list | None) -> None:
        """the frame as built: every inlet has run (filters, enrichers, states, files, her state lines), and
        what the first reply was shown meanwhile is in the chat."""
        if self._ready.done():
            return
        try:
            body = copy.deepcopy({k: v for k, v in form_data.items() if k != 'metadata'})
            meta = _own_copy(metadata)
            shown = with_chips(await shown_on(metadata), metadata.get('petal_chips'))
            if not self._ready.done():
                self._ready.set_result((body, meta, copy.deepcopy(list(events or [])), shown))
        except Exception as e:  # the first reply never pays for its sibling: only the second one ends
            log.warning(f'🍒 petal pick: the frame could not be copied ({e!r})')
            self.fail(e)

    def sent(self, payload: dict) -> None:
        """the first reply's final request, the bytes about to leave: the frame the second one sends (A52: kept in
        reach a while, so a side that doesn't finish can be written again from it)."""
        if not self._served.done():
            self._served.set_result(copy.deepcopy(payload))
            keep(self)

    def fail(self, error: BaseException) -> None:
        """the first reply ended before its frame was built or sent: the second goes on alone."""
        for future in (self._ready, self._served):
            if not future.done():
                future.set_exception(error)

    async def take(self, mine: dict) -> tuple:
        """the second reply's copy of the frame: the first one's request, its own ids, and what the first one
        was shown (what Petal got is the same for both, so both show it)."""
        body, metadata, events, shown = await asyncio.shield(self._ready)
        # 🍒 A52 · a frame rebuilt from her eyes holds no built metadata: the side's own request metadata stands in
        meta = {**_own_copy(metadata or mine), **{k: mine[k] for k in OWN if k in mine}}
        if meta.get('petal_chips') and mine.get('message_id'):  # the chips it's shown, named for it
            meta['petal_chips'] = _rekeyed(meta['petal_chips'], self.pair[0], mine['message_id'])
        form = {**copy.deepcopy(body), 'metadata': meta}
        await echo_shown(shown, self.pair, meta)
        return form, meta, copy.deepcopy(events)

    async def copy_for(self, own: dict) -> dict:
        """the first reply's final request for the second, its seed and its pull its own (A52: a frame rebuilt from a
        side's own record is sent exactly as it was, its seed and pull included)."""
        if getattr(self, 'exact', False) and self._served.done() and not self._served.exception():
            return copy.deepcopy(self._served.result())
        try:
            first = await asyncio.wait_for(asyncio.shield(self._served), SERVE_WAIT_S)
        except Exception as e:  # the first one never sent (failed, stopped): this one goes as it built itself
            log.warning(f'🍒 petal pick: the second reply sends its own request ({e!r})')
            return own
        sent = copy.deepcopy(first)
        if 'seed' in own:
            sent['seed'] = own['seed']
        else:
            sent.pop('seed', None)
        pull = _pull(own)
        xargs = dict(sent['vllm_xargs']) if isinstance(sent.get('vllm_xargs'), dict) else {}
        if pull is _KEEP:
            xargs.pop('petal_steer', None)
        else:
            xargs['petal_steer'] = copy.deepcopy(pull)
        if xargs:
            sent['vllm_xargs'] = xargs
        else:
            sent.pop('vllm_xargs', None)
        return sent


def bare_asked(raw: Any) -> bool:
    """🍒 A-ECHO · is this pick bare? her setting rides as `petal_pick_bare`: only an explicit false lets a pick wear
    a pull (an older page that never says is bare, the way her setting starts)"""
    return raw is not False


def arm_rules(raw: Any) -> dict | None:
    """her arms as the page sends them (`petal_arms`: {every, pull}) · None: no arms this turn. (A30's
    `strengths` may still ride along from an older page: the search chooses now, so they are let go.)"""
    if not isinstance(raw, dict):
        return None
    pull, every = raw.get('pull'), raw.get('every')
    if not isinstance(pull, str) or not pull.strip() or len(pull) > 200:
        return None
    if not isinstance(every, int) or isinstance(every, bool) or not 1 <= every <= 100:
        return None
    return {'every': every, 'pull': pull.strip()}


def _top(pull: str) -> tuple[dict | None, str | None]:
    """her pull read on the shelf at its ceiling → ({cap, key, what}, None) · (None, why): no arm"""
    top, top_what, why = petal_shelf.door(pull, petal_arms.CAP)
    if top is None:
        return None, why
    return {'cap': abs(float(top_what['strength'])), 'key': f"{top_what['kind']}:{top_what['id']}", 'what': top_what}, None


def _choose(pull: str, pair: list, side: int, rng: Any, answer: dict | None = None) -> tuple:
    """the arm's pull at the strength it tries: the moment's (A60 · `answer`, from the decision service) or the
    search's, inside its cap read on the shelf (0.5, or where the card ends). 0 is home: no steer, both sides plain.
    a try that pulls (≥ the search's smallest) is remembered until her pick (both ids), so the search learns from it
    whoever chose it · → (steer, what, why, extra {by, decision_id?, check?, home?})"""
    top, why = _top(pull)
    if top is None:
        return None, None, why, {}
    cap, key = top['cap'], top['key']
    if answer is not None:
        value = float(answer['value'])
        m = round(min(cap, value), 3) + 0.0
        extra = {'by': answer.get('by') or petal_decide.BY_ASKED,
                 **{k: answer[k] for k in ('decision_id', 'check') if k in answer}}
    else:
        value, m, extra = None, petal_arms.point(key, cap, rng), {'by': BY_SEARCH}
    if m <= 0:  # home: the moment says nothing pulls here (an arm still, so her pick says whether home was right)
        steer, what = None, {**{k: top['what'].get(k) for k in ('name', 'kind', 'id')}, 'strength': 0}
        extra['home'] = True
    else:
        steer, what, why = petal_shelf.door(pull, m)
        if steer is None:
            return None, None, why, {}
    if value is not None and value > cap + 1e-9:
        what = {**what, 'asked': round(value, 3)}  # the moment asked past her card's end: the card wins
    if m >= petal_arms.MIN_TRY:
        petal_arms.tried(key, cap, m, pair, side, by=extra['by'])
    return steer, what, None, extra


async def draw_arm(raw: Any, pair: list | None, *, user: Any = None, rng: Any = None, metadata: Any = None,
                   moment: dict | None = None) -> tuple[dict | None, str | None]:
    """🍒 A30 · is this pick an arm? 1 in her N: the side drawn, her pull read on the shelf, its strength the
    moment's (A60: the decision service, asked with her latest message and the turns before it) or, while that's away
    or slow, the global search's (A30b). → (arm, why): arm = {side, steer, what, by[, decision_id, check, home]} ·
    why = an arm the roll asked for that couldn't be served (her console says it; the pick goes on plain) · (None,
    None): not an arm this time, nothing says so (a search that chose instead says so in the log only: the pick stays
    blind until her 💗)."""
    rules = arm_rules(raw)
    if not rules or not pair:
        return None, None
    rng = rng or random
    try:
        if rng.random() * rules['every'] >= 1:
            return None, None
        if user is not None and getattr(user, 'role', None) != 'admin':
            return None, "no arm: the shelf is its keeper's (an admin's)"
        side = rng.randrange(2)
        top, why = await asyncio.to_thread(_top, rules['pull'])
        if top is None:
            return None, f'no arm: {why}'
        if moment is None:  # read from the chat only when the service could hear it
            moment = await petal_decide.moment_for(metadata) if petal_decide.where()[0] else {}
        answer = await petal_decide.ask(f"pull:{top['key']}", moment)
        steer, what, why, extra = await asyncio.to_thread(_choose, rules['pull'], list(pair), side, rng, answer)
    except Exception as e:  # an arm never costs her the pick: it goes on plain
        log.warning(f'🍒 petal pick: no arm ({e!r})')
        return None, 'no arm: the shelf could not be read'
    if steer is None and not extra.get('home'):
        return None, f'no arm: {why}'
    return {'side': side, 'steer': steer, 'what': what, **extra}, None


# ── picks that come to her (A30b): the seam a future trigger asks through ────────────────────────────────────
# a trigger is (context) → (bool, why) | None · the fusion check's surprise (its active learning) will be one:
# the moment the system can't tell what she'd want is the moment a pick teaches most. none is built yet.
OFFERS: list = []


def should_offer(context: dict) -> tuple[bool, str]:
    """🍒 A30b · should her next reply in this chat be a pick? asked after each of her turns ends (context:
    user_id, chat_id, message_id: the reply just written); the page arms "next reply" when one says yes, and her
    usual skips still hold (temporary chats, her voice, a call, tools). (False, why) while nothing asks."""
    for trigger in list(OFFERS):
        try:
            got = trigger(context)
        except Exception as e:  # a trigger never costs her the turn
            log.warning(f'🍒 petal pick: an offer trigger failed ({e!r})')
            continue
        if isinstance(got, (tuple, list)) and got and got[0] is True:
            return True, str(got[1] if len(got) > 1 and got[1] else 'a trigger asked')[:200]
    return False, 'nothing asks for a pick yet'


# ── 🌕 the fusion check (A34): one decider, registered here beside OFFERS ────────────────────────────────────
# (context) → (bool, why), asked once a reply is finished (context: utils/petal_fusion.context_for). v1 is her rate,
# aggressive at first and calming as her moons accumulate (petal_fusion.fusion_should_ask). the decision service's
# `offer:fusion` takes this one place in v2 (FUSION_ASK[0] = its client): the page and the routes never change,
# and the rails below hold whoever decides
FUSION_ASK: list = [petal_fusion.fusion_should_ask]


def ask_fusion(context: dict) -> tuple[bool, str]:
    """🌕 A34 · should this finished reply ask her how the fusion is going? the rails first (saved chats only, no
    internal chat or turn, never inside a pick, once a stretch, never in a young stretch), then the one decider."""
    why = petal_fusion.rails(context)
    if why:
        return False, why
    decide = FUSION_ASK[0] if FUSION_ASK else None
    if not callable(decide):
        return False, 'nothing decides the fusion check'
    try:
        got = decide(context)
    except Exception as e:  # a decider never costs her the turn
        log.warning(f'🌕 petal fusion: the decider failed ({e!r})')
        return False, 'the fusion check could not decide'
    if isinstance(got, (tuple, list)) and got:
        said = str(got[1]) if len(got) > 1 and got[1] else ''
        return (True, (said or 'asked')[:200]) if got[0] is True else (False, (said or 'not now')[:200])
    return False, 'not now'


def _pull(payload: dict) -> Any:
    xargs = payload.get('vllm_xargs')
    return xargs['petal_steer'] if isinstance(xargs, dict) and 'petal_steer' in xargs else _KEEP


def _num(v: Any) -> float | None:
    """a strength as vLLM would read it (a number, or a number written as text) · None when it isn't one"""
    if isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        n = float(v)
    elif isinstance(v, str) and v.strip():
        try:
            n = float(v)
        except ValueError:
            return None
    else:
        return None
    return round(n, 4) + 0.0 if n == n and abs(n) != float('inf') else None


def baseline_of(xargs: Any) -> dict:
    """🍒 A54 · the pull a request carries, read the way vLLM plays it: its `petal_steer` (an object, or the JSON
    string the wire carries) with the short way's keys merged over it (`petal_blend` · `petal_strength`).
      a blend           → {"blend": <slug>, "strength": s}
      one ♡ string      → {"string": <id>, "strength": s × k}        (a string's real strength is s × k)
      several strings   → {"string": "<a>+<b>", "strength": the largest by size, "strings": {<id>: s × k, …}}
      nothing pulls     → {"strength": 0}
      can't be read     → {"strength": null, "unread": "petal_steer" | "strength"}
    numbers to 4 places · a pull named at 0 keeps its name (it pulls nothing)."""
    if not isinstance(xargs, dict):
        return {'strength': 0}
    steer: dict = {}
    raw = xargs.get('petal_steer')
    if isinstance(raw, str):
        try:
            raw = json.loads(raw)
        except ValueError:
            return {'strength': None, 'unread': 'petal_steer'}
    if isinstance(raw, dict):
        steer = dict(raw)
    elif raw is not None:
        return {'strength': None, 'unread': 'petal_steer'}
    if 'petal_blend' in xargs:
        steer['blend'] = xargs['petal_blend']
    if 'petal_strength' in xargs:
        steer['strength'] = xargs['petal_strength']
    strings = steer.get('strings')
    if isinstance(strings, dict) and strings:
        k = _num(steer.get('strength', 1))
        if k is None:
            return {'strength': None, 'unread': 'strength'}
        played = {}
        for sid, s in strings.items():
            n = _num(s)
            if n is None:
                return {'strength': None, 'unread': 'strength'}
            played[str(sid)] = round(n * k, 4) + 0.0
        if len(played) == 1:
            ((sid, n),) = played.items()
            return {'string': sid, 'strength': n}
        top = max(played.values(), key=abs)
        return {'string': '+'.join(played), 'strength': top, 'strings': played}
    blend = steer.get('blend')
    if isinstance(blend, str) and blend.strip():
        if 'strength' not in steer:  # the blend's own strength: the request alone can't say it
            return {'blend': blend, 'strength': None, 'unread': 'strength'}
        n = _num(steer.get('strength'))
        if n is None:
            return {'blend': blend, 'strength': None, 'unread': 'strength'}
        return {'blend': blend, 'strength': n}
    return {'strength': 0}


def _set_down(frame_pull: dict) -> dict:
    """🍒 A-ECHO · a bare pick plays no pull: 0 on both sides, and a pull any inlet had set rides beside it"""
    out: dict = {'strength': 0}
    if isinstance(frame_pull, dict) and frame_pull.get('strength') != 0:
        out['set_down'] = copy.deepcopy(frame_pull)
    return out


def _under_arm(frame_pull: dict) -> dict:
    """an arm replaces any pull a filter set (A30): chat's baseline under it is 0 on both sides, and what it replaced
    rides beside it"""
    out: dict = {'strength': 0}
    if isinstance(frame_pull, dict) and frame_pull.get('strength') != 0:
        out['replaced'] = copy.deepcopy(frame_pull)
    return out


def played_baseline(pick: dict, payload: dict) -> dict:
    """🍒 A54 · the baseline a side really sent, read from its final request: what it pulls, unless that pull is its
    arm's (a steered side's pull is the arm's own, never chat's). what an arm replaced (known at the dress) stays."""
    arm = pick.get('arm') if isinstance(pick.get('arm'), dict) else None
    xargs = payload.get('vllm_xargs') if isinstance(payload, dict) else None
    if arm is None:
        out = baseline_of(xargs)
        dressed = pick.get('baseline') if isinstance(pick.get('baseline'), dict) else None
        if pick.get('bare') is True and dressed and 'set_down' in dressed:  # 🍒 A-ECHO · what a bare pick set down
            out['set_down'] = copy.deepcopy(dressed['set_down'])
        return out
    out = {'strength': 0} if arm.get('steered') else baseline_of(xargs)
    dressed = pick.get('baseline') if isinstance(pick.get('baseline'), dict) else None
    if dressed and 'replaced' in dressed:
        out['replaced'] = copy.deepcopy(dressed['replaced'])
    return out


def wore(metadata: Any, payload: Any) -> None:
    """🍒 A60 · what a reply wore, stamped from its first request at the send (routers/openai.py, after `serve`): the
    pull it really sent, read the way vLLM plays it (`baseline_of`: its string or blend and strength, 0 when nothing
    pulls), and who chose it: an arm's chooser on its pulled side (the moment's word, or `search`) · `none` on its
    plain side · `filter` for a pull any filter set · `none` when nothing pulled. filled in place into the reply's own
    `petal_wore` (the router holds a shallow copy of the metadata: the dict itself is shared with the saves), once: a
    later round of the same reply (its tools ran) keeps the first · a request with no such dict (a task, an ask, a
    continued reply) is no reply to stamp."""
    slot = metadata.get(WORE) if isinstance(metadata, dict) else None
    if not isinstance(slot, dict) or slot:
        return
    try:
        base = baseline_of(payload.get('vllm_xargs') if isinstance(payload, dict) else None)
        pick = metadata.get('petal_pick')
        arm = pick.get('arm') if isinstance(pick, dict) and isinstance(pick.get('arm'), dict) else None
        if arm is not None:
            by = (arm.get('by') or BY_SEARCH) if arm.get('steered') is True else BY_NONE
        elif base.get('strength') == 0 and not (base.get('string') or base.get('blend')):
            by = BY_NONE
        else:
            by = BY_FILTER
        slot.update({**base, 'by': by})
    except Exception as e:  # a stamp never costs her the reply
        log.warning(f'🍒 petal pick: what the reply wore went unstamped ({e!r})')


def frame_sha(payload: dict, held: dict | None = None) -> str:
    """a request's sha256 minus what a sibling owns (its seed, its pull): one frame, one sha. 🖐️ A59 · when she held a
    picture or set a message aside, what she held rides in the frame too (petal_held_core.core: the pictures and their
    forms, the messages set aside), so two siblings are one frame only when they held the same things · a turn that
    held nothing special hashes exactly as before."""
    body = {k: v for k, v in payload.items() if k != 'seed'}
    if held is not None:
        from open_webui.utils import petal_held_core

        if petal_held_core.holds_anything(held):
            body['petal_held'] = petal_held_core.core(held)
    xargs = body.get('vllm_xargs')
    if isinstance(xargs, dict):
        xargs = {k: v for k, v in xargs.items() if k != 'petal_steer'}
        if xargs:
            body['vllm_xargs'] = xargs
        else:
            body.pop('vllm_xargs', None)
    blob = json.dumps(body, sort_keys=True, ensure_ascii=False, separators=(',', ':'), default=str)
    return hashlib.sha256(blob.encode('utf-8')).hexdigest()


def wire_steer(payload: dict) -> dict:
    """vLLM's OpenAI server types `vllm_xargs` values as str | int | float | list: an object is refused (422,
    `petal_steer` "Input should be a valid string"). petal-strings reads `petal_steer` as a JSON string (the shape
    petal_pull.py in Anamnesis II/III sends), so a steer held as an object is serialised here, at the last moment.
    the pick record keeps the object. (Orchestrator hotfix A30c, nov 19: arms failed on every steered sibling.)"""
    xargs = payload.get('vllm_xargs') if isinstance(payload, dict) else None
    if isinstance(xargs, dict) and isinstance(xargs.get('petal_steer'), (dict, list)):
        payload['vllm_xargs'] = {**xargs, 'petal_steer': json.dumps(xargs['petal_steer'], ensure_ascii=False)}
    return payload


async def serve(metadata: dict | None, payload: dict) -> dict:
    """🍒 A29b · right before the bytes leave for the model (routers/openai.py): the first reply's request
    becomes the frame, the second sends a deep copy of it with its own seed and pull, and each reply's pick
    record learns what was really sent (seed, pull, `frame_sha`). anything else passes untouched."""
    pick = metadata.get('petal_pick') if isinstance(metadata, dict) else None
    if not isinstance(pick, dict) or pick.get('slot') not in (0, 1) or not isinstance(payload, dict):
        return wire_steer(payload)
    if pick.get('frame_sha'):  # a later round of the same reply (its tools ran): the frame was its first request
        return wire_steer(payload)
    try:
        frame = FRAMES.get(str((pick.get('pair') or [''])[0]))
        if frame is not None and pick.get('again') is True:  # 🍒 A52 · a side written again sends its frame
            payload = await frame.copy_for(payload)
        elif frame is not None and pick.get('slot') == 0:
            frame.sent(payload)
        elif frame is not None:
            payload = await frame.copy_for(payload)
    except Exception as e:  # her message is never lost to the pick: it goes as built
        log.warning(f'🍒 petal pick: served as built ({e!r})')
    try:  # in place: the router holds a merged copy of the metadata, the pick record itself is shared
        seed, pull = payload.get('seed'), _pull(payload)
        pick.update(
            {
                'seed': seed if isinstance(seed, int) and not isinstance(seed, bool) else None,
                'pull': None if pull is _KEEP else copy.deepcopy(pull),
                'frame_sha': frame_sha(payload, metadata.get('petal_held')),
                'baseline': played_baseline(pick, payload),  # 🍒 A54 · chat's baseline as it really went
            }
        )
    except Exception as e:
        log.warning(f'🍒 petal pick: the frame went unstamped ({e!r})')
    return wire_steer(payload)


async def shown_on(metadata: dict) -> dict:
    """what a reply has been shown so far, as the chat keeps it: statuses, chips (any filter's, the 9.4 ones,
    retrieval's), files and embeds."""
    try:
        chat_id, message_id = metadata.get('chat_id'), metadata.get('message_id')
        if not is_saved_chat_id(chat_id) or not message_id:
            return {}
        from open_webui.models.chats import Chats

        message = await Chats.get_message_by_id_and_message_id(chat_id, message_id) or {}
        return {key: copy.deepcopy(message[key]) for key in SHOWN if message.get(key)}
    except Exception as e:  # what she's shown never costs her the reply
        log.warning(f'🍒 petal pick: what the first reply was shown could not be read ({e!r})')
        return {}


def _chip_key(source: Any) -> Any:
    if not isinstance(source, dict):
        return json.dumps(source, sort_keys=True, default=str)
    sid = (source.get('source') or {}).get('id') if isinstance(source.get('source'), dict) else None
    return sid or json.dumps(source, sort_keys=True, default=str)


def with_chips(shown: dict | None, chips: list | None) -> dict:
    """what the chat kept, plus the 9.4 chips in `metadata['petal_chips']` it may not have kept (each chip once,
    by its id, in the order she was shown them)."""
    shown = dict(shown or {})
    sources = list(shown.get('sources') or [])
    seen = {_chip_key(s) for s in sources}
    for chip in chips or []:
        if isinstance(chip, dict) and _chip_key(chip) not in seen:
            seen.add(_chip_key(chip))
            sources.append(copy.deepcopy(chip))
    if sources:
        shown['sources'] = sources
    return shown


def _rekeyed(value: Any, first: str, mine: str) -> Any:
    """a copy with every id that names the first reply (`…-<first id>`) naming the second instead."""
    if isinstance(value, dict):
        return {
            k: (
                v[: -len(first)] + mine
                if k in ('id', 'source', 'message_id') and isinstance(v, str) and v.endswith(first)
                else _rekeyed(v, first, mine)
            )
            for k, v in value.items()
        }
    if isinstance(value, list):
        return [_rekeyed(v, first, mine) for v in value]
    return copy.deepcopy(value)


async def echo_shown(shown: dict | None, pair: list, metadata: dict) -> int:
    """what the first reply was shown while its frame was built, shown under the second one too, keyed to its
    own id: nothing runs again, so neither reply looks different from the other before she reads them.
    returns how many things were shown."""
    try:
        first, mine = (pair or [None])[0], metadata.get('message_id')
        if not shown or not first or not mine or first == mine:
            return 0
        from open_webui.socket.main import get_event_emitter

        emit = await get_event_emitter(metadata)
        if not emit:
            return 0
        n = 0
        for status in shown.get('statusHistory') or []:
            await emit({'type': 'status', 'data': _rekeyed(status, first, mine)})
            n += 1
        for source in shown.get('sources') or []:
            await emit({'type': 'source', 'data': _rekeyed(source, first, mine)})
            n += 1
        for key in ('files', 'embeds'):
            if shown.get(key):
                await emit({'type': key, 'data': {key: _rekeyed(shown[key], first, mine)}})
                n += len(shown[key])
        return n
    except Exception as e:  # a chip never costs her the reply
        log.warning(f'🍒 petal pick: what the first reply was shown stayed with it ({e!r})')
        return 0


# ── 🍒 A52 · a side that didn't finish, written again from its own frame ─────────────────────────────────────
def keep(frame: 'Frame') -> None:
    """a served frame, kept in reach (strong reference) for KEEP_S · the oldest let go past KEEP_MAX"""
    now = time.monotonic()
    KEPT.pop(frame.pair[0], None)
    KEPT[frame.pair[0]] = (now, frame)
    for key, (at, _f) in list(KEPT.items()):
        if now - at > KEEP_S:
            KEPT.pop(key, None)
    while len(KEPT) > KEEP_MAX:
        KEPT.pop(next(iter(KEPT)))


def kept(first_id: str) -> 'Frame | None':
    """the served frame of the pair whose first reply is `first_id`, while it is still in reach"""
    got = KEPT.get(str(first_id or ''))
    if not got:
        return None
    at, frame = got
    if time.monotonic() - at > KEEP_S:
        KEPT.pop(str(first_id), None)
        return None
    return frame if frame.served else None


def _served_of(record: dict | None) -> dict | None:
    payload = record.get('payload') if isinstance(record, dict) else None
    return payload if isinstance(payload, dict) and isinstance(payload.get('messages'), list) else None


def _eyes_first(chat_id: str, message_id: str) -> dict | None:
    """the first request a reply was sent, as her eyes keep it (round 1: later rounds are its tools' follow-ups)"""
    try:
        from open_webui.utils import petal_eyes

        rounds = petal_eyes.get(chat_id, message_id)
    except Exception:
        return None
    return _served_of(rounds[0]) if rounds else None


def _rebuilt(sibling_payload: dict, slot: int, mine: str, record: dict) -> tuple[dict | None, str | None]:
    """the sibling's exact request for the dead side: its own fresh seed and its own pull (a plain pick: the pull
    both were sent · an arm: unsteered, or her pull read on the shelf again at its strength, tagged with its id)"""
    sent = copy.deepcopy(sibling_payload)
    sent['seed'] = random.randrange(1, 2**31 - 1)
    arm = record.get('arm') if isinstance(record.get('arm'), dict) else None
    if arm is None:
        return sent, None
    xargs = dict(sent['vllm_xargs']) if isinstance(sent.get('vllm_xargs'), dict) else {}
    xargs.pop('petal_steer', None)
    if arm.get('steered'):
        try:
            strength = float(arm.get('strength'))
        except (TypeError, ValueError):
            return None, 'its arm has no strength to pull with again'
        steer, _what, why = petal_shelf.door(str(arm.get('name') or arm.get('id') or ''), strength)
        if steer is None:
            return None, f'its pull could not be read on her shelf again ({why})'
        xargs['petal_steer'] = json.dumps({**steer, 'tag': mine}, ensure_ascii=False)
    if xargs:
        sent['vllm_xargs'] = xargs
    else:
        sent.pop('vllm_xargs', None)
    return sent, None


def _from_eyes(pair: list, slot: int, served: dict, body: dict, meta: dict, exact: bool) -> 'Frame':
    """a frame rebuilt from her eyes, resolved at once: `exact` sends the dead side's own request as it was"""
    frame = Frame.__new__(Frame)
    frame.pair, frame.arm, frame.exact = list(pair), None, exact
    loop = asyncio.get_running_loop()
    frame._ready, frame._served = loop.create_future(), loop.create_future()
    for future in (frame._ready, frame._served):
        future.add_done_callback(_quiet)
    frame._ready.set_result((body, meta, [], {}))
    frame._served.set_result(served)
    FRAMES[frame.pair[0]] = frame
    keep(frame)
    return frame


def again_shape(message_ids: list, wanted: Any, metadata: dict) -> str | None:
    """the page's ask to write one side again: one reply id, the one it names, in a saved chat with a live page"""
    if not isinstance(wanted, str) or not wanted:
        return 'which side to write again was not said'
    if not isinstance(message_ids, list) or len(message_ids) != 1 or message_ids[0].get('message_id') != wanted:
        return 'a side is written again alone, by its own id'
    if not is_saved_chat_id(metadata.get('chat_id')):
        return 'temporary chats never pick'
    if not metadata.get('session_id'):
        return 'no live page to show it'
    if metadata.get('assistant_message_id') or metadata.get('regeneration_message_id'):
        return 'a continue or a guided regeneration is not a side written again'
    return None


async def stop_side(redis: Any, chat_id: str, message: dict | None) -> bool:
    """🍒 A52 · a side of a pick that didn't finish may still have a run writing it (a stream that stalled): stop it,
    by the run id the rig saved with the reply (the page may not know it) · True when one was running and stopped.
    the stop goes the upstream way (its words so far kept, the page told) · 0.14 names a task a run (an older reply
    may still carry task_id)"""
    meta = ((message or {}).get('meta') or {}) if isinstance(message, dict) else {}
    run_id = meta.get('run_id') or meta.get('task_id')
    if not run_id:
        return False
    from open_webui.runs import list_run_ids_by_item_id, stop_run

    try:
        if run_id not in (await list_run_ids_by_item_id(redis, chat_id) or []):
            return False
        result = await stop_run(redis, run_id)
        log.info('🍒 petal pick: the run still writing a side that didn\'t finish was stopped (%s)', (result or {}).get('message'))
        return bool((result or {}).get('status'))
    except Exception as e:  # a side that won't stop is said, never a crash
        log.warning(f'🍒 petal pick: a side that didn\'t finish could not be stopped ({e!r})')
        return False


def _unfinished(message: dict, record: dict) -> bool:
    """🍒 A52 · a side that never finished: not done, cut (its stream ended before its end), stopped mid-reply (an
    item left incomplete), failed, or empty"""
    if message.get('done') is not True or message.get('error') or record.get('cut') is True:
        return True
    if any(isinstance(i, dict) and i.get('status') == 'incomplete' for i in message.get('output') or []):
        return True
    return not (message.get('content') or message.get('output'))


async def again(
    chat_id: str, message_id: str, form_data: dict, metadata: dict, redis: Any = None
) -> tuple[dict | None, str | None]:
    """🍒 A52 · may this side of a pick be written again, from its own frame? → ({frame, record}, None) or
    (None, why). the frame: the pair's served frame while it is in reach (KEPT), else her eyes: the dead side's own
    first request (sent exactly as it was), else its sibling's with the dead side's seed and pull. a task still
    writing the side (it stalled) is stopped first, so nothing lands in it later. the side is emptied here (so the
    turn can be written over it); its record says `again: true`"""
    from open_webui.models.chats import Chats

    message = await Chats.get_message_by_id_and_message_id(chat_id, message_id)
    if await stop_side(redis, chat_id, message):
        message = await Chats.get_message_by_id_and_message_id(chat_id, message_id)
    record = (message or {}).get('petal_pick') if isinstance(message, dict) else None
    if not isinstance(record, dict) or not isinstance(record.get('pair'), list) or len(record['pair']) != 2:
        return None, 'that reply is no side of a pick'
    pair, slot = [str(x) for x in record['pair']], record.get('slot')
    if slot not in (0, 1) or pair[slot] != message_id:
        return None, 'that reply is no side of its pick'
    if (message.get('annotation') or {}).get('petal_pick') or message.get('petal_pick_end'):
        return None, 'that pick is already closed'
    sibling_id = pair[1 - slot]
    sibling = await Chats.get_message_by_id_and_message_id(chat_id, sibling_id)
    if not isinstance(sibling, dict) or (sibling.get('annotation') or {}).get('petal_pick') or sibling.get('petal_pick_end'):
        return None, 'its sibling is gone, or the pick is closed'
    if not _unfinished(message, record):
        return None, 'that side finished: nothing to write again'
    base = {k: record[k] for k in ('pair', 'slot', 'arm', 'bare') if k in record}
    frame = kept(pair[0])
    if frame is None:
        own = await asyncio.to_thread(_eyes_first, chat_id, message_id)
        if own is not None:
            served, exact = own, True
        else:
            sib = await asyncio.to_thread(_eyes_first, chat_id, sibling_id)
            if sib is None:
                return None, 'its frame is gone (no request kept for either side): keep the other one'
            served, why = await asyncio.to_thread(_rebuilt, sib, slot, message_id, record)
            if served is None:
                return None, why
            exact = True
        body = {
            'model': form_data.get('model'),
            'messages': copy.deepcopy(served.get('messages') or []),
            'stream': True,
            **({'vllm_xargs': copy.deepcopy(served['vllm_xargs'])} if isinstance(served.get('vllm_xargs'), dict) else {}),
        }
        frame = _from_eyes(pair, slot, served, body, {}, exact)
    if record.get('bare') is True:  # 🍒 A-ECHO · a bare pick's side written again goes bare too
        frame.bare = True
    # emptied, so the turn is written over it (the record and its stamps stay: it is still this pick's side)
    await Chats.upsert_message_to_chat_by_id_and_message_id(
        chat_id, message_id, {'content': '', 'output': [], 'done': False, 'error': None}, touch=False
    )
    log.info('🍒 petal pick: side %d written again (%s)', slot, 'its frame, in reach' if not getattr(frame, 'exact', False) else 'her eyes')
    return {'frame': frame, 'record': {**base, 'again': True}}, None


def frame_held(chat_id: str, message_id: str, record: dict | None) -> tuple[bool, str]:
    """(can a side be written again from its own frame?, from where) · the page's ↻ asks before it offers"""
    pair = record.get('pair') if isinstance(record, dict) else None
    if not isinstance(pair, list) or len(pair) != 2:
        return False, 'no pick'
    if kept(str(pair[0])) is not None:
        return True, 'in reach'
    if _eyes_first(chat_id, message_id) is not None:
        return True, 'her eyes (its own request)'
    other = str(pair[1] if str(pair[0]) == message_id else pair[0])
    if _eyes_first(chat_id, other) is not None:
        return True, 'her eyes (its sibling\'s request)'
    return False, 'its frame is gone'


def dress(form_data: dict, metadata: dict, steer: Any = _KEEP) -> dict:
    """🍒 the one place two siblings differ, right before the send. the first goes as built; the second samples
    on its own seed. `steer` (A30, from `Frame.steer_for`): a `petal_steer` value, or None for unsteered, makes
    the two differ in the pull, nothing else (a plain pick keeps the pull its frame built). the reply's pick
    record learns its seed and its pull here."""
    pick = metadata.get('petal_pick') if isinstance(metadata, dict) else None
    if not isinstance(pick, dict):
        return form_data
    try:
        return _dress(form_data, metadata, pick, steer)
    except Exception as e:  # her message is never lost to the pick's bookkeeping
        log.warning(f'🍒 petal pick: sent undressed ({e!r})')
        return form_data


def _dress(form_data: dict, metadata: dict, pick: dict, steer: Any) -> dict:
    frame_pull = baseline_of(form_data.get('vllm_xargs'))  # 🍒 A54 · chat's baseline, as every inlet built it
    if pick.get('slot') == 1:
        seed = form_data.get('seed')
        hers = isinstance(seed, int) and not isinstance(seed, bool)
        form_data['seed'] = seed + 1 if hers else random.randrange(1, 2**31 - 1)
        if not hers:  # 🔁 A62 · she asked for no seed: this side's was drawn, and its replay stamp says so
            metadata['petal_replay_drawn'] = True
    if steer is not _KEEP:  # A30 · the one line: dress(form_data, metadata, steer=…)
        xargs = dict(form_data.get('vllm_xargs') or {}) if isinstance(form_data.get('vllm_xargs'), dict) else {}
        for key in SHORT_PULL:  # the pull is this one, whole: nothing else rides beside it (or for the other side)
            xargs.pop(key, None)
        if steer is None:
            xargs.pop('petal_steer', None)
        else:
            xargs['petal_steer'] = steer
        if xargs:
            form_data['vllm_xargs'] = xargs
        else:
            form_data.pop('vllm_xargs', None)
    xargs = form_data.get('vllm_xargs')
    pull = xargs.get('petal_steer') if isinstance(xargs, dict) else None
    seed = form_data.get('seed')
    metadata['petal_pick'] = {
        **pick,
        'seed': seed if isinstance(seed, int) and not isinstance(seed, bool) else None,
        'pull': copy.deepcopy(pull),
        # 🍒 A54 · the baseline this side plays, beside its arm: a plain pick keeps its frame's pull on both sides;
        # an arm replaces it (0 on both, and what it replaced). the send (serve) stamps it again from the real request
        # · A-ECHO: a bare pick plays none (0 on both, and what it set down)
        'baseline': frame_pull if steer is _KEEP else _set_down(frame_pull) if pick.get('bare') is True
        else _under_arm(frame_pull),
    }
    form_data['metadata'] = metadata
    return form_data

"""🧪 page · A62 · replay on… under a reply: the panel opens on the model that answered it, a replay on it says it
matched exactly beside what came back the first time, another served name opens its own column, labeled · the chat
and its path never move (no message added) · Esc closes · a pick: each side its own seed and its own request, the
side she kept replayed byte for byte · her keep as a free number of days (empty keeps every request) · desktop and
phone"""

import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from api import Api  # noqa: E402
from check import Suite  # noqa: E402
from page import call, rhythm, run  # noqa: E402

S = Suite('page · replay')
A = Api()
HEART = '[data-petal-heart]'
HOME = Path(A.state['app']) / 'petal-open-webui' / 'replay'
PAIR = """(() => { const el = document.querySelector('[data-petal-pick]'); if (!el) return null;
  const ids = [...el.querySelectorAll('[data-pick-slot]')].map(s => s.querySelector('[id^=message-]')?.id?.slice(8));
  return ids.length === 2 && ids.every(Boolean) ? ids : null; })()"""


def knobs(**k) -> None:
    """the stand-in's knobs, its vLLM load gauges on (the replay reads quiet from them)"""
    A.model_knobs(gauges=True, **k)


def keep() -> object:
    return (((call('GET', '/api/v1/users/user/settings') or {}).get('ui') or {}).get('petalReplay') or {}).get('keep_days', 'unset')


async def tap(p, sel):
    await (p.p.tap(sel) if p.device == 'phone' else p.p.click(sel))


async def chat_id(p) -> str:
    """the chat's id from its address · 0.14 sets the address once the chat is saved, which can come after the replies
    are already on the page (a pick's two sides most of all): read too early, the address is still / (A-BLOOM stitch)"""
    return await p.until("(location.pathname.match(/\\/c\\/([^/]+)/) || [])[1] || null", 30, what='the chat id in the address')


def history_of(cid: str) -> dict:
    return (((call('GET', f'/api/v1/chats/{cid}') or {}).get('chat') or {}).get('history')) or {}


def path_of(h: dict) -> tuple:
    """the chat's path itself: who follows whom, each one's role and words, her current leaf"""
    msgs = h.get('messages') or {}
    return ({k: (m.get('parentId'), tuple(m.get('childrenIds') or []), m.get('role'), m.get('content'))
             for k, m in msgs.items()}, h.get('currentId'))


async def settled(p, cid: str) -> tuple:
    """the path once a pick's own bookkeeping has landed (the same for four reads in a row)"""
    last, same = None, 0
    for _ in range(120):
        now = path_of(history_of(cid))
        same = same + 1 if now == last else 0
        if same >= 3:
            return now
        last = now
        await p.p.wait_for_timeout(300)
    return last


async def under_a_reply(p):
    knobs()
    await p.new_chat()
    await p.send('[[single]] a story to replay')
    await p.until("document.body.innerText.includes('The garden wakes')", 60, what='the reply')
    await p.p.wait_for_selector('[data-petal-replay-open]', timeout=20000)
    cid = await chat_id(p)
    before = history_of(cid)
    await tap(p, '[data-petal-replay-open]')
    await p.p.wait_for_selector('[data-petal-replay] [data-replay-served="stub"]', timeout=15000)
    pressed = await p.js("document.querySelector('[data-replay-served=\"stub\"]').getAttribute('aria-pressed')")
    assert pressed == 'true', f'the model that answered it starts picked: {pressed}'
    line = await p.js("document.querySelector('[data-replay-params]').innerText")
    assert line.startswith('seed ') and '(drawn)' in line, line
    await tap(p, '[data-replay-go]')
    await p.until("document.querySelector('[data-replay-col=\"stub\"][data-replay-state=\"done\"] [data-replay-verdict]')"
                  "?.innerText.includes('matched exactly')", 30, what='a replay on the same model, matched exactly')
    # A62c · the panel opens on the stacked compare (the opening they share shown once): A62's columns, one tap away
    await tap(p, '[data-replay-layout="stacked"]')
    await p.p.wait_for_selector('[data-petal-replay] .pr-cols', timeout=5000)
    first = await p.js("document.querySelector('[data-replay-col=\"original\"]').innerText")
    assert 'The garden wakes' in first and 'as it came back' in first, first[:200]
    # another served name, its own column, labeled, no same-or-not
    await tap(p, '[data-replay-served="stub"]')
    await tap(p, '[data-replay-served="stub-b"]')
    await tap(p, '[data-replay-go]')
    await p.until("document.querySelector('[data-replay-col=\"stub-b\"][data-replay-state=\"done\"]')", 30, what='stub-b')
    b = await p.js("(() => { const c = document.querySelector('[data-replay-col=\"stub-b\"]'); "
                   "return {label: c.querySelector('.pr-label').innerText, verdict: !!c.querySelector('[data-replay-verdict]')}; })()")
    assert b['label'].startswith('stub-b') and not b['verdict'], b
    cols = await p.js("document.querySelectorAll('[data-petal-replay] .pr-col').length")
    assert cols == 3, f'the reply and two replays side by side: {cols}'
    await p.p.keyboard.press('Escape')
    await p.until("!document.querySelector('[data-petal-replay]')", 5, what='Esc closes')
    after = history_of(cid)
    assert after.get('messages') == before.get('messages') and after.get('currentId') == before.get('currentId'), \
        'the chat and its path untouched'
    shown = await p.js("document.querySelectorAll('[data-petal-replay-open]').length")
    return f'matched exactly · stub-b beside it · {cols} columns · the chat untouched · {shown} replay button'


async def a_pick(p):
    knobs()
    rhythm(True)
    try:
        await p.new_chat()
        await p.send(f'[[seeded]] two seeded stories, {p.device}')
        pair = await p.until(PAIR, 40, what='the pick')
        cid = await chat_id(p)
        msgs = {}
        for _ in range(150):
            msgs = history_of(cid).get('messages') or {}
            if all((msgs.get(m) or {}).get('petal_replay', {}).get('request_sha') and (msgs.get(m) or {}).get('done')
                   for m in pair):
                break
            await p.p.wait_for_timeout(200)
        st = {m: msgs[m]['petal_replay'] for m in pair}
        slot = {msgs[m]['petal_pick']['slot']: m for m in pair}
        shas = [st[m]['request_sha'] for m in pair]
        assert len(set(shas)) == 2, f'each side its own request: {shas}'
        assert all(st[m]['seed'] == msgs[m]['petal_pick']['seed'] and st[m]['drawn'] is True for m in pair), \
            f'each side wears the seed it was sent with, drawn: {st}'
        kept = [oct((HOME / f'{x}.json').stat().st_mode & 0o777) for x in shas]
        assert kept == ['0o600', '0o600'], kept
        second = slot[1]
        sel = f'[data-pick-this="{second}"]'
        # her keep buttons come once the two sides finish typing together on the page, which can end after their
        # stamps are already kept (A62b: the phone's swipe below used to look before they were drawn)
        await p.p.wait_for_selector(sel, state='attached', timeout=30000)
        if p.device == 'phone':  # one side at a time: her swipe to it, then her tap
            await p.p.evaluate(f"document.querySelector('{sel}').scrollIntoView({{block: 'nearest', inline: 'nearest'}})")
            await p.p.wait_for_timeout(150)
        await tap(p, sel)
        button = f'#message-{second} [data-petal-replay-open]'
        await p.p.wait_for_selector(button, timeout=20000)
        before = await settled(p, cid)  # her keep has landed (the pick's own writes, not the replay's)
        stamp_before = (history_of(cid).get('messages') or {}).get(second, {}).get('petal_replay')
        await p.p.wait_for_selector(button, timeout=20000)
        mark = A.model_mark()
        await tap(p, button)
        await p.p.wait_for_selector('[data-petal-replay] [data-replay-served="stub"]', timeout=15000)
        line = await p.js("document.querySelector('[data-replay-params]').innerText")
        assert line.startswith(f"seed {st[second]['seed']} (drawn)"), f'the side she kept, its own seed: {line}'
        await tap(p, '[data-replay-go]')
        await p.until("document.querySelector('[data-replay-col=\"stub\"][data-replay-state=\"done\"] [data-replay-verdict]')"
                      "?.innerText.includes('matched exactly')", 30, what='the side she kept, replayed: matched exactly')
        sent = [x.get('raw_sha256') for x in A.model_log(mark) if (x.get('headers') or {}).get('X-Petal-Try') == 'replay']
        assert sent == [st[second]['request_sha']], f'its own bytes, byte for byte: {sent}'
        await p.p.keyboard.press('Escape')
        await p.until("!document.querySelector('[data-petal-replay]')", 5, what='Esc closes')
        after = history_of(cid)
        assert path_of(after) == before, 'the chat and its path untouched (nothing added, moved or rewritten)'
        assert (after.get('messages') or {}).get(second, {}).get('petal_replay') == stamp_before, 'its stamp untouched'
        return f"two sides, two seeds, two requests · the second ({st[second]['seed']}) replayed byte for byte"
    finally:
        rhythm(False)


async def her_keep(p):
    A.ui(petalReplay={'keep_days': None})
    await p.new_chat()
    await tap(p, HEART)
    await tap(p, '.phh-foot')
    await p.p.wait_for_selector('#petal-replay-keep', timeout=15000)
    await p.p.evaluate("document.querySelector('#petal-replay-keep').scrollIntoView({block: 'center'})")
    ph = await p.js("document.querySelector('#petal-replay-keep').placeholder")
    assert ph == 'all', ph
    await p.until("document.querySelector('[data-replay-line]')?.innerText.includes(' kept · ')", 15,
                  what='her numbers, from the rig')
    line = await p.js("document.querySelector('[data-replay-line]').innerText")
    assert 'keeping every request' in line and ' kept · ' in line, line
    await p.p.fill('#petal-replay-keep', '30')
    await p.p.press('#petal-replay-keep', 'Tab')
    for _ in range(60):
        if keep() == 30:
            break
        await p.p.wait_for_timeout(100)
    assert keep() == 30, keep()
    await p.until("document.querySelector('[data-replay-line]').innerText.includes('keeping the last 30 days')", 5,
                  what='the line says her keep')
    await p.p.fill('#petal-replay-keep', '')
    await p.p.press('#petal-replay-keep', 'Tab')
    for _ in range(60):
        if keep() is None:
            break
        await p.p.wait_for_timeout(100)
    assert keep() is None, keep()
    return '30 days kept · empty: every request'


SCENARIOS = [
    ('replay on… under a reply: matched exactly, another name beside it, the chat untouched', under_a_reply),
    ('a pick: each side its own seed and request, the side she kept replayed byte for byte', a_pick),
    ('her keep: days as a free number, empty keeps every request', her_keep),
]

try:  # her voice stays quiet here: a replay is never read aloud, and the rig's ear for each voice's pace stays the trail's
    run(S, SCENARIOS, fresh_chat=False, storage={'petal-autoplay': 'off',
                                                 'petal-row-places': json.dumps({'replay': 'row'})})  # ROW-TIDY: on the row here
finally:
    A.ui(petalReplay={'keep_days': None})
    A.model_knobs()  # the stand-in as every other suite knows it
sys.exit(S.done())

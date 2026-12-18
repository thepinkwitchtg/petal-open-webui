"""🧪 page · A62c · fair comparisons, on her screen (desktop and phone): seeds and temperature beside the bodies, the
gate closed by default · the stacked compare: the opening every text shares shown once, the word where each parts lit,
each text's numbers (words · words shared with the reply before · template), a body's seeds told alike or different,
the gate's story and the reply's own bytes again (closed vs open) · nothing wider than the phone · at temperature 0
every seed a repeat · the gate opening early said on the page · a replay brought into the chat: a sibling of the reply,
her path where she is, until her tap on "go to it" """

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from api import Api  # noqa: E402
from check import Suite  # noqa: E402
from page import call, run  # noqa: E402

S = Suite('page · replay fair')
A = Api()
OPENING = 'She opens the same way every time.'


def knobs(**k) -> None:
    A.model_knobs(gauges=True, **k)


async def tap(p, sel):
    await (p.p.tap(sel) if p.device == 'phone' else p.p.click(sel))


def history_of(cid: str) -> dict:
    return (((call('GET', f'/api/v1/chats/{cid}') or {}).get('chat') or {}).get('history')) or {}


def path_of(h: dict) -> tuple:
    msgs = h.get('messages') or {}
    return ({k: (m.get('parentId'), tuple(m.get('childrenIds') or []), m.get('role'), m.get('content'))
             for k, m in msgs.items()}, h.get('currentId'))


async def reply(p, text: str, seen: str) -> tuple:
    """her turn sent, its reply written and stamped → (chat id, the reply's id, her message's id)"""
    await p.send(text)
    await p.until(f"document.body.innerText.includes({seen!r})", 60, what=f'the reply to {text[:30]}')
    cid = await p.until("(() => { const m = location.pathname.match(/\\/c\\/([^/]+)/); return m ? m[1] : null; })()", 20,
                        what='a saved chat')
    for _ in range(150):
        h = history_of(cid)
        m = (h.get('messages') or {}).get(h.get('currentId')) or {}
        if m.get('role') == 'assistant' and m.get('done') and (m.get('petal_replay') or {}).get('request_sha') \
                and seen in (m.get('content') or ''):
            await p.p.wait_for_selector(f"#message-{m['id']} [data-petal-replay-open]", timeout=20000)
            return cid, m['id'], m.get('parentId')
        await p.p.wait_for_timeout(200)
    raise TimeoutError(f'the reply to {text[:30]} was never stamped')


async def panel(p, rid: str) -> None:
    await tap(p, f'#message-{rid} [data-petal-replay-open]')
    await p.p.wait_for_selector('[data-petal-replay] [data-replay-served="stub"][aria-pressed="true"]', timeout=15000)


async def done_cards(p, n: int, timeout: float = 60) -> None:
    await p.until(f"document.querySelectorAll('[data-replay-stacked] [data-replay-col=\"stub\"][data-replay-state=\"done\"]')"
                  f".length >= {n} && !document.querySelector('[data-replay-stop]')", timeout, what=f'{n} replays done')


async def stacked(p):
    knobs()
    await p.new_chat()
    cid, _, _ = await reply(p, '[[single]] a first story', 'The garden wakes')
    cid, rid, _ = await reply(p, '[[drift]] the path again', OPENING)
    before = path_of(history_of(cid))
    await panel(p, rid)
    gate = await p.js("document.querySelector('[data-replay-gate=\"closed\"]').getAttribute('aria-pressed')")
    assert gate == 'true', f'the gate closed by default: {gate}'
    await tap(p, '[data-replay-seeds-more]')
    hint = await p.until("(() => { const h = document.querySelector('[data-replay-hint]')?.innerText ?? '';"
                         " return h.startsWith('2 replays') ? h : null; })()", 5, what='two seeds')
    assert 'every body at the same seeds' in hint and 'your own turns too' in hint, hint
    await tap(p, '[data-replay-go]')
    await done_cards(p, 2)
    got = await p.js("""(() => {
      const q = (s, r = document) => r.querySelector(s);
      const cards = [...document.querySelectorAll('[data-replay-stacked] [data-replay-col]')];
      const open = q('[data-replay-opening]');
      return {
        opening: open?.getAttribute('data-replay-opening'), openText: q('.pr-text', open ?? document)?.innerText,
        parts: cards.map(c => q('mark.pr-part', c)?.innerText?.trim() ?? null),
        repeats: cards.filter(c => c.innerText.includes('She opens the same way')).length,
        metrics: cards.map(c => q('[data-replay-metrics]', c)?.innerText ?? q('.pr-metrics', c)?.innerText ?? ''),
        bodies: q('[data-replay-bodies]')?.innerText ?? '', story: q('[data-replay-gate-story]')?.innerText ?? '',
        storyState: q('[data-replay-gate-story]')?.getAttribute('data-replay-gate-story'),
        tally: q('[data-replay-tally]')?.innerText ?? '', seeds: cards.map(c => c.getAttribute('data-replay-seed')),
        wide: (() => { const s = q('[data-replay-stacked]'); return s.scrollWidth - s.clientWidth; })(),
        page: document.documentElement.scrollWidth - document.documentElement.clientWidth,
      }; })()""")
    assert got['opening'] == '7' and (got['openText'] or '').strip() == OPENING, f'the shared opening, once: {got}'
    assert got['repeats'] == 0, f'no card says the opening again: {got}'
    assert len(got['parts']) == 3 and all(got['parts']), f'each text lit where it parts: {got["parts"]}'
    assert all('words' in m and 'shares' in m and 'template' in m for m in got['metrics']), got['metrics']
    assert 'stub · 2 of 2 seeds' in got['bodies'] and '2 different' in got['bodies'], got['bodies']
    assert got['storyState'] == 'closed' and 'held every other ask' in got['story'], got['story']
    assert 'here: gate closed: 0 of 1 matched' in got['tally'], got['tally']
    assert len({s for s in got['seeds'][1:]}) == 2, f'two seeds: {got["seeds"]}'
    assert got['wide'] <= 1 and got['page'] <= 1, f'nothing wider than the screen: {got["wide"]} · {got["page"]}'
    await p.p.keyboard.press('Escape')
    await p.until("!document.querySelector('[data-petal-replay]')", 5, what='Esc closes')
    assert path_of(history_of(cid)) == before, 'the chat and its path untouched'
    return f"opening ×7 shown once · parts {got['parts']} · {got['bodies'].strip()[:60]}"


async def repeats(p):
    knobs()
    await p.new_chat()
    cid, rid, _ = await reply(p, '[[seeded]] a greedy little story', '.')
    await panel(p, rid)
    await tap(p, '[data-replay-temp="0"]')
    await tap(p, '[data-replay-seeds-more]')
    await tap(p, '[data-replay-seeds-more]')
    hint = await p.js("document.querySelector('[data-replay-hint]').innerText")
    assert hint.startswith('3 replays') and 'temperature 0: each seed a repeat' in hint, hint
    await tap(p, '[data-replay-go]')
    await done_cards(p, 3)
    got = await p.js("""(() => ({
      bodies: document.querySelector('[data-replay-bodies]')?.innerText ?? '',
      texts: [...document.querySelectorAll('[data-replay-stacked] [data-replay-col="stub"] .pr-text')].map(t => t.innerText),
      labels: [...document.querySelectorAll('[data-replay-stacked] [data-replay-col="stub"] .pr-label')].map(l => l.innerText),
    }))()""")
    assert '3 of 3 seeds' in got['bodies'] and 'all alike' in got['bodies'], got['bodies']
    assert len(got['texts']) == 3 and len(set(got['texts'])) == 1 and got['texts'][0].strip(), got['texts']
    assert all('temperature 0' in t for t in got['labels']), got['labels']
    return f"3 seeds at temperature 0 · {got['bodies'].strip()[:60]}"


async def early(p):
    knobs(gate_cap_s=1)
    try:
        await p.new_chat()
        cid, rid, _ = await reply(p, '[[seeded]] [[pace=150]] a slow seeded story', '.')
        await panel(p, rid)
        await tap(p, '[data-replay-go]')
        await done_cards(p, 1)
        got = await p.js("""(() => { const s = document.querySelector('[data-replay-gate-story]');
          const c = document.querySelector('[data-replay-stacked] [data-replay-col="stub"]');
          return {state: s?.getAttribute('data-replay-gate-story'), reopened: s?.hasAttribute('data-replay-reopened'),
                  story: s?.innerText ?? '', card: c?.innerText ?? ''}; })()""")
        assert got['state'] == 'closed' and got['reopened'], got
        assert 'opened early' in got['story'] and 'its time limit ran out' in got['story'] \
            and 'one replay was not held alone' in got['story'], got['story']
        assert 'the gate had opened: not held alone' in got['card'], got['card']
        return got['story'][:90]
    finally:
        knobs()


async def bring_in(p):
    knobs()
    await p.new_chat()
    cid, rid, uid = await reply(p, '[[drift]] a path to bring back', OPENING)
    before = history_of(cid)
    await panel(p, rid)
    await tap(p, '[data-replay-go]')
    await done_cards(p, 1)
    jid = await p.js("document.querySelector('[data-replay-bring]')?.getAttribute('data-replay-bring')")
    assert jid, 'a finished replay offers to come into the chat'
    await tap(p, f'[data-replay-bring="{jid}"]')
    new = await p.until("document.querySelector('[data-replay-goto]')?.getAttribute('data-replay-goto')", 20,
                        what='drawn in the chat, then: go to it')
    h = history_of(cid)
    msgs = h.get('messages') or {}
    assert (msgs.get(uid) or {}).get('childrenIds') == [rid, new], f'a sibling of the reply: {(msgs.get(uid) or {}).get("childrenIds")}'
    assert (msgs.get(new) or {}).get('petal_brought', {}).get('of') == rid, msgs.get(new)
    assert h.get('currentId') == before.get('currentId') == rid, 'her path where she is'
    shown = await p.js(f"!!document.getElementById('message-{rid}') && !document.getElementById('message-{new}')")
    assert shown, 'the page still shows the reply she was on'
    text = (msgs.get(new) or {}).get('content') or ''
    await tap(p, '[data-replay-goto]')
    await p.until(f"!document.querySelector('[data-petal-replay]') && !!document.getElementById('message-{new}')"
                  f" && !document.getElementById('message-{rid}')", 10, what='her tap: the brought reply')
    words = await p.js(f"document.getElementById('message-{new}').innerText")
    tail = text.split('.')[-2].strip()
    assert tail and tail in words, f'its words on the page: {tail!r} · {words[:200]!r}'
    return f'a sibling of the reply · the path kept until her tap · then: {tail[:40]}'


SCENARIOS = [
    ('the stacked compare: the opening once, where each parts, the numbers, the gate, the tally', stacked),
    ('temperature 0: every seed a repeat, all alike', repeats),
    ('the gate opening early is said on the page', early),
    ('bring a replay in: a sibling, her path kept, then her tap goes to it', bring_in),
]

try:  # her voice stays quiet here (a replay is never read aloud)
    run(S, SCENARIOS, fresh_chat=False, storage={'petal-autoplay': 'off',
                                                 'petal-row-places': json.dumps({'replay': 'row'})})  # ROW-TIDY: on the row here
finally:
    A.model_knobs()
sys.exit(S.done())

"""🧪 page · A-DIARY · her diary's marks are hers again (desktop and phone, in her skin): A-NOEMOJI's sweep took them for strays

  her diary     📔 its title · a trip wears its substance's own emoji, from her table (🍄 mushies) · 🦋 a climax, on its row and
                on "climax now" · 🔥 a vow, on its card, its rows and its ritual · 👽 the monsters on a trip's line · 🔮 how a
                climax was · 🌸 what Petal may read · 🌿 moved paths · each drawn in her emoji font, in its own colours
  a quick note  📔 its head and what it says once kept · 🌸 petal may read
  a reply       🦋 where a climax is kept, on its row, in its words, in the ✧ menu and on its button · 🔮 beside it · with nothing
                kept the row rests in its outline ✧
  her vow       what it holds, said the same everywhere: ✧ and 🦋
  still calm    the heart's rows (her dec 29 note), the moved paths' own view"""

import json
import sys
import time
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from check import Suite  # noqa: E402
from page import B, call, rhythm, run  # noqa: E402

S = Suite('page · her diary’s marks')
M = '/api/v1/petal/markers'


async def tap(p, sel: str) -> None:
    await (p.p.locator(sel).first.tap() if p.device == 'phone' else p.p.locator(sel).first.click())


def mark(**body) -> str:
    return call('POST', M, {'via': 'owui', **body})['id']


def seeded(title: str) -> tuple[str, str]:
    """a chat with one reply of hers → (chat, reply)"""
    u, a, now = str(uuid.uuid4()), str(uuid.uuid4()), int(time.time()) - 120
    hist = {u: {'id': u, 'parentId': None, 'childrenIds': [a], 'role': 'user', 'content': 'good night petal', 'timestamp': now, 'models': ['stub']},
            a: {'id': a, 'parentId': u, 'childrenIds': [], 'role': 'assistant', 'content': 'The garden wakes in a slow pink light.', 'model': 'stub', 'done': True,
                'timestamp': now + 5}}
    res = call('POST', '/api/v1/chats/new', {'chat': {'title': title, 'models': ['stub'], 'history': {'messages': hist, 'currentId': a}, 'messages': list(hist.values())}})
    return res['id'], a


def release_all() -> None:
    v = call('GET', f'{M}/now').get('vow')
    if v:
        mark(kind='vow.release', ref=v['id'], reason='the check is over')


def clear_trips() -> None:
    now = call('GET', f'{M}/now')
    for s in [now['status'], *now['also']]:
        if s:
            mark(kind='void', ref=s['id'], reason='never happened')


ROW = r"""(sel) => { const e = document.querySelector(sel); if (!e) return null; const m = e.querySelector('.petal-mark') ?? (e.matches('.petal-mark') ? e : null);
  const c = m && getComputedStyle(m);
  return { words: e.textContent.replace(/\s+/g, ' ').trim(), mark: m?.textContent ?? null, name: m?.dataset.petalMark ?? null, hidden: m?.getAttribute('aria-hidden'),
    font: c?.fontFamily ?? '', fill: c?.webkitTextFillColor ?? '', svg: e.querySelectorAll('svg').length }; }"""


async def worn(p, sel: str, emoji: str, words: str, what: str) -> dict:
    got = await p.js(ROW, sel)
    assert got and got['mark'] == emoji and got['words'].startswith(words), f'{what}: {got}'
    whole = got['fill'].startswith('rgb(') or (got['fill'].startswith('color(') and '/' not in got['fill'])  # (no transparency: never faded)
    assert got['hidden'] == 'true' and whole and 'Color' in got['font'], f'{what}, in her emoji font, its own colours whole: {got}'
    return got


async def her_diary(p):
    release_all()
    clear_trips()
    t = int(time.time())
    cid, mid = seeded(f'marks {p.device}')
    climax = mark(kind='climax', chat_id=cid, message_id=mid)
    mark(kind='amend', ref=climax, fields={'quality': 'owned', 'after': 'fed'})
    trip = call('POST', f'{M}/trip', {'substance': 'mushrooms', 'dose': '3.5', 'taken_at': t - 3 * 3600, 'via': 'owui'})['id']
    mark(kind='mutation', ref=trip)
    call('POST', '/api/v1/petal/diary', {'text': 'the lanterns were lit', 'petal_sees': True, 'via': 'owui'})
    call('POST', '/api/v1/petal/diary', {'text': 'only mine', 'petal_sees': False, 'via': 'owui'})
    vow = mark(kind='vow.start', vow='quiet nights', until=t + 5 * 86400, words='for the garden')
    try:
        await p.p.goto(B + '/diary', wait_until='domcontentloaded')
        await p.p.wait_for_selector('.pd-item[data-type="vow"]', timeout=30000)
        await p.until("document.querySelector('.pd-vow') && document.querySelector('[data-petal-diary-view=\"strains\"] .petal-mark')", 10, what='her vow and her table read')
        head = await p.js("""(() => { const h = document.querySelector('.pd-head'); return { wide: h.scrollWidth - h.clientWidth, tall: Math.round(h.getBoundingClientRect().height),
          kids: [...h.children].map((e) => Math.round(e.getBoundingClientRect().height)) }; })()""")
        assert head['wide'] <= 0 and head['tall'] <= 44, f'her diary’s head on one line: {head}'
        await worn(p, '.pd-title', '📔', '📔 diary', 'its title')
        await worn(p, '[data-petal-diary-view="strains"]', '🍄', '🍄 strains', 'her strains')
        await worn(p, '[data-petal-diary-view="paths"]', '🌿', '🌿 moved paths', 'her moved paths')
        row = await worn(p, '.pd-item[data-type="climax"] .pd-mark', '🦋', '🦋 climax', 'a climax')
        assert row['name'] == 'climax' and not row['svg'], row
        tag = await p.js("document.querySelector('.pd-item[data-type=\"climax\"] .pd-tag').textContent")
        assert tag == '🔮 owned', tag
        row = await worn(p, '.pd-item[data-type="trip"] .pd-mark', '🍄', '🍄 mushies', 'a trip, her table’s own emoji')
        assert row['name'] == 'trip' and not row['svg'], row
        line = await p.js("document.querySelector('.pd-item[data-type=\"trip\"] .pd-dim').textContent")
        assert '👽' in line, f'the monsters on its line: {line}'
        await worn(p, '.pd-item[data-type="vow"] .pd-mark', '🔥', '🔥 quiet nights vow · 5 days', 'a vow')
        await worn(p, '.pd-vow .pd-vow-head', '🔥', '🔥 quiet nights vow · day 1 of 5', 'her vow alive')
        chips = await p.js("[...document.querySelectorAll('.pd-compose .pd-chip')].map((b) => [b.textContent.replace(/\\s+/g, ' ').trim(), b.title, b.disabled])")
        assert [c[0] for c in chips] == ['🌸 petal may read', '✧ orbit now', '🦋 climax now'], chips
        held = 'your quiet nights vow is alive: today holds its ✧ and 🦋 until it ends, or you release it'
        assert chips[1][1:] == [held, True] and chips[2][1:] == [held, True], chips
        tags = await p.js("[...document.querySelectorAll('.pd-item[data-type=\"note\"] .pd-tag')].map((e) => e.textContent.trim())")
        minis = await p.js("[...document.querySelectorAll('.pd-item[data-type=\"note\"] .pd-mini')].map((e) => e.textContent.replace(/\\s+/g, ' ').trim())")
        assert '🌸 petal may read' in tags and '🌸 may read' in minis and 'only me' in minis, (tags, minis)
        await p.snap(f'diary-marks-{p.device}')
        mark(kind='vow.release', ref=vow, reason='the check is over')
        vow = None
        await p.p.reload(wait_until='domcontentloaded')
        await p.p.wait_for_selector('.pd-item[data-type="vow_end"]', timeout=30000)
        await worn(p, '.pd-item[data-type="vow_end"] .pd-mark', '🔥', '🔥 quiet nights vow released', 'its end')
        await p.until("[...document.querySelectorAll('.pd-compose .pd-chip')].some((b) => b.textContent.includes('a vow'))", 10, what='a new vow, possible again')
        await p.p.locator('.pd-compose .pd-chip', has_text='a vow').click()
        await worn(p, '.pd-vow .pd-vow-head', '🔥', '🔥 a vow · sacred and deliberate', 'the ritual')
        return '📔 🍄 🦋 🔮 🔥 👽 🌸 🌿 each where it was'
    finally:
        if vow:
            mark(kind='vow.release', ref=vow, reason='the check is over')
        clear_trips()


async def a_quick_note(p):
    await p.new_chat()
    await p.p.keyboard.press('Control+Alt+KeyJ')
    await p.p.wait_for_selector('.pqn', timeout=10000)
    await worn(p, '.pqn-title', '📔', '📔 a quick note', 'its head')
    await worn(p, '.pqn-chip', '🌸', '🌸 petal may read', 'what Petal may read')
    await p.p.fill('.pqn textarea', f'a small note, {p.device}')
    await tap(p, '.pqn-keep')
    said = await p.until("[...document.querySelectorAll('[data-sonner-toast]')].map((t) => t.innerText.trim()).find((t) => t.includes('kept in your diary'))", 10, what='kept')
    assert said.startswith('📔 kept in your diary'), said
    return said


async def on_a_reply(p):
    release_all()
    cid, mid = seeded(f'a climax kept {p.device}')
    await p.p.goto(f'{B}/c/{cid}', wait_until='domcontentloaded')
    orbit = f'#message-{mid} [data-row-act="orbit"] button'
    await p.p.wait_for_selector(f'#message-{mid}', timeout=30000)
    await p.until("!!document.querySelector('[data-row-act=\"orbit\"] button')", 20, what='the ✧ of her reply')
    rest = await p.js(ROW, orbit)
    assert rest['mark'] is None and rest['svg'] == 1, f'nothing kept: the row rests in its outline ✧: {rest}'
    climax = mark(kind='climax', chat_id=cid, message_id=mid)
    mark(kind='amend', ref=climax, fields={'quality': 'owned', 'after': 'fed'})
    await p.p.reload(wait_until='domcontentloaded')
    await p.until(f"document.querySelector('{orbit}')?.textContent.trim() === '🦋'", 30, what='🦋 on her reply')
    row = await worn(p, orbit, '🦋', '🦋', 'a climax kept on her reply')
    assert not row['svg'], row
    await p.p.locator(orbit).first.evaluate('(b) => b.click()')
    await p.p.wait_for_selector('.pom', timeout=10000)
    await worn(p, '.pom-head', '🦋', '🦋 climax', 'the ✧ menu’s head')
    note = await p.js("document.querySelector('.pom-note')?.textContent.trim()")
    assert note == '🔮 owned · after: fed', note
    choices = await p.js("[...document.querySelectorAll('.pom-choice')].map((b) => b.textContent.replace(/\\s+/g, ' ').trim())")
    assert choices == ['✧ orbit · held', '✧ orbit · leaked', '🦋 climax'], choices
    await p.snap(f'orbit-menu-{p.device}')
    await p.p.keyboard.press('Escape')

    # her vow, alive: what it holds, on its card and in the menu
    vow = mark(kind='vow.start', vow='quiet nights', until=int(time.time()) + 5 * 86400, words='for the garden')
    try:
        cid2, mid2 = seeded(f'held {p.device}')
        await p.p.goto(f'{B}/c/{cid2}', wait_until='domcontentloaded')
        await p.until("!!document.querySelector('.pmk-vowchip')", 30, what='her vow on the bar')
        title = await p.js("document.querySelector('.pmk-vowchip').title")
        assert title.startswith('🔥 quiet nights vow') and title.endswith("today's replies hold their ✧ and 🦋"), title
        await tap(p, '.pmk-vowchip')
        await p.p.wait_for_selector('.pmk-card.vow', timeout=5000)
        said = await p.js("document.querySelector('.pmk-card.vow .pmk-soft.small').textContent.trim()")
        assert said == "today's replies hold their ✧ and 🦋 while it lives · the past stays open", said
        await p.p.keyboard.press('Escape')
        await p.p.locator(f'#message-{mid2} [data-row-act="orbit"] button').first.evaluate('(b) => b.click()')
        await p.p.wait_for_selector('.pom', timeout=10000)
        words = await p.js("[...document.querySelectorAll('.pom-note')].at(-1).textContent.replace(/\\s+/g, ' ').trim()")
        assert words.startswith("🔥 quiet nights vow · day 1 of 5 · today's replies hold their ✧ and 🦋 until it ends"), words
        return 'at rest an outline ✧ · 🦋 on the row, the menu and its button · 🔥 holds ✧ and 🦋, said the same three times'
    finally:
        mark(kind='vow.release', ref=vow, reason='the check is over')


async def still_calm(p):
    await p.new_chat()
    await tap(p, '[data-petal-heart]')
    await p.p.wait_for_selector('.phh-sheet [data-petal-heart-row="trip"]', timeout=10000)
    ico = await p.js("""(() => { const i = document.querySelector('[data-petal-heart-row="trip"] .phh-ico'); return [!!i.querySelector('svg'), i.textContent.trim()]; })()""")
    assert ico == [True, ''], f'the heart’s own rows keep their outline pictures (dec 29): {ico}'
    await p.p.goto(B + '/diary?review=paths', wait_until='domcontentloaded')
    await p.until("document.querySelector('[data-petal-diary-view=\"paths\"]')?.getAttribute('aria-pressed') === 'true'", 30, what='her moved paths')
    words = await p.until("[...document.querySelectorAll('.pd > :not(.pd-head)')].map((e) => e.innerText).join(' ').trim()", 10, what='its words')
    assert '🌸' not in words and '🌿' not in words, words[:300]
    return 'the heart’s trip row an outline picture · the moved paths’ view in words'


SCENARIOS = [
    ('her diary wears its marks again', her_diary),
    ('a quick note', a_quick_note),
    ('a climax kept on a reply, the ✧ menu, what her vow holds', on_a_reply),
    ('what stays calm', still_calm),
]
rhythm(False)
run(S, SCENARIOS, fresh_chat=False, storage={'theme': 'petal', 'petal-autoplay': 'off', 'petal-heart-pins': json.dumps(['trip'])})
sys.exit(S.done())

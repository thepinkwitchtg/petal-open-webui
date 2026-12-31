"""🧪 page · her chat, end to end: a reply arrives and her voice reads it to its end (autoplay as she writes), hush
whispers in the empty field, a temporary chat leaves only the time it was opened (contract 0), Petal names a new chat
after its first reply (A46 · A53) · desktop and phone"""

import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from check import Suite  # noqa: E402
from page import STATE, THREAD, call, knobs, rhythm, run  # noqa: E402

S = Suite('page · her chat')
OPENED = Path(STATE['app']) / 'temp-chats' / 'opened.jsonl'
WORDS = "document.body.innerText.includes('The garden wakes')"


async def reply_and_voice(p):
    await p.send('[[single]] hello garden')
    await p.until(WORDS, 60, what='her reply on the page')
    await p.until(f"(t => t.state === 'playing')({THREAD})", 60, what='her voice')
    await p.until(f"(t => t.state === 'ended')({THREAD})", 120, every=0.2, what='her voice to its end')
    return f"read to its end · {(await p.thread()).get('why')}"


async def hush_whispers(p):
    got = await p.until("""(() => { const e = document.querySelector('#chat-input p.is-editor-empty');
        const ph = e ? (e.getAttribute('data-placeholder') || '') : '';
        const g = window.petalHush && window.petalHush.glass ? window.petalHush.glass() : null;
        return ph.includes('soft little whisper') ? ph : (g && g.chars > 0 ? 'glass:' + g.chars : null); })()""",
                        60, every=0.2, what='a whisper in the empty field')
    return str(got)[:60]


async def temp_chat_time_only(p):
    before = len(OPENED.read_text().splitlines()) if OPENED.exists() else 0
    await p.p.goto(STATE['base'] + '/?temporary-chat=true', wait_until='domcontentloaded')
    await p.p.wait_for_selector('#chat-input', timeout=60000)
    await p.send('[[single]] a temporary hello')
    await p.until(WORDS, 60, what='her reply in the temporary chat')
    lines = OPENED.read_text().splitlines() if OPENED.exists() else []
    assert len(lines) - before == 1, f'{len(lines) - before} lines for one temporary chat'
    assert sorted(json.loads(lines[-1])) == ['at'], lines[-1]
    chats = call('GET', '/api/v1/chats/?page=1') or []
    assert not any('temporary hello' in json.dumps(c) for c in chats), 'a temporary chat was kept'
    return 'one line: the time alone'


async def petal_names_it(p):
    # the titles go one at a time, each after its own quiet stretch: the chats the suites before this one left in line are
    # named first, so the clock below is this chat's own (A-SKIN-b · four were still waiting, and her turn came at 88 s)
    t0 = time.monotonic()
    while time.monotonic() - t0 < 180:
        st = call('GET', '/api/v1/petal/titles/status') or {}
        lane = st.get('lane') or {}
        if not st.get('looking') and not lane.get('queued') and lane.get('chat') is None:
            break
        time.sleep(0.5)
    await p.send('[[single]] a chat to be named')
    await p.until(WORDS, 60, what='her reply')
    cid = await p.until("(location.pathname.match(/\\/c\\/([^/]+)/) || [])[1] || null", 30, what='the chat id')
    t0 = time.monotonic()
    title = None
    while time.monotonic() - t0 < 40:
        title = (call('GET', f'/api/v1/chats/{cid}') or {}).get('title')
        if title == 'A Small Pink Title':
            break
        time.sleep(0.5)
    assert title == 'A Small Pink Title', title
    return title


SCENARIOS = [
    ('a reply arrives and her voice reads it to its end', reply_and_voice),
    ('hush whispers in the empty field', hush_whispers),
    ('a temporary chat leaves only its time (contract 0)', temp_chat_time_only),
    ('Petal names a new chat after its first reply', petal_names_it),
]

knobs(pace={'petal': 30}, rtf={'petal': 0.2})
rhythm(False)
try:
    run(S, SCENARIOS)
finally:
    knobs()
sys.exit(S.done())

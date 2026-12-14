"""🧪 page · A61b · the sleep check on the page: the watcher's asleep guess shows under the next reply (its guess and
how sure, two taps), her tap folds it and the rig tells the stand-in watcher (never this page: no Origin) · her
settings: on/off and her window as a free number (empty: the watcher's own) · the heart's row turns it off and on ·
desktop and phone"""

import shutil
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from api import Api  # noqa: E402
from check import Suite  # noqa: E402
from page import call, run  # noqa: E402

S = Suite('page · sleep check')
A = Api()
HEART = '[data-petal-heart]'
shutil.rmtree(Path(A.state['app']) / 'petal-open-webui' / 'sleep-check', ignore_errors=True)


def guess(gid, ago_min=150.0, p=0.86):
    t = int(time.time() - ago_min * 60)
    return {'id': gid, 'question': 'asleep', 'at': t, 'asked_at': t + 3, 'said': 'asleep', 'p': p, 'window_min': 15}


def saved() -> dict | None:
    return ((call('GET', '/api/v1/users/user/settings') or {}).get('ui') or {}).get('petalSleepCheck')


async def tap(p, sel):
    await (p.p.tap(sel) if p.device == 'phone' else p.p.click(sel))


async def under_the_next_reply(p):
    A.ui(petalSleepCheck={'on': True, 'window_min': None})
    gid = f'g-page-{p.device}-{int(time.time())}'
    A.stand_knobs('sleep', guess=guess(gid))
    await p.new_chat()
    await p.send('[[single]] good morning petal')
    await p.until("document.body.innerText.includes('The garden wakes')", 60, what='the reply')
    await p.p.wait_for_selector('[data-petal-sleep="asking"]', timeout=15000)
    words = await p.js("document.querySelector('[data-petal-sleep]').innerText")
    assert 'asleep at' in words and '86 % sure' in words, words
    mark = A.stand_mark('sleep')
    await tap(p, '[data-sleep-tap="right"]')
    await p.p.wait_for_selector('[data-petal-sleep="folded"]', timeout=10000)
    said = await p.js("document.querySelector('[data-sleep-said]').innerText")
    assert said.strip() == 'you said right', said
    sent = [x for x in A.stand_log('sleep', mark) if x.get('path') == '/sleep/label']
    assert [(x['body']['guess_id'], x['body']['verdict'], x['body']['auto'], x['origin']) for x in sent] == [
        (gid, 'right', False, None)], sent
    # a tap on the folded line opens the two again; wrong goes too
    await tap(p, '[data-petal-sleep="folded"] button')
    await tap(p, '[data-sleep-tap="wrong"]')
    await p.until("document.querySelector('[data-sleep-said]')?.innerText.trim() === 'you said wrong'", 10, what='changed')
    return 'asked under the reply · right sent from the rig · changed to wrong'


async def her_settings(p):
    A.ui(petalSleepCheck={'on': True, 'window_min': None})
    await p.new_chat()
    await tap(p, HEART)
    await p.p.wait_for_selector('[data-petal-heart-row="sleep"]', timeout=5000)
    await tap(p, '[data-petal-heart-row="sleep"] button')
    for _ in range(60):
        if (saved() or {}).get('on') is False:
            break
        await p.p.wait_for_timeout(100)
    assert (saved() or {}).get('on') is False, saved()
    await tap(p, '[data-petal-heart-row="sleep"] button')
    for _ in range(60):
        if (saved() or {}).get('on') is True:
            break
        await p.p.wait_for_timeout(100)
    assert (saved() or {}).get('on') is True, saved()
    await tap(p, '.phh-foot')
    await p.p.wait_for_selector('#petal-sleep-window', timeout=15000)
    await p.p.evaluate("document.querySelector('#petal-sleep-window').scrollIntoView({block: 'center'})")
    ph = await p.js("document.querySelector('#petal-sleep-window').placeholder")
    assert ph == '15', ph
    await p.p.fill('#petal-sleep-window', '9')
    await p.p.press('#petal-sleep-window', 'Tab')
    for _ in range(60):
        if (saved() or {}).get('window_min') == 9:
            break
        await p.p.wait_for_timeout(100)
    assert saved() == {'on': True, 'window_min': 9}, saved()
    await p.p.fill('#petal-sleep-window', '')
    await p.p.press('#petal-sleep-window', 'Tab')
    for _ in range(60):
        if (saved() or {}).get('window_min', 0) is None:
            break
        await p.p.wait_for_timeout(100)
    assert saved() == {'on': True, 'window_min': None}, saved()
    return 'the heart turns it off and on · 9 min kept · empty: the watcher\'s own'


SCENARIOS = [
    ('the check under the next reply, her tap sent by the rig', under_the_next_reply),
    ('her settings: the heart row, her window as a free number', her_settings),
]

try:
    run(S, SCENARIOS, fresh_chat=False)
finally:
    A.stand_knobs('sleep')
    A.ui(petalSleepCheck={'on': True, 'window_min': None})
sys.exit(S.done())

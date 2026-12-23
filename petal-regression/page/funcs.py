"""🧪 page · A-FUNCS (dec 23) · a door to her functions, in her skin, desktop and phone

  🧩 her row            the user menu holds "Functions" right after Personalization (before Settings), for her admin
                        only, wearing Settings' own icon for it · one tap: the menu closes (on the phone the sidebar
                        too) and Settings opens straight on the Functions list, her filters in it
  🧩 never another's    a user who isn't the admin opens the same menu and finds no such row"""

import secrets
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
import standins  # noqa: E402
from api import Api  # noqa: E402
from check import Suite  # noqa: E402
from page import B, DESKTOP, PHONE, Page, init_script, run  # noqa: E402

S = Suite('page · funcs')
A = Api()
standins.install(A)  # the stand-in filter pair: rows the list must show
ROW = '.app-dropdown-menu [data-petal-functions]'
AVATAR = 'img[aria-label="Open User Profile Menu"]'
LIST = 'input[aria-label="Search Functions"]'
GUEST = {'name': 'Stand-in Guest', 'email': f'petal-guest-{secrets.token_hex(4)}@example.com',
         'password': 'Gst-' + secrets.token_hex(12)}  # a new one each run (the replica is thrown away after)


async def tap(p, target) -> None:
    await (target.tap() if p.device == 'phone' else target.click())


async def open_menu(p) -> None:
    """her avatar's menu, as she opens it (on the phone the sidebar first)"""
    await p.p.goto(f'{B}/', wait_until='domcontentloaded')
    if p.device == 'phone':
        opener = p.p.locator('button[aria-label^="Open Sidebar"]').locator('visible=true').first
        await opener.wait_for(timeout=30000)
        await tap(p, opener)
    avatar = p.p.locator(AVATAR).locator('visible=true').first
    await avatar.wait_for(timeout=30000)
    await tap(p, avatar)
    await p.p.wait_for_selector('.app-dropdown-menu', state='visible', timeout=10000)


async def her_row(p):
    await open_menu(p)
    row = p.p.locator(ROW)
    await row.wait_for(state='visible', timeout=10000)
    shape = await p.js("""(() => {
        const row = document.querySelector('.app-dropdown-menu [data-petal-functions]');
        const prev = row.previousElementSibling, next = row.nextElementSibling;
        return { text: row.innerText.trim(), href: row.getAttribute('href'), icon: !!row.querySelector('svg'),
                 after: prev && prev.hasAttribute('data-petal-personalization') ? 'personalization' : (prev?.innerText || '').trim(),
                 before: (next?.innerText || '').trim(),
                 personalization: !!document.querySelector('.app-dropdown-menu [data-petal-personalization]') };
    })()""")
    assert shape['text'] == 'Functions' and shape['icon'], shape
    assert shape['href'] == '/settings/admin/functions', shape
    if shape['personalization']:
        assert shape['after'] == 'personalization', f'right after Personalization ({shape})'
    assert shape['before'].startswith('Settings'), f'before Settings ({shape})'
    await tap(p, row)
    await p.p.wait_for_selector(LIST, state='visible', timeout=30000)
    for fid in (standins.FILTER_ID, standins.TOGGLE_ID):
        await p.p.wait_for_selector(f'[data-focus-row="{fid}"]', state='attached', timeout=15000)
    await p.p.wait_for_selector(ROW, state='hidden', timeout=5000)  # the menu closed behind the tap (its fade done)
    if p.device == 'phone':  # the sidebar slid away (off the screen, not only under the Settings view)
        await p.until("![...document.querySelectorAll('img[aria-label=\"Open User Profile Menu\"]')].some((e) => {"
                      " const r = e.getBoundingClientRect(); return e.checkVisibility() && r.right > 0 &&"
                      " r.left < innerWidth && r.bottom > 0 && r.top < innerHeight; })", 10,
                      what='the sidebar closed on the phone')
    return f"after {shape['after']} · before {shape['before'][:8]} · the list with her filters"


async def never_another(p):
    if not getattr(never_another, 'made', False):  # one guest for both devices
        made = A.post('/api/v1/auths/add', {**GUEST, 'role': 'user'})
        assert made.status == 200, made
        never_another.made = True
    ctx = await p.p.context.browser.new_context(**(PHONE if p.device == 'phone' else DESKTOP))
    try:
        r = await ctx.request.post(B + '/api/v1/auths/signin', data={'email': GUEST['email'], 'password': GUEST['password']},
                                   headers={'Origin': B, 'X-WebUI-Client': 'browser'})
        assert r.ok, f'the guest signs in ({r.status})'
        role = (await r.json()).get('role')
        assert role == 'user', role
        await ctx.add_init_script(init_script(p.device, {'theme': 'petal'}))
        guest = Page(await ctx.new_page(), p.device)
        await open_menu(guest)
        await guest.p.wait_for_selector('.app-dropdown-menu button:has-text("Settings")', state='visible', timeout=10000)
        rows = await guest.js("document.querySelectorAll('[data-petal-functions]').length")
        assert rows == 0, f'{rows} Functions rows for a user who is not the admin'
        return 'her menu, no Functions row'
    finally:
        await ctx.close()


SCENARIOS = [
    ('🧩 her Functions row opens her functions', her_row),
    ('🧩 another user never sees it', never_another),
]

run(S, SCENARIOS, fresh_chat=False, storage={'theme': 'petal'})
sys.exit(S.done())

"""🧪 page · A-CLOUD-b · a coding room, desktop and phone (the cloud stand-in connected for this suite alone)

  code out       a reply's code blocks in one zip, one tap from its ⋯: the paths they name kept, the rest numbered, the
                 zip named from the chat · a reply with no code shows no 📦
  the room       a whole room's files panel: its line (count, size, tokens, what didn't fit, by name on a tap), a zip it
                 holds as one row, its files a tree under it (folded until she opens it) · nothing moving at rest
  her composer   a zip dropped in a room's chat opens into its files: one chip for them (a tap lists their paths), sent
                 with her message and shown there as the same one chip

(apart from cloud_rooms.py: her page renews its session at every load, and a session renews 30 times a minute at most)
"""

import io
import json
import sys
import time
import urllib.request
import uuid
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from check import Suite  # noqa: E402
from page import B, STATE, call, run  # noqa: E402

S = Suite('page · cloud rooms, a coding room')
TAG = str(time.time_ns())[-6:]
CFG = call('GET', '/openai/config')
call('POST', '/openai/config/update', {
    'ENABLE_OPENAI_API': True, 'OPENAI_API_BASE_URLS': CFG['OPENAI_API_BASE_URLS'] + [STATE['cloud_url']],
    'OPENAI_API_KEYS': CFG['OPENAI_API_KEYS'] + ['cloud-key'], 'OPENAI_API_CONFIGS': CFG.get('OPENAI_API_CONFIGS') or {}})
call('GET', '/api/models?refresh=true')

CODE = '\n\n'.join([
    'Here is the app:',
    '```ts src/app.ts\nexport const app = "CODE-APP";\n```',
    'and its runner:',
    '```python\n# tools/run.py\nprint("CODE-RUN")\n```',
    'then:',
    '```bash\nnpm test\n```',
])


def multipart(fields: dict, files: list) -> tuple[bytes, str]:
    boundary = 'petal-' + uuid.uuid4().hex
    out = io.BytesIO()
    for k, v in fields.items():
        out.write(f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode())
    for name, filename, data, ctype in files:
        out.write(f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"; filename="{filename}"\r\n'
                  f'Content-Type: {ctype}\r\n\r\n'.encode())
        out.write(data + b'\r\n')
    out.write(f'--{boundary}--\r\n'.encode())
    return out.getvalue(), f'multipart/form-data; boundary={boundary}'


def post_form(path: str, fields: dict, files: list) -> dict:
    body, ctype = multipart(fields, files)
    req = urllib.request.Request(B + path, method='POST', data=body,
                                 headers={'Content-Type': ctype, 'Authorization': f"Bearer {STATE['token']}"})
    return json.loads(urllib.request.urlopen(req, timeout=120).read() or b'null')


def zipped(entries: list) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as zf:
        for path, data in entries:
            zf.writestr(path, data)
    return buf.getvalue()


def upload(name: str, text: str) -> dict:
    r = post_form('/api/v1/files/', {}, [('file', name, text.encode(), 'text/plain')])
    fid = r['id']
    end = time.monotonic() + 60
    while time.monotonic() < end and not ((call('GET', f'/api/v1/files/{fid}/data/content') or {}).get('content') or '').strip():
        time.sleep(0.25)
    return {'type': 'file', 'id': fid, 'name': name, 'size': len(text), 'status': 'uploaded', 'url': fid}


def seeded(title: str, reply: str, folder: str | None = None, model: str = 'stub') -> tuple[str, str]:
    """a chat with one reply already written (its words hers to choose)"""
    u, a, now = str(uuid.uuid4()), str(uuid.uuid4()), int(time.time())
    msgs = {u: {'id': u, 'parentId': None, 'childrenIds': [a], 'role': 'user', 'content': 'show me', 'timestamp': now},
            a: {'id': a, 'parentId': u, 'childrenIds': [], 'role': 'assistant', 'content': reply, 'model': model, 'done': True,
                'timestamp': now}}
    cid = call('POST', '/api/v1/chats/new', {'chat': {'title': title, 'models': [model], 'history': {'messages': msgs, 'currentId': a},
                                                      'messages': [msgs[u], msgs[a]]}, **({'folder_id': folder} if folder else {})})['id']
    return cid, a


async def tap(p, sel: str) -> None:
    loc = p.p.locator(sel).last
    await (loc.tap() if p.device == 'phone' else loc.click())


async def open_chat(p, cid: str, mid: str) -> None:
    await p.p.goto(f'{B}/c/{cid}', wait_until='domcontentloaded')
    await p.until(f"!!document.querySelector('#message-{mid} .buttons button[data-row-more]')", 40, what='the reply and its ⋯')


async def code_out(p):
    cid, rid = seeded(f'Code Out Test {TAG}', CODE)
    await open_chat(p, cid, rid)
    await tap(p, f'#message-{rid} .buttons button[data-row-more]')
    await p.until("!!document.querySelector('[data-row-more-item=\"code\"]')", 10, what='📦 in the ⋯')
    async with p.p.expect_download(timeout=20000) as got:
        await tap(p, '[data-row-more-item="code"]')
    dl = await got.value
    raw = Path(await dl.path()).read_bytes()
    with zipfile.ZipFile(io.BytesIO(raw)) as zf:
        files = {n: zf.read(n).decode() for n in zf.namelist() if not n.endswith('/')}
    assert dl.suggested_filename == f'code-out-test-{TAG}-code.zip', dl.suggested_filename
    assert files == {'src/app.ts': 'export const app = "CODE-APP";\n', 'tools/run.py': '# tools/run.py\nprint("CODE-RUN")\n',
                     'snippet-01.sh': 'npm test\n'}, files
    await p.until("document.body.innerText.includes('3 files in the zip · 2 named by the reply · 1 numbered')", 10, what='the toast')
    plain, pid = seeded(f'no code {TAG}', 'Only words here, nothing to zip.')
    await open_chat(p, plain, pid)
    assert not await p.js(f"!!document.querySelector('#message-{pid} [data-row-act=\"code\"]')"), 'no code: no 📦'
    return f'{dl.suggested_filename}: ' + ', '.join(sorted(files))


ROOM = call('POST', '/api/v1/folders/', {'name': f'a coding room {TAG}', 'data': {
    'system_prompt': 'You are the room.', 'petal_cloud': {'on': True, 'files': 'whole', 'budget': 4000}}})['id']
_rules, _big = upload('room-rules.md', 'tabs, never spaces\n'), upload('big-data.txt', 'BIG ' * 6000)
call('POST', f'/api/v1/folders/{ROOM}/update', {'data': {'files': [_rules, _big]}})
post_form('/api/v1/petal/cloud/zip', {'folder_id': ROOM, 'to': 'room'}, [('file', 'proj.zip', zipped([
    ('proj/src/app.py', 'print("app")\n'), ('proj/README.md', '# readme\n'), ('proj/node_modules/x.js', 'junk')]), 'application/zip')])


async def the_room(p):
    await p.p.goto(f'{B}/folders/{ROOM}', wait_until='domcontentloaded')
    await p.until("!!document.querySelector('[role=tab][data-tab-id=\"knowledge\"]')", 40, what='the files tab')
    await tap(p, '[role=tab][data-tab-id="knowledge"]')
    line = await p.until("document.querySelector('[data-petal-room-budget]')?.innerText", 30, what="the room's line")
    assert line.startswith('whole · 3 files · ') and "1 didn't fit" in line and 'of 4,000 tokens' in line, line
    await tap(p, '[data-petal-room-budget] button')
    over = await p.until("document.querySelector('[data-petal-room-over]')?.innerText", 5, what='what didn\'t fit')
    assert 'big-data.txt' in over, over
    zip_row = await p.until("document.querySelector('[data-petal-zip]')?.innerText", 10, what='the zip as one row')
    assert 'proj.zip' in zip_row and '2 files' in zip_row, zip_row
    assert not await p.js("!!document.querySelector('[data-petal-zip-tree]')"), 'folded until she opens it'
    await tap(p, '[data-petal-zip-toggle]')
    rows = await p.until("""[...document.querySelectorAll('[data-petal-zip-tree] > li')].map((li) =>
        ((d) => (d ? d + '/' : li.dataset.petalZipFile))(li.querySelector('[data-petal-zip-dir]')?.dataset.petalZipDir))""", 5,
                         what='its tree')
    assert rows == ['proj/', 'proj/src/', 'proj/src/app.py', 'proj/README.md'], rows
    await tap(p, '[data-petal-zip-dir="proj/src"]')
    await p.until("![...document.querySelectorAll('[data-petal-zip-file]')].some((e) => e.dataset.petalZipFile === 'proj/src/app.py')",
                  5, what='a folded folder hides what it holds')
    await p.p.wait_for_timeout(600)
    moving = await p.js("""(() => { const panel = document.querySelector('[data-petal-room-budget]')?.closest('ul');
        return document.getAnimations().filter((a) => a.playState === 'running' && panel?.contains(a.effect?.target)).length; })()""")
    assert moving == 0, f'nothing moves at rest: {moving}'
    return f'{line} · the zip a tree, folded at its folders'


# her field where she sees it: a computer opens a room's chat as a tab of its own (its field by its own id), the
# room's page and its field kept in the page behind it
FIELD = """[...document.querySelectorAll('#chat-input, [id^="chat-tab-input-"]')].find((e) => e.checkVisibility())"""
SHOWN_CHIP = """[...document.querySelectorAll('[data-petal-zip-chip]')].filter((e) => e.checkVisibility())"""


async def her_composer(p):
    cid, rid = seeded(f'a coding chat {TAG}', 'Ready when you are.', folder=ROOM, model='cloud-stub')
    await open_chat(p, cid, rid)
    await p.until(f'!!({FIELD})', 30, what='her field')
    files = await p.p.evaluate_handle(f"""({FIELD}).closest('form').parentElement.querySelector(':scope > input[type=file]')""")
    await files.as_element().set_input_files({'name': 'lib.zip', 'mimeType': 'application/zip', 'buffer': zipped([
        ('lib/util.py', 'def util():\n    return 1\n'), ('lib/data.py', 'DATA = 2\n'), ('lib/__pycache__/u.pyc', b'\x00')])})
    chip = await p.until(f'({SHOWN_CHIP})[0]?.innerText', 30, what='one chip for the zip')
    assert 'lib.zip' in chip and '2 files' in chip, chip
    assert await p.js(f'({SHOWN_CHIP}).length') == 1, 'one chip, not one per file'
    await tap(p, '[data-petal-zip-chip] > button:visible')
    listed = await p.until("[...document.querySelectorAll('[data-petal-zip-chip-list]')].find((e) => e.checkVisibility())?.innerText",
                           5, what='its paths')
    assert [x.strip() for x in listed.split('\n') if x.strip()] == ['lib/', 'data.py', 'util.py'], listed
    await p.p.keyboard.press('Escape')
    field = (await p.p.evaluate_handle(FIELD)).as_element()
    await (field.tap() if p.device == 'phone' else field.click())
    await p.p.keyboard.type('read the lib', delay=2)
    if p.device == 'phone':  # her thumb on the send arrow (the phone's Enter is a new line)
        await tap(p, '#send-message-button:visible')
    else:
        await p.p.keyboard.press('Enter')
    sent = await p.until("""(() => { const m = [...document.querySelectorAll('[id^=message-]')].find((e) =>
        e.innerText.includes('read the lib') && e.querySelector('[data-petal-zip-chip]'));
        return m ? m.querySelector('[data-petal-zip-chip]').innerText : null; })()""", 40, what='her sent message with its chip')
    assert 'lib.zip' in sent and '2 files' in sent, sent
    return 'lib.zip · 2 files: one chip in her field and in her sent message'


try:
    run(S, [('the code zip from ⋯', code_out), ("a whole room's files panel", the_room), ('a zip in a room\'s chat', her_composer)])
finally:
    call('POST', '/openai/config/update', CFG)
    call('GET', '/api/models?refresh=true')

sys.exit(S.done())

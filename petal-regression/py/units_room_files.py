"""🧪 py · A-CLOUD-b · a coding room's files (a throwaway database of stand-ins): ≈ tokens and the fence a file wears ·
the budget's edge (a file exactly at it goes whole, one token over is named, never cut, and a smaller one after it
still fits) · the room's files first, then each message's attachments, the newest first · the branch's own
attachments are all a cloud may receive (never a page's list, a picture, a chat by reference or a machine's file) ·
a whole send puts the room's files under its prompt and each attachment in its own message, under its path, once ·
a file its owner can no longer read never rides · the tick keeps `files: whole` and its budget · a zip: a path that
climbs out refuses it whole, its junk (caches, packages, version folders, virtual environments) and binaries stay in it,
links and locked files too, its caps refuse it plainly"""

import asyncio
import io
import sys
import time
import uuid
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from env import isolate  # noqa: E402

ROOT = isolate('units-room-files')
from check import Suite, raises  # noqa: E402

S = Suite('py · units-room-files')

import open_webui.config  # noqa: E402,F401  (its import builds the throwaway database)
from open_webui.models.files import FileForm, Files  # noqa: E402
from open_webui.models.folders import FolderForm, Folders  # noqa: E402
from open_webui.models.users import Users  # noqa: E402
from open_webui.utils import petal_cloud as C  # noqa: E402
from open_webui.utils import petal_room_files as RF  # noqa: E402
from open_webui.utils import petal_zip as Z  # noqa: E402

# ── words and blocks ──
S.eq('tokens · a quarter per plain character, one per any other (empty: none)', (
    RF.estimate_tokens('abcd'), RF.estimate_tokens('abcde'), RF.estimate_tokens('é'), RF.estimate_tokens('ab✨'),
    RF.estimate_tokens(''), RF.estimate_tokens(None)), (1, 2, 1, 2, 0, 0))
S.eq('block · its path as a header, a fence longer than any inside it, its language from its name', (
    RF.doc_block('src/a.py', 'x = 1'), RF.fence_for('a ```` b'), RF.lang_of('Dockerfile'), RF.lang_of('ui/App.tsx'),
    RF.lang_of('LICENSE')), ('### src/a.py\n```python\nx = 1\n```', '`````', 'dockerfile', 'tsx', ''))


def doc(path: str, words: int) -> RF.Doc:
    return RF.Doc(path=path, kind='file', id=path, text='word ' * words).settle()


a, big, small = doc('a.py', 40), doc('big.py', 400), doc('small.py', 8)
exactly = a.tokens + big.tokens + small.tokens
f = RF.Fit(budget=exactly)
f.take([a, big, small])
S.eq('budget · every file exactly at the budget goes whole', ([d.path for d in f.kept], f.over, f.used), (
    ['a.py', 'big.py', 'small.py'], [], exactly))
f = RF.Fit(budget=exactly - 1)
f.take([a, big, small])
S.eq('budget · one token over: the last that overflows is named, never cut', (
    [d.path for d in f.kept], [d.path for d in f.over]), (['a.py', 'big.py'], ['small.py']))
f = RF.Fit(budget=a.tokens + small.tokens)
f.take([a, big, small])
S.eq('budget · a file that doesn\'t fit is passed over, a smaller one after it still goes', (
    [d.path for d in f.kept], [d.path for d in f.over], f.used), (['a.py', 'small.py'], ['big.py'], a.tokens + small.tokens))
block = RF.room_block(f.kept, f.over, [], f.used, f.budget)
S.true('budget · the cloud reads what didn\'t fit by name (its words never arrive, not even a part)',
       f'Not included (over the room\'s budget): big.py (≈{big.tokens:,} tokens)' in block and block.count('word ') == 48
       and block.startswith('## Room files (whole) · 2 files · ≈'), block[:300])
r1, old, new = doc('room.md', 10), doc('old.txt', 30), doc('new.txt', 30)
f, rk, per = RF.fit([r1], [[old], [new]], r1.tokens + new.tokens)
S.eq('order · the room\'s files first, then the attachments, the newest message first', (
    [d.path for d in rk], [[d.path for d in m] for m in per], [d.path for d in f.over]), (['room.md'], [[], ['new.txt']], ['old.txt']))
waiting, ok = RF.Doc(path='scan.pdf', kind='file', why='waiting'), doc('ok.py', 3)
f = RF.Fit(budget=10_000)
f.take([waiting, ok])
S.eq('waiting · a file still being read is named apart (and says so in her status)', (
    [d.path for d in f.waiting], RF.summary_line(RF.summary(f, 2))), (
    ['scan.pdf'], f'whole · 1 file · ≈{ok.tokens} of 10,000 tokens · 1 still being read'))  # 🧹 A-NOEMOJI
over_line = RF.summary_line({'count': 3, 'used': 61234, 'budget': 96000, 'over': [
    {'path': 'x/big.json'}, {'path': 'b.csv'}, {'path': 'c.log'}, {'path': 'd.bin'}], 'waiting': []})
S.eq('status · what didn\'t fit, by name (three, then how many more)', over_line,
     'whole · 3 files · ≈61,234 of 96,000 tokens · 4 didn\'t fit: big.json, b.csv, c.log +1')

# ── what a cloud may receive of the attachments ──
msgs = [
    {'role': 'system', 'files': [{'type': 'file', 'id': 'sys'}]},
    {'role': 'user', 'files': [{'type': 'file', 'id': 'f1'}, {'type': 'image', 'url': 'data:x'}, {'type': 'chat', 'id': 'c1'},
                               {'type': 'filesystem', 'id': 'm1'}, {'type': 'file', 'id': 'pic', 'content_type': 'image/png'}]},
    {'role': 'assistant', 'files': [{'type': 'file', 'id': 'made-by-a-reply'}]},
    {'role': 'user', 'files': [{'type': 'file', 'id': 'f1'}, {'type': 'text', 'name': 'pasted', 'content': 'hello'},
                               {'type': 'note', 'id': 'n1'}, {'type': 'collection', 'id': 'k1'}, {'type': 'url', 'url': 'https://example.test'},
                               {'type': 'web_search', 'collection_name': 'x'}, 'junk']},
]
S.eq('branch · only her messages\' own attachments, once each: no picture, no chat, no machine file, no reply\'s file', [
    i.get('id') or i.get('name') or i.get('url') for i in RF.branch_files(msgs)], ['f1', 'pasted', 'n1', 'k1', 'https://example.test'])

# ── the tick ──
tick = C.settle_tick({'on': True, 'files': 'whole', 'budget': '50000'}, None, is_admin=True, now=1000)
S.eq('tick · whole and its budget kept (clamped) · chunks says nothing · not sent: kept', (
    tick, C.settle_tick({'on': True, 'files': 'chunks'}, tick, is_admin=True, now=2000),
    C.settle_tick({'on': True}, tick, is_admin=True, now=2000)['files'],
    C.settle_tick({'on': True, 'budget': 10}, tick, is_admin=True)['budget'],
    C.settle_tick({'on': True, 'budget': None}, tick, is_admin=True).get('budget')), (
    {'on': True, 'at': 1000, 'functions': [], 'tools': [], 'skills': [], 'files': 'whole', 'budget': 50000},
    {'on': True, 'at': 1000, 'functions': [], 'tools': [], 'skills': [], 'budget': 50000}, 'whole', RF.BUDGET_MIN, None))
S.eq('tick · the room a send carries says how its files go', (
    C.room_of({'data': {'petal_cloud': {'on': True, 'files': 'whole', 'budget': 2_000_000}}}),
    RF.files_mode(C.room_of({'data': {'petal_cloud': {'on': True}}})), RF.budget_of({'files': 'whole'})), (
    {'on': True, 'at': None, 'functions': [], 'tools': [], 'skills': [], 'files': 'whole', 'budget': RF.BUDGET_MAX},
    'chunks', RF.BUDGET_DEFAULT))


# ── a zip ──
def zip_of(entries: list) -> io.BytesIO:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as zf:
        for e in entries:
            if isinstance(e, zipfile.ZipInfo):
                zf.writestr(e, b'target')
            else:
                zf.writestr(e[0], e[1])
    buf.seek(0)
    return buf


for bad in ('../evil.py', 'ok/../../evil.py', '/etc/hosts', 'C:/x/evil.py', '\\\\server\\x.py', 'a\\..\\..\\b.py'):
    e = raises(Z.ZipRefused, Z.read, zip_of([('fine.py', 'ok'), (bad, 'x')]), 'bad.zip')
    S.true(f'zip · a path that climbs out ({bad}) refuses it whole: nothing unpacked', e is not None and e.status == 400
           and 'nothing was unpacked' in str(e), repr(e))
link = zipfile.ZipInfo('proj/link.py')
link.create_system = 3
link.external_attr = (0o120777 << 16)
junk = zip_of([
    ('proj/src/main.py', 'print(1)\n'), ('proj/node_modules/x/index.js', 'x'), ('proj/.git/HEAD', 'ref'),
    ('proj/venv/pyvenv.cfg', 'home = /x'), ('proj/venv/lib/python3.12/site-packages/y.py', 'y'), ('proj/.venv/z.py', 'z'),
    ('proj/__pycache__/m.cpython-312.pyc', b'\x00\x01'), ('proj/.pytest_cache/v', 'c'), ('proj/pkg.egg-info/PKG-INFO', 'p'),
    ('proj/.DS_Store', b'\x00'), ('__MACOSX/proj/._main.py', b'\x00'), ('proj/logo.png', b'\x89PNG'),
    ('proj/blob.dat2', b'\x00\x01\x02'), ('proj/latin.txt', 'caf\xe9'.encode('latin-1')), link,
    ('proj/README.md', '\ufeff# hi ✨\n'), ('proj/empty/__init__.py', ''), ('proj/', ''),
])
plan, files = Z.read(junk, 'proj.zip')
S.eq('zip · its junk and binaries stay in it, counted by why · its text keeps its paths', (
    [(f.path, f.text) for f in files], dict(plan.skipped), Z.skipped_line(plan.skipped)), (
    [('proj/src/main.py', 'print(1)\n'), ('proj/README.md', '# hi ✨\n'), ('proj/empty/__init__.py', '')],
    {'junk': 10, 'binary': 3, 'link': 1}, '10 caches, packages and version folders · 3 binaries · 1 links'))
_, files = Z.read(zip_of([('pyvenv.cfg', 'home'), ('bin/activate', 'x'), ('lib/python3/site.py', 's'), ('src/app.py', 'app')]), 'v.zip')
S.eq('zip · a virtual environment at its top: only its own folders stay in, the code beside it comes out', [f.path for f in files], ['src/app.py'])
import warnings  # noqa: E402

with warnings.catch_warnings():
    warnings.simplefilter('ignore', UserWarning)  # zipfile says it too: the stand-in names a path twice on purpose
    p2, _ = Z.read(zip_of([('a.py', 'x'), ('a.py', 'y'), ('big.txt', 'b' * (Z.FILE_MAX_BYTES + 1))]), 't.zip')
S.eq('zip · a path twice, a file over 2 MB: set aside, said', dict(p2.skipped), {'twice': 1, 'too_big': 1})
saved = (Z.FILES_MAX, Z.TEXT_MAX_BYTES, Z.ENTRIES_MAX)
try:
    Z.FILES_MAX, Z.TEXT_MAX_BYTES, Z.ENTRIES_MAX = 3, 1000, 6
    caps = (raises(Z.ZipRefused, Z.read, zip_of([(f'f{i}.py', 'x') for i in range(4)]), 'many.zip'),
            raises(Z.ZipRefused, Z.read, zip_of([('a.txt', 'a' * 600), ('b.txt', 'b' * 600)]), 'heavy.zip'),
            raises(Z.ZipRefused, Z.read, zip_of([(f'node_modules/{i}.js', 'x') for i in range(7)]), 'entries.zip'))
    S.eq('zip · its caps refuse it plainly (too many files, too much text, too many entries): 413', [
        (e.status, str(e).split(':')[0]) if e else None for e in caps], [
        (413, 'this zip holds 4 files once its junk is set aside'), (413, 'unpacked, this zip would be 1 KB of files'),
        (413, 'this zip holds 7 entries')])
finally:
    Z.FILES_MAX, Z.TEXT_MAX_BYTES, Z.ENTRIES_MAX = saved
S.eq('zip · not a zip: refused in plain words', str(raises(Z.ZipRefused, Z.read, io.BytesIO(b'not a zip'), 'x.zip')),
     'this isn\'t a zip I can open')
S.eq('zip · a file\'s name in storage: letters, digits and a few marks (its path stays words)', (
    Z.storage_name('src/my file (1).py'), Z.storage_name('.env'), Z.storage_name('a/b/'), Z.storage_name('ok-name_2.ts')),
    ('my_file__1_.py', 'env', 'file', 'ok-name_2.ts'))


async def main():
    uid, other = str(uuid.uuid4()), str(uuid.uuid4())
    user = await Users.insert_new_user(uid, 'Stand-in', f'standin-{uid[:6]}@example.test', role='admin')
    await Users.insert_new_user(other, 'Someone else', f'else-{other[:6]}@example.test', role='user')

    async def file(owner: str, name: str, text: str | None, path: str | None = None, status: str = 'completed') -> dict:
        fid = str(uuid.uuid4())
        data = {'status': status, **({'content': text} if text is not None else {})}
        meta = {'name': path or name, 'content_type': 'text/plain', 'size': len(text or ''), **({'petal_path': path} if path else {})}
        await Files.insert_new_file(owner, FileForm(id=fid, filename=name, path=f'/nowhere/{fid}', data=data, meta=meta))
        return {'type': 'file', 'id': fid, 'name': path or name, 'size': len(text or ''), **({'petal_path': path} if path else {})}

    main_py = await file(uid, 'main.py', 'print("ROOM-MAIN")\n' + 'x = 1\n' * 1000, 'proj/src/main.py')
    readme = await file(uid, 'README.md', '# ROOM-README\n', 'proj/README.md')
    huge = await file(uid, 'huge.json', '"ROOM-HUGE" ' * 4000)
    pending = await file(uid, 'scan.pdf', None, status='pending')
    attached = await file(uid, 'notes.md', 'ATTACHED-NOTES\n')
    folder = await Folders.insert_new_folder(uid, FolderForm(name='a coding room', data={
        'system_prompt': 'ROOM PROMPT', 'files': [main_py, readme, huge, pending],
        'petal_cloud': {'on': True, 'files': 'whole', 'budget': 2000}}))
    room = C.room_of(folder)
    docs = await RF.room_docs(folder, user)
    S.eq('room · its files in path order, each under its own path (a zip\'s kept)', (
        [d.path for d in docs], [d.why for d in docs]), (['huge.json', 'proj/README.md', 'proj/src/main.py', 'scan.pdf'],
                                                        [None, None, None, 'waiting']))
    view = await RF.budget_view(folder, room, user)
    S.eq('room · its page\'s line: count, what fit, what didn\'t (by name), what is still being read', (
        view['mode'], view['count'], [r['path'] for r in view['files']], [r['path'] for r in view['over']],
        [r['path'] for r in view['waiting']], view['used'] <= 2000), (
        'whole', 2, ['proj/README.md', 'proj/src/main.py'], ['huge.json'], ['scan.pdf'], True))

    messages = [
        {'role': 'system', 'content': 'ROOM PROMPT'},
        {'role': 'user', 'content': 'first, with notes', 'files': [attached]},
        {'role': 'assistant', 'content': 'ok'},
        {'role': 'user', 'content': [{'type': 'text', 'text': 'again, the room file attached'}], 'files': [main_py]},
    ]
    form = {'messages': messages, 'files': [*RF.branch_files(messages), {'type': 'url', 'url': 'https://example.test'}]}
    s = await RF.whole_send(form, folder, room, user)
    sysm, first, last = form['messages'][0]['content'], form['messages'][1]['content'], form['messages'][3]['content']
    S.true('whole · the room\'s files under its prompt, each under its path, what didn\'t fit named',
           sysm.startswith('ROOM PROMPT\n\n## Room files (whole) · 2 files · ≈') and '### proj/src/main.py\n```python\nprint("ROOM-MAIN")'
           in sysm and '### proj/README.md' in sysm and 'ROOM-HUGE' not in sysm and 'huge.json (≈' in sysm
           and 'Not included yet (still being read): scan.pdf' in sysm, sysm[:500])
    S.true('whole · an attachment in its own message, under its path, before her words',
           first.startswith('## Attached files · 1 file · ≈') and '### notes.md\n```markdown\nATTACHED-NOTES' in first
           and first.endswith('first, with notes'), first[:300])
    S.eq('whole · a room file attached again rides once (the room\'s copy) · retrieval keeps only what whole mode can\'t carry', (
        last, form['files'], s['count'], [o['path'] for o in s['over']]), (
        [{'type': 'text', 'text': 'again, the room file attached'}], [{'type': 'url', 'url': 'https://example.test'}], 3, ['huge.json']))

    tight = await Folders.insert_new_folder(uid, FolderForm(name='a tight room', data={
        'files': [main_py, readme], 'petal_cloud': {'on': True, 'files': 'whole'}}))
    both = sum(d.tokens for d in await RF.room_docs(tight, user))
    at = await RF.budget_view(tight, {'files': 'whole', 'budget': both}, user)
    one_over = await RF.budget_view(tight, {'files': 'whole', 'budget': both - 1}, user)
    S.eq('whole · the budget\'s edge on a real room: exactly at it both go, one token less one is named', (
        at['count'], at['over'], one_over['count'], [o['path'] for o in one_over['over']]), (2, [], 1, ['proj/src/main.py']))

    theirs = await file(other, 'theirs.txt', 'THEIR-WORDS')
    mine = await file(uid, 'mine.txt', 'NOT-THEIRS-TO-GIVE')
    them = await Users.get_user_by_id(other)
    their_room = await Folders.insert_new_folder(other, FolderForm(name='their room', data={
        'files': [theirs, mine], 'petal_cloud': {'on': True, 'files': 'whole'}}))
    S.eq('room · a file its owner can no longer read never rides (only what its owner may still give)', [
        d.path for d in await RF.room_docs(their_room, them)], ['theirs.txt'])

    plain = await Folders.insert_new_folder(uid, FolderForm(name='a chunks room', data={
        'files': [main_py], 'petal_cloud': {'on': True}}))
    S.eq('chunks · a room that doesn\'t say whole reads in chunks', RF.files_mode(C.room_of(plain)), 'chunks')


asyncio.run(main())
sys.exit(S.done())

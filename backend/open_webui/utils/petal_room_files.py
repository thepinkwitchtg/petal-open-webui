"""☁️ A-CLOUD-b · a coding room's files, whole

A cloud room reads its files in one of two ways (`data.petal_cloud.files`):
  · `chunks` (the default): through retrieval, as A-CLOUD shipped
  · `whole`: every room file and every attachment of the branch goes in full, each under its path, up to the room's
    budget (`data.petal_cloud.budget`, ≈ tokens). A file is never cut in half: what doesn't fit is named, to her (the
    room's page, the reply's status) and to the cloud (a line under the files)

Only a cloud's request in that room reads them whole: Petal's own requests are untouched. The allowlist holds: the
room's own files (as its owner may still read them) and the attachments stored on the branch, never a page's list.

≈ tokens: a quarter per plain (ASCII) character, one per any other character (deterministic, a little generous).
"""

from __future__ import annotations

import logging
import math
import re
from dataclasses import dataclass, field
from typing import Any

log = logging.getLogger(__name__)

FILES_MODES = ('chunks', 'whole')
BUDGET_DEFAULT = 96_000
BUDGET_MIN = 1_000
BUDGET_MAX = 1_000_000

# what whole mode carries in full (everything else an attachment can be stays with retrieval)
WHOLE_KINDS = ('file', 'text', 'note', 'collection', 'folder')
# what a cloud may receive of a branch's attachments (pictures ride as image parts; a chat by reference never rides;
# a machine's files are the rig's own)
BRANCH_KINDS = ('file', 'doc', 'text', 'note', 'collection', 'folder', 'url', 'canvas', 'artifact')

LANGS = {
    'py': 'python', 'pyi': 'python', 'ts': 'typescript', 'tsx': 'tsx', 'js': 'javascript', 'mjs': 'javascript',
    'cjs': 'javascript', 'jsx': 'jsx', 'svelte': 'svelte', 'vue': 'vue', 'html': 'html', 'htm': 'html', 'css': 'css',
    'scss': 'scss', 'sass': 'sass', 'less': 'less', 'json': 'json', 'jsonc': 'jsonc', 'md': 'markdown',
    'markdown': 'markdown', 'yml': 'yaml', 'yaml': 'yaml', 'toml': 'toml', 'ini': 'ini', 'cfg': 'ini', 'sh': 'bash',
    'bash': 'bash', 'zsh': 'bash', 'fish': 'fish', 'ps1': 'powershell', 'sql': 'sql', 'go': 'go', 'rs': 'rust',
    'java': 'java', 'kt': 'kotlin', 'kts': 'kotlin', 'swift': 'swift', 'c': 'c', 'h': 'c', 'cc': 'cpp', 'cpp': 'cpp',
    'cxx': 'cpp', 'hpp': 'cpp', 'cs': 'csharp', 'rb': 'ruby', 'php': 'php', 'lua': 'lua', 'r': 'r', 'xml': 'xml',
    'svg': 'xml', 'dart': 'dart', 'scala': 'scala', 'ex': 'elixir', 'exs': 'elixir', 'hs': 'haskell', 'nix': 'nix',
    'zig': 'zig', 'tf': 'hcl', 'proto': 'protobuf', 'graphql': 'graphql', 'gql': 'graphql', 'diff': 'diff',
    'patch': 'diff', 'csv': 'csv', 'tsv': 'tsv', 'txt': 'text', 'log': 'text', 'env': 'bash', 'glsl': 'glsl',
}
NAMED_LANGS = {'dockerfile': 'dockerfile', 'makefile': 'makefile', 'justfile': 'makefile', 'gemfile': 'ruby',
               'rakefile': 'ruby', 'procfile': 'text', 'cmakelists.txt': 'cmake'}


# ── her settings ─────────────────────────────────────────────────────────────────────────────────────────────────


def files_mode(room: Any) -> str:
    """`whole` only when the room says so (anything else reads as `chunks`)"""
    return 'whole' if isinstance(room, dict) and room.get('files') == 'whole' else 'chunks'


def clamp_budget(value: Any) -> int:
    try:
        n = int(value)
    except (TypeError, ValueError):
        return BUDGET_DEFAULT
    return max(BUDGET_MIN, min(BUDGET_MAX, n))


def budget_of(room: Any) -> int:
    return clamp_budget(room.get('budget')) if isinstance(room, dict) and room.get('budget') is not None \
        else BUDGET_DEFAULT


# ── words and blocks ─────────────────────────────────────────────────────────────────────────────────────────────


def estimate_tokens(text: str | None) -> int:
    """≈ tokens: a quarter per plain (ASCII) character, one per any other"""
    if not text:
        return 0
    plain = len(text.encode('ascii', 'ignore'))
    return math.ceil(plain / 4) + (len(text) - plain)


def lang_of(path: str) -> str:
    name = (path or '').rsplit('/', 1)[-1].lower()
    if name in NAMED_LANGS:
        return NAMED_LANGS[name]
    ext = name.rsplit('.', 1)[-1] if '.' in name.lstrip('.') else ''
    return LANGS.get(ext, '')


def fence_for(text: str) -> str:
    """a fence longer than any run of backticks inside the text (so a markdown file never closes it early)"""
    runs = [len(m.group(0)) for m in re.finditer(r'`{3,}', text or '')]
    return '`' * max(3, (max(runs) + 1) if runs else 3)


def clean_path(path: Any, fallback: str = 'file') -> str:
    text = re.sub(r'\s+', ' ', str(path or '')).strip().replace('\\', '/')
    return (text or fallback)[:300]


def doc_block(path: str, text: str) -> str:
    fence = fence_for(text)
    body = text if text.endswith('\n') else text + '\n'
    return f'### {path}\n{fence}{lang_of(path)}\n{body}{fence}'


def _n(value: int) -> str:
    return f'{value:,}'


# ── what a room holds ────────────────────────────────────────────────────────────────────────────────────────────


@dataclass
class Doc:
    path: str
    kind: str
    id: str | None = None
    text: str | None = None
    why: str | None = None  # waiting · empty · gone (none: readable)
    block: str = ''
    tokens: int = 0
    bytes: int = 0

    def ready(self) -> bool:
        return self.why is None and self.text is not None

    def settle(self) -> Doc:
        if self.ready():
            self.block = doc_block(self.path, self.text or '')
            self.tokens = estimate_tokens(self.block)
            self.bytes = len((self.text or '').encode('utf-8'))
        return self

    def shown(self) -> dict:
        out = {'path': self.path, 'kind': self.kind, 'tokens': self.tokens}
        if self.why:
            out['why'] = self.why
        return out


async def _prefetch(ids: list, cache: dict) -> None:
    """many files in a few reads (a zip's two thousand files never cost two thousand queries)"""
    from open_webui.models.files import Files

    wanted = [i for i in dict.fromkeys(ids) if isinstance(i, str) and i and i not in cache]
    for start in range(0, len(wanted), 400):
        part = wanted[start:start + 400]
        try:
            found = {f.id: f for f in await Files.get_files_by_ids(part)}
        except Exception:
            found = {}
        for i in part:
            cache[i] = found.get(i)


async def _file_doc(file_id: Any, path_hint: Any, user: Any, *, trusted: bool = False,
                    cache: dict | None = None) -> Doc | None:
    from open_webui.models.files import Files

    if not isinstance(file_id, str) or not file_id:
        return None
    if cache is not None and file_id in cache:
        f = cache[file_id]
    else:
        try:
            f = await Files.get_file_by_id(file_id)
        except Exception:
            f = None
    if f is None:
        return Doc(path=clean_path(path_hint), kind='file', id=file_id, why='gone')
    if not trusted and not (getattr(user, 'role', None) == 'admin' or f.user_id == getattr(user, 'id', None)):
        from open_webui.utils.access_control.files import has_access_to_file

        if not await has_access_to_file(file_id, 'read', user):
            return None
    meta = f.meta or {}
    path = clean_path(meta.get('petal_path') or path_hint or meta.get('name') or f.filename)
    data = f.data or {}
    text = data.get('content')
    if isinstance(text, str) and (text.strip() or data.get('status') == 'completed'):
        return Doc(path=path, kind='file', id=file_id, text=text).settle()  # an empty file is shown empty
    return Doc(path=path, kind='file', id=file_id, why='waiting' if data.get('status') == 'pending' else 'empty')


async def _note_docs(note_id: Any, user: Any, prefix: str = '') -> list[Doc]:
    from open_webui.models.notes import Notes, page_paths
    from open_webui.utils.access_control.notes import has_note_access

    try:
        note = await Notes.get_note_by_id(note_id)
    except Exception:
        note = None
    if note is None or not (getattr(user, 'role', None) == 'admin' or await has_note_access(user.id, note, 'read')):
        return []
    pages = (note.data or {}).get('pages') or []
    paths = page_paths(pages) if pages else {}
    out = []
    for page in pages:
        text = ((page.get('content') or {}).get('md') or '').strip()
        sub = paths.get(page.get('id')) or page.get('title') or 'page'
        name = f'{note.title}.md' if len(pages) == 1 else f'{note.title}/{sub}.md'
        doc = Doc(path=clean_path(prefix + name), kind='note', id=f'note:{note.id}:{page.get("id")}')
        if text:
            doc.text = text
            doc.settle()
        else:
            doc.why = 'empty'
        out.append(doc)
    return out


async def _collection_docs(kb_id: Any, user: Any, prefix: str = '', *, trusted: bool = False) -> list[Doc]:
    from open_webui.models.access_grants import AccessGrants
    from open_webui.models.knowledge import Knowledges

    try:
        kb = await Knowledges.get_knowledge_by_id(kb_id)
    except Exception:
        kb = None
    if kb is None:
        return []
    if not (trusted or getattr(user, 'role', None) == 'admin' or kb.user_id == user.id or await AccessGrants.has_access(
            user_id=user.id, resource_type='knowledge', resource_id=kb.id, permission='read')):
        return []
    out = []
    files = await Knowledges.get_files_by_id(kb.id)
    cache = {f.id: f for f in files}
    for f in files:
        meta = f.meta or {}
        doc = await _file_doc(f.id, '', user, trusted=True, cache=cache)
        if doc:
            out.append(_placed(doc, f'{prefix}{kb.name}/{meta.get("petal_path") or meta.get("name") or f.filename}'))
    return out


def _placed(doc: Doc, path: str) -> Doc:
    doc.path = clean_path(path)
    return doc.settle()


async def docs_of_items(items: list, user: Any, *, trusted_files: bool = False, prefix: str = '',
                        depth: int = 0, cache: dict | None = None) -> list[Doc]:
    """every readable piece of a list of entries (a room's files, or one message's attachments), in their order"""
    out: list[Doc] = []
    cache = {} if cache is None else cache
    await _prefetch([i.get('id') for i in items or [] if isinstance(i, dict) and (i.get('type') or 'file') == 'file'],
                    cache)
    for item in items or []:
        if not isinstance(item, dict):
            continue
        kind = item.get('type') or 'file'
        if kind == 'file':
            from open_webui.utils.misc import is_raster_image_content_type

            if is_raster_image_content_type(item.get('content_type')):
                continue  # a picture rides as an image part, never as text
            doc = await _file_doc(item.get('id'), item.get('petal_path') or item.get('name'), user,
                                  trusted=trusted_files, cache=cache)
            if doc:
                out.append(_placed(doc, prefix + doc.path) if prefix else doc)
        elif kind == 'text':
            text = (item.get('file') or {}).get('data', {}).get('content') or item.get('content') or ''
            doc = Doc(path=clean_path(prefix + str(item.get('name') or 'pasted text.txt')), kind='text')
            if isinstance(text, str) and text.strip():
                doc.text = text
                doc.settle()
            else:
                doc.why = 'empty'
            out.append(doc)
        elif kind == 'note':
            out.extend(await _note_docs(item.get('id'), user, prefix))
        elif kind == 'collection':
            out.extend(await _collection_docs(item.get('id'), user, prefix, trusted=trusted_files))
        elif kind == 'folder' and depth == 0:
            from open_webui.models.folders import Folders
            from open_webui.utils.access_control.files import get_owner_accessible_folder_files

            try:
                other = await Folders.get_folder_by_id(item.get('id'))
            except Exception:
                other = None
            if other is None:
                continue
            if not (getattr(user, 'role', None) == 'admin' or other.user_id == user.id):
                from open_webui.utils.access_control.folders import has_folder_access

                if not await has_folder_access(user.id, other, 'read', db=None):
                    continue
            inner = await get_owner_accessible_folder_files(other)
            out.extend(await docs_of_items(inner, user, trusted_files=True, prefix=f'{prefix}{other.name}/',
                                           depth=depth + 1, cache=cache))
    return out


async def room_docs(folder: Any, user: Any) -> list[Doc]:
    """the room's own files, as its owner may still read them, in path order"""
    from open_webui.utils.access_control.files import get_owner_accessible_folder_files

    if not (getattr(folder, 'data', None) or {}).get('files'):
        return []
    items = await get_owner_accessible_folder_files(folder)
    docs = await docs_of_items(items, user, trusted_files=True)
    return sorted(_unique(docs), key=lambda d: d.path.lower())


def _unique(docs: list[Doc], seen: set | None = None) -> list[Doc]:
    seen = seen if seen is not None else set()
    out = []
    for d in docs:
        key = d.id or f'{d.kind}:{d.path}'
        if key in seen:
            continue
        seen.add(key)
        out.append(d)
    return out


# ── the budget ───────────────────────────────────────────────────────────────────────────────────────────────────


@dataclass
class Fit:
    budget: int
    kept: list = field(default_factory=list)
    over: list = field(default_factory=list)
    waiting: list = field(default_factory=list)  # waiting · empty · gone
    used: int = 0

    def take(self, docs: list[Doc]) -> list[Doc]:
        """in order: a file that fits goes whole, one that doesn't is named (a smaller one after it may still fit)"""
        taken = []
        for d in docs:
            if not d.ready():
                self.waiting.append(d)
            elif self.used + d.tokens <= self.budget:
                self.used += d.tokens
                self.kept.append(d)
                taken.append(d)
            else:
                self.over.append(d)
        return taken


def fit(room: list[Doc], attachments: list[list[Doc]], budget: int) -> tuple[Fit, list[Doc], list[list[Doc]]]:
    """the room's files first (in path order: the workspace stays the same turn after turn), then the attachments,
    the newest message first → (the fit, the room's kept, each message's kept in its own order)"""
    f = Fit(budget=budget)
    room_kept = f.take(room)
    per_message: list[list[Doc]] = [[] for _ in attachments]
    for i in range(len(attachments) - 1, -1, -1):
        per_message[i] = f.take(attachments[i])
    return f, room_kept, per_message


def _not_in(docs: list[Doc], label: str) -> str:
    if not docs:
        return ''
    names = ', '.join(f'{d.path} (≈{_n(d.tokens)} tokens)' if d.tokens else d.path for d in docs)
    return f'\n\n{label}: {names}'


def room_block(kept: list[Doc], over: list[Doc], waiting: list[Doc], used: int, budget: int) -> str:
    head = (f'## Room files (whole) · {len(kept)} file{"" if len(kept) == 1 else "s"} · '
            f'≈{_n(used)} of {_n(budget)} tokens')
    body = '\n\n'.join(d.block for d in kept)
    return (head + ('\n\n' + body if body else '')
            + _not_in(over, "Not included (over the room's budget)")
            + _not_in([d for d in waiting if d.why == 'waiting'], 'Not included yet (still being read)')
            + _not_in([d for d in waiting if d.why != 'waiting'], 'Not included (empty or gone)'))


def attach_block(kept: list[Doc], over: list[Doc], waiting: list[Doc]) -> str:
    tokens = sum(d.tokens for d in kept)
    head = f'## Attached files · {len(kept)} file{"" if len(kept) == 1 else "s"} · ≈{_n(tokens)} tokens'
    body = '\n\n'.join(d.block for d in kept)
    return (head + ('\n\n' + body if body else '')
            + _not_in(over, "Not included (over the room's budget)")
            + _not_in([d for d in waiting if d.why == 'waiting'], 'Not included yet (still being read)')
            + _not_in([d for d in waiting if d.why != 'waiting'], 'Not included (empty or gone)'))


# ── a branch's attachments (the allowlist) ───────────────────────────────────────────────────────────────────────


def _key(item: dict) -> str | None:
    kind = item.get('type') or 'file'
    ident = item.get('id') or item.get('url')
    if not ident and kind == 'text':
        content = (item.get('file') or {}).get('data', {}).get('content') or item.get('content') or ''
        ident = f'{item.get("name")}:{len(content)}:{hash(content)}'
    return f'{kind}:{ident}' if ident else None


def branch_files(messages: list) -> list[dict]:
    """what a cloud may receive of the attachments: the ones stored on the branch's own messages, in order, once
    each · never a page's list"""
    from open_webui.utils.misc import is_raster_image_content_type

    out, seen = [], set()
    for m in messages or []:
        if not isinstance(m, dict) or m.get('role') != 'user':
            continue
        for item in m.get('files') or []:
            if not isinstance(item, dict) or (item.get('type') or 'file') not in BRANCH_KINDS:
                continue
            if is_raster_image_content_type(item.get('content_type')):
                continue  # a picture rides as an image part
            key = _key(item)
            if key is None or key in seen:
                continue
            seen.add(key)
            out.append(item)
    return out


# ── a cloud's request, whole ─────────────────────────────────────────────────────────────────────────────────────


def _prepend(message: dict, block: str) -> None:
    content = message.get('content')
    if isinstance(content, list):
        message['content'] = [{'type': 'text', 'text': block}, *content]
    else:
        text = content if isinstance(content, str) else ''
        message['content'] = f'{block}\n\n{text}' if text else block


def _system_append(form_data: dict, block: str) -> None:
    messages = form_data.setdefault('messages', [])
    if messages and isinstance(messages[0], dict) and messages[0].get('role') == 'system':
        first = messages[0]
        content = first.get('content')
        if isinstance(content, list):
            first['content'] = [*content, {'type': 'text', 'text': block}]
        else:
            text = content if isinstance(content, str) else ''
            first['content'] = f'{text}\n\n{block}' if text.strip() else block
    else:
        messages.insert(0, {'role': 'system', 'content': block})


async def whole_prepare(form_data: dict, messages: list, folder: Any, room: dict, user: Any) -> dict:
    """a cloud's request in a whole room, while its messages still hold their attachments (the stored branch): each
    attachment goes into its own message, in full under its path · the room's files wait for the room's prompt
    (`block`, put under it by `whole_system`) · retrieval keeps only what whole mode doesn't carry → the summary"""
    budget = budget_of(room)
    rooms = await room_docs(folder, user) if folder is not None else []
    seen = {d.id or f'{d.kind}:{d.path}' for d in rooms}
    where: list[dict] = []
    attachments: list[list[Doc]] = []
    for m in messages or []:
        if not isinstance(m, dict) or m.get('role') != 'user':
            continue
        items = [f for f in m.get('files') or [] if isinstance(f, dict) and (f.get('type') or 'file') in WHOLE_KINDS]
        if not items:
            continue
        docs = _unique(await docs_of_items(items, user), seen)
        if docs:
            where.append(m)
            attachments.append(docs)

    f, room_kept, per_message = fit(rooms, attachments, budget)
    for m, docs, kept in zip(where, attachments, per_message):
        _prepend(m, attach_block(kept, [d for d in docs if d in f.over], [d for d in docs if d in f.waiting]))

    form_data['files'] = [
        x for x in form_data.get('files') or []
        if isinstance(x, dict) and (x.get('type') or 'file') not in WHOLE_KINDS
    ]
    out = summary(f, len(rooms))
    out['block'] = room_block(room_kept, [d for d in f.over if d in rooms], [d for d in f.waiting if d in rooms],
                              sum(d.tokens for d in room_kept), budget) if rooms else ''
    return out


def whole_system(form_data: dict, prepared: dict | None) -> None:
    """the room's files under the room's own prompt (its system message), once that prompt is in place"""
    if prepared and prepared.get('block'):
        _system_append(form_data, prepared['block'])


async def whole_send(form_data: dict, folder: Any, room: dict, user: Any) -> dict:
    """both steps at once (a request whose messages still hold their attachments)"""
    prepared = await whole_prepare(form_data, form_data.get('messages') or [], folder, room, user)
    whole_system(form_data, prepared)
    return {k: v for k, v in prepared.items() if k != 'block'}


def summary(f: Fit, room_count: int = 0) -> dict:
    return {
        'mode': 'whole',
        'budget': f.budget,
        'used': f.used,
        'count': len(f.kept),
        'room_count': room_count,
        'bytes': sum(d.bytes for d in f.kept),
        'over': [d.shown() for d in f.over],
        'waiting': [d.shown() for d in f.waiting],
    }


def _names(rows: list, most: int = 3) -> str:
    names = [r['path'].rsplit('/', 1)[-1] for r in rows[:most]]
    return ', '.join(names) + (f' +{len(rows) - most}' if len(rows) > most else '')


def summary_line(s: dict) -> str:
    """what her reply's status says (never silent about what didn't fit)"""
    line = (f'☁️ whole · {s["count"]} file{"" if s["count"] == 1 else "s"} · ≈{_n(s["used"])} of '
            f'{_n(s["budget"])} tokens')
    if s['over']:
        line += f' · {len(s["over"])} didn\'t fit: {_names(s["over"])}'
    waiting = [w for w in s['waiting'] if w.get('why') == 'waiting']
    if waiting:
        line += f' · {len(waiting)} still being read'
    return line


def worth_saying(s: dict) -> bool:
    return bool(s.get('count') or s.get('over') or s.get('waiting'))


async def budget_view(folder: Any, room: dict, user: Any) -> dict:
    """what the room's page shows: its files as a whole send would take them (attachments come per chat)"""
    rooms = await room_docs(folder, user)
    f, kept, _ = fit(rooms, [], budget_of(room))
    return {**summary(f, len(rooms)), 'mode': files_mode(room), 'files': [d.shown() for d in kept]}

"""☁️ A-CLOUD-b · a zip dropped into a room, unpacked into files that keep their paths

Only text comes out: binaries, caches, node_modules, version-control folders and virtual environments stay in the zip
(each set-aside counted by why). A zip is refused whole, with nothing unpacked, when it is too big, holds too much, or
holds a path that climbs out of it (`../`, `/abs`, `C:\\`): nothing is ever written where a zip's path says, every
file lands in storage under its own id, its path kept as words.
"""

from __future__ import annotations

import re
import stat
import zipfile
from collections import Counter
from dataclasses import dataclass, field
from typing import IO

ZIP_MAX_BYTES = 64 * 1024 * 1024  # the zip itself
TEXT_MAX_BYTES = 32 * 1024 * 1024  # all its text, unpacked
FILE_MAX_BYTES = 2 * 1024 * 1024  # one file of it
FILES_MAX = 2000  # files kept from one zip
ENTRIES_MAX = 50_000  # entries it may hold at all (its junk included)

JUNK_DIRS = {
    '.git', '.hg', '.svn', '.bzr', 'node_modules', 'bower_components', 'jspm_packages', '__pycache__',
    '.mypy_cache', '.pytest_cache', '.ruff_cache', '.pytype', '.hypothesis', '.tox', '.nox', '.cache',
    '.parcel-cache', '.turbo', '.gradle', '.svelte-kit', '.next', '.nuxt', '.angular', '.expo', '.dart_tool',
    '.eggs', '.venv', '__MACOSX', 'site-packages', 'dist-packages', '.ipynb_checkpoints', '.terraform', '.yarn',
    '.pnpm-store', '.sass-cache', '.vercel', '.netlify', '.serverless', '.webpack',
}
JUNK_FILES = {'.ds_store', 'thumbs.db', 'desktop.ini', '.coverage', 'ehthumbs.db', 'icon\r'}
JUNK_SUFFIXES = ('.egg-info',)
BINARY_EXT = {
    'png', 'jpg', 'jpeg', 'gif', 'webp', 'bmp', 'ico', 'icns', 'tif', 'tiff', 'psd', 'ai', 'sketch', 'fig', 'xcf',
    'heic', 'avif', 'pdf', 'zip', 'gz', 'tgz', 'bz2', 'xz', 'zst', '7z', 'rar', 'tar', 'jar', 'war', 'ear', 'apk',
    'aab', 'ipa', 'dmg', 'iso', 'img', 'exe', 'msi', 'dll', 'so', 'dylib', 'a', 'o', 'obj', 'lib', 'class', 'pyc',
    'pyo', 'pyd', 'wasm', 'bin', 'dat', 'db', 'sqlite', 'sqlite3', 'mp3', 'wav', 'flac', 'ogg', 'oga', 'opus', 'm4a',
    'aac', 'mid', 'midi', 'mp4', 'm4v', 'mov', 'avi', 'mkv', 'webm', 'wmv', 'woff', 'woff2', 'ttf', 'otf', 'eot',
    'safetensors', 'ckpt', 'pt', 'pth', 'onnx', 'gguf', 'ggml', 'npy', 'npz', 'pkl', 'pickle', 'h5', 'hdf5',
    'parquet', 'feather', 'arrow', 'xls', 'xlsx', 'doc', 'docx', 'ppt', 'pptx', 'odt', 'ods', 'odp', 'key', 'pages',
    'numbers', 'blend', 'fbx', 'glb', 'stl', '3mf', 'lockb', 'jks', 'keystore', 'p12', 'pfx', 'der', 'swf', 'sav',
}
REASONS = ('junk', 'binary', 'too_big', 'link', 'locked', 'twice')


class ZipRefused(Exception):
    """a zip refused whole (nothing unpacked): `status` the door's answer, the message her words"""

    def __init__(self, message: str, status: int = 400):
        super().__init__(message)
        self.status = status


@dataclass
class Plan:
    name: str
    keep: list = field(default_factory=list)  # (ZipInfo, path)
    skipped: Counter = field(default_factory=Counter)
    declared: int = 0


@dataclass
class Unpacked:
    path: str
    text: str
    size: int


def _mb(n: int) -> str:
    return f'{n / (1024 * 1024):.0f} MB' if n >= 1024 * 1024 else f'{max(1, n // 1024)} KB'


def _shown(path: str) -> str:
    flat = re.sub(r'[\x00-\x1f]', '?', path)
    return flat if len(flat) <= 80 else flat[:77] + '…'


def clean(raw: str) -> str | None:
    """a zip entry's name as a relative path (None: a folder entry) · raises ZipRefused when it climbs out"""
    if '\x00' in raw:
        raise ZipRefused(f'a name in this zip holds a NUL byte ({_shown(raw)}): nothing was unpacked')
    name = raw.replace('\\', '/')
    if name.startswith('/') or re.match(r'^[A-Za-z]:', name) or name.startswith('//'):
        raise ZipRefused(f'a path in this zip starts outside it ({_shown(raw)}): nothing was unpacked')
    parts = [p for p in name.split('/') if p not in ('', '.')]
    if any(p == '..' for p in parts):
        raise ZipRefused(f'a path in this zip climbs out of it ({_shown(raw)}): nothing was unpacked')
    if not parts or name.endswith('/'):
        return None
    return '/'.join(parts)


VENV_PARTS = {'bin', 'Scripts', 'lib', 'Lib', 'lib64', 'include', 'Include', 'share', 'pyvenv.cfg'}


def junk(path: str, venvs: set) -> bool:
    """a cache, a package folder, a version folder, a virtual environment (a folder holding `pyvenv.cfg`; at the
    zip's top, only its own folders: her code beside it stays)"""
    parts = path.split('/')
    if parts[-1].lower() in JUNK_FILES:
        return True
    if any(p in JUNK_DIRS or p.lower().endswith(JUNK_SUFFIXES) for p in parts[:-1]):
        return True
    for v in venvs:
        if (v == '' and parts[0] in VENV_PARTS) or (v and path.startswith(v + '/')):
            return True
    return False


def binary_name(path: str) -> bool:
    name = path.rsplit('/', 1)[-1].lower()
    return '.' in name and name.rsplit('.', 1)[-1] in BINARY_EXT


def is_link(info: zipfile.ZipInfo) -> bool:
    return info.create_system == 3 and stat.S_ISLNK(info.external_attr >> 16)


def text_of(raw: bytes) -> str | None:
    """its words, when it is text (UTF-8, no NUL) · None: a binary"""
    if b'\x00' in raw[:8192]:
        return None
    try:
        text = raw.decode('utf-8')
    except UnicodeDecodeError:
        return None
    return text[1:] if text.startswith('\ufeff') else text


def plan(zf: zipfile.ZipFile, name: str) -> Plan:
    """what a zip would give, before a byte of it is read · raises ZipRefused (the whole zip, nothing unpacked)"""
    infos = zf.infolist()
    if len(infos) > ENTRIES_MAX:
        raise ZipRefused(f'this zip holds {len(infos):,} entries: a room unpacks up to {ENTRIES_MAX:,}', 413)
    named = [(info, clean(info.filename)) for info in infos]  # every path checked first: one escape refuses all
    venvs = {(path.rsplit('/', 1)[0] if '/' in path else '') for _, path in named
             if path and path.rsplit('/', 1)[-1] == 'pyvenv.cfg'}
    out = Plan(name=name)
    seen = set()
    for info, path in named:
        if path is None or info.is_dir():
            continue
        if junk(path, venvs):
            out.skipped['junk'] += 1
        elif is_link(info):
            out.skipped['link'] += 1
        elif info.flag_bits & 0x1:
            out.skipped['locked'] += 1
        elif binary_name(path):
            out.skipped['binary'] += 1
        elif info.file_size > FILE_MAX_BYTES:
            out.skipped['too_big'] += 1
        elif path in seen:
            out.skipped['twice'] += 1
        else:
            seen.add(path)
            out.keep.append((info, path))
            out.declared += info.file_size
    if len(out.keep) > FILES_MAX:
        raise ZipRefused(f'this zip holds {len(out.keep):,} files once its junk is set aside: a room takes up to '
                         f'{FILES_MAX:,} at once', 413)
    if out.declared > TEXT_MAX_BYTES:
        raise ZipRefused(f'unpacked, this zip would be {_mb(out.declared)} of files: a room takes up to '
                         f'{_mb(TEXT_MAX_BYTES)} at once', 413)
    return out


def unpack(zf: zipfile.ZipFile, p: Plan) -> list[Unpacked]:
    """the kept files' words (a header that lied about its size is read no further than the cap)"""
    out, total = [], 0
    for info, path in p.keep:
        try:
            with zf.open(info) as fh:
                raw = fh.read(FILE_MAX_BYTES + 1)
        except (RuntimeError, NotImplementedError, zipfile.BadZipFile, OSError, EOFError):
            p.skipped['locked' if info.flag_bits & 0x1 else 'binary'] += 1
            continue
        if len(raw) > FILE_MAX_BYTES:
            p.skipped['too_big'] += 1
            continue
        total += len(raw)
        if total > TEXT_MAX_BYTES:
            raise ZipRefused(f'unpacked, this zip grows past {_mb(TEXT_MAX_BYTES)} of files: nothing was unpacked', 413)
        text = text_of(raw)
        if text is None:
            p.skipped['binary'] += 1
            continue
        out.append(Unpacked(path=path, text=text, size=len(raw)))
    return out


def read(fh: IO[bytes], name: str) -> tuple[Plan, list[Unpacked]]:
    """a zip's whole answer: its plan and its text (raises ZipRefused)"""
    try:
        zf = zipfile.ZipFile(fh)
    except (zipfile.BadZipFile, zipfile.LargeZipFile, OSError, ValueError):
        raise ZipRefused("this isn't a zip I can open")
    with zf:
        p = plan(zf, name)
        files = unpack(zf, p)
    return p, files


def skipped_line(skipped: Counter) -> str:
    words = {'junk': 'caches, packages and version folders', 'binary': 'binaries', 'too_big': 'too big (over 2 MB)',
             'link': 'links', 'locked': 'locked', 'twice': 'named twice'}
    return ' · '.join(f'{n:,} {words[k]}' for k in REASONS if (n := skipped.get(k)))


def storage_name(path: str) -> str:
    """the file's name in storage (its own id goes before it): letters, digits and a few marks only"""
    base = path.rsplit('/', 1)[-1]
    safe = re.sub(r'[^\w.\-+@]', '_', base).lstrip('.') or 'file'
    return safe[:120]

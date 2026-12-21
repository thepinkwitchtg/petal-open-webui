"""
petal_md 📝 — her md wins (§11.10), for the fork's small sectioned asks (A58: her picture notes, the fusion read)

a shipped md beside the code holds neutral words in `## section` blocks; her copy in
`Petal-App-Data/petal-open-webui/<name>` wins section by section: a section she left out speaks the shipped words, a
section she emptied stays silent. comments (`<!-- … -->`) are never words. facts reach the words only through slots
(`{{slot}}`, filled by petal_lounge.render: a line whose fact is empty right now stays unsaid, a line with an unknown
slot is skipped and named). nothing here writes her copy: she makes it by copying the shipped file.
"""

from __future__ import annotations

import hashlib
import os
import re
from pathlib import Path

_COMMENTS = re.compile(r'<!--.*?-->', re.S)
_SECTION = re.compile(r'^##[ \t]+(.+?)[ \t]*$', re.M)


def home() -> Path:
    root = Path(os.environ.get('PETAL_APP_DATA') or '~/Gardens/Documents/Petal-App-Data').expanduser()
    return root / 'petal-open-webui'


def sections(text: str, names: tuple) -> dict:
    """'## name' sections of an md, comments dropped → {name: words} (only the names asked for, the first of each)"""
    text = _COMMENTS.sub('', text or '')
    out: dict = {}
    heads = list(_SECTION.finditer(text))
    for i, h in enumerate(heads):
        end = heads[i + 1].start() if i + 1 < len(heads) else len(text)
        name = h.group(1).strip().lower()
        if name in names and name not in out:
            out[name] = text[h.end():end].strip('\n')
    return out


def _mtime(p: Path) -> float | None:
    try:
        return p.stat().st_mtime
    except OSError:
        return None


class Words:
    """one sectioned ask: shipped words beside the code, her copy in her folder"""

    def __init__(self, shipped: Path, name: str, names: tuple):
        self.shipped = shipped
        self.name = name
        self.names = tuple(names)
        self._memo: dict = {'key': None, 'doc': None}

    def path(self) -> Path:
        return home() / self.name

    def words(self) -> dict:
        """{section: (words, by)} · by 'yours' (her copy holds the section: emptied stays silent) · 'shipped'"""
        mine = self.path()
        key = (_mtime(self.shipped), _mtime(mine), str(mine))
        if self._memo['key'] == key and self._memo['doc'] is not None:
            return self._memo['doc']
        try:
            shipped = sections(self.shipped.read_text(encoding='utf-8'), self.names)
        except OSError:
            shipped = {}
        try:
            hers = sections(mine.read_text(encoding='utf-8'), self.names) if key[1] is not None else {}
        except OSError:
            hers = {}
        doc = {}
        for n in self.names:
            if n in hers:
                doc[n] = (hers[n] if hers[n].strip() else '', 'yours')
            else:
                doc[n] = (shipped.get(n, ''), 'shipped')
        self._memo.update(key=key, doc=doc)
        return doc

    def state(self) -> dict:
        """{path, by: {section: yours | shipped}, shipped_sha} · for her settings and the landing's numbers"""
        try:
            sha = hashlib.sha256(self.shipped.read_bytes()).hexdigest()[:12]
        except OSError:
            sha = None
        return {'path': f'petal-open-webui/{self.name}', 'by': {n: by for n, (_w, by) in self.words().items()},
                'shipped_sha': sha}

"""🧪 py · the fork's build (A-VIBES-b · dec 24: her rig served look.css and the fonts as 404, tokens v0.3, after a
full build, until --skin) · on a copy of the script in a stand-in fork, with a stand-in npm and uv, never her rig:
a full build syncs the skin into backend static too · it re-seats the editable install with
`uv pip install --python <her OWUI python> -e .` · a missing uv never stops it (it says so) · --skin still syncs alone
· a failed amber snapshot still stops before building"""

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from env import FORK  # noqa: E402
from check import Suite  # noqa: E402

S = Suite('py · units-build')

SCRIPT = FORK / 'petal-build.sh'
SKIN = FORK / 'static' / 'static' / 'petal'
WORK = Path(tempfile.mkdtemp(prefix='petal-build-'))
BASH = shutil.which('bash') or '/bin/bash'


def stand_in(tag: str, amber_ok: bool = True, uv: bool = True) -> dict:
    """a stand-in fork (the real skin, an old tokens.css in backend static), its tools, and the env to run it"""
    root = WORK / tag / 'fork'
    home = WORK / tag / 'home'
    tools = WORK / tag / 'tools'
    for d in (root, home, tools):
        d.mkdir(parents=True, exist_ok=True)
    shutil.copy2(SCRIPT, root / 'petal-build.sh')
    shutil.copytree(SKIN, root / 'static' / 'static' / 'petal')
    (root / 'static' / 'static' / 'custom.css').write_text("@import url('/static/petal/theme.css');\n")
    (root / 'static' / 'static' / 'loader.js').write_text('// loader\n')
    back = root / 'backend' / 'open_webui' / 'static' / 'petal'
    back.mkdir(parents=True)
    (back / 'tokens.css').write_text('/* 🌸 petal · tokens  ·  v0.3 (stale) */\n')
    (root / 'petal-ghost-check.sh').write_text('#!/bin/bash\necho "👻 ghost check ran"\n')
    logs = WORK / tag / 'logs'
    logs.mkdir()
    # npm: `run build` copies static/ into build/ as vite does · uv: writes down what it was asked
    (tools / 'npm').write_text(f'#!/bin/bash\necho "$@" >> "{logs}/npm"\n'
                               '[[ "$1 $2" == "run build" ]] && mkdir -p build && cp -r static/. build/\nexit 0\n')
    if uv:
        (tools / 'uv').write_text(f'#!/bin/bash\necho "$@" >> "{logs}/uv"\nexit 0\n')
    py = home / '.venvs' / 'openwebui' / 'bin' / 'python'
    py.parent.mkdir(parents=True)
    py.write_text('#!/bin/bash\nexit 0\n')
    amber = home / 'amber.py'
    amber.write_text(f'import sys\nopen({str(logs / "amber")!r}, "a").write(" ".join(sys.argv[1:]) + "\\n")\n'
                     f'sys.exit({0 if amber_ok else 1})\n')
    for f in (tools / 'npm', tools / 'uv', py, root / 'petal-ghost-check.sh'):
        if f.exists():
            f.chmod(0o755)
    # PATH: the stand-in tools, then a bin of its own holding only what the script and the stand-ins call (cp ·
    # mkdir · chmod · git · python3): never a real npm or uv
    bin_ = WORK / tag / 'bin'
    bin_.mkdir()
    for name in ('cp', 'mkdir', 'chmod', 'git', 'python3'):
        real = shutil.which(name)
        if real:
            (bin_ / name).symlink_to(real)
    path = os.pathsep.join([str(tools), str(bin_)])
    env = {'PATH': path, 'HOME': str(home), 'PETAL_BUILD_ROOT': str(root), 'PETAL_AMBER_PY': str(amber), 'LANG': 'C.UTF-8'}
    return {'root': root, 'logs': logs, 'py': py, 'env': env}


def run(si: dict, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run([BASH, str(si['root'] / 'petal-build.sh'), *args], cwd=str(si['root']), env=si['env'],
                          capture_output=True, text=True, timeout=120)


def read(p: Path) -> str:
    return p.read_text() if p.exists() else ''


def same_tree(a: Path, b: Path) -> list:
    """the files under a that b lacks or holds otherwise"""
    out = []
    for f in sorted(a.rglob('*')):
        if f.is_file():
            g = b / f.relative_to(a)
            if not g.exists() or g.read_bytes() != f.read_bytes():
                out.append(str(f.relative_to(a)))
    return out


def full_build_syncs_skin():
    si = stand_in('full')
    p = run(si)
    assert p.returncode == 0, f'exit {p.returncode}: {(p.stdout + p.stderr)[-800:]}'
    src = si['root'] / 'static' / 'static' / 'petal'
    for dest in ('build/static/petal', 'backend/open_webui/static/petal'):
        miss = same_tree(src, si['root'] / dest)
        assert not miss, f'{dest} lacks {miss[:6]}'
    back = si['root'] / 'backend' / 'open_webui' / 'static'
    assert 'v0.3 (stale)' not in read(back / 'petal' / 'tokens.css'), 'backend static still holds the old tokens'
    for f in ('look.css', 'fonts/fonts.json', 'fonts/JosefinSans-Variable.ttf'):
        assert (back / 'petal' / f).exists(), f'backend static lacks petal/{f}'
    assert read(back / 'custom.css') and read(back / 'loader.js'), 'custom.css + loader.js beside the skin'
    assert read(si['logs'] / 'npm').strip() == 'run build', read(si['logs'] / 'npm')
    assert read(si['logs'] / 'amber').strip() == 'snapshot --kind prebuild', read(si['logs'] / 'amber')
    assert 'skin + face synced into build/ and backend static' in p.stdout, p.stdout[-600:]
    assert '👻 ghost check ran' in p.stdout, 'the ghost check still runs at the end'
    return f"{len(list(src.rglob('*')))} skin files in backend static"


def full_build_reseats_with_uv():
    si = stand_in('uv')
    p = run(si)
    assert p.returncode == 0, f'exit {p.returncode}: {(p.stdout + p.stderr)[-800:]}'
    want = f"pip install --python {si['py']} -e . --quiet"
    assert read(si['logs'] / 'uv').strip() == want, f"uv was asked: {read(si['logs'] / 'uv')!r}"
    assert 'pip install' not in read(si['logs'] / 'npm'), 'no pip anywhere else'
    return want.replace(str(si['py']), '<her OWUI python>')


def uv_missing_never_stops():
    si = stand_in('nouv', uv=False)
    p = run(si)
    assert p.returncode == 0, f'a missing uv stopped the build: exit {p.returncode}: {(p.stdout + p.stderr)[-800:]}'
    assert 'uv not found' in p.stdout, p.stdout[-600:]
    assert (si['root'] / 'backend/open_webui/static/petal/look.css').exists(), 'the skin synced anyway'
    assert '✨ done' in p.stdout and '👻 ghost check ran' in p.stdout, 'the build went to its end'
    return 'said so · the skin synced · the build ended'


def no_owui_python_never_stops():
    si = stand_in('nopy')
    si['py'].unlink()
    p = run(si)
    assert p.returncode == 0, f'exit {p.returncode}: {(p.stdout + p.stderr)[-800:]}'
    assert 'no OWUI python' in p.stdout and not read(si['logs'] / 'uv'), p.stdout[-600:]
    return 'said so · uv never asked'


def skin_alone_still_syncs():
    si = stand_in('skin')
    (si['root'] / 'build' / 'static').mkdir(parents=True)
    p = run(si, '--skin')
    assert p.returncode == 0, f'exit {p.returncode}: {(p.stdout + p.stderr)[-800:]}'
    assert not same_tree(si['root'] / 'static/static/petal', si['root'] / 'backend/open_webui/static/petal')
    assert not read(si['logs'] / 'npm') and not read(si['logs'] / 'uv') and not read(si['logs'] / 'amber'), 'nothing else ran'
    return 'synced alone'


def amber_failure_still_stops():
    si = stand_in('amber', amber_ok=False)
    p = run(si)
    assert p.returncode == 1 and 'amber snapshot failed' in p.stdout, f'exit {p.returncode}: {p.stdout[-400:]}'
    assert not read(si['logs'] / 'npm'), 'it built anyway'
    return 'not building'


for label, fn in [
    ('a full build syncs the skin into backend static too', full_build_syncs_skin),
    ('a full build re-seats the editable install with uv (her OWUI venv has no pip)', full_build_reseats_with_uv),
    ('a missing uv never stops the build, it says so', uv_missing_never_stops),
    ('no OWUI python at its place never stops the build, it says so', no_owui_python_never_stops),
    ('--skin still syncs alone', skin_alone_still_syncs),
    ('a failed amber snapshot still stops before building', amber_failure_still_stops),
]:
    S.check(label, fn)

shutil.rmtree(WORK, ignore_errors=True)
sys.exit(S.done())

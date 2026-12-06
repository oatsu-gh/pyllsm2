"""Sync vendored ciglet sources from a local ciglet checkout.

Usage (from the workspace root):
    uv run python pyllsm2/tools/sync_ciglet.py            # copy + record commit
    uv run python pyllsm2/tools/sync_ciglet.py --check    # exit 1 if vendor differs
"""

import argparse
import filecmp
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SRC = ROOT.parent / 'ciglet'
DST = ROOT / 'vendor' / 'libllsm2' / 'external' / 'ciglet'
VERSION_FILE = DST / 'UPSTREAM_COMMIT'
FILES = [
    'ciglet.c',
    'ciglet.h',
    'readme.md',
    'external/fast_median.c',
    'external/fastapprox-all.h',
    'external/fastapprox-all-nosimd.h',
    'external/fftsg_h.c',
    'external/wavfile.c',
]


def git(src: Path, *args: str) -> str:
    """Run git in `src` and return stripped stdout."""
    return subprocess.run(
        ['git', '-C', str(src), *args], check=True, capture_output=True, text=True
    ).stdout.strip()


def git_try(src: Path, *args: str) -> str:
    """Like `git`, but return '' on failure."""
    try:
        return git(src, *args)
    except subprocess.CalledProcessError:
        return ''


def record(src: Path) -> str:
    """Build the UPSTREAM_COMMIT line: commit, branch, origin url, pushed state."""
    commit = git(src, 'rev-parse', 'HEAD')
    branch = git(src, 'rev-parse', '--abbrev-ref', 'HEAD')
    url = git_try(src, 'remote', 'get-url', 'origin') or 'no-origin'
    pushed = 'pushed' if git_try(src, 'branch', '-r', '--contains', 'HEAD') else 'unpushed'
    return f'{commit} ({branch}, {url}, {pushed})\n'


def main() -> int:
    """Copy files from ciglet (or only check with --check)."""
    ap = argparse.ArgumentParser()
    ap.add_argument('--src', type=Path, default=DEFAULT_SRC)
    ap.add_argument('--check', action='store_true')
    args = ap.parse_args()
    src: Path = args.src

    missing = [f for f in FILES if not (src / f).is_file()]
    if missing:
        sys.exit(f'missing in {src}: {missing}')

    diff = [
        f
        for f in FILES
        if not (DST / f).is_file() or not filecmp.cmp(src / f, DST / f, shallow=False)
    ]
    if args.check:
        for f in diff:
            print(f'differs: {f}')
        recorded = VERSION_FILE.read_text() if VERSION_FILE.is_file() else ''
        head = git(src, 'rev-parse', 'HEAD')
        if recorded.split(' ')[0] != head:
            print(
                f'UPSTREAM_COMMIT mismatch: recorded {recorded.split(" ")[0][:7] or "none"}, HEAD {head[:7]}'
            )
            return 1
        return 1 if diff else 0

    if git(src, 'status', '--porcelain', '--', *FILES):
        sys.exit(f'{src} has uncommitted changes in synced files; commit them first')

    for f in FILES:
        (DST / f).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src / f, DST / f)
    line = record(src)
    VERSION_FILE.write_text(line)
    print(f'synced {len(FILES)} files from {line[:7]} ({len(diff)} changed)')
    return 0


if __name__ == '__main__':
    sys.exit(main())

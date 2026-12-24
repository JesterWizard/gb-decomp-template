#!/usr/bin/env python3
"""Remove untracked, non-ignored files at the repository root.

Worker shell redirects occasionally create root files such as `=150`, `660`,
`expr`, `unk0_9` or `half.unk0_9`. They are never intentional. This lists (or
deletes) every root-level *file* that is neither tracked nor git-ignored, so
`git add -A` cannot pick them up.

    python3 tools/decomp/clean_root.py            # list only
    python3 tools/decomp/clean_root.py --delete   # remove
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=str(ROOT), capture_output=True, text=True).stdout


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--delete", action="store_true")
    a = ap.parse_args()

    tracked = {p for p in git("ls-tree", "--name-only", "HEAD").splitlines() if p}
    strays = []
    for p in sorted(ROOT.iterdir()):
        if not p.is_file() or p.name in tracked:
            continue
        if git("check-ignore", p.name).strip():
            continue
        if p.name.startswith(".git"):
            continue
        strays.append(p)

    for p in strays:
        print(("removed " if a.delete else "stray   ") + p.name)
        if a.delete:
            p.unlink(missing_ok=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

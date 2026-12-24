#!/usr/bin/env python3
"""Insert auto-style labels (Call_BBB_AAAA) at instruction boundaries that have none (stage 2).

  addlabel.py 02:4B4E 10:6BD2 ...      # or: addlabel.py --from FILE (one BB:AAAA per line)

mgbdis only labels addresses it saw a direct jp/call/jr to. Far-call tables, banked
trampolines and jump tables reach code it never labelled; this makes those entry points
nameable with symbols.py. Pure label insertion: ROM bytes cannot change (make compare checks).
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common  # noqa: E402
from common import LABEL_RE, SECTION_RE  # noqa: E402


def index_addresses() -> dict[tuple[int, int], tuple[Path, int, bool]]:
    """(bank, addr) -> (file, line index of the instruction, has_label_directly_above)"""
    out = {}
    for path in common.asm_files():
        lines = path.read_text().splitlines()
        bank = addr = 0
        for i, raw in enumerate(lines):
            m = SECTION_RE.match(raw.strip())
            if m:
                addr = int(m.group(3), 16) if m.group(3) else 0
                bank = int(m.group(4), 16) if m.group(4) else 0
                continue
            if LABEL_RE.match(raw):
                continue
            ins = common.split_instr(raw)
            if not ins:
                continue
            mn, ops = ins
            if mn in common.DATA_DIRECTIVES:
                addr += common._data_size(mn, ops) or 0
                continue
            j = i - 1
            labelled = False
            while j >= 0 and (not lines[j].strip() or LABEL_RE.match(lines[j])):
                if LABEL_RE.match(lines[j]):
                    labelled = True
                j -= 1
            out[(bank, addr)] = (path, i, labelled)
            addr += common.instr_size(mn, ops) or 1
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("addrs", nargs="*")
    ap.add_argument("--from", dest="src")
    a = ap.parse_args()
    want = list(a.addrs)
    if a.src:
        want += [l.strip() for l in Path(a.src).read_text().split() if l.strip()]
    idx = index_addresses()
    edits: dict[Path, list[tuple[int, str]]] = {}
    added = skipped = missing = 0
    for w in sorted(set(want)):
        b, ad = common.parse_key(w)
        hit = idx.get((b, ad))
        if not hit:
            print(f"skip {w}: not an instruction boundary")
            missing += 1
            continue
        path, i, labelled = hit
        if labelled:
            skipped += 1
            continue
        edits.setdefault(path, []).append((i, f"Call_{b:03x}_{ad:04x}:"))
        added += 1
    for path, ed in edits.items():
        lines = path.read_text().splitlines()
        for i, label in sorted(ed, reverse=True):
            lines.insert(i, label)
        path.write_text("\n".join(lines) + "\n")
    print(f"addlabel: {added} added, {skipped} already labelled, {missing} not found")
    return 0


if __name__ == "__main__":
    sys.exit(main())

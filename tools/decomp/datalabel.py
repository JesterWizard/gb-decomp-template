#!/usr/bin/env python3
"""Insert named labels inside `db` data runs (stage 2); splits a `db` line where the address falls mid-line.

  datalabel.py 02:4000=LevelHeader 02:4008=LevelPalettes ...   # or: datalabel.py --from FILE (one BB:AAAA=Name per line)

Companion of addlabel.py for data: ROM bytes cannot change (make compare checks). Refuses an address that is
in a line that is not plain `db $xx` bytes, and an address that already has a label (use symbols.py set).
"""
from __future__ import annotations

import argparse
import re
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common  # noqa: E402
from common import LABEL_RE, SECTION_RE  # noqa: E402

DS_RE = re.compile(r"^(\s*)ds\s+(\$?[0-9a-fA-F]+)\s*,\s*(\$[0-9a-fA-F]{2})\s*$")
DB_RE = re.compile(r"^(\s*)db\s+((?:\$[0-9a-fA-F]{2}\s*,\s*)*\$[0-9a-fA-F]{2})\s*$")


def apply_to_file(path: Path, wants: dict[int, str]) -> list[str]:
    """wants: addr -> name for this file's bank. Returns error strings."""
    lines = path.read_text().splitlines()
    out, errs, addr, pending = [], [], 0, dict(wants)
    for raw in lines:
        m = SECTION_RE.match(raw.strip())
        if m:
            addr = int(m.group(3), 16) if m.group(3) else 0x4000
            out.append(raw)
            continue
        if LABEL_RE.match(raw):
            out.append(raw)
            if addr in pending:
                errs.append(f"{addr:04x}: already labelled ({raw.strip()}); use symbols.py set")
                del pending[addr]
            continue
        ins = common.split_instr(raw)
        if not ins:
            out.append(raw)
            continue
        mn, ops = ins
        size = (common._data_size(mn, ops) if mn in common.DATA_DIRECTIVES else common.instr_size(mn, ops)) or 1
        hit = [a for a in pending if addr <= a < addr + size]
        if not hit:
            out.append(raw)
            addr += size
            continue
        dsm = DS_RE.match(raw)
        if dsm:
            n, fill = int(dsm.group(2).replace("$", "0x"), 0), dsm.group(3)
            pos = 0
            for a in sorted(hit) + [None]:
                end = (a - addr) if a is not None else n
                if end > pos:
                    out.append(f"{dsm.group(1)}ds {end - pos}, {fill}")
                if a is not None:
                    out.append("")
                    out.append(f"{pending.pop(a)}:")
                    pos = end
            addr += size
            continue
        dm = DB_RE.match(raw)
        if not dm:
            for a in hit:
                errs.append(f"{a:04x}: inside non-db line `{raw.strip()}`")
                del pending[a]
            out.append(raw)
            addr += size
            continue
        vals = [v.strip() for v in dm.group(2).split(",")]
        cuts = sorted(hit)
        start = 0
        for a in cuts + [None]:
            end = (a - addr) if a is not None else len(vals)
            if end > start:
                out.append(f"{dm.group(1)}db " + ", ".join(vals[start:end]))
            if a is not None:
                out.append("")
                out.append(f"{pending.pop(a)}:")
                start = end
        addr += size
    for a in sorted(pending):
        if addr <= a < 0x8000:     # past the last emitted byte: the file ends before the (zero) padding the linker adds
            if a > addr:
                out.append(f"    ds {a - addr}, $00")
            out += ["", f"{pending[a]}:"]
            addr = a
        else:
            errs.append(f"{a:04x}: address not found")
    path.write_text("\n".join(out) + "\n")
    return errs


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("items", nargs="*")
    ap.add_argument("--from", dest="src")
    a = ap.parse_args()
    items = list(a.items)
    if a.src:
        items += [l.strip() for l in Path(a.src).read_text().splitlines() if l.strip()]
    per = defaultdict(dict)
    for it in items:
        k, name = it.split("=")
        b, ad = k.split(":")
        per[int(b, 16)][int(ad, 16)] = name
    bad = 0
    for bank, wants in sorted(per.items()):
        path = common.bank_file(bank)
        for e in apply_to_file(path, wants):
            print(f"{bank:02x}:{e}")
            bad += 1
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())

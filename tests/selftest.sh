#!/usr/bin/env bash
# End-to-end smoke test on a synthetic ROM: init -> compare -> analyze -> name -> block
# -> redisasm -> carve. Runs in a temp copy so the working tree is untouched.
# Needs tools/rgbds + tools/mgbdis (bash build_tools.sh).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
cd "$ROOT"
tar --exclude=./.git --exclude=./build -cf - . | tar -xf - -C "$TMP"
cd "$TMP"
export PATH="$TMP/tools/rgbds:$PATH"
command -v rgbasm >/dev/null || { echo "selftest: rgbasm missing (bash build_tools.sh)"; exit 1; }

echo "== build fixture ROM"
( cd tests/fixture && rgbasm -o /tmp/fixture.$$.o fixture.asm && rgblink -o "$TMP/baserom.gbc" /tmp/fixture.$$.o \
  && rgbfix -v -c -m MBC1 -t FIXTURE -p 0xFF "$TMP/baserom.gbc" && rm -f /tmp/fixture.$$.o )

echo "== init + compare"
./init_project.sh --name fixture --game-name Fixture
make compare | tail -1

echo "== analyze"
python3 tools/decomp/analyze.py --check
python3 tools/decomp/analyze.py
python3 - <<'PY'
import json
s = json.load(open("analysis/suspects.json"))
assert s, "expected the string/pointer table after reti to be flagged"
print("suspects:", [(x["key"], x["approx_size"]) for x in s])
f = json.load(open("analysis/functions.json"))
assert "Call_000_0184" in f and f["Call_000_0184"]["callers"], f.keys()
PY

echo "== blocks: mark the pointer table + string as data, re-disassemble"
python3 tools/decomp/symbols.py block data 00:01a1 12
python3 tools/decomp/symbols.py generate
python3 tools/decomp/redisasm.py --force
python3 tools/decomp/analyze.py
python3 - <<'PY'
import json
assert not json.load(open("analysis/suspects.json")), "suspect should be gone after .data block"
PY

echo "== names + RAM, apply"
python3 tools/decomp/symbols.py set 00:0184 ClearMem --confidence high --evidence "zeroes BC bytes starting at HL"
python3 tools/decomp/symbols.py ram C000 wFrameCounter --evidence "inc'd every frame in the VBlank handler"
python3 tools/decomp/symbols.py ram FF80 hScratch --evidence "written by AddScore"
python3 tools/decomp/symbols.py apply
grep -q "ClearMem" src/bank_000.asm && grep -q "wFrameCounter" src/bank_000.asm && grep -q "hScratch" src/bank_000.asm
make compare | tail -1

echo "== redisasm picks the names up natively"
python3 tools/decomp/redisasm.py --force --no-compare
grep -q "^ClearMem" src/bank_000.asm
python3 tools/decomp/symbols.py apply
make compare | tail -1

echo "== docs + tier + status"
make analyze >/dev/null
python3 tools/decomp/document.py
python3 tools/decomp/tier.py
python3 tools/decomp/report_status.py | sed -n 1,8p

echo "== most-called first, and docs follow a rename"
python3 tools/decomp/symbols.py list --unnamed --by-callers | tee /tmp/unnamed.$$ 
grep -q "callers" /tmp/unnamed.$$; rm -f /tmp/unnamed.$$
printf '# ClearMem\n\nZeroes BC bytes at HL.\n' > docs/functions/ClearMem.md
python3 tools/decomp/symbols.py set 00:0184 ZeroMemory --confidence high --evidence "zeroes BC bytes starting at HL"
test ! -e docs/functions/ClearMem.md && grep -q "^# ZeroMemory" docs/functions/ZeroMemory.md
grep -q "Zeroes BC bytes" docs/functions/ZeroMemory.md
python3 tools/decomp/symbols.py apply
make compare | tail -1

echo "== freeze + carve"
python3 tools/decomp/redisasm.py --freeze
python3 tools/decomp/carve.py ZeroMemory Call_000_018c engine/memory.asm
make compare | tail -1
test -f src/engine/memory.asm

echo "== stage-2 helpers: RAM rename, labels, batch names, review"
python3 tools/decomp/symbols.py ram C000 wTick --evidence "inc'd every frame in the VBlank handler"
python3 tools/decomp/symbols.py apply
grep -q "wTick" src/bank_000.asm && ! grep -rq "wFrameCounter" src/*.asm src/engine
python3 tools/decomp/addlabel.py 00:0186
grep -q "^Call_000_0186:" src/engine/memory.asm
echo '[{"at":"00:0186","name":"ClearLoop","conf":"medium","ev":"counter step inside ZeroMemory"}]' > batch.json
python3 tools/decomp/batch_name.py batch.json
grep -q "ClearLoop" src/engine/memory.asm
python3 tools/decomp/datalabel.py 00:0114=LogoSecondRow
grep -q "^LogoSecondRow:" src/bank_000.asm
python3 tools/decomp/review_names.py
grep -q ClearLoop docs/naming-review.md
if python3 -c "import PIL" 2>/dev/null; then python3 tools/decomp/gfxdump.py 0 && test -s docs/gfx/bank_00.png; fi
if python3 -c "import pyboy" 2>/dev/null; then python3 tools/decomp/trace_run.py 600 && grep -q ZeroMemory analysis/trace.json; fi
python3 - <<'PY'
import sys
sys.path.insert(0, "tools/decomp")
import common
assert common.instr_size("db", r'"a\nb\\", 0') == 5  # escapes are one byte each
PY
make compare | tail -1

echo "selftest OK"

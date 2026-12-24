# Workflow lessons

Carried over from the GBA matching-decomp project (agbcc), keeping only what is
architecture-independent, plus the GB-specific loop.

## General

- **Root-cause, don't chase.** When `make compare` fails after an edit, `cmp -l a.gbc b.gbc | head`
  tells you the first differing offset. Map it to a label (`<FILE_NAME>.sym`), bisect by
  reverting half the edit. Never retry variations hoping one works.
- **Names are claims.** Evidence first: the caller that proves it, the register contract,
  the RAM it touches. Prefer an honest `Call_BBB_AAAA` to a wrong name that misfiles code in
  `docs/`.
- **Manifests are tracked.** `analysis/symbols.json`, `analysis/blocks.json` and
  `baserom.sym` are the record of what you learned. Generated-and-ignored things must be
  regenerable from tracked ones. (The GBA project lost a manifest to `make tidy` because it
  lived under `build/`.)
- **Renames go through the tool.** A plain text replace corrupts strings, comments and
  local labels.
- **A tool that deletes things needs a dry run.** Same lesson as `prune_drafts.py --apply`
  wiping a user's drafts: `redisasm.py` therefore refuses with uncommitted edits in `src/`.
- **Report `make` explicitly**, commit only when asked, never with a failing compare.
- **Ping when done:** `tools/notify_done.sh "<game> decomp" "<summary>"` as the last step.

## Choosing what to do next

- **Measure before planning a batch.** `report_status.py` first. Finish free work before new
  work: suspects, names recorded but not applied (`symbols.py apply` warnings), stubs that
  still say TODO. Interrupted sessions leave these behind.
- **Order by leverage, not by address.** `symbols.py list --unnamed --by-callers` puts the
  most-called functions first; each one makes many callers readable.
- **Classify the problem before working on it.** A data-as-code region, an unnamed leaf and a
  banked dispatcher need different methods. One list sorted by size or address hides that.
- **Name clones together.** Copy the reasoning from an understood sibling and check only what
  differs.
- **Time-box a name.** If a few minutes of reading does not produce evidence, keep
  `Call_BBB_AAAA`, note what you learned, and move on.

## Keeping the context small

- Do not re-read long docs every session. Start with the scripts and open a doc by the
  symptom you have.
- Print the top few rows of a sweep or search, not the whole table or listing.
- An old note, doc or name is a hypothesis. Re-check it against the current asm before
  building on it.
- Write a lesson down when something cost you real time: symptom, cause, fix. A new lesson
  that replaces an old one should remove it, so two files never give different rules.

## Parallel agents

- Workers are **read-only**: each gets its own scratch directory and a list that no other
  worker has, and reports proposed names with evidence. One integrator runs `symbols.py`,
  `apply` and `make compare`. Two writers would overwrite `analysis/symbols.json` and share
  one ROM. (`.claude/skills/orchestrate/` runs editing workers one at a time instead.)
- A worker's report is a claim. Rebuild and spot-check its evidence before accepting it.
- Before `git add`, run `python3 tools/decomp/clean_root.py`: stray shell redirects leave odd
  files at the repository root.

## Emulator / save testing

- Emulators write battery saves next to the ROM (PyBoy: `<rom>.ram`, on `stop()`). Test a real
  save on a copy of both ROM and save in a temp directory, or call `stop(save=False)`.
- A trace is ground truth for what ran, not for what did not: a function that never executed in
  a scripted session is still a static guess.

## GB specific

- Fix data-as-code *first*. Every later analysis (call graph, RAM refs) is polluted by
  instructions that are really tables.
- Use an emulator trace if you can get one: executed addresses are ground truth for `.code`,
  and everything never executed that mgbdis called code is a candidate for `.data`.
- Name the bank switcher, VBlank handler, joypad reader, memcpy/memset, and the text printer
  before anything else; they appear in nearly every function's callee list.
- Freeze early. Once suspects are mostly noise, `redisasm.py --freeze` and hand-edit; stage 1
  re-disassembly is destructive by design.
- Keep per-bank `make compare` green at every step; a failing compare after a `carve` is
  rolled back for you, a failing compare after a hand edit is yours to bisect.

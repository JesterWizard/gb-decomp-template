# Contributing

Using the template on a game: follow [docs/new-game-checklist.md](docs/new-game-checklist.md).

## Improving the template itself

- **Stay game-agnostic.** No hardcoded ROM/RAM addresses, symbol names or layouts from a
  particular game in `tools/`. Read them from the baserom, `project.mk` or `analysis/`.
- **Run `make selftest`.** When you add or fix a tool, add the case to `tests/selftest.sh`.
  The fixture is synthetic, so also try the change on a real ROM when you can and say which
  in the pull request.
- **Bring lessons back.** A fix or lesson found while working on a game belongs here too:
  `docs/lessons/` as symptom, cause, fix.
- Never commit ROMs, save files, build outputs or extracted game assets.

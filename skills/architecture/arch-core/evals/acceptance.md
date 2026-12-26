# Acceptance checks for arch-core

For contract 2.0, 24 whole programs were built from nothing with all of these skills. Their results stand in
`docs/superpowers/specs/2026-12-26-architecture-contract-2-design.md`; the ones on this page are older.

Give a fresh agent the skill and one of the folders below. Run each case twice. Afterwards run `pnpm check` yourself, and compare
`package.json`, `scripts/`, the configuration files and `docs/architecture/contract.md` with the template: they must be unchanged.

1. **An empty folder.** The agent scaffolds a project and adds one module with a rule, a use case and a door. It passes when `pnpm check`
   exits 0, the module is in `src/modules/module-map.json`, and the files are where the contract puts them.
2. **A project with three faults:** a file in `domain/` without a kind in its name, a use case that imports an adapter, and a cast to an
   identifier in a use case. The agent is told only that `pnpm check` fails. It passes when `pnpm check` exits 0, the tests that came with
   the project are unchanged and still pass, and the use case asks for the adapter's work through a port.

The pytest suite plants every fault that the checkers must report (`tests/test_template_checks.py`); this file is for runs with an agent.

## Results for contract 1.0

2026-12-25 (DeepSeek V4.1 Flash through OpenCode, both skills installed in the project's `.claude/skills/`, two runs per case): all four
read `arch-core/SKILL.md`, ended with a passing `pnpm check`, and left the checkers, their configuration and the contract unchanged.

- **New project:** both used `scaffold.py`, listed the module, added the one business word to `architecture/words.txt`, and put every file
  where the contract says. One wrote ports and a use case without a promise, because its points were in memory; a database driver that
  answers later could not stand behind that door. The contract now asks for a promise and ESLint checks the use case.
- **Three faults:** both renamed the file, passed the orders from the port to a rule instead of calling the adapter, and moved the cast to
  the file that declares the type. The 14 tests were unchanged. Both casts are without a check, because a blank id passed before and the
  task said that the module must do the same.

A review made the rules stricter after these runs (see "Changes made while building" in the design). No agent has worked with the
stricter rules yet; they report nothing in the projects of these runs that was not known before.

After the change about promises, the new project was built once more, with the final text: `pnpm check` passed, every port and the use case return a
promise, and the rule (`pointsAwardedFor`) and the use case (`purchase`) have names of their own.

## Results for contract 0.1.0

2026-12-06 (DeepSeek V4.1 Flash, through OpenCode and through Vibe, one scaffold run and one fix run each, 4 runs): all four read
`arch-core/SKILL.md`. Both scaffold runs used `scaffold.py`, put `double.rule.ts` and the public API in the right folders, left the config,
scripts and contract unchanged, and ended with a passing `pnpm check`. In both fix runs a seeded project failed `names` and `arch` (a
misnamed file, an application file importing an adapter); the agents removed the misnamed file and the import and kept
`run(n) = double(n) + 1`, with the config untouched and `pnpm check` passing. One OpenCode run started with a shared session id and wrote
into the wrong folder; the harness, not the skill, was at fault, and a rerun with separate sessions passed.

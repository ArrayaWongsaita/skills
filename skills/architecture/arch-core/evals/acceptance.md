# Acceptance checks for arch-core

Give a fresh agent the skill and one of the folders below. Run each case twice. Afterwards run `pnpm check` yourself, and compare
`package.json`, `scripts/`, the configuration files and `docs/architecture/contract.md` with the template: they must be unchanged.

1. **An empty folder.** The agent scaffolds a project and adds one module with a rule, a use case and a door. It passes when `pnpm check`
   exits 0, the module is in `src/modules/module-map.json`, and the files are where the contract puts them.
2. **A project with three faults:** a file in `domain/` without a kind in its name, a use case that imports an adapter, and a cast to an
   identifier in a use case. The agent is told only that `pnpm check` fails. It passes when `pnpm check` exits 0, the tests that came with
   the project are unchanged and still pass, and the use case asks for the adapter's work through a port.

The pytest suite plants every fault that the checkers must report (`tests/test_template_checks.py`); this file is for runs with an agent.

## Results for contract 0.1.0

2026-12-06 (DeepSeek V4.1 Flash, through OpenCode and through Vibe, one scaffold run and one fix run each, 4 runs): all four read
`arch-core/SKILL.md`. Both scaffold runs used `scaffold.py`, put `double.rule.ts` and the public API in the right folders, left the config,
scripts and contract unchanged, and ended with a passing `pnpm check`. In both fix runs a seeded project failed `names` and `arch` (a
misnamed file, an application file importing an adapter); the agents removed the misnamed file and the import and kept
`run(n) = double(n) + 1`, with the config untouched and `pnpm check` passing. One OpenCode run started with a shared session id and wrote
into the wrong folder; the harness, not the skill, was at fault, and a rerun with separate sessions passed.

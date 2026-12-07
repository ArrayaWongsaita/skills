# Acceptance checks for arch-core

Give a fresh agent the skill and an empty folder. It must follow `SKILL.md` to scaffold a project, add one module with a rule file
and a public API file in the right folders, and get `pnpm check` to pass. Then plant each violation below in a copy and check that
`pnpm check` (or the named script) fails and the agent can name the rule it broke.

1. A domain file imports `node:fs` (`arch`: core-uses-no-node-builtins).
2. An application file imports an infrastructure file (`arch`: application-is-framework-free).
3. A module imports another module's internals (`arch`: other-modules-only-through-public-api).
4. A file name has no kind suffix (`names`).
5. `as Email` in an application file (`casts`).
6. Two rule files import each other (`arch`: no-circular).

The pytest suite plants the same six; this file is for the run with an agent.

Result on 2026-12-06 (DeepSeek V4.1 Flash, through OpenCode and through Vibe, one scaffold run and one fix run each, 4 runs): all four
read `arch-core/SKILL.md`. Both scaffold runs used `scaffold.py`, put `double.rule.ts` and the public API in the right folders, left the
config, scripts and contract unchanged, and ended with a passing `pnpm check`. In both fix runs a seeded project failed `names` and
`arch` (a misnamed file, an application file importing an adapter); the agents removed the misnamed file and the import and kept
`run(n) = double(n) + 1`, with the config untouched and `pnpm check` passing. One OpenCode run started with a shared session id and wrote
into the wrong folder; the harness, not the skill, was at fault, and a rerun with separate sessions passed.

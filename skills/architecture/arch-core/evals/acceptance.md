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

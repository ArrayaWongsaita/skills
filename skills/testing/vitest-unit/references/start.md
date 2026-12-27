# Putting it into a project

For a project with Vitest 3.2 or later, Node 20.16 or later, and git. `unit:faults` also needs `typescript` in the project.

1. **Run** `python3 <skill>/scripts/setup.py <project>`, with `--scripts <folder>` when the scripts should not go to `scripts`. `<project>` is the folder of the `package.json` that has Vitest: in a repository with several packages, run it for each one that needs it. Run it again at any time to bring the scripts and the block up to date.
2. **Another configuration?** When the project runs its unit tests with `--config <file>`, add the same to `unit:changed` and `unit:faults` in `package.json`.
3. **Check:** add a blank line to a file that a test uses, run `unit:changed`, see the right tests, and undo exactly that edit.
4. **Say what runs everything.** The project's own script, mostly `test`, stays as it is. When the whole suite takes a few seconds it can stand in `pre-commit`, else in `pre-push` or CI. Leave git hooks and CI to the user.

`setup.py` reports as JSON:

| Field | Meaning |
|---|---|
| `created`, `updated`, `unchanged` | files |
| `kept` | scripts in `package.json` that were there under the same name and stay as they are |
| `hidden_from_claude` | `null`, or the file `by` which Claude Code does not read `AGENTS.md`. Offer the user to `add` the line in the file `to` |

Faults are planted in JavaScript and TypeScript files, not in `.vue` or `.svelte`. Tests that cannot run beside each other, for example because of a fixed port, are tried one at a time, which takes longer.

Old tests stay as they are. One gets its new form when its rule is changed.

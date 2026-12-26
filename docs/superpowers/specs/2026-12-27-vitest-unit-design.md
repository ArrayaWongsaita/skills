# Design: vitest-unit

Status: approved by the owner on 2026-12-27.

## Intent and why

The owner wants the ideas of `playwright-e2e` for unit tests: tests that read easily, that hit what matters, no more of them than needed, and a run of only what changed. Agents write many unit tests that repeat the code or look only at the easy case, so faults get through all the same.

## Goals

1. Each test guards against a named fault. The faults that a machine can plant are planted by a machine.
2. A reviewer holds the cases against the task without opening the code: a table of what goes in and what comes out.
3. An agent runs the tests of what it changed, and is told which changed files no test reaches.

## Non-goals

- End-to-end tests (`playwright-e2e`), tests of components in a browser, snapshots of whole pages.
- A manual of Vitest, or rules that `@vitest/eslint-plugin` checks. The skill names it.
- A coverage target. A line can be covered by a test that notices nothing.
- Jest. The part about choosing and writing fits it, the scripts do not.

## Anti-goals

- A test for every function. Tests of getters, types, or what a library does.
- Green because no test ran.
- A second set of rules in a project of the `arch-*` family.

## What was tried (Vitest 5.1.2, 2026-12-27)

| Tried | Seen |
|---|---|
| `vitest run --changed` after a change two imports away | exactly the test that uses it |
| The same for a file without a test, and for a data file that a test reads from disk | 0 tests, exit 0 |
| The same with `--passWithNoTests=false` | exit 1 when no test ran, but no word about which file |
| `vitest related <file>` | answers for one file, so a script can name the files that no test reaches |
| `--changed` after a change of the Vitest configuration | all tests |

`arch-core` has `plant-faults.mjs` (109 lines). It gives the changed code to Vitest through a plugin, so the files on disk are never touched.

## Approaches

| | Trade-off |
|---|---|
| **A. A skill of its own, `vitest-unit`** (the owner's choice) | for any project, short, beside `playwright-e2e`; the choice of cases is written twice, in a version for each kind of test |
| B. One skill for all tests | the choice stands once; the skill just merged is taken apart, and an agent reads more every time |
| C. More in the `arch-*` skills | the least work; no use to other projects |

For planted faults:

| | Trade-off |
|---|---|
| **The script of `arch-core`, made general** (picked) | small, only the changed lines, leaves files alone; knows few kinds of fault |
| Stryker | many kinds of fault; packages and a configuration in each project, slower, and a long list of findings that do not matter |
| By hand, as in `playwright-e2e` | nothing to install; costs an agent many steps for each case |

## The skill

`skills/testing/vitest-unit/`: `SKILL.md`, `references/writing.md`, `references/start.md`, `template/` (two scripts and the block for `AGENTS.md`), `scripts/setup.py`, `tests/`, `evals/`.

### Step 1: choose the cases

For each rule in the change, before any test code: **what comes out wrong if this breaks, and which test fails today?**

Look at: both sides of a limit and the limit itself; nothing, one and many; what is refused, and with which reason; rounding, money, dates and time zones; a branch that only a rare input takes.

| It is | Then |
|---|---|
| a rule, a sum, a decision, a conversion | a unit test |
| a line that only passes something on | no test |
| what a type rules out already | no test |
| several parts together, a page, a sign-in | an end-to-end or integration test |
| hard to test without many mocks | take the rule out into a function of its own, and test that |

### Step 2: write

- **Cases of one rule are a table** (`test.each`): the values that decide, the result, and why the row is there. Two or more cases of the same form are a table, one is a plain test.
- **The title says the condition and the result.** Each row has a title of its own.
- **Results are written out** (`pays: 117`), never worked out again as the code does it.
- **One behaviour for each test:** arrange, act, assert, with a blank line between them when it is longer than a few lines.
- **The values that matter stand in the test;** a small function such as `anOrder({ total: 100 })` fills in the rest. No shared `let` that `beforeEach` fills.
- **Mock only what is outside:** network, time, chance. Prefer a value handed in, or a small stand-in, to `vi.mock` of a module of your own.
- **Look at what comes out,** not at which inner function was called.
- **`toThrow` names the error.** No snapshot where a few values say it.
- No `if` in a test. A comment only for a reason.

### Step 3: run the part, and plant faults

| Command | Does |
|---|---|
| `pnpm unit:changed` | runs the tests that use a changed file, and names the changed code files that no test reaches |
| `pnpm unit:changed --since main` | the same for the whole branch |
| `pnpm unit:faults` | plants one fault after another in the changed lines and names those that no test notices |

`unit:changed` ends as Vitest does. When code changed and no test ran at all, it ends with 2. A named file is not an error by itself: many files need no unit test. The agent answers for each with the table of step 1.

`unit:faults` plants: a moved limit (`<` to `<=`), another number, `&&` to `||`, a condition that is always true or always false, `+` to `-`, an early `return` or `throw` left out. It has a limit of faults for one run, and says when it left some out. A fault that changes nothing a caller can see is not a reason for a test: the agent says so, or takes the line out.

An agent runs `unit:changed` while it works and once at the end, and `unit:faults` once at the end, where rules changed. A full unit run is quick in most projects and may stand in `pre-commit`; where it is slow, `pre-push` or CI.

### With the other skills

- `playwright-e2e` sends cases here, and this skill sends flows there.
- In a project with the `arch-*` contract, the contract and its own `pnpm check` and `pnpm faults` hold. The skill says so in one line, and `setup.py` stops there.

## Decided by the owner

- A skill of its own for any project, building on the ideas of `playwright-e2e`.
- Tests that read easily.

## My calls

- The name `vitest-unit`, and the script names `unit:changed` and `unit:faults`.
- Planting faults by a script that needs `typescript` in the project. Without it, only `unit:faults` is missing.
- A file that no test reaches is named, not refused.
- Tables as the usual form.
- The oldest Vitest version is found while planning.

## How we know that it works

- pytest for `setup.py` and the texts; the scripts against small made-up projects with real Vitest, which needs no browser. The tests are skipped where it is not installed.
- A trial like the last one: a feature with rules, with and without the skill, judged by planted faults, the number of tests and the tests that were run. The number of runs is agreed first.

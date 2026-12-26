---
name: vitest-unit
description: Use when writing, changing or reviewing unit tests with Vitest, when deciding which cases of a rule need a test, when tests are hard to read, repeat the code or pass although the code is wrong, when there are too many tests or mocks, or when only the tests of the changed part should run.
---

# Unit tests with Vitest

Write a unit test only for a fault that no test catches yet, write it so that a reader can hold it against the task without opening the code, and let a script plant faults to see what slips through.

Talk with the user in their language. Code and test titles are in the language that the project's tests use.

All paths below are relative to this skill's base directory, written `<skill>/…`.

- **A project with `docs/architecture/contract.md`** follows the `arch-*` skills: use their rules, `pnpm check` and `pnpm faults`, and leave this skill.
- **No `unit:changed` in `package.json`?** When the user wants to set it up, follow `<skill>/references/start.md`. When they only asked for a test, do steps 1 and 2, run the tests with `vitest related --run --passWithNoTests=false <changed files>`, and offer it at the end.

## Step 1: Choose the cases

Do this before any test code. For each rule in the task, ask: **what comes out wrong if this breaks, and which test fails today?**

| It is | Then |
|---|---|
| caught by a test already | nothing to do |
| a rule, a sum, a decision, a conversion | a case |
| a line that only passes something on, or what a library does | no test |
| what a type rules out already | no test |
| several parts together, a page, a sign-in | an integration or end-to-end test (skill `playwright-e2e`) |
| hard to test without many mocks | take the rule out into a function of its own, and test that |

Look at these first:

- a limit: just below, exactly on it, and just above when that differs
- nothing, one, many; a value that is missing
- what is refused, and with which reason
- money, rounding, dates, time zones, the end of a month
- two rules that meet: which one wins
- the neighbour of what is refused: Saturday, when Sundays are refused
- **inputs that would hide a mistake:** two pieces and not one, so that a forgotten amount shows; different values in fields that could be mixed up

**Take the expected values from the task, not from the code.** A value copied from what the code returns proves nothing. When the task does not say what should come out, ask, or name your assumption in the report.

Show the choice as a short table (rule, cases, what you leave out) and go on.

## Step 2: Write

Read `<skill>/references/writing.md` before you write the first test. In short:

- Two or more cases of one rule are a table, with a word on why each row is there.
- The title says condition and result. The expected value is written out, never worked out.
- The values that decide stand in the test, and a small function fills in the rest.
- Mock only what is outside: network, time, chance.
- No `if`, no loop, no shared `let`.

For a fault that somebody reported, write the case first and see it fail.

## Step 3: Run the part, and plant faults

| Command | Does |
|---|---|
| `pnpm unit:changed` | runs the tests that use a file that is not committed yet, and names changed files that no test uses |
| `pnpm unit:changed --since main` | the same for everything since the branch left `main` |
| `pnpm unit:faults` | plants one fault after another in the changed lines and names those that no test notices. Your files stay as they are |

Both take `--config <file>`. `unit:faults` also takes `--since`, `--max` (60 faults) and `--seconds` (30 for each fault). With npm, put `--` before the first flag: `npm run unit:changed -- --since main`.

- **While you work,** run `unit:changed`.
- **At the end,** when a rule, a limit or a sum changed, run `unit:faults` once, and once more after you added cases.
- The whole suite is run by `pre-commit`, `pre-push` or CI. Run it yourself only when the user asks.

**A fault that no test notices** has one of three answers:

1. A person could see it: add the row or the case. Work out its result from the task.
2. Nobody could see it, such as `>=` for `>` where both sides give the same: leave it, and say so.
3. The line does nothing: take it out, when it is part of your change.

Never write a test only to make the list empty. **An empty list does not mean that the cases are complete:** the script knows few kinds of fault. Go through the task once more, rule by rule.

**A changed file that no test uses:** answer with the table of step 1. A file that only passes things on needs none.

Exit code 2 means that nothing was run, or that the result says nothing. That is not a pass:

| It says | Do |
|---|---|
| no unit test uses what changed | go back to step 1 for these files. When they need no test, say so in the report |
| nothing is uncommitted | use `--since` |
| tests fail before any fault is planted | mend them first |
| faults did not reach the tests | test the code itself where a test mocks it. Else prove the cases by hand: change the line, see the test fail, undo exactly that edit |

## Report

Keep it short:

- the rules, and the cases that guard each
- the faults that no test notices, and why that is fine
- what you left without a test, and why
- tests of this part that catch nothing of their own. Delete them only when the user agrees
- which tests were run, and that the whole suite was not

## Reporting problems with this skill

When something in this skill goes wrong or does not fit (a script error, a validator error that was wrong, a brief that misled a subagent, a limit or rule that did not fit real content), keep a list in the conversation and add one line as soon as you see it:

`- <bug|improvement|docs> · <what happened> · <where: the script, brief or rule> · <stage>`

A subagent's `Skill problem:` line goes in too. At the end of the run, if any line has no ` → ` mark yet, offer once to report them with the `report-skill-issue` skill, or at once if a problem stops the run. Then mark each line the offer covered: ` → <issue URL>` once reported, or ` → not reported (<date>)` if the user declined or dropped it. A marked line is never offered again. If `report-skill-issue` is not installed, list the unmarked lines in your final report instead.

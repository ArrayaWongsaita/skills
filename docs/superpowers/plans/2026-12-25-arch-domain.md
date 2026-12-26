# `arch-domain` Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A skill that makes an agent refuse senseless input, make impossible states impossible to write, and report the decisions it made alone.

**Architecture:** One `SKILL.md` with one worked example, a box office. Pytest takes the code blocks out of the skill, puts them in the sample project and runs the project's own checks on them. Agent runs then show whether the text works.

**Tech Stack:** Markdown; Python 3.11+ with pytest; the checkers of `arch-core/template/` (TypeScript, ESLint, vitest).

**Spec:** `docs/superpowers/specs/2026-12-25-arch-domain-design.md`

## Global Constraints

- Branch `feat/arch-domain`, from `main`. One Conventional Commit per task, scope `arch-domain`.
- English in the repo. No home-folder path, and nothing from the owner's private projects.
- The contract, the template and the other skills do not change.
- The skill repeats no rule of the contract and no naming rule of `readable-code`.
- At most 8 paid OpenCode runs: 6, and 2 only after a change of the wording.

## Review Focus

- A `NaN` that reaches a rule through a list inside the request: refused, with the line it came from.
- A stored value that breaks a rule: the store throws; nobody gets a refusal for it.
- A result of arithmetic on two values, such as a sum: has the value type again, made in the file that owns the type.
- A project whose `domain/` was written before this skill: the skill does not tell the agent to rewrite what the task does not touch.
- A module without states or without numbers: the skill does not make the agent invent them.

### Task 1: The skill, with an example that is tested

**Files:**
- Create: `skills/architecture/arch-domain/SKILL.md`, `skills/architecture/arch-domain/reviewed-against.json`, `skills/architecture/arch-domain/evals/acceptance.md`
- Modify: `skills/architecture/tests/test_template_checks.py`, near `EXAMPLE_IN_THE_SKILL`

**Interfaces:**
- Produces: three code blocks in `SKILL.md`. The first line of each is a comment with its file name: `// seat-count.value.ts`, `// reservation.entity.ts`, `// calendar-day.value.ts`. The test removes that line.
- Produces: `examples_in(skill: str) -> dict[str, str]`, file name to code.

- [ ] **Step 1: Write the failing tests.** `examples_in("arch-domain")` has exactly those three names. The three files join `ALLOWED_CODE` under `{ORDERING}/domain/`. One new test puts these two lines in a file of their own beside the example, runs `tsc`, and finds one error on each line:

```typescript
export const unpaid: Reservation = { status: "paid", id, showId, seats, heldAt };
export const unchecked: SeatCount = 2;
```

- [ ] **Step 2: Run them.** `uv run --no-project --python 3.12 --with pytest pytest skills/architecture/tests -q -k "domain or allowed"`. Expected: FAIL, `arch-domain/SKILL.md` does not exist.
- [ ] **Step 3: Write `SKILL.md`** with the seven points of the spec in that order, then "When not to" (the last two lines of Review Focus, and the limit on value types), then the section on reporting problems from `AGENTS.md` in the form `readable-code` uses. The frontmatter:

```yaml
name: arch-domain
description: Use when writing or changing business rules in `domain/` of an architecture project, when a request brings numbers, texts or dates that a rule relies on, when something has a status that changes, or when a task leaves a business decision open.
```

- [ ] **Step 4: Write `reviewed-against.json`**: contract `1.0.0`, sections `File kinds`, `Rules`, `Results and words`, no skills.
- [ ] **Step 5: Write `evals/acceptance.md`** with the full text of the tasks `pricing`, `delivery` and `membership`, the edge cases, what passes, and the results of the six runs without the skill.
- [ ] **Step 6: Run all architecture tests**, one process for `test_template_checks.py` and one for the other files, at the same time, and `skills/meta/report-skill-issue/tests`. Expected: all pass.
- [ ] **Step 7: Commit** `feat(arch-domain): teach values, states and open decisions`, with the spec and this plan in a `docs(architecture)` commit before it.

### Task 2: Six runs with the skill

**Files:**
- Modify: `skills/architecture/arch-domain/evals/acceptance.md`; `SKILL.md` only when a run shows that the wording failed

- [ ] **Step 1: Make six projects** with `scaffold.py`, link the three skills of this branch into each project's `.claude/skills/`, and start all six runs at the same time. The message is the one of the runs without the skill. `membership`:

> Add a module `membership` for a gym. A person buys a membership for a number of months, from a first day that they choose. They can freeze it for a number of days, at most 60 days in total for one membership; the last day moves by as many days. A frozen membership can be resumed early, and then only the days that were used count. A membership can be cancelled with a reason. Each refusal has its own reason, and one about a limit carries its numbers. The caller gets the membership as it is after the step.

- [ ] **Step 2: Check each run**, all at the same time: `pnpm check`, the files that may not change, the edge cases through the public API, and the impossible states with `tsc`.
- [ ] **Step 3: Read all six** `domain/` folders and final reports. Expected: every criterion under Testing in the spec holds in all six.
- [ ] **Step 4: When one does not hold**, change the wording once, and run the task that failed again, at most twice. Report what still fails; do not run more.
- [ ] **Step 5: Write the results** into `evals/acceptance.md`, failures included, and commit `docs(arch-domain): record the agent runs`.

### Task 3: Review and pull request

- [ ] **Step 1: One fresh reviewer** reads the whole branch with the spec and Review Focus. Fix what matters, each with a test that failed first.
- [ ] **Step 2: Run all architecture tests and the `report-skill-issue` tests again.** Expected: all pass.
- [ ] **Step 3: Set the spec's status**, push, and open a pull request to `main`. The owner merges, then installs it with `npx skills add ArrayaWongsaita/skills -g -s arch-domain`.

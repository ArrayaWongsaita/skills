# `arch-application` Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A skill that makes agents write use cases which survive simultaneous requests and breakdowns.

**Architecture:** Text and one worked example in `SKILL.md`. The architecture test suite takes the example out of the text and compiles, lints and runs it.

**Tech Stack:** Markdown, TypeScript in the `arch-core` template, pytest, vitest.

**Spec:** `docs/superpowers/specs/2026-12-25-arch-application-design.md`

## Global Constraints

- No change of the contract (1.0.0), of `arch-core/template/` or of another skill.
- All text in English; the repo is public: no home paths and no run logs in it.
- The example passes `pnpm check` and does not share a subject with a trial task (`enrolment`, `rewards`, `wallet`).
- At most 8 more paid runs: 6 in Task 2, 2 in Task 3.
- One commit per change, Conventional Commits, scope `arch-application`. The owner merges.

## Review Focus

- A request that repeats an id with other data (same sale id, another show): the first sale counts, and nothing new is charged.
- A job that asks again while the first request is still running: one of them gets `changed-meanwhile`, and the money is taken once.
- A decline that cannot be saved because the show has changed: the next try gives the seat back once.
- A module with one save and nothing outside: the skill does not make the agent add statuses, jobs or an event list.
- A project whose `application/` was written before this skill: the agent does not rewrite what the task does not touch.

### Task 1: The skill and its tested example

> Changed while building: the example knows a sale by buyer and show instead of an id from the caller, and `buySeat` became `startSale` and `finishSale` behind the door. The spec gives the reasons.

**Files:** Create `skills/architecture/arch-application/SKILL.md`, `reviewed-against.json`, `evals/acceptance.md`, `skills/architecture/tests/application-example.spec.ts`. Modify `skills/architecture/tests/test_template_checks.py`.

**Interfaces:** Code blocks in `SKILL.md` start with their path inside the module, such as `// domain/sale.entity.ts`. The door is `createTickets({ sales, payments, announcements })` with `buySeat`, `listUnfinishedSales` and `publishEvents`.

- [ ] Write `application-example.spec.ts` with these tests: the last seat for two buyers gives `["accepted", "changed-meanwhile"]` and one charge; one sale id twice at once, then again, uses one seat and one charge; the same id with another show changes nothing; a decline gives the seat back once; no answer keeps the seat, and asking again for each of `listUnfinishedSales` finishes it; a save that breaks after the charge leads to one charge; two that settle one sale at the same time lead to one charge; an event goes out once its line works again.
- [ ] Add `test_the_application_example_does_what_the_skill_says`, and put the example into `ALLOWED_CODE` so that the whole check covers it. Run both: they fail, because the skill does not exist.
- [ ] Write `SKILL.md` with the points of the spec, `reviewed-against.json` (contract 1.0.0) and `acceptance.md` with the tasks, what to look for and the results without the skill.
- [ ] Run the architecture and `report-skill-issue` tests: all pass.
- [ ] In copies, remove one at a time: the version check, the version of the show, the earlier sale, `no-answer`, the return of the seat, the stored events. The tests notice each one.
- [ ] Commit `docs(architecture): design and plan arch-application`, then `feat(arch-application): teach steps that survive clashes and breakdowns`.

### Task 2: Six runs with the skill

- [ ] Run `enrolment`, `rewards` and `wallet` twice each, with the messages of the runs without the skill.
- [ ] Send the same probes through each door, and compare the size of `wallet` with the earlier runs.
- [ ] Write the results, failures included, into `acceptance.md`. When a criterion fails, change the wording. Commit.

### Task 3: Review, last runs, pull request

- [ ] One fresh reviewer reads the whole branch with the spec, the Review Focus and the rulings.
- [ ] Fix Critical and Important findings in one pass, each with a test that failed first.
- [ ] Run the final text twice, on the tasks that say most about what changed. Record the results without changing the text again.
- [ ] Run all tests, push, open the pull request to `main`.

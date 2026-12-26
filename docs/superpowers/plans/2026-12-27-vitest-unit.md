# vitest-unit Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add the `vitest-unit` skill: choose the cases that matter, write them as tables that read easily, run the tests of what changed, and let a script plant faults.

**Architecture:** Two Node scripts, copied into a project. `unit-changed.mjs` names the changed code files that no test reaches and runs `vitest run --changed`. `unit-faults.mjs` hands changed code with one fault to Vitest through a plugin, each in a process of its own. `setup.py` installs them as in `playwright-e2e`.

**Tech Stack:** Node, Vitest and TypeScript of the project; Python (stdlib only); pytest with `uv`.

**Spec:** `docs/superpowers/specs/2026-12-27-vitest-unit-design.md`

## Global Constraints

- Vitest 3.2 or later, Node 20.11 or later. Only `unit-faults.mjs` needs `typescript`.
- Exit codes. `unit-changed.mjs`: that of Vitest, 2 when it stops before a run. `unit-faults.mjs`: 0 when it could plant, whatever it found; 2 when it could not.
- Files on disk are never changed by a planted fault.
- `SKILL.md` under 1,200 words, block under 120. Conventions of `AGENTS.md`. Commits `feat(vitest-unit): …`. No push until the owner asks.

## Review Focus

1. A planted fault makes an endless loop: that process is stopped with all its workers after a time limit, and counts as noticed.
2. The fault never reaches the tests (Vitest projects in 3.x, a cache): say so and end with 2, never "no test notices".
3. Tests that fail before any fault is planted: stop and name them.
4. Code changed and no test runs, or everything is committed: 2, not green.
5. A changed data file that a test reads from disk is named like a code file.

## Tasks

### Task 1: `unit-changed.mjs`

**Files:** `skills/testing/vitest-unit/template/unit-changed.mjs`, `tests/conftest.py`, `tests/test_changed.py`, `tests/project/package.json` with its lock file.

**Interfaces:** `unit-changed.mjs [--since <ref>] [-- <arguments for vitest>]`, in `scripts/` of the project. Fixture `project`: a git copy of `tests/project` with `node_modules` linked, `write`, `commit`, `run(script, *args)`. Skipped when Vitest is not installed.

- [ ] Tests first: a change two imports away runs one test file; an unreached file is named and the rest runs; only an unreached file: 2; a data file is named; nothing changed: 2 with `--since`; `--since` takes commits and open work; a failing test gives 1; only a document changed: 0 with a word; a forgotten `.only` fails; a deleted file does no harm.
- [ ] Implement, see them pass, commit.

### Task 2: `unit-faults.mjs`

**Interfaces:** `unit-faults.mjs [--since <ref>] [--max <n>, 60] [--seconds <n>, 30]`. Kinds: moved limit, number plus one, `&&`/`||`, `===`/`!==`, `if` always true and never, `+`/`-` (not beside a text), a `throw` or early `return` left out. Only changed lines of code files that are not tests. A file that no test reaches gets one line.

- [ ] Tests first: each kind is found in a rule with weak tests; a full table notices all; only changed lines; the five lines of Review Focus; more faults than `--max` says how many were left out; files stay byte for byte.
- [ ] Implement, see them pass, try with Vitest 3.2, 4 and 5, commit.

### Task 3: `setup.py`, the block, the texts

As in `playwright-e2e`: package scripts `unit` (`vitest run`), `unit:changed`, `unit:faults`; stops in a project with the `arch-*` contract. `SKILL.md`, `references/start.md`, `references/writing.md` (examples run as tests), `evals/`. `AGENTS.md` of this repo.

- [ ] Tests first, implement, commit.

### Task 4: Trial and review

- [ ] Two Vibe runs, with and without the skill (agreed by the owner on 2026-12-27). Record.
- [ ] One fresh reviewer for the branch, fix, commit.

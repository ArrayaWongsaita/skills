# `arch-prisma` Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A stack skill that puts a PostgreSQL store with Prisma 8 behind the ports of a module.

**Architecture:** A template that `scaffold.py --from arch-prisma` copies, and a `SKILL.md` with one worked store. The store is the one for the `arch-application` example, so its existing tests judge it.

**Tech Stack:** Prisma 8.0.1, `@prisma/orm-postgres` 8.0.1, PostgreSQL 17, `pg`, Zod 4, the `arch-core` template, pytest, vitest, Docker for the tests on a database.

**Spec:** `docs/superpowers/specs/2026-12-25-arch-prisma-design.md`

## Global Constraints

- No change of the contract (1.0.0), of `arch-core/template/` or of another skill.
- All text in English; the repo is public: no home paths and no run logs in it.
- Only containers and databases that this work creates are touched. They listen on 127.0.0.1 and are removed afterwards.
- Tests never call GitHub or a model provider. Prisma's telemetry is off (`DO_NOT_TRACK=1`).
- At most 8 paid runs: 2 in Task 1, 4 in Task 3, 2 in Task 4.
- Conventional Commits, scope `arch-prisma`. The owner merges.

## Review Focus

- A `save` that refuses after its first write: nothing of it is stored.
- An unknown database error, such as a lost connection: it is thrown, and never told as `changed-meanwhile`.
- A module name with a hyphen, and a second module with a table of the same name.
- A list with no rows, and a left join whose right side is missing.
- Test files that run at the same time, and a test run that is stopped halfway: no shared data; what is left behind is named `test_…` in the test server only.

### Task 1: Two runs without the skill

**Files:** none in the repo. The runs and probes stay outside it.

- [ ] Prepare one start project: a finished module in memory, a second module that owns a name, and the message with the task from the spec. Write down what to look for before the runs.
- [ ] Run it once with OpenCode and once with Vibe, with `arch-core`, `readable-code`, `arch-domain` and `arch-application`.
- [ ] Send the probes, and note what was right as well. The skill leaves out what both did right, unless a check needs it.

### Task 2: The template, the skill and their tests

**Files:** Create `skills/architecture/arch-prisma/`: `SKILL.md`, `reviewed-against.json`, `template-versions.json`, `evals/acceptance.md`, `template/` with the files under "The layout" that do not belong to a module. Create `skills/architecture/tests/test_prisma.py`. Modify `AGENTS.md` (test command, if it changes).

**Interfaces:**
- `openDatabase(url: string): Database`
- `savedWhole<Saved>(database, save: (transaction) => Promise<Result<Saved, "changed-meanwhile">>): Promise<Result<Saved, "changed-meanwhile">>`
- `assertChanged(changedRows: number): void`, which throws unless it is 1
- `freshDatabase(): Promise<{ database, url, drop() }>`, which reads `TEST_DATABASE_URL`
- `prismaSales(database: Database): Sales` in the example

- [ ] Try three open points first, and record the answers in the spec: what `prisma skills sync` writes and where; whether a contract without models can be emitted, so that a project passes the check before its first table; what an agent sees when the test server is not running.
- [ ] Write the failing tests without a database: the scaffolded project with the example passes typecheck, names, imports and lint; a planted relation, a planted `orm.<other module>`, a planted `sql.<other module>` and a stale `contract.json` are each reported.
- [ ] Write the failing tests on PostgreSQL: the store contract for memory and Prisma; twenty simultaneous saves give one accepted and one stored sale; a refusal after the first write stores nothing; a broken connection is thrown; an unknown status is thrown; the list is one statement with `JOIN`; an empty list; a contract change without a migration fails. The `arch-application` example runs with 400 double purchases and checks counts, not winners.
- [ ] Write the template and `SKILL.md` until they pass. Run `record_template_versions.py arch-prisma`.
- [ ] In copies, remove one at a time: `version` in a `where`, `assertChanged`, the transaction, one SQL state, the check of the status. The tests notice each one.
- [ ] Run all architecture and `report-skill-issue` tests. Commit `docs(architecture): design and plan arch-prisma`, then `feat(arch-prisma): put a PostgreSQL store behind the ports`.

### Task 3: Four runs with the skill

- [ ] The task of Task 1 twice with OpenCode and twice with Vibe. The same probes.
- [ ] They pass when `pnpm check` exits 0, no probe finds a fault, the list is one join, nothing crosses a module, and the domain and application files are unchanged unless the task asks for it.
- [ ] Write the results, failures included, into `acceptance.md`. When a criterion fails, change the wording or the template. Commit.

### Task 4: Review, last runs, pull request

- [ ] One fresh reviewer reads the whole branch with the spec, the Review Focus and the rulings.
- [ ] Fix Critical and Important findings in one pass, each with a test that failed first.
- [ ] Run the final text once with OpenCode and once with Vibe. Record the results without changing the text again.
- [ ] Run all tests, with and without Docker. Remove the containers. Push, and open the pull request to `main`.

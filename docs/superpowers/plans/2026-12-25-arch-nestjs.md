# Contract 1.1 and `arch-nestjs` Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** One route table per module that every HTTP stack can use, and a stack skill that puts finished modules on a NestJS server with it.

**Architecture:** The table's types and functions go into `src/shared/http.ts` of the `arch-core` template (contract 1.1.0, own pull request). `arch-nestjs` adds a template that `scaffold.py --from arch-nestjs` copies: it makes controllers from tables, and starts and stops the server. The worked example is the one of `arch-application`, so its existing tests judge it.

**Tech Stack:** NestJS 12.7 with `@nestjs/platform-node`, esbuild, the `arch-core` template, pytest, vitest, Docker for the tests on a database.

**Spec:** `docs/superpowers/specs/2026-12-25-arch-nestjs-design.md`

## Global Constraints

- Contract 1.1.0 is a MINOR change: a project that is valid under 1.0.0 stays valid, and nothing is removed from `src/shared/http.ts`.
- `src/shared/http.ts` imports no framework.
- All text in English; the repo is public: no home paths, no run logs, no code of the owner's other projects.
- Only containers and databases that this work creates are touched. They listen on 127.0.0.1 and are removed afterwards.
- Tests never call GitHub or a model provider.
- At most 8 paid runs: 2 in Task 2, 4 in Task 4, 2 in Task 5.
- Conventional Commits, scopes `arch-core`, `architecture`, `arch-application` and `arch-nestjs`. The owner merges.

## Review Focus

- A query that comes twice (`?page=1&page=2`), or is empty (`?page=`): the domain gets a value that it refuses, never 0 and never a list.
- `null` against a missing field: "no limit" and "leave it as it is" stay two things.
- A result with a reason that is not in the table, possible only through a cast: 500, never an answer without a status.
- An address that cannot be decoded (`/sales/%FF`), and a body that is a list, a text or a number: an answer below 500.
- The sign-in itself fails, such as a database that does not answer: 500, and the route stays closed.

### Task 1: Contract 1.1 (branch `feat/architecture-contract-1-1`, own pull request)

The branch starts from `main` after pull request #77 is merged, or from its branch until then. Its first commit holds the design and this plan.

**Files:**
- Modify: `skills/architecture/arch-core/template/src/shared/http.ts`, `http.spec.ts`, `contract.md` (section HTTP), `arch-core/SKILL.md` (what `typecheck` looks at, what the project gets)
- Modify: `skills/architecture/tests/sample/src/modules/ordering/presentation/http/ordering.http.ts` and `web/ordering.routes.ts` (the sample uses a table), `tests/test_template_checks.py`
- Modify: `contract-versions.json`, `arch-core/template-versions.json`, the five `reviewed-against.json`

**Interfaces, produced for Task 3:**
- `type Reader<Value> = { inBody(field): Value; inAddress(given): Value }`; `text`, `number`, `yesOrNo`, `optional(read)`, `orNone(read)`, `listOf(read)`, `fields<Value>({ … })`
- `type Source<Value>`; `fromSignIn`, `fromPath`: `Source<string>`; `fromQuery(read)`, `fromBody(read)`
- `type Route<Ask>`, `type RoutesOf<Module>`, `type AnyRoute`
- `type Asked = { signedInId: string; path; query; body }`, each of the last three a record of unknown fields
- `methodAndPath(route: AnyRoute): [Method, string]`
- `requestFrom(route: AnyRoute, asked: Asked): Record<string, unknown>`
- `answerTo(route: AnyRoute, answer: unknown): { status: number; body?: unknown }`
- `faultsOf(routes: Record<string, AnyRoute | undefined>): string[]`
- `notSignedIn = { reason: "not-signed-in" }`

- [ ] Write the failing tests in `http.spec.ts`: each reader with a right, a wrong, a missing and a `null` field; `number` in an address gives `NaN` for `""`, `" "`, `["1", "2"]` and `"2x"`; `requestFrom` takes the id from the sign-in although the body has a field of that name; `answerTo` gives 201, 200, 204 and the refusal with its details, hands on a plain answer with a field `accepted`, and throws for a reason without a status.
- [ ] Write the failing tests for `faultsOf`, one for each row of the spec's right-hand column, plus a right table that gives `[]`. Compare whole messages, such as `showSale: saleId comes from the path, but "/sales/:id" has no :saleId`.
- [ ] Write the failing tests in `test_template_checks.py`: one table for each row of the spec's left-hand column does not compile, and the message names the field or the reason.
- [ ] Run them: `uv run --no-project --python 3.12 --with pytest pytest skills/architecture/tests/test_template_checks.py -q`. Expected: the new ones fail.
- [ ] Implement in `http.ts` until they pass. Move the sample to a table.
- [ ] Edit `contract.md` as the spec says under "Contract 1.1", with version 1.1.0. Run `record_contract_versions.py --note "one route table per module for every HTTP stack"` and `record_template_versions.py`.
- [ ] Run `impact.py contract`, review the five skills, correct what is outdated, and set their `contract` to `1.1.0`.
- [ ] Update a copy of a 1.0.0 project with `scaffold.py`. Expected: no error, `pnpm check` passes, its own `StatusByReason` tables still work.
- [ ] Run all architecture and `report-skill-issue` tests. Commit `docs(architecture): design and plan arch-nestjs`, then `feat(arch-core): one route table per module, contract 1.1`.
- [ ] One fresh reviewer reads the branch. Fix Critical and Important findings, each with a test that failed first. Push, and open the pull request to `main`.

### Task 2: Two runs without the skill

**Files:** none in the repo. The runs and probes stay outside it.

- [ ] Prepare one start project with contract 1.1: the finished modules `tickets` and `rewards` in memory, a given sign-in, and the task from the spec. Write down what to look for before the runs.
- [ ] Run it twice with OpenCode, with `arch-core`, `readable-code`, `arch-domain` and `arch-application`.
- [ ] Send the probes, and note what was right as well. The skill leaves out what both did right, unless a check needs it.

### Task 3: The template, the skill and their tests (branch `feat/arch-nestjs`, on top of Task 1)

**Files:** Create `skills/architecture/arch-nestjs/`: `SKILL.md`, `reviewed-against.json`, `template-versions.json`, `evals/acceptance.md`, `template/` with the three files that the spec's layout marks as template. Create `skills/architecture/tests/nestjs-project/` (packages with a lockfile) and `tests/test_nestjs.py`. Modify `arch-application/SKILL.md` (section 5), `AGENTS.md` (the install line).

**Interfaces:**
- `endpointsOf<Module>(name: string, module: Module, routes: RoutesOf<Module>): Type`, which throws `The routes of <name> are wrong.` with one line for each fault
- `type SignIn = { signedInIdOf(headers): Promise<string | null> }`; `Public()`, `SignedInId()`
- `createServer({ controllers, providers?, signIn, isHealthy, trustedOrigins?, https? }): Promise<NestNodeApplication>`, where `isHealthy(): Promise<void>` throws when the system cannot work
- `type Job = { name: string; everyMilliseconds: number; run(): Promise<void> }`
- `startJobs(jobs): { stop(mostMilliseconds = 10_000): Promise<void> }`, `runOnce(jobs): Promise<void>`

- [ ] Write the failing tests without a database: the scaffolded project with the example passes types, names, imports and lint; the HTTP stories give the answers of the contract; the five lines of the Review Focus; a request from another site is 403, and passes from a trusted origin; every route is 401 without a sign-in unless its table says `openTo: "everyone"`; an ordinary controller sets a cookie and is closed unless it says `@Public()`; two routes with one address stop the start; `GET /health` is 200, and 500 when `isHealthy` throws; no answer holds the cause of a failure.
- [ ] Write the failing tests for jobs and stopping: no overlap, an error is logged and the job runs again, `runOnce` runs the others when one fails, a stuck job is named after the limit, and a request in progress ends with 201 while new connections are refused.
- [ ] Write the failing test for someone else's thing: it walks over the routes with `:` in the address, and finds a planted hole.
- [ ] Write the failing tests on PostgreSQL: the event of a sale reaches `rewards` once in effect although it is sent twice; three copies with the lock send each event once; the esbuild file starts, answers, and stops on `SIGTERM` with exit code 0.
- [ ] Write the failing test for `https`: with the setting of the spec a client that offers only `X25519` or `prime256v1` is refused, and `secp384r1` is accepted.
- [ ] Write the template and `SKILL.md` until they pass. Run `record_template_versions.py arch-nestjs`.
- [ ] In copies, remove one at a time: the guard, `faultsOf`, `FailureAnswers`, `enableCsrfProtection`, the limit of `stop`, the abort check of `startJobs`, `routeConflictPolicy`. The tests notice each one.
- [ ] Run all architecture and `report-skill-issue` tests. Commit `feat(arch-application): connect the event of one module to another`, then `feat(arch-nestjs): put finished modules on a NestJS server`.

### Task 4: Four runs with the skill

- [ ] The task of Task 2 four times with OpenCode. The same probes.
- [ ] They pass when `pnpm check` exits 0, no probe finds a fault, all routes that fit are in a table, no controller only passes on, and the domain and application files are unchanged.
- [ ] Write the results, failures included, into `acceptance.md`. When a criterion fails, change the wording or the template. Commit.

### Task 5: Review, last runs, pull request

- [ ] One fresh reviewer reads the whole branch with the spec, the Review Focus and the rulings.
- [ ] Fix Critical and Important findings in one pass, each with a test that failed first.
- [ ] Run the final text twice with OpenCode. Record the results without changing the text again.
- [ ] Run all tests, with and without Docker. Remove the containers. Push, and open the pull request to `main`, after the one of Task 1.

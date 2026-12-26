# Architecture Contract 1.0 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Move `arch-core` and `readable-code` to contract 1.0.0: the new layout, five checks in `pnpm check`, and a place where one skill per stack plugs in.

**Architecture:** A project declares its modules in `src/modules/module-map.json` and its stacks in `architecture/stacks/*.json`. One reader, `scripts/architecture.cjs`, gives both to the file-name checker and to dependency-cruiser. ESLint checks how the core is written. The tests keep one small sample project with a file of every kind, plant all faults of one tool in one copy of it, and run each tool once.

**Tech Stack:** Python 3.11+ (stdlib) with pytest; Node.js 22.18+, pnpm, TypeScript, vitest, dependency-cruiser, ESLint with typescript-eslint and cspell.

**Spec:** `docs/superpowers/specs/2026-12-25-architecture-contract-1-design.md`, build order item 1. Its section "Changes made while planning" is part of the spec.

**Trial:** Tasks 1 to 4 and the contract text were tried outside this repo first. There, 113 checker tests and 25 scaffold tests passed, and taking out any one rule made a test fail. The handover names that folder. Start from its files. The tables below say what must be true, so the plan also works without them.

## Global Constraints

- Work on the branch `feat/architecture-contract-1`, from `main`. One Conventional Commit per task. Every test in `skills/architecture/tests` passes after every task.
- English everywhere in the repo. No home-folder path, and nothing from the owner's private projects.
- `scaffold.py` never deletes a file, and never overwrites one that the project changed. The contract is the one exception, as today.
- Tests never use the network. Without the template's `node_modules` they fail and name the install command, as today.
- After any change in `arch-core/template/`, run `python3 skills/architecture/arch-core/scripts/record_template_versions.py` and commit the JSON with the change.
- Every message of a checker says what to do instead.
- Template dependencies: `@cspell/eslint-plugin ^10.7.0`, `@types/node ^26.6.11`, `dependency-cruiser ^18.9.0`, `eslint ^10.17.0`, `typescript ^5.9.3`, `typescript-eslint ^8.77.0`, `vitest ^5.1.2`.

"Run the tests" means both lines, from the repo root:

```bash
pnpm --dir skills/architecture/arch-core/template install --frozen-lockfile
uv run --no-project --python 3.12 --with pytest pytest skills/architecture/tests -q
```

## Review Focus

1. A project with its own `package.json`, which is every project that added a package, is updated: it is told that `lint` and ESLint are missing, instead of passing a check that no longer runs everything. (Task 4)
2. An import that the checker cannot find, such as a short name for a `.tsx` file, fails instead of passing unread. (Task 2)
3. `/* eslint-disable */` in the core: the fault below it is still reported. (Task 3)
4. Files nobody thinks about: `.DS_Store` anywhere in `src/`, and a stylesheet in a stack's folder, are left alone. (Task 1)
5. A request field of the wrong type (`{"quantity": null}`), and an API that answers with nothing or with HTML: refused, or thrown with the address, never guessed. (Task 1)

## File Structure

In `skills/architecture/arch-core/template/`:

| File | Responsibility | Task |
|---|---|---|
| `package.json`, `pnpm-lock.yaml`, `pnpm-workspace.yaml`, `tsconfig.json`, `vitest.config.ts`, `.gitignore` | the project's setup, which no stack has to edit | 1, 3 |
| `scripts/architecture.cjs` | reads and checks the module map and the registrations | 1 |
| `scripts/check-file-names.mjs` | file kinds and folders | 1 |
| `src/modules/module-map.json` | starts as `{}`; the project owns it | 1 |
| `src/shared/{words,result,identifier,http}.ts`, each with a `.spec.ts` | the words that every layer uses | 1 |
| `.dependency-cruiser.cjs` | who may import whom | 2 |
| `eslint.config.mjs`, `scripts/house-rules.mjs` | how the core is written; the three rules that no plugin has | 3 |
| `cspell.json`, `architecture/words.txt` | dictionary; the project's own business words | 3 |
| `contract.md` | contract 1.0.0 | 6 |
| deleted: `scripts/check-casts.mjs`, `src/shared/predicates/`, `src/shared/results/` | | 1 |

Elsewhere in `skills/architecture/`: `arch-core/scripts/{scaffold,record_template_versions}.py` (4), `tests/sample/` and `tests/test_template_checks.py` (1 to 3), `readable-code/` (5), both `SKILL.md` files, records and `evals/` (5, 6).

---

### Task 1: Template base, shared words and the file-name checker

**Files:**
- Create, rewrite and delete the template files marked 1 above
- Create: `skills/architecture/tests/sample/`
- Rewrite: `skills/architecture/tests/test_template_checks.py`
- Modify: `skills/architecture/tests/test_skills.py`, and only the file paths named in both `SKILL.md` files

**Interfaces:**
- Produces, in `scripts/architecture.cjs`: `moduleMap(): Record<string, string[]>` and `stacks(): { name, skill, layer, packages, kinds, ownFolders }[]`. `name` is the file name without `.json`, and `ownFolders` is `{}` when the file leaves it out. Without the folder `architecture/stacks/`, `stacks()` is `[]`. A wrong declaration throws an `Error` whose message starts with the file's path.
- Produces, in `src/shared/`:
  - `words`: `isMissing(value)`, `isPresent(value)` (type guards), `isBlank(text)`, `isEmpty(list)`, `not(condition)`
  - `result`: `accept(value): Accepted<Value>`, `reject(reason, details = {}): Rejected<Reason>`, `isAccepted`, `isRejected`, and the types `Details`, `Result<Value, Reason>`. Accepted is `{ accepted: true, value }`; rejected is `{ accepted: false, reason, details }`
  - `identifier`: `Identifier<Name>`, `identifierFrom<Name>(text): Identifier<Name> | null`
  - `http`: `StatusByReason<Reason>`, `bodyIsNotJson`, `somethingBroke`, `refusalBody(rejected)`, `fieldsOf(body)`, `textFrom(field): string`, `numberFrom(field): number`, `askApi<Value, Reason>(method, url, body?): Promise<Result<Value, Reason>>`
- Produces, in the test file: `make_project(root, files=None) -> Path` (template, plus sample, plus `files`, with `node_modules` linked) and `run(root, *command) -> (code, stdout, stderr)`.

- [ ] **Step 1: Create the branch and commit the design and this plan** as `docs: design architecture contract 1.0` and `docs: plan architecture contract 1.0`.

- [ ] **Step 2: Add the sample project.** Two modules, `catalog` (no `domain/`) and `ordering` (uses `catalog`), and two made-up stacks. `web` is a presentation stack with the pretend package `typescript`, the kinds `routes` and `page`, and the own folder `src/pages` (`page`, `layout`). `filedb` is an infrastructure stack with the package `node:sqlite`. The sample has one file of every kind in the spec's table, plus `order.module.css` in `presentation/web/`, `src/pages/site.css`, `src/pages/orders/page.tsx`, and a test that imports a `.tsx` file by its short name. `infrastructure/orders.contract.ts` exports `describeOrders(technology, openOrders)`, and the specs of both stores call it.

- [ ] **Step 3: Write the failing tests.** The old tests for imports and casts go with the old layout; Tasks 2 and 3 bring them back for the new one. File names, planted in one copy, one run of `node scripts/check-file-names.mjs`:

| File in `src/modules/ordering/`, or in `src/` | Message contains |
|---|---|
| `domain/refund.ts` | `end the name with .entity.ts or .value.ts or .rule.ts or .events.ts` |
| `domain/price.adapter.ts`, `domain/order.entity.tsx` | `end the name with .entity.ts` |
| `application/notes.md` | `end the name with .use-case.ts` |
| `domain/rules/refund.rule.ts`, `composition/ordering.composition.ts`, `src/main.ts` | `no file belongs in this folder` |
| `infrastructure/mongo/orders.adapter.ts`, `presentation/fastify/ordering.routes.ts` | `registers itself in architecture/stacks/` |
| `presentation/web/helpers.ts` | `end the name with .routes.ts or .page.ts` |
| `src/pages/orders/order-list.tsx` | `code files in src/pages/ are named page, layout` |
| `src/shared/helpers.ts`, `src/shared/fastify-responses.ts` | `end the name with .value.ts` |

A second test asserts that no other file is reported. The copy also has `src/.DS_Store` and `src/modules/ordering/.DS_Store`.

Wrong declarations, one run each. The exit code is 1, and the output has the message without a stack trace:

| Fault | Message contains |
|---|---|
| a module folder that the map does not list | `module-map.json does not list the module "billing"` |
| a circle | `has a circle: catalog -> ordering -> catalog` |
| an unknown module; text instead of a list | `"ordering" uses "catalogue"`; `"ordering" needs a list` |
| a map that is not JSON | `src/modules/module-map.json: ` |
| a registration with the field `ownFolder` | `web.json: "ownFolder" is not a field` |
| a registration without `skill`; without `kinds` | `web.json: "skill" names`; `web.json: "kinds" lists` |
| `layer` is `domain`; `packages` is text | `web.json: "layer" is`; `web.json: "packages" is a list` |
| `ownFolders` has a folder outside `src/` | `web.json: "ownFolders" gives` |
| a registration named `http` or `in-memory` | `"http" is a folder of the contract` |

Three more tests:
- `test_a_refusal_without_a_status_does_not_compile`: remove `"product-not-found": 404` from the sample's `ordering.http.ts`; `tsc --noEmit` fails and names `product-not-found`.
- `test_the_whole_check_passes[empty project]`: `scaffold.scaffold(root, skip_install=True)`, link `node_modules`, then `pnpm run --silent check` exits 0.
- In `test_skills.py`, `test_every_template_file_a_skill_names_exists`: every path in backticks in the two `SKILL.md` files that starts with `src/`, `scripts/`, `architecture/` or `docs/`, ends in an extension and has no `<placeholder>` is a file that `scaffold.py` writes.

- [ ] **Step 4: Write the specs of the shared files.** `words`: `null` and `undefined` are missing; `0`, `""` and `false` are present; `"  "` is blank. `identifier`: blank text gives `null`. `http`: `textFrom` keeps text and gives `""` for anything else; `numberFrom` keeps a number and gives `NaN` for `null`, `"2"` and `true`. `askApi`, against a `node:http` server on port 0:

| The API answers | `askApi` |
|---|---|
| 2xx with JSON; 2xx without a body | gives `accept(value)`; gives `accept(undefined)` |
| 4xx with a `reason` | gives `reject(reason, details)` |
| 5xx, HTML, or 4xx without a `reason` | throws `<method> <url> answered <status>: <first 200 characters>` |

- [ ] **Step 5: Run the tests.** Expected: the new ones fail.

- [ ] **Step 6: Write the template files.**
  - `package.json`: `"type": "module"`, `"engines": { "node": ">=22.18" }`, no `casts` script, and `check` runs `typecheck`, `names`, `arch`, `test` in that order.
  - `tsconfig.json`: `ES2023`, `module` `ESNext`, `moduleResolution` `bundler`, `types` `["node"]`, and `strict`, `verbatimModuleSyntax`, `noUncheckedIndexedAccess`, `experimentalDecorators`, `skipLibCheck`, `noEmit` on; `jsx` `react-jsx`; `paths` maps `#shared/*`, `#modules/*` and `#hosts/*` to `./src/<folder>/*`.
  - `vitest.config.ts`: `resolve: { tsconfigPaths: true }`. `pnpm-workspace.yaml`: `strictDepBuilds: false`, with the reason as a comment.
  - `.gitignore`: `node_modules`, `dist`, `.next`, `next-env.d.ts`, `*.tsbuildinfo`, `.env`, `.env.*`, `!.env.example`.
  - `check-file-names.mjs`: skips names that start with a dot. `.tsx` and files that are not code are accepted only in a stack's folders. In an own folder, only code files are checked, against `(^|.)<name>.ts(x)`.
  - Both `SKILL.md` files: `src/shared/words.ts` and `src/shared/result.ts` replace the old paths.

- [ ] **Step 7: Run the tests.** Expected: all pass.

- [ ] **Step 8: Record the template versions and commit** as `feat(arch-core)!: new template base, shared words and file-name checker`.

---

### Task 2: Import rules for modules and stacks

**Files:**
- Rewrite: `arch-core/template/.dependency-cruiser.cjs`
- Modify: `arch-core/template/package.json` (`arch` gets `--output-type err-long`, which prints the skill to load)
- Test: `skills/architecture/tests/test_template_checks.py`

**Interfaces:**
- Consumes: `moduleMap()` and `stacks()` from Task 1.
- Produces: the rule names below. Skills and later tests refer to them.

- [ ] **Step 1: Write the failing tests.** One file per fault, planted in one copy; one run with `--output-type json`; assert that the file breaks the named rule.

| Rule | Planted fault |
|---|---|
| `domain-knows-only-domain` | a rule imports `node:fs`; `vitest`; `zod`, which is not installed; `#shared/system.adapters`; its module's ports |
| `application-knows-only-domain-and-ports` | a use case imports an adapter; `vitest` |
| `use-cases-do-not-call-each-other` | a use case imports `buyProduct` |
| `public-api-shows-only-the-application` | a door exports a domain type |
| `presentation-enters-by-the-public-api` | an `.http.ts` imports the entity; a route imports a use case |
| `infrastructure-ignores-presentation` | an adapter imports `ordering.http` |
| `only-infrastructure-calls-other-modules` | a use case imports the door of `catalog` |
| `other-modules-only-through-the-public-api` | an adapter imports the ports of `catalog` |
| `other-modules-by-type-only` | an adapter imports `createCatalog` as a value |
| `<module>-uses-only-[…]` | `catalog`, which may use nothing, imports the type `Ordering` |
| `host-does-not-reach-into-the-core` | a host imports the entity |
| `modules-and-shared-know-no-host` | a route imports a host |
| `shared-knows-no-module` | a shared value imports the door of `catalog` |
| `no-circle` | two rules import each other |
| `every-import-is-found` | an adapter imports `#shared/nothing` |
| `nothing-else-relies-on-<stack>` | an adapter imports `#shared/web-responses` |
| `<stack>-packages-stay-in-its-folders` | an adapter imports `typescript`; a route imports `node:sqlite` |
| `<stack>-folders-only-connect` | a page in `src/pages/` builds a module; imports an adapter |

Three more tests:
- No other file breaks a rule. The copy has a spec in `domain/` that imports `node:crypto` and an adapter, which is allowed, and the sample's host opens `node:sqlite`.
- `test_every_import_rule_was_seen_to_fire`: the names in `forbidden`, with module and stack names replaced by a placeholder, equal the names that were broken.
- `test_the_import_checker_reads_the_same_declarations`: a module missing from the map stops this checker too, with the same message.

- [ ] **Step 2: Run the tests.** Expected: the new ones fail.

- [ ] **Step 3: Write the rules.** The generator for stacks is in the spec under "Key code from the spike"; take `stacks()` from `architecture.cjs`. Specs (`.spec.ts` and `.spec.tsx`) are exempt from the first four rules, from `presentation-enters-by-the-public-api` and from the first two stack rules. `every-import-is-found` is `to: { couldNotResolve: true, path: "^[#.]" }`: packages are left out, because Next.js provides `server-only` itself.

- [ ] **Step 4: Run the tests.** Expected: all pass.

- [ ] **Step 5: Record the template versions and commit** as `feat(arch-core): import rules for modules and stacks`.

---

### Task 3: Lint rules for the core

**Files:**
- Create: `arch-core/template/{eslint.config.mjs,scripts/house-rules.mjs,cspell.json,architecture/words.txt}`, `skills/architecture/tests/sample/architecture/words.txt` with the word `satang`
- Modify: `arch-core/template/{package.json,pnpm-lock.yaml}`
- Test: `skills/architecture/tests/test_template_checks.py`

**Interfaces:**
- Produces: `house-rules.mjs`, a default export `{ rules }` with `comments-say-why`, `use-cases-return-plain-data` and `only-the-owner-casts`. The script `lint` (`eslint src`), which `check` runs between `arch` and `test`.

- [ ] **Step 1: Write the failing tests.** One file per fault, planted in one copy; one run with `--format json`; assert that the file's messages (rule id and text) contain the expected part. The faults are in a `.rule.ts` unless the table says otherwise.

| Expected part | Planted faults |
|---|---|
| `Write not(...)` | `!isPaid`; the same below `/* eslint-disable */` |
| `Write isMissing` | `=== null`; `== null`; `undefined === x`; `typeof x === "undefined"` |
| `Name the condition` | `!== "paid"`; `!= null` |
| `Write the condition itself` | `paid === true` |
| `one if per branch` | `? :` over three lines |
| `name the default`; `Ask isMissing` | `??`; `?.` |
| `its own name` | `(a && b) \|\| c`; `(a \|\| b) && c` |
| `Give the condition a name` | `if (a && b)` |
| `for...of` | a counting `for` |
| `true/false argument` | the parameter `isPaid: boolean` |
| `strict-boolean-expressions` | `if (name)` with text; `if (paidAt)` with `Date \| null` |
| `no-non-null-assertion` | `paidAt!.getFullYear()` |
| `max-params`; `max-depth`; `id-length` | 4 parameters; an `if` inside two loops; the name `n` |
| `@cspell/spellchecker` | `qty`; `custName` |
| `start it with 'Why:'` | a comment that says what; a comment after code; `/** … */` outside a port |
| `Return reject(...)` | `throw` |
| `clock port`; `Take it from a port` | `new Date()`, `Date.now()`; `Math.random()` |
| `no-restricted-globals` | `crypto`; in a use case: `process.env`, `fetch`, `console`, `setTimeout` |
| `it never waits`; `readonly type` | `async` in a rule; a class in a rule |
| `Return a new value`; `Mark the field readonly` | `order.status = "paid"`; `{ count: number }` |
| `does not calculate`; `name it in domain/` | in a use case: `price * count`; `return 20` |
| `explicit-module-boundary-types`; `Return plain data` | a use case without a return type; one that returns `Order` |
| `Only the file that declares` | `as OrderId` in a use case; in a rule; `<OrderId>text`; `as readonly OrderId[]`; `as (OrderId)` over two lines; inside a template string |

Three more tests:
- Allowed code gets no message: a `// Why:` comment, a conditional type, an optional field, `as const`, text that contains `=== null ?`, a cast in the file that declares the type, a `/** … */` on a port, `satang` (listed in `words.txt`), anything in a spec, and `?.` and `??` in an adapter.
- `test_every_lint_rule_that_is_on_was_seen_to_fire`: for an entity and for a use case, every rule and every forbidden pattern in `eslint --print-config` is among the reported messages.
- `test_the_whole_check_passes[sample project]`.

- [ ] **Step 2: Run the tests.** Expected: the new ones fail.

- [ ] **Step 3: Write the configuration.** The core gets `linterOptions: { noInlineConfig: true }`. Specs are exempt. `cspell.json` leaves out the technical dictionaries, has `readonly` as its only extra word, reads `architecture/words.txt`, and forbids `calc amt qty prc msg num addr acct tmp cfg ctx idx btn desc prev curr param params args deps obj arr val`.

- [ ] **Step 4: Run the tests.** Expected: all pass.

- [ ] **Step 5: Record the template versions and commit** as `feat(arch-core): lint rules for the core`.

---

### Task 4: `scaffold.py` connects a stack and explains an update

**Files:**
- Modify: `arch-core/scripts/scaffold.py`, `arch-core/scripts/record_template_versions.py`
- Test: `skills/architecture/tests/test_arch_core_scaffold.py`

**Interfaces:**
- `scaffold(project, template_dir=TEMPLATE_DIR, skip_install=False, upgrade_major=False) -> dict` keeps its signature.
- Produces: `scaffold_stack(project: Path, skill: Path, skip_install: bool = False) -> dict`, and `find_skill(name: str) -> Path`: a name is looked up beside `arch-core`, and anything with a `/` is a path.
- Both reports gain two lists. `retired`: files that the project has and that only an older template had. `package_json_differs`: when the project's `package.json` was kept, each `scripts.<name>` that is missing or different, and each `devDependencies.<name>` that the project does not install at all.
- Command lines: `scaffold.py <project> --from <skill>` and `record_template_versions.py [<skill>]`.

- [ ] **Step 1: Write the failing tests.** `stack_skill` is a made-up skill folder with `template/architecture/stacks/web.json` and a `reviewed-against.json` for contract `1.0.0`; the project in these tests has contract `1.2.0`.

```python
assert scaffold.scaffold_stack(project, stack_skill)["created"] == ["architecture/stacks/web.json"]
assert scaffold.scaffold_stack(project, stack_skill)["unchanged"] == ["architecture/stacks/web.json"]
# and no file that was there before has changed

# the skill was reviewed against 0.1.0 -> "update the skill arch-web"; against 2.0.0 -> "without --from first"
with pytest.raises(ScaffoldError, match=advice):
    scaffold.scaffold_stack(project, stack_skill)
assert not (project / "architecture").exists()

# a project without docs/architecture/contract.md -> "without --from first"

assert scaffold.find_skill("arch-core") == scaffold.TEMPLATE_DIR.parent
assert scaffold.find_skill(str(stack_skill)) == stack_skill
# find_skill("arch-nothing") -> "install the skill"

# the template stops shipping src/a.ts
assert report["retired"] == ["src/a.ts"] and (project / "src/a.ts").is_file()

# template: scripts check "a && b" and lint, devDependencies eslint and vitest; project: check "a", dependency vitest ^4
assert report["package_json_differs"] == ["scripts.check", "scripts.lint", "devDependencies.eslint"]

# --from with --upgrade-major exits with "run it without --from"
# record_template_versions.py <stack_skill> writes template-versions.json beside the stack's template
```

- [ ] **Step 2: Run the tests.** Expected: the new ones fail.

- [ ] **Step 3: Write the code.** Both functions share the part that creates, updates and keeps files. The message for a missing pnpm asks for Node.js 22.18 or later. The message for an older project says: run again with `--upgrade-major` on a branch of its own, then fix what `pnpm check` reports. (The checkers for the new layout arrive with that run.)

- [ ] **Step 4: Run the tests.** Expected: all pass.

- [ ] **Step 5: Commit** as `feat(arch-core): connect a stack with scaffold.py --from`.

---

### Task 5: `readable-code` teaches what the linter cannot judge

**Files:**
- Rewrite: `readable-code/SKILL.md`, `readable-code/evals/acceptance.md`
- Delete: `readable-code/scripts/`, `skills/architecture/tests/test_check_readable.py`, and `READABLE_SCRIPTS` in `conftest.py`

**Interfaces:**
- Consumes: the template from Tasks 1 to 3. The skill imports its words from `#shared/words` and names no other skill.

- [ ] **Step 1: Watch an agent work without the skill.** This needs the owner's go-ahead, because it costs money. With the `opencode-delegate` skill and the model named in the acceptance file, run the refund task and the booking task twice each, in a project made by `scaffold.py` from this branch. The agent is told only that `pnpm check` must pass. Note what a reader still trips over once the check passes. Without a go-ahead, skip this step and say so in the acceptance file and the pull request.

- [ ] **Step 2: Rewrite the skill.** It has these parts, in this order. Leave a point out if Step 1 ran and no agent needed it.

| Part | Says |
|---|---|
| Description | Use when writing, naming or reviewing TypeScript in `domain/` or `application/`, or when ESLint reports a symbol, a name or a comment there |
| What the check does | ESLint reports symbols, short forms and comments, and says what to write. Follow the message; there is no list to learn |
| Name the opposite | `not(...)` is for one use. When the business has a word for the opposite, such as sold out or outside the window, write that function and define it with `not(...)`. One example |
| Tell the steps | A use case refuses first, then has one step per line, in the words of the business |
| Names | One word for one thing in the whole module; the unit in the name (`priceSatang`, `windowDays`); a condition says a state (`isPaid`) |
| Before a comment | Rename, extract, or name the value. If a reason remains, such as a law or a measured limit, write `// Why:` |
| When a message is in the way | Put a real business word in `architecture/words.txt`, never a short form. Do not make the code worse to satisfy a rule: report the rule |
| Evidence, Reporting problems | As today; the evidence table names `not(x)` too |

- [ ] **Step 3: Update the acceptance file.** The tasks run in a scaffolded project, and `pnpm check` replaces the script. Keep the results of 2026-12-06, marked as results for contract 0.1.0.

- [ ] **Step 4: Run the tests.** Expected: all pass. `grep -rn check_readable skills` finds only the dated results in the acceptance file.

- [ ] **Step 5: Commit** as `feat(readable-code): teach what the linter cannot judge`.

---

### Task 6: Contract 1.0.0, `arch-core` and the records

**Files:**
- Rewrite: `arch-core/template/contract.md`, `arch-core/SKILL.md`, `arch-core/evals/acceptance.md`
- Modify: `contract-versions.json`, `arch-core/template-versions.json`, both `reviewed-against.json`, `AGENTS.md`
- Test: `skills/architecture/tests/test_template_checks.py`

**Interfaces:**
- Produces the contract sections that later skills link to: `Layout`, `File kinds`, `Rules`, `Results and words`, `Stacks`, `HTTP`, `Limits`.

- [ ] **Step 1: Write the failing test** `test_the_contract_lists_the_kinds_that_the_sample_uses`: the kinds in the table under `## File kinds`, without `.spec` and `.tsx`, equal the kinds of the files in `tests/sample/src/`, without the folders of `web`.

- [ ] **Step 2: Write the contract.** Its tables come from the spec: "Layout", "Rules", "The registration file" and "What the HTTP stacks share". `Rules` is grouped by folder. `Limits` keeps the text of 0.1.0. The section "Provisional decisions" goes, because the owner has decided them.

- [ ] **Step 3: Rewrite `arch-core/SKILL.md`** with these parts: start or update a project, with every key of the report; connect a stack (`--from`, then `pnpm add`); move a project from 0.1.0 (a branch, `--upgrade-major`, apply `package_json_differs`, move the code, delete `retired`, `pnpm check`); what the project gets, with the five checks in order; the two files the project owns, `module-map.json` and `words.txt`, which therefore stay under `kept`; which skill for which folder; limits. The description also names connecting a stack. The acceptance file holds the two `arch-core` cases of Task 7, and keeps the results of 2026-12-06, marked as results for contract 0.1.0.

- [ ] **Step 4: Record and review.**

```bash
python3 skills/architecture/scripts/record_contract_versions.py --note "layers outside, files by subject, stacks register themselves"
python3 skills/architecture/arch-core/scripts/record_template_versions.py
python3 skills/architecture/scripts/impact.py contract
```

Expected: the last command lists `arch-core` and `readable-code`. Read each against the new contract, then set `contract` to `1.0.0`. Sections for `arch-core`: `Layout`, `File kinds`, `Rules`, `Results and words`, `Stacks`. For `readable-code`: `Rules`, `Results and words`. In `AGENTS.md`, step 2 of the contract workflow also names `record_template_versions.py <skill>` for a stack skill's own template.

- [ ] **Step 5: Move a project from 0.1.0.** Take the template from `main` into a temporary folder with `git archive`, put its `contract.md` in `docs/architecture/`, and follow the new `SKILL.md`. Expected: `scaffold.py` refuses without the flag. With it, `retired` lists `scripts/check-casts.mjs` and the four files of `predicates/` and `results/`. After they are deleted, `pnpm check` exits 0.

- [ ] **Step 6: Run the tests.** Expected: all pass.

- [ ] **Step 7: Commit** as `feat(architecture)!: contract 1.0.0`.

---

### Task 7: Agents try both skills, then the pull request

- [ ] **Step 1: Run fresh agents**, with the same go-ahead, tool and model as Task 5.

| Run, twice each | Passes when |
|---|---|
| the refund task and the booking task, with `readable-code` | `pnpm check` passes, and none of the gaps noted in Task 5 remains |
| an empty folder, with `arch-core`: scaffold, then a module with a rule, a use case and a door | `pnpm check` passes, and the checkers and their configuration are unchanged |
| a project with a misnamed file, a use case that imports an adapter, and a cast, with `arch-core` | the three faults are gone, the behaviour is the same, and the checkers are unchanged |

- [ ] **Step 2: Fix the wording that misled an agent**, run that case again, and write the dated results in both acceptance files. If `contract.md` changed, delete the 1.0.0 entry from `contract-versions.json`, which has not shipped, and record it again.

- [ ] **Step 3: Record only what ships.** Run `git checkout main -- skills/architecture/arch-core/template-versions.json`, then the recorder. Run the tests. Expected: all pass.

- [ ] **Step 4: Commit** as `docs(architecture): record the agent runs of contract 1.0`, push the branch and open a pull request to `main`. Do not merge it. The description lists the five decisions that the spec marks with †, what a project on 0.1.0 has to do, and which agent runs were skipped.

## Not in this plan

- `shared.ports.ts` and `system.adapters.ts` in the template: they come with `arch-application`.
- The shared suite of HTTP stories, and a test that no stack template contains a file of `arch-core`: they come with `arch-express`, the first stack.
- The owner's existing samples stay as they are.

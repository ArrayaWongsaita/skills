# Contract 2.1 and `arch-nextjs` Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A stack skill that gives an architecture project a Next.js web app whose components are used again, and contract 2.1, which lets a stack bring what that needs.

**Architecture:** Contract 2.1 adds four optional fields to the registration of a stack, in a pull request of its own. `arch-nextjs` is a template that `scaffold.py --from arch-nextjs` copies, one `SKILL.md` and one reference. The tests of this repo build an example app with it, the lending desk of the trials, and use it in Chrome, alone and in front of a server made with the template of `arch-nestjs`. The code that the skill shows is the code of that app.

**Tech Stack:** Next.js 16.5.3, React 19.3.1 with the React Compiler 1.0.0, React Hook Form 7.94.0, `@hookform/resolvers` 7.0.29, Zod 4.6.7, shadcn 4.24.1 on Radix, Tailwind 4.3.5, Playwright 1.66.1 with the installed Chrome, pytest, vitest.

**Spec:** `docs/superpowers/specs/2026-12-26-arch-nextjs-design.md`

**Drafts:** `<trials>` is the owner's folder `nextjs-rounds`, outside this repo. `<trials>/draft/arch-core/` and `<trials>/draft/arch-nextjs/` are contract 2.1, the template and the text as they passed the trials. "From the draft" means: copy the file, then make the changes that the step names. Nothing else of `<trials>` goes into the repo unless a step names it.

## Global Constraints

- Contract 2.1.0 is a MINOR change: a project that is valid under 2.0.0 stays valid. No checker of the core names a package of React or Next.js.
- The versions are those under Tech Stack, exact, in the commands of the skill and in the tests.
- All text in English. The repo is public: no home paths, no run logs, no names or code of the owner's other projects.
- Templates, scripts and docs use `pnpm`.
- Tests never call GitHub or a model provider, and need no network after `pnpm install --frozen-lockfile`. Without Chrome the browser tests are skipped, without Docker those on PostgreSQL.
- What a test starts listens on a free port of 127.0.0.1 and is stopped, also when the test fails.
- `SKILL.md` has fewer than 500 lines, and its `description` begins with "Use when" and has at most 1,024 characters. A stack skill relies on `arch-core` and `arch-application` only; it may name another skill as an example.
- At most 8 paid runs, all in Task 6: `vibe` with DeepSeek V4.1 Flash. The owner allowed them on 2026-12-26, and chose that one agent does all tasks and a fresh reviewer reads the result.
- Conventional Commits, scopes `arch-core`, `architecture` and `arch-nextjs`. Add files by name: `skills/teaching/` in the owner's checkout is not part of this work. The owner merges.

## What this plan adds to the design

Found on 2026-12-26, by trying the drafts on what the design does not mention:

| Tried | Seen | Added |
|---|---|---|
| connecting a project that has contract 2.0 | `"order" is not a field`. After the core is updated, a `package.json` of the project's own never runs the checks of the stack | Task 1: `--from` says what to run first, and checks that nobody runs are a fault |
| a component as `const Card = () => …` | neither the list nor the check sees it | Task 3: a component is a `function` |
| a store that breaks while a part of a page loads | Next.js takes the whole page away, with its navigation | Task 2: `src/app/error.tsx`, 14 lines |
| `src/proxy.ts` and `src/instrumentation.ts` | "no file belongs in this folder" | Task 1: `ownFolders` may name `src` itself |
| a server of `arch-nestjs` in the same project | 14 of 14 hidden tests with only the host changed. But a kept query fails (`cookies()` inside `"use cache"`), a request has no time limit, and the connect commands replace the server's `build` and `start` | Tasks 4 and 5 |

## Review Focus

- **A project that is there already,** with contract 2.0 or a `package.json` of its own: `--from arch-nextjs` changes nothing and says what to run first, and `pnpm check` fails when it would leave the components out. (Task 1)
- **A component written in another way than the examples,** as `const Card = () => …`, in `memo(…)` or as `export default`: `pnpm check` names it. (Task 3)
- **A store, or the program behind the app, that breaks or never answers while a page loads:** the navigation stays, one can try again, the page does not show the cause, and nobody waits longer than 10 seconds. (Tasks 2 and 4)
- **Files that Next.js wants directly in `src/`,** such as `proxy.ts`: `pnpm check` accepts them. (Tasks 1 and 3)
- **A server in the same project:** its scripts stay, and a query that is kept works through the door too. (Tasks 4 and 5)

### Task 1: Contract 2.1 (branch `feat/architecture-contract-2-1`, own pull request)

**Files:** in `skills/architecture/`
- Create: `arch-core/template/scripts/check-stacks.mjs`; `tests/sample/architecture/stacks/web.eslint.mjs`, `tests/sample/src/entry.ts`, `tests/sample/src/parts/orders/order-line.ts`, `tests/sample/src/parts/prices/price-tag.ts`
- Modify: in `arch-core/template/` `scripts/architecture.cjs`, `scripts/check-file-names.mjs`, `.dependency-cruiser.cjs`, `eslint.config.mjs`, `tsconfig.json`, `package.json`, `contract.md`; `arch-core/scripts/scaffold.py`, `arch-core/SKILL.md`; `tests/sample/architecture/stacks/web.json`, `tests/test_template_checks.py`, `tests/test_arch_core_scaffold.py`
- Record: `contract-versions.json`, `arch-core/template-versions.json`, six `reviewed-against.json`

**Interfaces, produced:**
- `architecture/stacks/<stack>.json`, all optional: `order: string[]`, `apart: string[]`, `lint: string` (a module whose default export is a list of ESLint settings), `checks: string[]` (each runs with `pnpm exec`, split at spaces, without a shell). `ownFolders` also takes the key `src`, for files directly in `src/`.
- Rules `<stack>-<folder>-does-not-look-up` and `<stack>-<folder>-stay-apart`; `<folder>` is the last part of its path.
- `pnpm run stacks`, the first step of `pnpm check`: runs every command of every stack, says `<stack>: "<command>" found something` for each that failed, and exits 1 then.
- The short name `#features/*`.

- [ ] **Step 1: Branch and starting point.** Make a worktree with the branch from `main`. Commit the design and this plan: `docs(architecture): design and plan arch-nextjs`. Install the three `node_modules` as `AGENTS.md` says, and run `uv run --no-project --python 3.12 --with pytest pytest skills/architecture/tests -q`. Expected: all pass.

- [ ] **Step 2: Let the made-up stack of the sample use everything new.** `web.json`:

```json
{
  "skill": "arch-web",
  "layer": "presentation",
  "packages": ["typescript", "pretend-framework"],
  "kinds": ["routes", "page"],
  "ownFolders": { "src": ["entry", "proxy"], "src/pages": ["page", "layout"], "src/parts": ["[a-z-]+"] },
  "order": ["src/pages", "src/parts"],
  "apart": ["src/parts"],
  "lint": "architecture/stacks/web.eslint.mjs",
  "checks": ["node -e console.log('web-was-checked')"]
}
```

`web.eslint.mjs` turns on `no-alert` for `src/pages/**/*.ts`. `entry.ts` exports `site`, made with `createShopSite` of `#hosts/web-shop.host`; `order-line.ts` exports a function `orderLine`, and `price-tag.ts` a function `priceTag`.

- [ ] **Step 3: Write the failing tests in `test_template_checks.py`.**

```python
def web(**fields):
    return {WEB: json.dumps({"skill": "arch-web", "layer": "presentation", "packages": [], "kinds": ["routes"]} | fields)}

# DECLARATIONS
"text instead of a list of checks": (web(checks="next typegen"), f'{WEB}: "checks" is a list of texts'),
"settings for ESLint that are not there": (web(lint="architecture/stacks/nothing.mjs"), f'{WEB}: "lint" names a file with ESLint settings, and architecture/stacks/nothing.mjs is not there'),
"checks that nobody runs": (
    web(checks=["node -v"]) | {"package.json": '{"type": "module", "scripts": {"check": "pnpm run typecheck"}}'},
    f'{WEB}: nobody runs its "checks": begin the script "check" in package.json with "pnpm run stacks && "'),
# NAMES
"src/parts/orders/OrderLine.ts": "code files in src/parts/ are named [a-z-]+",
# IMPORTS
"a part looks up to a page": ("src/parts/orders/a.ts", USES.format("page", "../../pages/orders/page"), "web-parts-does-not-look-up"),
"a part uses a part of another subject": ("src/parts/orders/b.ts", USES.format("priceTag", "../prices/price-tag"), "web-parts-stay-apart"),
"a file directly in src builds a module": ("src/proxy.ts", USES.format("createOrdering", "#modules/ordering/ordering.public-api"), "web-folders-only-connect"),
"an adapter uses a file directly in src": (f"{ORDERING}/infrastructure/in-memory/f.adapter.ts", USES.format("site", "../../../../entry"), "nothing-else-relies-on-web"),
# ALLOWED_IMPORTS
"src/pages/d/page.ts": USES.format("orderLine", "../../parts/orders/order-line"),
"src/parts/orders/order-list.ts": USES.format("orderLine", "./order-line"),
# FAULTY (lint)
"a rule that a stack brings": ("src/pages/e/page.ts", 'alert("x");', "no-alert"),


def test_every_check_of_a_stack_runs_and_each_that_fails_is_named(tmp_path):
    root = make_project(tmp_path / "project", web(checks=["node -e process.exit(3)", "node -e console.log('the-second-ran')"]))
    code, out, err = run(root, "pnpm", "run", "--silent", "stacks")
    assert code == 1 and "the-second-ran" in out
    assert 'web: "node -e process.exit(3)" found something' in err and "console.log" not in err


def test_the_first_step_names_a_wrong_declaration_without_a_stack_trace(tmp_path):
    files, expected = DECLARATIONS["unknown field"]
    code, out, err = run(make_project(tmp_path / "project", files), "node", "scripts/check-stacks.mjs")
    assert code == 1 and expected in err and "    at " not in err
```

`test_the_whole_check_passes` also asserts `web-was-checked` in the output of the sample project. `src/main.ts` keeps its message in `NAMES`, "no file belongs in this folder", although `src` is an own folder now.

- [ ] **Step 4: Write the failing test in `test_arch_core_scaffold.py`.** `test_a_stack_written_for_another_major_stops_before_touching_anything` becomes `test_a_stack_written_for_another_contract_stops_before_touching_anything`. The project of these tests has 1.2.0:

```python
[("0.1.0", "update the skill arch-web"), ("1.3.0", "without --from first"), ("2.0.0", "without --from first")]
```

- [ ] **Step 5: Run both files.** Expected: the new cases fail, every other test passes.

- [ ] **Step 6: Implement.** The checkers, `eslint.config.mjs`, `tsconfig.json` and `package.json` from the draft. Then, beyond the draft:
  - `architecture.cjs`: `ownFolders` accepts `src`, and the message on `checks` from Step 3 stands when the script `check` of `package.json` does not contain `pnpm run stacks`.
  - `check-file-names.mjs` and `.dependency-cruiser.cjs`: the key `src` means the files `src/<name>.ts` and `.tsx` with these names, and nothing below.
  - `check-stacks.mjs` prints the message of a wrong registration only, as `check-file-names.mjs` does. The draft prints a stack trace.
  - `every-import-is-found` names `#features/` among the short names.
  - `scaffold.py`: `_check_reviewed_major` compares MAJOR and MINOR. A project that is behind the skill gets `the project's contract is 1.2.0 but arch-web was written for 1.3.0: run scaffold.py on the project without --from first. Nothing was changed.` A skill that is behind within the same MAJOR goes on as before. The price: once a skill was reviewed for 2.1.0, a project with 2.0.0 is updated before it can connect that skill, also when the skill needs nothing new.

- [ ] **Step 7: Run both files.** Expected: all pass.

- [ ] **Step 8: The text.** `contract.md` from the draft, version 2.1.0. Its row on `ownFolders` reads: "optional: the stack's own folders under `src/`, each with the names of its code files; `src` itself for files that the framework wants there". The sentence on what `pnpm add` writes also names what `pnpm pkg set` writes. In `arch-core/SKILL.md` the table of checks begins with the row `stacks`: "what a connected stack brings, such as the look at the components of a web app". Then:

```bash
python3 skills/architecture/scripts/record_contract_versions.py --note "a stack may bring folders in an order, folders that stay apart, ESLint settings and checks of its own"
python3 skills/architecture/arch-core/scripts/record_template_versions.py
python3 skills/architecture/scripts/impact.py contract
```

Read each of the six skills it lists against the new text, correct what is no longer true, and set its `contract` to `2.1.0`.

- [ ] **Step 9: Update a project of contract 2.0.** Make one in a scratch folder with the `scaffold.py` of `main`, add a script `build` to its `package.json`, and run the new `scaffold.py` on it (`git archive main skills/architecture/arch-core | tar -x -C <scratch>` gives the old one). Expected: `package_json_lacks` is `["scripts.stacks"]`, `package_json_differs` is `["scripts.check"]`, and `pnpm check` exits 0.

- [ ] **Step 10: Run all architecture tests and those of `report-skill-issue`.** Expected: all pass. `python3 wiki/wiki.py check` names `wiki/architecture.md`, because files that it covers were changed: compare it with them, then run `python3 wiki/wiki.py checked architecture.md`. Commit `feat(arch-core): folders, lint settings and checks of a stack's own, contract 2.1`, push, and open the pull request to `main`.

### Task 2: The form, the blocks and an app that uses them (branch `feat/arch-nextjs`, on top of Task 1)

**Files:** in `skills/architecture/`
- Create, from the draft, in `arch-nextjs/template/`: the settings (`next.config.ts`, `tsconfig.nextjs.json`, `components.json`, `postcss.config.mjs`, `playwright.config.ts`, `architecture/stacks/nextjs.json`), `src/app/`, `src/shared/blocks/`, `src/shared/form/`, `test/browser/`
- Create: `arch-nextjs/reviewed-against.json`, `tests/nextjs-project/{package.json,pnpm-lock.yaml,pnpm-workspace.yaml}`, `tests/nextjs-example/`, `tests/test_nextjs.py`
- Modify: `AGENTS.md` of the repo

**Interfaces, produced:**
- `useActionForm<Values>(schema: $ZodType<unknown, Values>, { startValues: Values; action: (values: Values) => Promise<FormAnswer>; onSaved?(): void }): ActionForm<Values>`
- `type FormAnswer = { fieldErrors: Record<string, string>; formError?: string } | undefined`; `refusedWith({ field?, says }, place = "*"): FormAnswer`; `type RefusalWords<UseCase, Values = object>`
- `openAction(schema, act)`; `actionFor(whoIsSignedIn)`, which makes the `signedInAction(schema, act)` of a host
- `Form`, `TextField`, `TextAreaField`, `SelectField`, `CheckboxField`, `SubmitButton`, each with `form`; `FormField` and `useField` for a new kind of field
- `ActionButton { action, variant, children }`, `ConfirmDialog { trigger, title, children, confirmLabel, confirmAction }`, `FormDialog { trigger, title, children }`, `MainNav { links }`, `PageFrame`, `PageHeader { title, children }`, `BackLink`, `Section`, `Facts`, `Fact`, `EmptyState`, `Notice`, `TableSkeleton { rows }`, `useOpen()`
- `whatIsSeen(page): { field(label), button(name), link(name), heading(name), text(words) }`

- [ ] **Step 1: The packages of the tests.** `tests/nextjs-project/package.json` has the `devDependencies` of the core template, everything that the connect commands of the draft add, at the versions under Tech Stack, and for Task 4 `@nestjs/common`, `@nestjs/core` and `@nestjs/platform-node` 12.7.6, `reflect-metadata` 0.2.2, `rxjs` 7.8.2 and `esbuild` 0.28.2. Its scripts are those of a project that has a server too: the ones of the core template, `dev`, `parts` and `browser` as the connect commands write them, `build:web` and `start:web` for Next.js, and for the server `build` (esbuild, as in section 5 of `arch-nestjs`, from `src/hosts/nestjs-lending-start.host.ts` to `dist/lending-desk.js`) and `start`. `pnpm-workspace.yaml` is that of the core template. In `AGENTS.md` the install line gets `skills/architecture/tests/nextjs-project`, "all three" becomes "all four", and it says that the browser tests need Chrome and are skipped without it.

- [ ] **Step 2: The example app.** Into `tests/nextjs-example/` from `<trials>/act-lab/`: `src/modules/`, `src/features/`, `src/app/` without `globals.css`, `src/shared/ui/` (made by the shadcn command of the skill, never edited) and `src/shared/blocks/{day,money}.tsx`. With these changes:
  - `src/hosts/lending.modules.ts` has `openLendingStores()` and `createLendingModules(stores, ids = { nextEquipmentId: randomUUID, nextLoanId: randomUUID })`, which gives `{ equipment, loans }`; `src/hosts/nextjs-lending.host.ts` is the block of the draft's section 6.
  - `getEquipment` ends with `notFound()` for an unknown id, outside the function that is kept, so that `EquipmentDetails` never sees a refusal. The page reads its `searchParams` with `textFrom`.
  - What the lending desk does not need is tried on one page, `/lab`: `lab-rows/` becomes `src/app/lab/page.tsx` and `src/features/lab/`, its actions are made with `openAction`, and it gets an `ActionButton` whose action refuses with "Not today".
  - `/` leads to the equipment, so `test/browser/home.browser.ts` of the example takes the place of the one in the template. `test/browser/lending.ts` has what several tests need: `signedInAs(page, name)`, which sets the cookie `session` to `token-of-<name>`, and `fill(page, name)` for the form of the equipment.
  - The loans of the person `unlucky` throw `new Error("the store does not answer: password=hunter2")` while the file that `LENDING_BREAKS` names is there.

- [ ] **Step 3: Write the browser tests** in `tests/nextjs-example/test/browser/`: `form.browser.ts`, `loans.browser.ts` and `rows.browser.ts` with the 9, 13 and 3 tests of `<trials>/judge/{form,loans,rows}.spec.ts` (address `/lab`), and `leaving.browser.ts`:

```ts
test.beforeEach(({ page }) => signedInAs(page, "ann"));

const lying = (page: Page) => page.locator("[role=dialog], [role=alertdialog]").filter({ visible: true });

for (const opens of ["Change", "Retire"]) {
  test(`${opens}: whoever goes back and forward finds the dialog closed`, async ({ page }) => {
    await page.goto("/equipment");
    await whatIsSeen(page).link("Drill").click();
    await whatIsSeen(page).button(opens).click();
    await expect(lying(page)).toHaveCount(1);
    await page.goBack();
    await expect(lying(page)).toHaveCount(0);
    await page.goForward();
    await expect(whatIsSeen(page).heading("Drill")).toBeVisible();
    await expect(lying(page)).toHaveCount(0);
  });
}

test("when the sign-in has ended, the form says so and keeps what was typed", async ({ page, context }) => {
  await page.goto("/equipment/new");
  await fill(page, "Saw");
  await context.clearCookies();
  await whatIsSeen(page).button("Add equipment").click();
  await expect(whatIsSeen(page).text("Sign in first.")).toBeVisible();
  await expect(whatIsSeen(page).field("Name")).toHaveValue("Saw");
});

test("a part that breaks leaves the navigation, hides the cause, and can be tried again", async ({ page }) => {
  await signedInAs(page, "unlucky");
  writeFileSync(process.env.LENDING_BREAKS!, "");
  await page.goto("/loans");
  await expect(whatIsSeen(page).text("This did not work")).toBeVisible();
  await expect(whatIsSeen(page).link("Equipment")).toBeVisible();
  expect(await page.content()).not.toContain("hunter2");
  rmSync(process.env.LENDING_BREAKS!);
  await whatIsSeen(page).button("Try again").click();
  await expect(whatIsSeen(page).heading("My loans")).toBeVisible();
});

test("a button says what its action refuses", async ({ page }) => {
  await page.goto("/lab");
  await whatIsSeen(page).button("Ask").click();
  await expect(whatIsSeen(page).text("Not today")).toBeVisible();
});
```

- [ ] **Step 4: Write `test_nextjs.py`.** A project of these tests is made as a user makes it: `scaffold`, `scaffold_stack` with `arch-nextjs`, the package files of `tests/nextjs-project/`, then `pnpm install --offline --frozen-lockfile` (2 seconds). A link to another `node_modules` is not enough: `next build` stops at it. Without `tests/nextjs-project/node_modules` the tests fail with the command that makes it, as in `test_nestjs.py`. `PORT` in `playwright.config.ts` becomes a free one. Chrome is there when `chromium.launch({ channel: "chrome" })` works.

| Test | Asserts |
|---|---|
| `test_the_packages_of_these_tests_are_those_of_the_template` | as in `test_nestjs.py` |
| `test_a_new_project_passes_the_check` | the template with only `src/shared/ui/` added: `pnpm check` exits 0 |
| `test_a_new_project_shows_its_first_page` | the same project: `pnpm browser` exits 0 |
| `test_the_example_passes_the_whole_check` | `pnpm check` exits 0 |
| `test_a_person_can_use_the_example` | `pnpm browser` exits 0, and no test was skipped |
| `test_what_must_not_compile_does_not` | a file in `src/features/loans/` with one `@ts-expect-error` for each of these, and `tsc --noEmit` exits 0: a field name that the form does not have, `startValues` without `purpose`, `RefusalWords` without one reason, a `field` that the form does not have, `parts.*.cuont`, `signedInAction` whose function wants a field that the schema lacks |

- [ ] **Step 5: Run it.** `uv run --no-project --python 3.12 --with pytest pytest skills/architecture/tests/test_nextjs.py -q`. Expected: all fail, because the skill has no template.

- [ ] **Step 6: The template,** from the draft, `src/app/error.tsx` included. `nextjs.json` has no `lint` yet, `checks` is `["next typegen"]`, and `ownFolders` gets `"src": ["proxy", "instrumentation", "instrumentation-client"]`. `reviewed-against.json`: contract `2.1.0`, sections `Layout`, `Rules`, `Results and words`, `Stacks`, `HTTP`, no skills.

- [ ] **Step 7: Run it.** Expected: all pass.

- [ ] **Step 8: Take the safeguards out, one at a time,** each in a copy, four copies side by side. The test beside each has to fail; if none does, write it.

| Without | Fails |
|---|---|
| `keepDirtyValues: false` in `useActionForm` | a form that stays on its page is empty again after saving |
| the check of `turn` in `sendValues` | two clicks at once send it once |
| `letNextHandleItsOwn` in `answerOf` | after saving it goes on |
| `showErrorsWithoutField` | hidden errors are said |
| `shouldFocus` in `showRefusal` | a refusal of the server gets the focus |
| `method="post"` in `Form` | without JavaScript nothing that was typed gets into the address |
| `place` in `refusedWith` | errors at the right row |
| the cleanup in `useOpen` | whoever goes back and forward finds the dialog closed |
| `isMissing(person)` in `actionFor` | an action refuses who is not signed in |
| `src/app/error.tsx` | a part that breaks leaves the navigation |

- [ ] **Step 9: Record and commit.** `python3 skills/architecture/arch-core/scripts/record_template_versions.py arch-nextjs`, then `feat(arch-nextjs): the form, the blocks and an app that uses them`.

### Task 3: What `pnpm check` finds

**Files:** in `skills/architecture/`
- Create, from the draft: `arch-nextjs/template/scripts/parts.mjs`, `arch-nextjs/template/scripts/check-parts.mjs`, `arch-nextjs/template/architecture/stacks/nextjs.eslint.mjs`
- Modify: `arch-nextjs/template/architecture/stacks/nextjs.json`, `tests/test_nextjs.py`

**Interfaces:**
- Consumes: the registration fields and rule names of Task 1.
- Produces: `node scripts/parts.mjs [words]`; `node scripts/check-parts.mjs [--since <commit>]`, which prints `components ok`, or one line `<file>:<line>: <text>` for each finding and exits 1. A finding about a whole file has no line.

- [ ] **Step 1: Write the failing tests.** All faults of one tool are planted in one copy of the example, so each tool runs once. The 19 rows of `FAULTS` in `<trials>/arms/plant.py` with their messages, each in a file of its own, and:

```python
"a component as an arrow function": ("src/features/loans/odd-arrow.tsx", "export const OddArrow = () => <p>odd</p>;\n", "write it as `function OddArrow(…)`"),
"a small one that stays in its file": ("src/features/loans/odd-inner.tsx", "const Small = () => <p>odd</p>;\nexport function OddInner() {\n  return <Small />;\n}\n", "write it as `function Small(…)`"),
"a component in memo": ("src/features/loans/odd-memo.tsx", 'import { memo } from "react";\nexport const OddMemo = memo(function Odd() {\n  return <p>odd</p>;\n});\n', "write it as `function OddMemo(…)`"),
"a component as the default export": ("src/features/loans/odd-default.tsx", "export default function OddDefault() {\n  return <p>odd</p>;\n}\n", "export it by its name: `export function OddDefault(…)`"),
```

These stay without a message: every file of the example; `src/proxy.ts`, `src/instrumentation.ts` and `src/instrumentation-client.ts`, also from `names` and `arch`; `export const LoansChart = dynamic(() => import("./loans-chart"))` in a feature, and a context made with `createContext`.

| Test | Asserts |
|---|---|
| `test_the_list_shows_what_a_part_takes_and_when_to_use_it` | `node scripts/parts.mjs` has the line `  ConfirmDialog { trigger, title, children, confirmLabel, confirmAction }  Asks once more before something that cannot be taken back.` |
| `test_the_list_can_be_searched` | `dialog` gives `ConfirmDialog` and `FormDialog` and not `PageHeader`; `nothing-like-this` gives ``nothing found: `pnpm parts` shows all`` |
| `test_an_old_project_is_told_only_about_what_changed` | in a git repository whose first commit has a feature with `<button>`, and a new file with `<table>` that is not committed: `--since HEAD` names the new file only, and without it both are named |

- [ ] **Step 2: Run it.** Expected: the new tests fail.

- [ ] **Step 3: Implement.** Both scripts and the ESLint settings from the draft; `lint` and `node scripts/check-parts.mjs` go into `nextjs.json`. Then, beyond the draft: in `.tsx` files of `src/app/`, `src/features/`, `src/shared/blocks/` and `src/shared/form/`, a `const` at the top level whose name begins with a capital letter is a finding when its value is an arrow function, a function expression, or a call of `memo` or `forwardRef`. In the last three folders a default export is one too.

- [ ] **Step 4: Run it.** Expected: all pass. The whole file needs about a minute and a half; start what does not depend on each other side by side when it needs more.

- [ ] **Step 5: Record the template versions of `arch-nextjs` and commit** `feat(arch-nextjs): list the components, and check how they are made and used`.

### Task 4: The business in another program

**Files:** in `skills/architecture/`
- Create, from the draft: `arch-nextjs/template/src/shared/nextjs-responses.ts`, `arch-nextjs/references/in-front-of-an-api.md`
- Create: `tests/nextjs-door.spec.ts`, `tests/nextjs-api.spec.ts`; in `tests/nextjs-example/` `src/hosts/nestjs-lending.host.ts`, `src/hosts/nestjs-lending-start.host.ts` (listens on `PORT`) and `src/modules/{equipment,loans}/presentation/http/*.http.ts` (tables from `<trials>/api-lab/`)
- Modify: `tests/test_nextjs.py`: the example is connected to `arch-nestjs` too, so that its `pnpm check` covers both stacks in one project

**Interfaces:**
- Consumes: `endpointsOf`, `byCookie`, `createServer`, `runServer` of the `arch-nestjs` template; `createLendingModules`, `openLendingStores` of Task 2.
- Produces:
  - `type Where = { address: string; headers(): Promise<Record<string, string>>; mostMilliseconds?: number }`, 10,000 when it is left out
  - `doorOverHttp<Module>()(routes, where: Where)`: the functions of `Module` that have a row in `routes`, with their types
  - `apiAt(where: Where & { reasonOf?(refusal: { status: number; body: unknown }): string }): AskApi`
  - `runLendingDesk(modules: ReturnType<typeof createLendingModules>, port?: number): Promise<Running>` in `nestjs-lending.host.ts`; `Running` is what `runServer` gives, `{ url, close() }`

- [ ] **Step 1: Write `nextjs-door.spec.ts`.** Both spec files of this task are copied into `test/` of the example, as `test_nestjs.py` does with its own, and run in vitest with `server-only` replaced by its `empty.js`. Two lending desks start with the same stores and with ids that count. One is asked directly, the other through `runLendingDesk`, and for each request of a list both answers are equal (`toEqual`): the loans of nobody yet, a loan with the purpose `ชั้นวาง`, the same days again (`equipment-is-taken`), a blank purpose, more than 14 days, giving back the loan `a/b?c=ü` (`loan-is-unknown`), giving back twice (`loan-is-over`), equipment by words and kind. Besides:

| Case | Expected |
|---|---|
| no cookie, a route for who is signed in | rejects with `"GET /loans" answered 401 not-signed-in` |
| a route with `openTo: "everyone"` | `headers` is not asked |
| a server that never answers, `mostMilliseconds: 50` | rejects within a second |
| a server that answers 502 with a page of HTML | rejects with `answered 502` |

- [ ] **Step 2: Write `nextjs-api.spec.ts`.** It uses `loansApi` from the block `src/api/loans.api.ts` of the reference, which is a whole file, against a small `node:http` server:

| Case | Expected |
|---|---|
| an answer of the right shape | the value; with `refuses`, `accept(value)` |
| an answer of another shape | rejects |
| 409 with `{ "reason": "equipment-is-taken", "until": "2026-03-09" }`, listed in `refuses` | `reject("equipment-is-taken", { until: "2026-03-09" })`, compared by `reason` and `details.until` |
| the same reason, not listed | rejects with `"POST /loans" answered 409` |
| `reasonOf: ({ status }) => (status === 409 ? "equipment-is-taken" : "")` and an answer without a reason | the refusal |
| `path: { loanId: "../users/1" }` | the server sees `/loans/..%2Fusers%2F1/until` |
| three requests | `headers` was asked three times |
| a server that never answers, `mostMilliseconds: 50` | rejects within a second |

`test_what_must_not_compile_does_not` of Task 2 gets three more lines: a route with `:loanId` without `path`, with a `path` of another name, and a function of the door that has no row in the table. In the same project the third block of the reference compiles beside the second one, as `src/hosts/nextjs-loans-api.host.ts`.

- [ ] **Step 3: Write `test_a_person_can_use_the_example_in_front_of_a_server`.** The test puts the first block of the reference in the place of `src/hosts/nextjs-lending.host.ts`, and changes no other file. It builds the server with `pnpm build`, starts it with `LENDING_BREAKS`, and runs `pnpm browser` with `API_ADDRESS` and the same `LENDING_BREAKS`. Expected: all browser tests pass, also the one with `unlucky`: now the store breaks in the server.

- [ ] **Step 4: Run the new tests.** Expected: they fail.

- [ ] **Step 5: Implement.** From the draft, with these changes: one type `Where` for both functions, with the time limit in both; an answer that is not JSON is an error with its status; the door leaves `headers` out for a route that is open to everyone. In the reference the first block becomes a whole host with everything that the one in `SKILL.md` exports, and the third one a whole file too. It says besides: when a page without parameters shows a kept list, `next build` asks for it, so the other program has to answer then.

- [ ] **Step 6: Run `test_nextjs.py`.** Expected: all pass. Record the template versions of `arch-nextjs`, and commit `feat(arch-nextjs): the business in another program`.

### Task 5: The skill

**Files:** in `skills/architecture/` unless the path says otherwise
- Create: `arch-nextjs/SKILL.md` from the draft, `arch-nextjs/evals/acceptance.md`, `tests/repair-shop/`
- Modify: `tests/test_nextjs.py`, `wiki/architecture.md` of the repo

**Interfaces:**
- Consumes: the example app and `tests/nextjs-project/package.json`.
- Produces: `tests/repair-shop/src/` (modules, route tables and hosts from `<trials>/nestjs-behind/`) and `tests/repair-shop/repairs.browser.ts` (the 14 hidden tests of `<trials>/judge/repairs.spec.ts`). They stand outside the skill's folder, because a worker reads whatever is installed with the skill.

- [ ] **Step 1: Write the failing tests.** `EXAMPLE` is `tests/nextjs-example/`:

```python
def shown():
    """Every code block of SKILL.md that begins with a path."""
    return re.findall(r"```tsx?\n// (src/\S+)\n(.*?)```", (SKILL / "SKILL.md").read_text(encoding="utf-8"), re.DOTALL)


def lines_of(code):
    return [line.strip() for line in code.splitlines() if line.strip()]


@pytest.mark.parametrize(("rel", "code"), shown())
def test_the_code_in_the_skill_is_the_code_of_the_example(rel, code):
    of_the_example = iter(lines_of((EXAMPLE / rel).read_text(encoding="utf-8")))
    assert [line for line in lines_of(code) if line not in of_the_example] == []
```

The three blocks of the reference are used in Task 4. `test_the_connect_commands_give_what_these_tests_use` reads the first `bash` block: each `name@version` equals the version in `tests/nextjs-project/package.json`, each name without a version is in it, each part after `shadcn add --yes` is a file of `src/shared/ui/`, and `pnpm pkg set`, run on an empty `package.json`, writes scripts that are in it too, `build` and `start` under the names `build:web` and `start:web`. `test_the_start_project_of_the_eval_passes_the_check` connects both stacks, adds `tests/repair-shop/src/`, and `pnpm check` exits 0.

- [ ] **Step 2: Run `test_nextjs.py`.** Expected: pytest cannot collect it, because there is no `SKILL.md` yet.

- [ ] **Step 3: Write `SKILL.md`** from the draft. Make its blocks and the example equal, and add:
  - **1. Connect:** a project that is there already runs `scaffold.py <project>` without `--from` first, and does what the report says about `package.json`. A project that has a `build` or a `start`, such as those of a server, keeps them and gets `build:web` and `start:web`. The project's `AGENTS.md` gets these lines:

```markdown
- `docs/architecture/contract.md` says where a file goes, and which file may import which.
- Before the first page, component, form or Server Action, read the skill `arch-nextjs`.
- Before you make a component, run `pnpm parts`: it lists those that are there, and when to use each.
```

  - **2. Look first:** a project with old pages writes `node scripts/check-parts.mjs --since main` in `architecture/stacks/nextjs.json`, and hears only about what stands in files that were changed.
  - **4. A component:** "**It is a `function` with a name,** `export function LoanStatus(…)`: `pnpm parts` and the check find only these."
  - **5. A page:** "**A part that breaks** ends at `src/app/error.tsx`: the navigation stays, and one can try again. Do not catch errors in a component."
  - **6. Reading:** who may see something is asked in the query, and never only in a layout or in `src/proxy.ts`.

- [ ] **Step 4: Write `evals/acceptance.md`:** how to make the start project, the task (from `<trials>/arms/task-repairs.md`; the business is behind the NestJS server of the same project), what to look for (Step 3 of Task 6), and the results of the trials from the design, with a pointer to it.

- [ ] **Step 5: The wiki.** `wiki/architecture.md`: `covers` gets the new `SKILL.md`; Decisions gets one line: the UI of a subject stands in `src/features/` and not in its module, with a link to "Approaches" in the design.

- [ ] **Step 6: Run all architecture tests, those of `report-skill-issue`, and `python3 wiki/wiki.py check`.** Expected: all pass, once the page was compared and recorded with `checked`. Commit `feat(arch-nextjs): the skill`.

### Task 6: A fresh worker, a fresh reviewer, the pull request

**Files:** Modify `arch-nextjs/evals/acceptance.md`, and what the run and the review show to be wrong.

- [ ] **Step 1: The start project,** from an empty folder outside the repo, with the commands of `SKILL.md` word for word and with the network, then those of `arch-nestjs`, then `tests/repair-shop/src/`. Expected: `pnpm check`, `pnpm exec next build` and `test/browser/home.browser.ts` pass. The architecture skills go into its `.agents/skills/` without their `evals/`.

- [ ] **Step 2: One run** with the `vibe-delegate` skill and the task of `evals/acceptance.md`. The worker is not told what is looked for.

- [ ] **Step 3: Judge it.** It passes when all of these hold:
  - `pnpm check` and `next build` exit 0, and 14 of 14 hidden tests pass
  - nothing by hand, no import between features, no dialog outside `src/shared/blocks/`
  - no file of the template was changed, except `layout.tsx`, `page.tsx`, `globals.css` and `home.browser.ts`
  - the report has "Components" with a reason for each new one, and "Read first"

- [ ] **Step 4: A second fresh worker** gets a change in the app that the first one made: one more subject that needs some of the parts that the first worker wrote. It passes when Step 3 holds, and when it uses those parts instead of making them again. This is what the skill is for, and the trials looked at it only with parts that came with the template.

- [ ] **Step 5: If a run does not pass,** change the text or the template, a template only with a test that failed first, and run again, up to 8 runs in all. If the last one does not pass either, stop and show the owner what is left.

- [ ] **Step 6: Write the results into `evals/acceptance.md`,** failures too. Commit `docs(arch-nextjs): record the runs with the installed skill`.

- [ ] **Step 7: One fresh reviewer** reads both branches with the design, the Global Constraints and the Review Focus. Fix Critical and Important findings in one pass, each with a test that failed first.

- [ ] **Step 8: Run everything once more:** all architecture tests with Docker and Chrome, and `test_nextjs.py` without Chrome (expected: the browser tests are skipped, the others pass). Look that no server and no container of this work is left. Push, and open the pull request to `main`, after the one of Task 1.

# playwright-e2e Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add the `playwright-e2e` skill: an agent chooses the cases that matter, writes tests that read easily, and runs only the tests of the part it changed.

**Architecture:** `template/e2e-changed.mjs` is copied into a project beside its map `areas.json`. It reads the git diff, turns changed app code into tags and changed test code into spec files, and runs the union through Playwright's `--test-list`. `scripts/setup.py` puts it into a project with two package scripts and a block in `AGENTS.md`. `SKILL.md` and two references hold what needs judgement.

**Tech Stack:** Node (no packages), Python (stdlib only), pytest run with `uv`, Markdown.

**Spec:** `docs/superpowers/specs/2026-12-27-playwright-e2e-design.md`

## Global Constraints

- Test command: `uv run --no-project --python 3.12 --with pytest pytest skills/testing/playwright-e2e/tests -q`. No browser, no network, no model.
- The script: one file, Node 20.11 or later, no packages, Playwright 1.56 or later. `scripts/setup.py`: Python 3.11 or later.
- Exit codes of the script: 2 when it stops before a run, 0 when every changed file is ignored, else the code of Playwright. Choices and errors go to stderr.
- The block in `AGENTS.md` stays under 120 words, `SKILL.md` under 1,200.
- `SKILL.md`: `name` equals the folder name, `description` starts with `Use when` and has at most 1024 characters, and `## Reporting problems with this skill` has the text from this repo's `AGENTS.md`, without a work folder.
- English everywhere. The repo is public: no home path, and no name, code or text of a private project.
- Commits are `feat(playwright-e2e): …` or `docs(playwright-e2e): …`, on `feat/playwright-e2e`. No push and no PR until the owner asks.

## Review Focus

1. Next.js folders such as `app/(shop)/[id]/` in the map: brackets and parentheses are plain letters, only `*` and `**` are patterns (Task 1).
2. The agent has committed already, so nothing is uncommitted: an error that names `--since`, never a green run (Task 2).
3. The project is a folder of a larger repository, and a shared package beside it changed: the file is named as `../packages/ui/…`, not passed over (Task 2).
4. Only the sign-in setup file, a data file or a snapshot of the tests changed: `--only-changed` finds no test for these, and the script must not call that fine (Task 2).
5. A test file does not compile: the message of Playwright is shown, and nothing counts as chosen (Task 1).

---

### Task 1: Choose by area and run

**Files:**
- Create: `skills/testing/playwright-e2e/template/e2e-changed.mjs`
- Create: `skills/testing/playwright-e2e/tests/conftest.py`
- Test: `skills/testing/playwright-e2e/tests/test_choose.py`

**Interfaces:**
- The script stands in the folder of the tests. Its map is `areas.json` beside it; the project is the nearest folder above with a `package.json`. Playwright is `@playwright/test/cli`, resolved from the project and run with the same Node.
- Command line: `e2e-changed.mjs [@area …] [--since <ref>] [--config <file>] [-- <arguments for the run>]`. Areas and `--since` together are wrong use. A `--` that is there twice does no harm.
- `areas.json`: `areas` (tag to patterns), `ignore` (patterns), and `setupProjects`, optional: names of the Playwright projects that only prepare, such as `["setup"]`. Their tests need no tag. An unknown key is an error.
- Listing: `test --list --reporter=json`. Tags come without `@`; a spec has `file`, `title`, `tags` and `tests[].projectName`; the titles of the suites above it, without the file's own, make the path. `errors` that is not empty stops the script.
- List file for `--test-list`, one line for each test: `[project] › file › suite › title`, with `file` as in the listing. Without a project name the brackets are left out. It lies in a temporary folder and is removed afterwards.
- Produces, in `conftest.py`: the fixture `project`, a git repository with one commit, holding `app/cart/page.tsx`, `app/checkout/page.tsx`, `lib/auth.ts`, `e2e/areas.json`, `e2e/e2e-changed.mjs`, `e2e/cart.spec.ts`, `e2e/flow.spec.ts`, and a stand-in for `@playwright/test` in an ignored `node_modules`. Methods: `write(path, text)`, `git(*args)`, `areas(**keys)`, `tests(list[dict])` with `file`, `title`, `tags`, `project="chromium"`, `suites=()`, `only_changed(files: list[str])`, `run(*args, cwd=".") -> CompletedProcess`, `ran() -> dict | None` with `list: list[str]` and `args: list[str]`. The stand-in answers `--list` from these, writes down a run, and exits with the number in `exit-code` when that file is there.

The made-up tests: `cart.spec.ts` "adds" `@cart`; `flow.spec.ts` "buys" `@cart @checkout @main`; `login.setup.ts` "signs in" in project `setup`.

- [ ] **Step 1: Write the failing tests** in `test_choose.py`:
  - `test_a_change_in_an_area_runs_the_tests_with_its_tag`: change `app/checkout/page.tsx`; the list is `["[chromium] › flow.spec.ts › buys"]`, exit 0, stderr names the file and `@checkout`.
  - `test_two_areas_run_each_test_once`: change both pages; 2 lines.
  - `test_an_area_by_name_needs_no_change`: `@cart` runs 2 tests; `@nope` exits 2 and names the areas there are.
  - `test_brackets_in_a_path_are_letters`: area `app/(shop)/[id]/**`, change `app/(shop)/[id]/page.tsx`; chosen. `app/(shop)/i/page.tsx` is unknown.
  - `test_patterns`, one row each: `docs/**` has `docs/a/b.txt`; `**/*.md` has `a.md` and `x/a.md`; `app/*.tsx` has `app/a.tsx`, not `app/b/a.tsx`; `lib/auth.ts` has itself only.
  - `test_an_unknown_file_stops_before_a_run`: change `lib/new.ts` and `app/cart/page.tsx`; exit 2, stderr has `lib/new.ts` and `areas.json`, `ran()` is `None`.
  - `test_ignored_files_only`: exit 0, stderr says that nothing had to run, `ran()` is `None`.
  - `test_a_test_without_an_area_stops`: a test with tags `[]`, and one with `["slow"]`; exit 2, both named with file and title. The setup project is exempt through `setupProjects`, and not without it.
  - `test_a_tag_that_is_no_area_is_fine_beside_one`: `["cart", "slow"]` runs.
  - `test_an_area_without_tests`: exit 2, names the area.
  - `test_a_test_file_that_does_not_compile`: the listing has an error; exit 2 with its message.
  - `test_the_exit_code_is_that_of_playwright`: `exit-code` 1 gives 1.
  - `test_arguments_after_two_dashes_go_to_the_run`: `-- --headed` is in `args`; `--config x.ts` is in the listing and in the run.
  - `test_odd_titles_stay_as_they_are`: `pays -> gets #1 > two` inside the suite `group` is `[chromium] › cart.spec.ts › group › pays -> gets #1 > two`.
  - `test_a_map_that_is_wrong`: no file, no JSON, unknown key, an area without `@`; exit 2 with the reason.
- [ ] **Step 2: Run them** and see them fail because the script is not there.
- [ ] **Step 3: Implement** the script. Changed files for now: `git diff --name-only -z --no-renames HEAD` and `git ls-files --others --exclude-standard -z`. The script and `areas.json` never count as changed.
- [ ] **Step 4: Run them:** all pass.
- [ ] **Step 5: Commit** `feat(playwright-e2e): run the tests of the areas that changed`.

### Task 2: What changed

**Files:**
- Modify: `skills/testing/playwright-e2e/template/e2e-changed.mjs`
- Test: `skills/testing/playwright-e2e/tests/test_changed_files.py`

**Interfaces:**
- Consumes: the fixture `project` and the command line of Task 1.
- `--since <ref>` compares with the merge base of `<ref>` and `HEAD`, uncommitted and new files included.
- Order for each changed file: `ignore`; then `areas` (a test file may stand there too); then, inside a `testDir` of the listing: a spec file of a project that is not a setup project, or a file in `<spec file>-snapshots/`, chooses that spec file; other code (`.ts .tsx .mts .cts .js .jsx .mjs .cjs`) goes to `--only-changed=<commit>`; a deleted code file there is only mentioned. Everything else is unknown.
- When `--only-changed` is asked and finds no test outside the setup projects, the helper files it was asked for are unknown.

- [ ] **Step 1: Write the failing tests** in `test_changed_files.py`:
  - `test_nothing_changed_is_an_error`: exit 2, stderr has `--since`.
  - `test_since_takes_commits_and_open_work`: a branch with a commit in `app/cart/`, an open change in `app/checkout/`, and later commits on `main` in `lib/auth.ts`; `--since main` chooses cart and checkout only. An unknown ref: exit 2 with its name.
  - `test_new_and_deleted_app_files_count`: a new `app/cart/x.tsx` and a deleted `app/checkout/page.tsx` choose both areas.
  - `test_a_moved_file_counts_in_both_places`.
  - `test_a_changed_spec_runs_all_of_it_and_nothing_else`.
  - `test_a_helper_runs_the_specs_that_import_it`: `e2e/pages/cart.ts` with `only_changed(["cart.spec.ts"])`.
  - `test_a_helper_that_no_test_imports`, `test_the_setup_file`, `test_a_data_file_of_the_tests`: exit 2 with the file's name; with the file under `@main` in the map, `flow.spec.ts` runs.
  - `test_a_snapshot_runs_its_spec`: `e2e/cart.spec.ts-snapshots/a.png`.
  - `test_a_deleted_spec_alone`: exit 0, stderr says that no test is left to run for it.
  - `test_a_project_inside_a_repository`: the project in `web/`, a change in `packages/ui/a.ts`; unknown as `../packages/ui/a.ts`, and chosen by the pattern `../packages/ui/**`.
  - `test_it_runs_from_a_subfolder`, `test_a_file_name_in_thai_with_a_space`, `test_no_git_and_no_commit`: the last exits 2 with a reason.
- [ ] **Step 2: Run them** and see those fail that Task 1 does not cover.
- [ ] **Step 3: Implement.** Paths from git are relative to the repository: run git at its top and turn them into paths from the project.
- [ ] **Step 4: Run all tests:** all pass.
- [ ] **Step 5: Try the real thing,** in a throwaway project outside this repo with `@playwright/test` 1.56 and the latest: one app change, one helper change, a setup project, two browsers. The chosen tests run and no others.
- [ ] **Step 6: Commit** `feat(playwright-e2e): know what changed, in a branch and in the test code`.

### Task 3: Put it into a project

**Files:**
- Create: `skills/testing/playwright-e2e/scripts/setup.py`
- Create: `skills/testing/playwright-e2e/template/agents-block.md`
- Test: `skills/testing/playwright-e2e/tests/test_setup.py`

**Interfaces:**
- `setup.py <project> [--tests e2e]`: writes `<tests>/e2e-changed.mjs` (always the skill's copy), `<tests>/areas.json` (only when it is not there), the scripts `e2e` (`playwright test`) and `e2e:changed` (`node <tests>/e2e-changed.mjs`) in `package.json`, and the block in `AGENTS.md`. Report as JSON: `created`, `updated`, `unchanged`, `kept` (package scripts of the same name with other content, left alone), `hidden_from_claude`. Exit codes 0, 1 refused before anything is written, 2 wrong use.
- `put_block` and `hidden_from_claude` follow `skills/meta/project-wiki/scripts/setup.py`, with the marks `<!-- BEGIN:playwright-e2e` and `<!-- END:playwright-e2e -->`. They are copied: skills are installed one by one.
- The first `areas.json` has `@main` with `package.json`, the lock file and the Playwright config that are there, and `ignore` with `docs/**` and `**/*.md`.
- The block says: run `<pm> e2e:changed` once at the end of a task and `<pm> e2e:changed -- --last-failed` while mending; `--since <main branch>` after commits; never the whole suite unless the user asks; an unknown file gets a line in `areas.json`; use the `playwright-e2e` skill before writing a test. `<pm>` is `pnpm`, `yarn`, `bun run` or `npm run`, from the lock file, `pnpm` without one.

- [ ] **Step 1: Write the failing tests:** a first run creates all four; a second changes nothing; `package.json` keeps its indentation, key order and last newline; an existing `e2e` script is kept and reported; an existing `areas.json` is untouched; text outside the block stays byte for byte; a broken block, a broken `package.json`, no `package.json` or no tests folder is refused with nothing written; the block has under 120 words; the script it installed runs in the fixture project.
- [ ] **Step 2: Run them** and see them fail.
- [ ] **Step 3: Check** what `<pm> e2e:changed -- --last-failed` hands to the script for each package manager that is installed, and correct the block or the script where one differs. `--last-failed` belongs to the run, not to the listing.
- [ ] **Step 4: Implement, run all tests:** all pass.
- [ ] **Step 5: Commit** `feat(playwright-e2e): put the script, the map and the block into a project`.

### Task 4: The texts

**Files:**
- Create: `skills/testing/playwright-e2e/SKILL.md`, `references/start.md`, `references/writing.md`, `evals/acceptance.md`
- Modify: `AGENTS.md` (the layout list and the test command)
- Test: `skills/testing/playwright-e2e/tests/test_skill_md.py`

`SKILL.md` has the three steps of the spec: the table of answers, what to look at first, the proof with a planted fault and how to undo it, the commands, and what the final report names (cases and what guards them, proofs, tests that catch nothing of their own, what was run). `start.md` is "Putting it into a project" from the spec, with the check that the areas together give the full suite. `writing.md` has the rules of step 2, each with a short reason, one flow test and one short test, both made up, and names `eslint-plugin-playwright` for the rest.

- [ ] **Step 1: Write the failing tests,** after the pattern of `skills/meta/project-wiki/tests/test_skill_md.py`: frontmatter; both references linked and no others; every script, command, flag and field of the report in the texts exists; the word limit; the example `areas.json` passes the script.
- [ ] **Step 2: Run them** and see them fail.
- [ ] **Step 3: Write the texts.** Run the examples of `writing.md` in the throwaway project of Task 2, with the fault they guard against planted once: they pass without it and fail with it.
- [ ] **Step 4: Run** all tests of the skill, and `skills/meta/report-skill-issue/tests`: all pass.
- [ ] **Step 5: Commit** `feat(playwright-e2e): the skill and its references`.

### Task 5: Trial with a real worker

**Files:**
- Create: `skills/testing/playwright-e2e/evals/scenarios.md`
- Modify: `skills/testing/playwright-e2e/evals/acceptance.md`, and what the trial shows to be wrong

- [ ] **Step 1: Write the scenarios:** (1) add a feature to a small shop app with tests for what matters; (2) mend a fault in one part of an app with a suite; (3) review a part whose tests overlap. Judged by planted faults that the tests catch, the number of new tests, and which tests were run, taken from a log and not from the worker's words.
- [ ] **Step 2: Ask the owner** for the number of runs and the model. Proposed: scenarios 1 and 2, with and without the skill, once each: 4 runs. **Do not start before the answer.**
- [ ] **Step 3: Run, mend, and record** the results in `acceptance.md`, failures included.
- [ ] **Step 4: Commit** `docs(playwright-e2e): record the trial`.

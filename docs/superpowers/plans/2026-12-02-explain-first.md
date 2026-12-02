# Explain-first Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Let a course chapter have no exercise, plan each Part's explanation for a newcomer, end a Part with a button to the next one, and prove it by rebuilding the baseline course.

**Architecture:** `course-builder` gets a chapter `kind` (`practice` default, `concept`) that its scripts honour; `part-slides` gets a story section in its plan, a Closing without playground steps, a next-Part button in the template and a newcomer read-through step. Briefs (markdown) are pinned by tests that grep for the rules.

**Tech Stack:** Python 3.11+ stdlib and pytest (scripts); React + vitest + pnpm (template); markdown briefs.

**Spec:** `docs/superpowers/specs/2026-12-02-explain-first-design.md`

## Global Constraints

- Work on branch `feat/explain-first`, one commit per task, Conventional Commits with the skill as scope (`feat(course-builder): …`). Never push.
- Python 3.11+, stdlib only; tests never call GitHub or a model.
- A `course.md` written before this change parses and behaves as today (every row `practice`).
- Every `SKILL.md` keeps its `## Reporting problems with this skill` section.
- After any change under `skills/teaching/part-slides/template/`, run `python3 skills/teaching/part-slides/scripts/record_template_versions.py` and commit `template-versions.json` with it.
- Repo is public: no private paths, memory names or user config in any file; made-up fixtures only.
- Test commands (from repo root): `uv run --no-project --python 3.12 --with pytest pytest skills/teaching/course-builder/tests -q`; `pnpm --dir skills/teaching/part-slides/template install --frozen-lockfile && pnpm --dir skills/teaching/part-slides/template test && pnpm --dir skills/teaching/part-slides/template run build`; `uv run --no-project --python 3.12 --with pytest pytest skills/teaching/part-slides/tests -q`.

## Review Focus

- An old `course.md` (no `kind` column) must still parse, with every chapter `practice`.
- A `concept` row that has a `files` cell is an error, not silently ignored.
- A course whose chapters are all `concept` must not crash `check_playground`, `pilot_ramp` or `course_md --pilot`.
- Parts numbered with a gap (1, 3) get the next button to the next built Part (3), not to `n+1`.
- A built `concept` chapter must still be named by the README row (the whole check's `readme` finding), though it has no folder.
- A `pilot` chapter with no folder yet must not fail a whole check (`apply_unit.py skeleton` before chapter 01).

---

### Task 0: Commit the spec and this plan

**Files:** `docs/superpowers/specs/2026-12-02-explain-first-design.md`, `docs/superpowers/plans/2026-12-02-explain-first.md`

- [ ] **Step 1:** `git switch -c feat/explain-first`; add both files; `git commit -m "docs: design and plan of the explain-first change"`.

### Task 1: `kind` column in `course_md.py`

**Files:** Modify `skills/teaching/course-builder/scripts/course_md.py`; Test `skills/teaching/course-builder/tests/test_course_md.py`

**Interfaces:**
- Produces: `Chapter.kind: str = "practice"` (values `KINDS = ("practice", "concept")`); header variants accepted: base, base+`files`, base+`kind`, base+`files`+`kind`, with `files` then `kind` before `status`; `set_status` works on rows of all four widths; `Course.practice() -> list[Chapter]` returns chapters whose kind is `practice`.

- [ ] **Step 1: Write failing tests:** `test_kind_column_is_read` (a `kind` header with a `concept` row gives `chapter.kind == "concept"`), `test_a_table_without_kind_is_all_practice`, `test_a_concept_row_with_a_files_cell_is_an_error` (message names the chapter and says `files`), `test_an_unknown_kind_is_an_error`, `test_set_status_works_with_files_and_kind_columns`, `test_course_practice_lists_only_practice_chapters`.
- [ ] **Step 2:** Run `pytest skills/teaching/course-builder/tests/test_course_md.py -q`; expect the new tests FAIL.
- [ ] **Step 3: Implement** the four header variants in `parse`, a `kind` cell validated against `KINDS`, the `concept`+`files` error in `_files`' caller, `Course.practice`, and the width check in `set_status` as `len(cells) in {widths of the four variants}`.
- [ ] **Step 4:** Run the whole course-builder test command; expect PASS.
- [ ] **Step 5:** Commit `feat(course-builder): a chapter kind, practice or concept`.

### Task 2: The scripts skip `concept` chapters

**Files:** Modify `scripts/check_playground.py` (`_checked`, `check_tree`), `scripts/apply_unit.py` (`apply`), `scripts/wrong_answers.py` (`check`), `scripts/pilot_ramp.py` (`ramp`, `report`); Tests in `tests/test_check_playground.py`, `test_apply_unit.py`, `test_wrong_answers.py`, `test_pilot_ramp.py`

**Interfaces:**
- Consumes: `Chapter.kind`, `Course.practice()` (Task 1).
- Produces: `_checked(course, only)` never returns a `concept` chapter; for `only=<concept nn>` it returns `[]`. `check_tree` still names every built chapter (including `concept`) in the README check but does not look for its folder. `apply_unit.apply(..., nn=<concept>)` returns `"chapter NN: concept, slides only: nothing to apply"` and changes nothing. `wrong_answers.check` for a concept chapter returns `([], ["chapter NN is a concept chapter: no wrong answers"])` style skip with exit 0. `pilot_ramp.ramp` omits concept chapters and `report` ends with a line `concept chapters skipped: NN, NN` when there are any.

- [ ] **Step 1: Write failing tests** with a made-up two-chapter course (01 practice built, 02 concept built, no folder for 02): `test_whole_check_does_not_look_for_a_concept_folder`, `test_readme_must_still_name_a_built_concept_chapter` (README without `02-…` gives a `readme` finding), `test_apply_unit_on_a_concept_chapter_changes_nothing`, `test_wrong_answers_skips_a_concept_chapter`, `test_ramp_skips_concept_chapters_and_says_so`, `test_a_course_of_only_concept_chapters_checks_ok` (whole check returns no findings, `pilot_ramp.report` does not raise).
- [ ] **Step 2:** Run the four test files; expect FAIL.
- [ ] **Step 3: Implement** each skip as above. A whole-unit path (`finish`, `skeleton`) runs only `practice` chapters.
- [ ] **Step 4:** Run the course-builder tests; expect PASS.
- [ ] **Step 5:** Commit `feat(course-builder): scripts skip concept chapters`.

### Task 3: Tool fixes found in the baseline

**Files:** Modify `scripts/check_playground.py` (`check_tree`, `run_chapter`), `scripts/pilot_ramp.py` (`ramp`); Tests as above.

**Interfaces:**
- Produces: `pilot_ramp.count_ideas(practises: str) -> int` splitting on `,`, `;`, `·` and the joining words ` and `, ` แล้ว `, ` และ ` (empty parts dropped; never on plain spaces). `check_tree` skips a chapter with status `pilot` or `building` whose folder does not exist when `only is None`. `run_chapter` adds a finding `run-names-no-exercise` when the `main` run of a chapter with exercises prints none of `ข้อ N` for its numbers.

- [ ] **Step 1: Write failing tests:** `test_count_ideas` (`"ตัดข้อความ แล้วนับชิ้น"` → 2; `"a, b · c"` → 3; `"one two three"` → 1), `test_whole_check_skips_a_pilot_chapter_with_no_folder`, `test_main_run_that_names_no_exercise_is_a_finding`, `test_main_run_that_names_an_exercise_is_ok`.
- [ ] **Step 2:** Run; expect FAIL.
- [ ] **Step 3: Implement** the three changes; `ramp` uses `count_ideas`.
- [ ] **Step 4:** Run the course-builder tests; expect PASS.
- [ ] **Step 5:** Commit `fix(course-builder): count ideas in Thai cells, skip an unapplied pilot chapter, flag a run that names no exercise`.

### Task 4: `course-builder` briefs

**Files:** Modify `skills/teaching/course-builder/SKILL.md`, `references/outline.md`, `references/playground.md`, `references/pilot-and-pattern.md`, `references/waves.md`; Test `tests/test_explain_first_docs.py` (new)

**Interfaces:** the briefs state the spec's `course-builder` changes 1–6 in its words: the `kind` column and its choosing rule; the per-chapter question and the capstone exception; the one-third `concept` note; no limit on chapters, only the user cuts, each outline row shown with the chapters that build on it, stage length as guidance; a `concept` chapter's README row marked "slides only"; pilot approval of each story section and the wave stand-in; slide worker is the strongest model available; a `concept` unit is slides only.

- [ ] **Step 1: Write failing tests** in `test_explain_first_docs.py` that read the markdown and assert: `outline.md` contains `kind`, `concept` and `Only the user cuts`; `outline.md` no longer says `A stage has 3–5 chapters` as a rule (it says guidance); `playground.md` contains `slides only`; `waves.md` contains `story section` and `slides only`; `pilot-and-pattern.md` contains `story section`; no reference tells the Closing to show a run on `main` or `solutions`.
- [ ] **Step 2:** Run; expect FAIL.
- [ ] **Step 3:** Edit the five files. Keep `SKILL.md`'s resume table and Step 4/5 text consistent with `concept` (status `done` without `review`).
- [ ] **Step 4:** Run the course-builder tests (including `test_skill_md.py`, `test_check_structure.py`); expect PASS.
- [ ] **Step 5:** Commit `docs(course-builder): concept chapters, no chapter limit, the story section in the pilot and waves`.

### Task 5: The next-Part button in the template

**Files:** Create `skills/teaching/part-slides/template/src/components/nextPart.ts`; Modify `components/Nav.tsx`, `components/Deck.tsx`, `src/App.tsx`, `src/strings.ts`, `src/theme/base.css`; Test `components/Deck.test.tsx`; Run `scripts/record_template_versions.py`.

**Interfaces:**
- Produces: `export type NextPart = { part: number; title: string } | null;` and `export const NextPartContext = createContext<NextPart>(null);` in `nextPart.ts`; `Nav` takes `next?: NextPart` and, when `index === total - 1` and `next` is set, renders `<a className="rs-nav-next-part" href={formatRoute({ name: 'part', part: next.part })}>` with the text of string key `nextPart` (`en`: `Next Part: {title}`, `th`: `ไปบทถัดไป: {title}`); `App` wraps `PartView` in `NextPartContext.Provider` with the following entry of `listParts()` (by list order, not `part + 1`), or `null`; `Deck` reads the context and passes it to `Nav`. Style: small, muted, no thick one-sided border.

- [ ] **Step 1: Write failing tests** in `Deck.test.tsx`: `last slide shows a link to the next Part` (href `#/part/3` for provider `{part: 3, title: 'Tokens'}` from Part 1), `a slide that is not the last has no next link`, `no next Part (null) shows no next link`.
- [ ] **Step 2:** `pnpm --dir skills/teaching/part-slides/template test`; expect the three FAIL.
- [ ] **Step 3: Implement** as above, plus an `App.test.tsx` case that Parts 1 and 3 built give Part 1 a next of `{part: 3, …}`.
- [ ] **Step 4:** Run `pnpm … test` and `pnpm … run build`; expect PASS. Run `record_template_versions.py`; run `pytest skills/teaching/part-slides/tests -q`; expect PASS.
- [ ] **Step 5:** Commit `feat(part-slides): a button to the next Part on a Part's last slide`.

### Task 6: `part-slides` briefs: story, Closing, examples, read-through

**Files:** Modify `skills/teaching/part-slides/SKILL.md`, `references/plan-list.md`, `references/slides.md`, `references/interview.md`, `references/check-and-revise.md`, `references/research.md` if it names the Closing how-to; Test `tests/test_references.py`

**Interfaces:** the briefs state the spec's `part-slides` changes 1, 2, 4, 5, 6, 7, 9, 10 in its words: the story section (Start, Where they get stuck, Order, running comparison with where it stops fitting, route of each hard idea) written first and shown first; the coverage table column `stuck point → slide`; the Closing with no playground steps; real-situation examples and one running comparison kept in `course-notes.md`; the interview's learner's-world question; `watchout` from real misunderstandings; a `check` slide on by default for a concept chapter; the newcomer read-through with its four lists and its no-subagent fallback; budgets unchanged. The `<!-- budgets: … -->` line in `plan-list.md` stays equal to `budgets.ts`.

- [ ] **Step 1: Write failing tests** in `test_references.py`: `plan-list.md` has `Where they get stuck` and the coverage header `stuck point`; its Closing section does not contain `git show`, `solutions` or `SKIPPED`; `interview.md` has `learner's world`; `check-and-revise.md` has `newcomer` and the four lettered lists `(a)`–`(d)`; `slides.md` documents no `Steps` slide for playground how-to in the Closing; the existing budget-line test still passes.
- [ ] **Step 2:** Run `pytest skills/teaching/part-slides/tests -q`; expect FAIL.
- [ ] **Step 3:** Edit the briefs. Keep `SKILL.md` short (`test_it_stays_short`).
- [ ] **Step 4:** Run the part-slides tests; expect PASS.
- [ ] **Step 5:** Commit `feat(part-slides): plan the story first, a Closing that leads on, and a newcomer read-through`.

### Task 7: Stage grouping and position line (droppable)

**Files:** Modify `skills/teaching/part-slides/template/src/components/Home.tsx`, `components/where.tsx`, `src/stages.ts` (new, optional data), `scripts/scaffold.py` (writes `src/stages.ts` once if missing), `skills/teaching/course-builder/scripts/course_md.py` (`stages(course_dir) -> list[dict]` from `## Stages`), `scripts/apply_unit.py` (`finish` and `skeleton` write `web/src/stages.ts`); tests beside each.

**Interfaces:** `stages.ts` exports `stages: { title: string; from: number; to: number }[] = []`. With a non-empty list, `Home` groups cards under each stage title; `whereOf` appends `Part 3 / 8` style text (string key `stagePosition`, `{n}` and `{m}` of the stage) to the muted place line. Empty list: nothing changes.

- [ ] **Step 1: Write failing tests:** `Home` groups two Parts under one stage title; `whereOf` shows `3/8` inside a stage and nothing outside one; `course_md.stages` parses `- ช่วง 1 name: 01–03` lines; `scaffold.py` writes `stages.ts` only when missing.
- [ ] **Step 2:** Run the three test commands; expect FAIL.
- [ ] **Step 3: Implement** as above; run `record_template_versions.py`.
- [ ] **Step 4:** Run all three test commands; expect PASS.
- [ ] **Step 5:** Commit `feat(part-slides): group Parts by stage and show the position in a stage`.

### Task 8: Rebuild the baseline course and measure (not a commit)

**Files:** a new trial folder outside this repo; results go into the spec's last section.

- [ ] **Step 1:** Create `~/Documents/course-trials-llm-after` with `.claude/skills/` symlinked to this branch's skills, the same `AGENTS.md`, and the interview text of the baseline run (`.msgs/A.txt` of `course-trials-llm-base`).
- [ ] **Step 2:** Drive vibe through the same turns as the baseline (outline, Step 3 and chapter 01, Part 1 slides, chapter 02 and Part 2) with `vibe_turn.py --detach`, resuming after a provider 502.
- [ ] **Step 3:** Mix the slide texts of the two runs (Parts 1–2 each) with no names; have a reader that is not told which is which apply the spec's rubric (verification point 3) and count the spec's targets.
- [ ] **Step 4:** Write the counts and what did not move into the spec's Verification section; for a count that did not move, change or drop its rule (a new task) before merging.
- [ ] **Step 5:** Run a third trial on a subject with some no-exercise chapters; record the result the same way.

### Task 9: Finish

- [ ] **Step 1:** Run all three test commands; expect PASS.
- [ ] **Step 2:** Ask the user before opening a PR. The PR body ends with `Closes ArrayaWongsaita/skills-issues#37` (fixed earlier by `e75a83f`) and names no trial content.

---

## Self-review

- **Spec coverage:** course-builder 1–2 (Tasks 1–2), 3 and 5–6 (Task 4), 4 (Task 3), 7 (Task 3); part-slides 1, 2, 4–7, 9, 10 (Task 6), 3 (Task 5), 8 (Task 7); verification (Task 8); #37 (Task 9). Non-goals untouched.
- **Types:** `Chapter.kind`, `Course.practice()`, `count_ideas`, `NextPart`, `NextPartContext` are named once and used unchanged downstream.
- **Proportion:** the plan states interfaces and tests; bodies are left to the implementer.

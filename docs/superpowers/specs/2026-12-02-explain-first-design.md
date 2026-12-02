# Design: slides that plan the explanation, chapters that need no exercise, and a closing that leads on

- Date: 2026-12-02
- Status: Draft, waiting for the user's approval
- Size: a change across two skills (`part-slides`, `course-builder`), and one template change
- Touches: `skills/teaching/part-slides/` (`SKILL.md`, `references/interview.md`, `references/plan-list.md`, `references/slides.md`, `references/check-and-revise.md`, `template/src/components/Deck.tsx`, `Nav.tsx`, `Home.tsx`, `template/src/strings.ts`, `template/src/check/budgets.ts` and tests, `template-versions.json`), `skills/teaching/course-builder/` (`SKILL.md`, `references/outline.md`, `references/playground.md`, `references/waves.md`, `references/pilot-and-pattern.md`, `scripts/course_md.py`, `scripts/check_playground.py`, `scripts/apply_unit.py`, `scripts/wrong_answers.py`, `scripts/pilot_ramp.py`)

## Intent

The user wants the course that comes out to be the best explanation a person who knows nothing about the subject, and finds it hard to grasp, can follow. Cost and the number of Parts do not matter; the quality of the explanation does. They said so over one conversation, and what they asked for is:

1. A Part with a playground does not need to be every Part. Some Parts have nothing to do with the hands.
2. The part of the slides that tells the learner to run a command on `main`, then on `solutions`, and to go work in the playground is not needed in the slides. The end of a Part should have a button to the next Part.
3. Examples should be emphasised, and may be mapped to real life.
4. Plan how to tell it, so that a person who does not know the subject and finds it hard to understand gets it. Do not cap the number of slides: a cap squeezes the explanation.
5. Do not cap the number of Parts. If it is too many, the user cuts it down; the skill must not ask the user to add, and must not trim on its own.

## Evidence: a baseline run of the skills as they are

A made-up course on how a language model answers (learner: an adult who has never written code, has used a chat assistant) was run through `course-builder` at `1cbd90c`, with the vibe worker (DeepSeek V4.1 Flash), pilot chapters 01 and 02. The user's role was played by the run's driver. Only structure and numbers are recorded here, never course content.

| What the run showed | Count or fact |
|---|---|
| The outline marked 5 of 14 chapters "reading only". `check_playground.py` reports `no-exercise` for any of them, `files` refuses 0 and `under test` cannot say "none" | the worker had to give chapter 01 an exercise |
| In this run, that exercise changed what chapter 01 teaches: an overview became a small coding task about a different idea, and the Part ends by saying "the real thing is bigger than this" | the cover's promise and the content do not match |
| Slides that are playground how-to (the steps, the command, the run on `main`, the run on `solutions`) | 4 of 14 in Part 1, 5 of 17 in Part 2 (two of the five are one Steps slide that the 160-character cap split in two) |
| Slides that carry the idea itself | 4 of 14 and 5 of 17 |
| One drawing reused with a different part lit | 6 of 14 slides in Part 1, 5 of 17 in Part 2 |
| A real-life comparison | none in either Part |
| The question a newcomer asks first ("why does it do this at all?") | answered in neither Part |
| Words used before they are explained, for a learner who has never coded | "function", "list", "branch", "main", "solutions" and the name of the tool |
| A `watchout` slide that is a coder's slip, not a misunderstanding of the idea | 1 in Part 1; Part 2's watchouts are real misunderstandings |
| A summary split in two by the 160-character cap | 1 in Part 2 (a second "and two more things to remember" slide) |
| Tool problems the worker met, each checked against the code | `pilot_ramp.py` counts ideas by commas only (`pilot_ramp.py:59`); `check_playground.py` reports `no-exercise` (`:179`); `apply_unit.py skeleton` runs every built chapter, so a `pilot` chapter whose folder is not in the repo yet fails with `missing-folder` (`check_tree`); nothing checks that a run named its exercises (the worker's own runner caused it, but the check let it through); the `lsof` port check in `check-and-revise.md` printed nothing while another course held the port |

The read-through of both Parts, written as an adult who has used the product and never coded, is in the trial folder (`baseline-readthrough-part1.md`, not in this repo). The same read-through, with the same rubric, is run on the rebuilt course.

## Goals

1. A chapter may have no exercise. The playground and the slides then follow the same outline with that chapter's slides only.
2. A Part's slides tell a story planned for this learner: where they start, where they get stuck, in what order the ideas come, one running example or comparison from life, and how each hard idea is explained.
3. The Closing leads to the next Part with a button, and holds no steps for the playground.
4. No limit on the number of Parts or slides. The user cuts; the skill makes cutting cheap.
5. A newcomer-reader check finds, before the user reads anything, the words used before they are explained, the jumps and the slides that say nothing.

## Non-goals

- A different slide template, a new layout or new visual style. The chrome stays quiet, as it is.
- Rewriting a course already built. New courses only, or a change that applies to a built course as it is.
- Audio, narration, or a quiz tool. The `check` phase and its `Question` and `Answer` layouts exist and are used.
- Changing the playground's own convention for a chapter that does have an exercise (one file, one command, one exercise, wrong answers).

## Anti-goals (a failure even when every check passes)

- A `concept` chapter that only repeats the previous chapters. It teaches one idea that cannot be done with the hands, or asks the learner to produce something (a closing chapter where they explain the course's goal in their own words is such a chapter).
- An analogy that is stretched past where it fits. Where it breaks is said on a slide.
- A different comparison in every Part. One running example or comparison for the course, so the learner carries one thing.
- Trimming the outline to fit a feeling about length. Only the user cuts.
- A story section written once and ignored: the coverage table and the read-through must use it.

## Approaches considered

A. **Patch each rule where it stands.** Remove the Closing's how-to text, add the button, loosen the `no-exercise` check. Smallest diff. Does not plan the explanation, so the baseline's other findings (no first question answered, no comparison, one drawing reused) stay. Rejected.

B. **A story layer in the plan, a chapter kind in the outline, a closing that leads on.** The plan gets a section written before the slide rows; the outline gets a `kind`; the template gets the next-Part button; the check gets a newcomer read-through. Each rule is one place and one test. **Chosen**, and the user chose to measure it against the baseline (approach 2 of three offered).

C. **Replace the Part rhythm with a free-form narrative.** Gives the author the most room, but removes the one thing the learner relies on to know where they are: the same segments in every topic. Rejected.

## Changes

### `course-builder`

1. **Chapter kind.** The outline gets an optional `kind` column: `practice` (the default, as today) or `concept`. The rule for choosing: it is `practice` when the learner does something a check can fail; otherwise `concept`. A `concept` row has `under test` `–` and `files` empty. A `course.md` without the column still parses and every row is `practice`.
2. **A `concept` chapter** has no folder in the playground, no `units/NN/` exercise, no wrong answers and no check run. It has its Part's slides, built the same way, and a row in the README's contents table marked "slides only", with no folder. `check_playground.py` (including its README check, which today wants every chapter's folder named), `apply_unit.py`, `wrong_answers.py` and `pilot_ramp.py` skip it, and say they skipped it. A unit for a `concept` chapter is the slides only, as in "From an existing playground". Its status goes `outline` → `pilot` or `building` → `done` without `review`.
3. **Proposing the outline** asks, for every chapter, "can the learner do something here that a check can fail?" and writes the answer as the row's reason. A chapter that only repeats other chapters is not a chapter; a capstone where the learner produces the course's goal is. A course where more than a third of the chapters are `concept` gets a note to the user saying so (a note, not a refusal).
4. **The difficulty ramp** counts `practice` chapters only, and `pilot_ramp.py` counts ideas by commas, semicolons, `·` and the joining words "and", "แล้ว" and "และ" (counting by spaces would count every Thai phrase break), so a Thai cell with two clauses counts as two.
5. **No limit on chapters.** The outline text says so and says that only the user cuts. When the user cuts a row, the skill names the chapters that build on it and changes their `builds on` or example before anything is built. Each row of the table shown to the user ends with the chapters that build on it. Stage length is guidance, not a count.
6. **The worker for a chapter's slides** is the strongest model available to the run, and each chapter's story section is written by the model that talks to the user before a cheaper worker writes the slides. In the pilot the user approves each chapter's story section with its slide plan. In a wave the user is away, so the pilot's approval and `pattern.md` stand in for it, as they already do for the plan, and the foreman checks the built slides against the chapter's "where they get stuck" list; the user reviews after the wave.
7. **Tool fixes found in the baseline:** `apply_unit.py skeleton` works before the first chapter (a `pilot` chapter whose folder is not in the repo yet is skipped by a whole check, as a `building` one already is); `check_playground.py` reports a `main` run that names none of the chapter's exercises instead of `ok`.

### `part-slides`

1. **The plan has a story section before the slide rows**, written first and shown to the user first:
   - *Start*: what the learner already knows and what they have never heard of.
   - *Where they get stuck*: a list, each with the reason.
   - *Order*: which idea needs which; a word is never used before the slide that explains it.
   - *The running example or comparison*, taken from the learner's world (asked in the interview), and where it stops fitting.
   - *The route of each hard idea*: a picture of the comparison, then the thing traced through it, then the code or the real run if there is one, then where it stops fitting.
   The coverage table gets a column "stuck point → the slide that answers it". A stuck point without a slide means the plan is not finished.
2. **The Closing** is the summary, the bridge to the next Part, and the sources. It has no steps for the playground, no command, and no runs on `main` or `solutions`. A Part that goes with a chapter's exercise may end its summary with one line that names the chapter's folder. `plan-list.md`, `slides.md` and the course-builder text that asked for the how-to slides are changed to match.
3. **A button to the next Part** on the last slide of a Part, named with the next Part's title (`listParts()` gives the order). On the last Part, or when the next Part is not built yet, there is no extra button: the home link is already in the bar. The strings are in `strings.ts`. The template tests cover the three cases, and `record_template_versions.py` is run.
4. **Examples and real life.** The first `know` slide draws the comparison from the learner's world; the next slide traces one thing through it. Code examples use a real situation, not `foo` and `bar`. One running comparison per course, kept in `course-notes.md` so later Parts reuse it. Where it stops fitting is a `watchout` slide.
5. **The interview** asks what the learner's world is (work, what they have met), once, with a proposal.
6. **`watchout` comes from real misunderstandings.** In a course with a playground the list comes from `wrong_answers.py`'s classic mistakes; otherwise from the stuck-points list. A slip in the learner's typing is not a `watchout` for a chapter that teaches an idea.
7. **A `check` slide of the "predict, then see" kind is on by default for a `concept` chapter** (a `Question` then its `Answer`). It stays off for a `practice` chapter, whose exercise does that work.
8. **Position among many Parts.** The home page groups Parts by stage when `course.md` has stages, and a slide shows "Part 3 of 8 in this stage" in the small muted line above the title.
9. **The newcomer read-through**, after the build and the check page: a reader that has not seen the subject, the research or the plan reads the Part's slides in order and reports (a) a word used before it is explained, (b) a jump, (c) a slide after which it cannot say what it learned, (d) a stuck point from the story that no slide answers. The author fixes what it finds and runs the check page again. The reader may be a subagent, on a different model from the author's when the run has one. In a harness with no subagent, the author reads the slides once more with only the slide text open (no plan, no research, no code) and writes the same four lists.
10. **The 160-character text limit and the 12-slide note stay as they are** (`budgets.ts` does not change). More text is more slides, which is what the user wants. Taking the playground steps out of the Closing removes the split Steps slide; a Summary whose list needs a second slide gets one, and nothing in the check forbids it.

## Constraints

- The next-Part button is one place (the end of the deck) and is tested in `Deck.test.tsx`. The stage grouping and the position line (`part-slides` change 8) need the stages to reach the template: `course.md`'s `## Stages` goes through `scaffold.py` into the course's data, which the builder designs. That change is the last commit and may be dropped without affecting the others. `template-versions.json` is recorded after each template change.
- Scripts are Python 3.11+ stdlib; tests are pytest and never call GitHub or a model.
- Every `SKILL.md` keeps its `## Reporting problems with this skill` section.
- A `course.md` and an outline written before this change still parse and behave as today.

## Verification

1. Unit tests for each changed script and the template, run with the commands in `AGENTS.md`.
2. **The same made-up course is built again with the changed skills**, with the same worker, the same learner and the same interview answers, to the same pilot (chapters 01 and 02), in a new folder. The rebuilt course uses the same cheap worker for the slides, so the change measured is the skill's and not the model's; the stronger slide worker (`course-builder` change 6) is measured in the third run or by a second pass over the same plan. Each run is one sample from a model that does not repeat itself, so a count that moves by one is not evidence; the targets below are large moves.
3. **The same read-through rubric is applied to both runs, by a reader who is not told which is which** (the slide texts of the two runs, mixed, with no names). The baseline notes in the trial folder were written by the same agent that wrote this design, so they are evidence of what to look for, not a blind score; the blind pass is the score. and the counts of the table above are compared: slides that are playground how-to (target 0), slides that carry the idea (target: all but the cover, the summary and the sources), distinct pictures per Part (target: no drawing reused on more than 3 slides), a comparison from life (target: in every chapter), the first question answered (target: yes), words used before they are explained (target: 0 found by the newcomer reader), the chapter's promise against its content (target: matches).
4. A third run on a different subject that has no exercise at all in some chapters, to see that the `concept` path works on content other than the first course.
5. If a count does not move, the rule behind it is changed or dropped, and the design is amended with what was found.

### What the rebuild showed

Same course, same worker, same learner, same interview text. Chapter 01 of the baseline was a coding exercise on letters and numbers; with the changed skills the outline made it a `concept` chapter (five of sixteen are `concept`), so the two Part 1 decks were read, mixed and unnamed, by a reader who was not told which was which.

| Count | Baseline | Rebuilt |
|---|---|---|
| Slides that carry the idea | 2 to 4 | 6 (plus 6 predict-then-see slides) |
| Slides on how to work in the practice repo | 4 | 0 |
| Different drawings (most reuses of one) | 1 (6) | 4 (3) |
| Answers the newcomer's first question | no | half: it says the model continues text and does not look up, but not where the continuing was learned |
| Watchout is a misunderstanding of the idea | no (a coding slip) | yes |
| Everyday comparison | none | familiar situations, no running comparison drawn |
| Reader's score of ten | 2 | 7 |

What the reader found that the rebuilt deck still lacks: a line the plan's own story approved contradicts a later slide (the fix line of the watchout), a claim that is too absolute for the learner's own experience (files, images and memory in a chat app), a production note on the sources slide title, a source about the wrong idea, and two summary slides where one would do. The briefs were changed for the ones a brief can prevent: the newcomer reader also hunts for contradictions, (d) is answered from the stuck points written as questions, the sources slide has a plain title with run notes kept off it, and a source must be about the Part's idea. Not changed: the running comparison was planned (a phone keyboard) but never reached a slide; the plan's own check (every story line has a slide) names the comparison only as text, so a later change should make the coverage table list it.

## Open, with a default

1. **Where the story section lives.** Default: the top of `plan.md`, above the rows.
2. **The share of `concept` chapters that earns a note.** Default: more than a third.
3. **Whether a `concept` chapter is built in the pilot.** Default: the pilot is the first three chapters whatever their kind, and chapter 01 is often a `concept`.
4. **The newcomer reader's model.** Default: one reader per Part on a model other than the author's; a second reader only for the pilot chapters.

## Risks

- A course of many `concept` chapters is slides only. Mitigation: the note, and `kind` is the user's call.
- A comparison that misleads. Mitigation: the "where it stops fitting" slide, and the reader's question (d).
- The newcomer reader is the same family of model as the author, so it may not be lost where a person is. Mitigation: a different model for the reader when one is configured, and the user's own read of the story section first, since the user knows where the learner gets stuck.
- More slides and more steps cost more time per Part. Accepted by the user.
- The button to the next Part when Parts are built out of order. Mitigation: it uses `listParts()`, which lists only built Parts.

## What is left to the builder

The exact wording of the briefs, the names of the columns and strings, the order of the commits (one commit per skill and per change, Conventional Commits with the skill as the scope), the test cases, and the shape of the reader's report. Closing the stale issue #37 (fixed by `e75a83f`) is a housekeeping step of the first commit that touches `part-slides`.

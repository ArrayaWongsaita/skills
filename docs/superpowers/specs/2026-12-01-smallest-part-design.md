# Design: the smallest Part, one file, and slides that cover the topic

- Date: 2026-12-01
- Status: Approved 2026-12-01; implemented in the working tree, not yet committed; revised the same day after two trial courses (see Revision after the trial courses, which replaces the server/client and `files` rules below)
- Size: a change across two skills
- Touches: `skills/teaching/part-slides/` (`references/plan-list.md`, `references/research.md`, `template/src/check/budgets.ts` and its tests, `template-versions.json`), `skills/teaching/course-builder/` (`SKILL.md`, `references/outline.md`, `references/playground.md`, `references/pilot-and-pattern.md`, `references/waves.md`, `scripts/course_md.py`, `scripts/check_playground.py`)

## Intent

The user ran the skills on real content and found three problems:

1. A Part that held several topics left the learner confused and unfocused.
2. The playground had many files that pointed at each other, so a learner without the basics spent the lesson following code around instead of learning the command.
3. The slide budgets (slides per topic, per Opening, per Part) made the agent squeeze a topic or skip an explanation so the check would pass.
4. The pilot was one chapter, and chapter 1 is usually the introduction. The user approved it, then chapters 2 and 3 got harder and no longer matched what the user wanted: what the pilot settled said nothing about a chapter with real content.

A small course that cannot be used wastes the whole cost of building it; a large course that works is worth more. The user accepts many small Parts (more than 40 for a course is fine) and a higher build cost.

This applies to courses built from now on. A course already built is not rewritten, unless a change can be applied to it as it is.

## The rule: split first, combine afterwards

Two pieces of content that can each be used alone are never taught in the same Part. Each gets its own Part, and a later Part teaches them used together. Example: `git add`, then `git commit`, then "add and commit together". The combined Part also stops the learner from concluding that the two always come as a pair.

The test for every pair of pieces: *if the learner knew only one of them, could they do something meaningful with it?*

| Answer | Decision | Example |
|---|---|---|
| Yes, it works alone | Separate Parts, then a "used together" Part | `git add`, `git commit` |
| No, the other cannot be left out | Superseded (see Revision): two Parts that take turns, each editing one side and giving the other ready-made | a chat server and its client |
| It is an option or flag of the same command | A slide inside the Part | `git log --oneline` |

A Part that joins two pieces says why in its plan row (outline row for `course-builder`). Without that reason, the check treats it as a Part that should be split.

## Changes to `part-slides`

### A small Part

- A small Part has exactly one topic. Its Opening is one slide (cover, with "after this you can do X"). Its Closing is one slide (what you can do now, the bridge to the next Part, sources).
- A topic that is the whole Part needs no divider: the cover names it. The divider rule applies only to a Part with more than one topic.
- The topic keeps its rhythm (know, parts, example, watchout, try).
- `plan-list.md` today says that a topic with too many parts either merges the parts the learner uses together or splits into two topics. Reverse the preference: split first, merge only for the "cannot be left out" case.

### No slide-count limits, a coverage requirement instead

The three count limits (`TOPIC_MAX` 9, `OPENING_MAX` 3, `PART_MAX` 40 and `PART_NOTE_FROM` 35 in `budgets.ts`) are `problem` findings. An agent that meets a problem finding makes it go away by squeezing or skipping, which is the cause of problem 3. They go.

What stays:

- **The per-slide text limit** (160 Thai characters, 220 elsewhere). It pushes the other way: text that does not fit becomes another slide. It protects the learner's focus and costs no coverage.
- **The phase order** (know, parts, example, watchout, check) and the id order.

What is added:

- **Coverage.** `research.md` ends with a list of what the learner must understand to use this topic (the meaning, each part, each option the learner will meet, the usual mistakes). `plan.md` has a coverage table with one row per item and the slide that explains it. The user sees the table when they approve the plan. A plan with an item that has no slide is not complete.
- **No repeats.** The rule "no slide says what an earlier one said" stays. The line "fewer slides is better: five clear slides beat nine that repeat" is rewritten, because it asks for compression. The new line says: as many slides as the topic needs, none that repeat, none left out.
- **One soft signal, optional.** When a topic passes about 12 slides, the check page may print a `note` (never a `problem`): "does this topic hold two?". It does not fail anything. Drop it if the user prefers no number at all.

Template files change, so `record_template_versions.py` is run and the JSON is committed with the change. The test that compares `plan-list.md`'s budget line with `budgets.ts` is updated to the remaining numbers.

## Changes to `course-builder`

- **Outline:** one chapter is one thing the learner can do alone. A row that joins more than one piece carries the reason. When two pieces can each be used alone, the table gets a "used together" row after them.
- **Stages:** the 3–5 chapters per stage rule would force merging once chapters are small. Allow longer stages (suggest up to 8), and keep "never one stage that holds the whole course".

### One file per chapter

Today a chapter folder holds the small thing under test, the exercise file, often helpers, and a small script the run command calls. The learner follows code from one to the next.

- **Default: one file per chapter** that holds everything the learner reads: the header comment, the worked example (it runs), the given code, and the exercises with their `👉`.
- **Two or three files only when the subject has separate parts that run apart:** server and client, front end and back end, or a language that needs two files (HTML and its script). The outline row says how many files and why, in a new optional column `files` (default 1, so an existing `course.md` still parses).
- **The file explains itself.** A learner never has to open another file to understand it. A helper the file calls is named by what it does and is not part of what the learner must read; a check that needs a helper keeps it in the skeleton.
- **The check:** `check_playground.py` counts the learner-facing files in each chapter folder and reports a problem when there are more than the row's `files`. Helpers in the skeleton and scripts the run command calls do not count.
- The earlier idea of a line limit becomes guidance in `playground.md` (it fits on one screen), not a check.

Slides read their code from the playground, so one file also means one source per chapter for the slides to read.

### A pilot of three chapters

Today Step 4 builds chapter 1 and the user reviews it. Chapter 1 is an introduction, so what the user approves says little about a chapter with real content, and `pattern.md` is written from that one chapter.

- **The pilot is the first three chapters (01–03).** `course.md` gets an optional header line `Pilot: 01–03` (default: the first three rows, or all rows when there are fewer), so nothing changes for a `course.md` without it. Chapters outside it follow `pattern.md` in waves, as today.
- **"At least three":** at the outline's approval the skill says in one line what the pilot will *not* show (for example "no chapter with two files before 07"). The user may extend the pilot. It always extends from the start, because a chapter builds on the ones before it.
- **Built one at a time, each reviewed before the next starts.** Chapter 01 is built with its slides (Part 1) and the user reviews it, in the browser and in the playground. Only when they approve it does chapter 02 start, and then 03 in the same way. The chapters build on each other and the playground's git runs one chapter at a time, so the order costs nothing. When chapter 03 is approved, the skill goes on to the waves by itself, as it does today after the pilot.
- **Each review is of the new chapter and of what it changed.** The review shows a difficulty-ramp table with one row per pilot chapter built so far: new ideas it adds, exercises, learner-facing files and lines, slides, and anything it uses that no earlier chapter taught. The skill says where the new chapter jumps. The table is how the user judges "this got harder than I wanted" without opening every file.
- **A change that applies to the whole pattern is applied back.** When the review of chapter 02 changes a rule (say, how long an exercise file runs), the skill applies it to the earlier pilot chapters too, and says what it changed in them. Chapters are small, so this is cheap, and it keeps the pilot chapters consistent with the pattern they are the examples of.
- **`pattern.md`** is written after chapter 01's review and extended after each later review, so the next chapter is built from it. It ends with `Status: final` once chapter 03 (or the last pilot chapter) is approved. It gets one new section, how a chapter gets harder (what a later chapter may add and what it may not), which chapters 02 and 03 settle, and quotes each rule from the pilot chapter that shows it best.
- **Resume:** "the pilot is not finished" means `pattern.md` is missing or lacks `Status: final`, instead of "chapter 01 is not `done`". A pilot chapter carries the status `pilot` while it is being built and reviewed, then `done`; the skill continues with the first pilot chapter that is not `done`.
- **The user may end the pilot early.** "Chapter 01 and 02 are enough" is the user's choice: the skill writes `Status: final` and says which chapters the pattern was drawn from. The default is not to ask.
- **Waves:** the worker brief says the pilot chapters are the examples (follow the one closest in kind), and the pilot's approval stands in for the worker's plan approval, as chapter 01's does today.

The chapters are small under the split-first rule, so three chapters now cost about what one cost before.

## Decided with the user

- Many small Parts are accepted, including a higher build cost.
- Splitting beats merging whenever the pieces work alone.
- A merged Part is allowed only when one piece cannot be tried without the other.
- New courses only; an existing course is not rewritten unless a change applies to it as it is.
- One file per chapter by default, two or three only for server and client style subjects.
- No limit on how many slides a topic may have; the agent explains the topic as fully as it needs.
- The pilot is at least three chapters, built one at a time: chapter 01, then 02 after the user approves 01, then 03 after they approve 02, then the skill works on its own.

## Open, with a default

1. **The soft note at about 12 slides.** Default: include it as a `note` that fails nothing.
2. **Stage length.** Default: up to 8 chapters.
3. **When the first three chapters are all easy.** Default: the skill only tells the user and offers to extend the pilot; it does not extend it by itself.

## Risks

- A topic with no slide limit could grow with repeated slides. Mitigation: the coverage table (every slide has a reason to exist) and the no-repeat rule, checked by the pilot review.
- The learner loses their place among many Parts. Mitigation: a position marker ("part 3 of 8 in this stage"); check whether the template already shows one before building anything.
- "Used together" Parts that repeat the earlier ones. Mitigation: the plan row must name what is new when the pieces meet.
- One file per chapter can run long for a subject that needs a lot of given code. Mitigation: the chapter is probably two chapters (the same split rule).
- Three review rounds instead of one. Mitigation: each round is about one small chapter, and the ramp table keeps it short; the user may end the pilot early.
- A rule found in chapter 02 or 03 means a change in the earlier pilot chapters. Mitigation: they are small, and the skill applies the change itself.
- Cost. Small Parts suit the cheaper workers `foreman` already uses, so the cost per Part falls even though the Part count rises.

## Tests

Each change gets a test beside the existing ones: the budget check no longer reports a count problem and still reports a too-long slide; the `plan-list.md` budget line matches `budgets.ts`; the outline parser reads the optional `files` column and still reads a `course.md` without it; the playground check reports a chapter that has more learner-facing files than its row allows; `course_md.py` reads the optional `Pilot:` line, defaults to the first three rows without it, and rejects a pilot whose chapters build on a chapter outside it; the resume table in `SKILL.md` goes by `pattern.md` having `Status: final` and by the first pilot chapter that is not `done`. The template's own tests and build run, since `budgets.ts` is in the template.

## Revision after the trial courses

Two trials followed the first implementation: a beginner JavaScript course built with the vibe worker (3 pilot chapters) and a hand-written course of 50 small chapters with a server side and a client side, which the skill's first checks rejected on all 50 chapters. Only structure and numbers are recorded here, never course content.

| Evidence | Change |
|---|---|
| The hand-written course has 1 exercise in every chapter, 1 edited file in every chapter (`client` and `server` alternating), 4 files in the folder, 12–16 slides per Part with no cap | `files` counts the files the learner **edits** (those with a 👉 line); given files (the other side, a page, the checks) never count. A subject with two sides takes turns: one chapter edits the server and gives the client, the next the reverse. The default is **one exercise per chapter** ("one command, one exercise") |
| The first rule counted every file in the folder and advised "put it in one file" | `too-many-files` names the edited files and advises moving an exercise to another chapter; `README` must say how to tell which file to edit when chapters hold given files |
| The trial worker could not edit the skeleton but needed `loadError` and an awaiting `exercise` in every check | The skeleton's check helper includes both from the start; `apply_unit.py <course_dir> skeleton` changes shared files after the pilot and runs every built chapter |
| One-exercise chapters weakened "one wrong answer per exercise" to one | `wrong_answers.py` requires at least three wrong answers (and one per exercise), each of which must fail |
| Chapters of the first trial packed 4 signs, or `if` and `else`, into one chapter | The split test also asks whether each piece shows its own effect when run; two halves of one visible idea (an HTTP header with `JSON.stringify`) stay one chapter |
| Exercises that repeat the worked example with other values | `apply_unit.py` prints a note (never a failure) for an answer of three or more lines with the shape of the example's lines; the review decides |
| Small tool bugs found by workers | `scaffold.py` with `.` left the course slug empty; wrapped Thai titles collided at `line-height` 1.3; a chapter's own check in `checks/` was counted as outside the chapter; `course-notes.md` belongs to the foreman in a `course-builder` course |

New scripts: `wrong_answers.py` (tries each wrong answer, saves the runs), `pilot_ramp.py` (the difficulty table with ▲ at jumps and files edited and given).

Not tested yet: the waves (chapters after the pilot) with several workers at once.

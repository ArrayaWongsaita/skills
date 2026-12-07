# Pilot and pattern

Read this at Step 4, to build the pilot chapters one at a time and turn what the user settles into `pattern.md`.

The pilot is where systemic mistakes are cheap: a few chapters, built for real, each looked at by the user before the next one starts. The pilot is the chapters named by `Pilot:` in `course.md` (the first three unless the user chose more). Chapter 01 is usually an introduction, so what it settles says little about a chapter with real content: chapters 02 and 03 are there to settle how a chapter gets harder.

Where the pilot stands:

```bash
python3 <skill>/scripts/course_md.py <course_dir> --pilot
```

It prints the pilot's chapters, `next` (the first that is not `done`, or null) and `final` (whether `pattern.md` says `Status: final`). Build the `next` chapter as below, review it, and go on to the next one. When `next` is null and `final` is false, finish `pattern.md`.

## Build one pilot chapter, NN

A `concept` chapter skips steps 2 to 5 (it has no folder, no exercise, no wrong answers and no run): do step 1, then step 6, and its status goes to `done` without `review`.

1. `python3 <skill>/scripts/course_md.py <course_dir> --set NN pilot`
2. Write the chapter, as `playground.md` describes, into `<course_dir>/units/NN/main/` and `<course_dir>/units/NN/solutions/`, with paths from the playground's root (`units/NN/main/lessons/NN-first-render/…`). Start from the outline row: its `practises`, its `under test`, its `files`, what it `builds on`. Follow `pattern.md` once it exists (it does from chapter 02 on).
3. Check and apply it:

   ```bash
   python3 <skill>/scripts/apply_unit.py <course_dir> NN
   ```

   It copies each into a temporary worktree of its branch, checks the shape and runs the commands, and commits on both branches only when both pass. Fix and run it again until it prints `chapter NN: committed`.
4. Try to fool it, as the learner would. Write the chapter's wrong answers into `<course_dir>/units/NN/wrong/<name>/`: one folder per wrong answer, holding the exercise file (with its `ข้อ N`, `แนวทาง:` and `👉` lines kept) with one exercise answered the wrong way, with the path from the playground's root. Name it for the mistake (`let-instead-of-const`, `loose-equals`, `typed-true`). Write at least three (and at least one per exercise), **the classic mistakes of this subject** among them: the ones a teacher of it would name (`=` for `===`, `==` for `===`, a missing brace, the two branches swapped), a mistyped name, a value that is nearly right, and a syntax error. Then:

   ```bash
   python3 <skill>/scripts/wrong_answers.py <course_dir> NN
   ```

   It tries each wrong answer on the unit's `main`, and every one must make the run fail: a run that passes names the wrong answer the check lets through, so strengthen the check (`playground.md`, A check). It also needs one wrong answer per exercise. Then read `units/NN/wrong-runs/<name>.txt` as the learner would: each must say which exercise and what was wrong, in words this learner reads, and a message must be true (a `==` is a comparison, so it is not "typed true"). Fix the unit until they do, and show the user one such output at the review.
5. Save the real runs for the slides:

   ```bash
   python3 <skill>/scripts/check_playground.py <course_dir> --chapter NN --save-output <course_dir>/runs
   ```

6. Build the chapter's slides with `part-slides`, as Part N of the same course (`scaffold.py --part N`). It writes the brief from `course.md` instead of interviewing, and takes code from the playground with its `sync_listings.py` (its `references/slides.md`, Code). The slides explain what the exercises have the learner do, mostly with pictures; the code on a slide is the playground's code. Two rules every chapter's slides keep:
   - **No slide shows an exercise's answer**, not even a line of an Anatomy strip. A listing from `solutions` that is an exercise's test or code gives the exercise away; show the worked example of the header, or a separate example file in the chapter folder, instead.
   - **The Closing leads on and does not teach the playground**: the summary, the bridge to the next Part and the sources. It holds no steps, no command and no run on `main` or `solutions`; the README says how to work in the playground. At most one line of the summary names the chapter's folder.

## The story section, before a chapter's slides

Each chapter's slide plan starts with a story section (`part-slides`, `references/plan-list.md`): where the learner starts, where they get stuck, the order of the ideas, the example data, the words the chapter leans on and the route of each hard idea. In the pilot, show it to the user with the plan and let them correct it before the slides are written: the user knows where this learner gets stuck. A `concept` chapter is built the same way and has slides only (its unit is its Part).

## The user's review, after each pilot chapter

The pilot chapters are built one at a time: the next one starts only when the user has approved this one. Show the user the real thing: the exercise file on `main`, the solution on `solutions`, and the slides in the browser. Show the **difficulty ramp** with it:

```bash
python3 <skill>/scripts/pilot_ramp.py <course_dir>
```

It prints one row per pilot chapter built so far (ideas practised, exercises, learner files and lines, slides) and marks a ▲ where a column jumps. Under it write the two things only a person can say: what each chapter uses that **no earlier chapter taught** (it should be nothing), and whether the new chapter adds **one** new idea. A chapter that adds two ideas that can each be used alone is two chapters (`outline.md`, Split first): say so, and change `course.md` first. Say where the new chapter jumps, so the user can judge "this got harder than I wanted" without opening every file. Ask what to change in each. Apply the changes the same way (edit `units/NN/…`, run `apply_unit.py` again, rebuild the slides), until they are happy.

When a change is to a rule and not to this chapter alone (how long an exercise file runs, how a hint reads, what a picture shows), it is **applied back** to the earlier pilot chapters the same way, and you tell the user what you changed in them: the chapters are small, and the pilot chapters are the examples the pattern quotes, so they must follow it. Then `course_md.py <course_dir> --set NN done` and update `pattern.md`.

**Shared code moves to the skeleton once the pilot is done.** `pilot_ramp.py` names the pilot chapters whose check files hold 8 or more identical lines; the pilot is not final while it names any. When two pilot chapters' check files hold the same helper code (reading the learner's source, finding a keyword, a Thai message), move it into the skeleton before the waves: write it into `<course_dir>/units/skeleton/main/` and `units/skeleton/solutions/` and run `python3 <skill>/scripts/apply_unit.py <course_dir> skeleton`, which runs every built chapter and refuses a change that breaks one, then make the pilot chapters use it too. A wave's workers run at the same time and may not edit a shared file, so without this every worker copies the helper into its own check and a bug is fixed in as many places as there are chapters.

The user may end the pilot early ("01 and 02 are enough"). Then write `Status: final` and say in `pattern.md` which chapters the pattern was drawn from. Do not ask by default.

## `pattern.md`

Write it after chapter 01's review with `Status: draft` as its first line after the title, and extend it after every later review, so the next chapter is built from it. When the last pilot chapter is approved, change the line to `Status: final`: `--pilot` reports `final` only then, and the waves start only then.

Write what the reviews settled as short rules a worker can follow without seeing the conversation. Cover what the pilot decided, and only that:

- **The exercise file:** the kind of exercise (the learner writes the test, or the code), the header's parts and length, the hint style (one line, a direction not the answer), the number of exercises per chapter (one by default), how a pending test or check is written, and what a wrong answer prints (quote the output the user saw).
- **The thing under test and the files:** about how big, how it is named, what it may use, and that it lives in the one file the learner edits (the files given beside it, and which side each chapter edits when a subject has two).
- **Solutions:** the `solutions` branch only, or `.solutions/` copies on `main` too.
- **The slides of a chapter:** the topics a chapter usually has, which example each topic's code comes from (never an exercise's answer), what a picture shows, which output is shown, and the Closing (summary, bridge, sources). A drawing the rule tells later chapters to reuse must take what changes between chapters (a file name, the labels) as props: a worker may not edit Part 1's files, so a drawing with chapter 1's names written into it gets copied instead of reused.
- **How a chapter gets harder:** what a later chapter may add over the one before it (one new idea, a longer file, a second exercise kind, a new file) and what it may not (using something not yet taught, two ideas at once). Chapters 02 and 03 settle this; quote the ramp table the user approved.
- **Words:** the terms the course uses for its ideas, in the playground's language.

Quote the pilot chapters' files by path as the example of each rule, the one that shows it best; do not copy them in. When a later review changes a rule, change `pattern.md` and say from which wave it applies.

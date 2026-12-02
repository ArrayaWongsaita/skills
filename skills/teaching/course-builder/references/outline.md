# Outline

Read this at Step 2, and whenever you change `course.md`.

## The format of `course.md`

`course_md.py` reads exactly this; keep the headings, the `Key: value` lines and the column names.

```markdown
# Testing React components

Learner: เขียน React ได้ แต่ยังไม่เคยเขียนเทสต์
Goal: เขียนเทสต์ที่ render component กดเหมือนผู้ใช้ แล้วตรวจว่าอะไรเปลี่ยน
Stack: TypeScript, React, Vitest, Testing Library, pnpm, Node 20
Slides language: th
Pilot: 01–03

## Playground

Chapters folder: lessons
Install: pnpm install
Setup check: pnpm test setup-check
Run chapter: pnpm vitest run {folder}
Run all: pnpm vitest run

## Stages

- ช่วง 1 พื้นฐาน: 01–03
- ช่วง 2 การกระทำของผู้ใช้: 04–06

## Outline

| NN | slug | title | practises | builds on | under test | status |
|---|---|---|---|---|---|---|
| 01 | first-render | Render แล้วหาข้อความ | render, screen.getByText | – | Hello.tsx | outline |
| 02 | find-by-role | หาด้วยบทบาท | getByRole, name | 01 | Greeting.tsx | outline |
| 03 | find-by-label | หาด้วยป้ายชื่อ | getByLabelText | 01, 02 | Form.tsx | outline |
```

The table may have one more column, `files`, between `under test` and `status`: how many files the learner edits in the chapter. It is empty or `1` for almost every chapter, and files the learner does not edit (the other side of a pair, a page that shows the result, the checks) do not count. A chapter where one exercise truly changes two files at once says `2: <the reason>`: a number from 1 to 3 and, from 2 up, the reason after a colon. With the column the table reads:

```markdown
| NN | slug | title | practises | builds on | under test | files | status |
|---|---|---|---|---|---|---|---|
| 04 | live-chat | แชทสด | emit and listen in one handler | 03 | chat | 2: the event name must change on both sides at once | outline |
```

 `course_md.py` refuses a row with more than one file and no reason, and `check_playground.py` reports a chapter in which the learner edits more files (files with a `👉`) than its row allows.

A second optional column, `kind`, goes after `files` (or after `under test` when there is no `files` column) and before `status`: `practice` (the default) or `concept`. A `practice` chapter has an exercise: the learner does something a check can fail. A `concept` chapter teaches one idea that cannot be done with the hands, or asks the learner to produce something (a **capstone** where they explain the course's goal in their own words is such a chapter); it has slides only, no folder in the playground, no wrong answers and no check run, its `under test` is `–` and its `files` cell is empty (`course_md.py` refuses a `files` cell on it). Its status goes `outline`, `pilot` or `building`, then `done`, without `review`. Separate the ideas of `practises` with a comma or `·` (`pilot_ramp.py` counts them that way; a Thai `แล้ว` or `และ` inside a phrase does not split it). A `–` in the `files` cell means empty, as in the other cells. In a `concept` row `practises` says what the learner can explain afterwards, in the language of the course. A table with no `kind` column is all `practice`:

```markdown
| NN | slug | title | practises | builds on | under test | kind | status |
|---|---|---|---|---|---|---|---|
| 05 | why-numbers | ทำไมต้องเป็นตัวเลข | อธิบายได้ว่าทำไมต้องแปลงเป็นตัวเลข | 04 | – | concept | outline |
```

`Pilot:` (optional, in the head of the file) names the chapters built and reviewed one at a time before the rest, as `01–03` or `01, 02, 03`. Without it the pilot is the first three chapters. A pilot chapter may build only on chapters in the pilot, so a pilot always grows from the start.

- `Run all:` is optional: a whole check (`check_playground.py` with no `--chapter`) runs it on both branches too.
- `Run chapter:` may use `{folder}` (`lessons/01-first-render`), `{nn}` (`01`) and `{slug}`.
- The keys (`Learner:`, `Goal:`, …) and the column names stay as they are: the parser reads them. The values are in the slides' language (`Slides language:`), except `slug`, the commands, and names of the tool's API in `practises`, which stay as the tool writes them.
- `slug` is lowercase letters, digits and hyphens; the chapter's folder is `<Chapters folder>/NN-<slug>`.
- `builds on` names the chapters this one needs, separated by commas (`01, 02`), or `–`.
- `under test` is the small thing the chapter's exercises test or work on: a component, a function, a page, a table or a small data set.
- `status` starts at `outline` for every row. The scripts change it; to change it yourself, run `python3 <skill>/scripts/course_md.py <course_dir> --set NN STATUS`.

## Proposing the outline

1. Research the order in which this subject is learnt: the tool's own guide, two or three well-regarded courses or tutorials. Note what each step needs from the ones before it. Read the documentation of the version in `Stack:` (a docs site's default page is often a newer version, with features the course's version lacks). When the tool's own documentation is a reference manual with no learning order, take the order from the tutorials, and the details from the manual.
2. Order the chapters for this learner, not for the sources: each chapter practises one new thing, and uses only what earlier chapters taught. A chapter whose `builds on` names a later chapter is in the wrong place.
3. **Split first.** Two pieces that can each be used alone are never one chapter: each gets its own row, and a later row teaches them used together (`git add`, `git commit`, then add and commit together). The learner then learns each piece alone, and does not conclude that the two always come as a pair. Ask of every pair: *if the learner knew only one of them, could they do something meaningful with it, and see its effect when they run it?* A piece with no visible effect alone (an HTTP header that the client ignores, a type annotation the program never checks) belongs in the chapter of the piece that shows it: two halves of one visible idea are one chapter, and a chapter of several things that each show their own effect is several chapters.

   | Answer | Row |
   |---|---|
   | Yes, it works alone | its own chapter, then a "used together" chapter that names in `practises` what is new when they meet |
   | No, the other cannot be tried without it (a socket's server and client) | two chapters that take turns: one chapter edits the server and gives the client ready-made, the next edits the client and gives the server ready-made. Each chapter edits **one** file; a pair that truly changes both in one exercise says so in `files` with the reason |
   | It is an option or flag of the same command | a section of the chapter, not a row |

   Many small chapters are the goal, not a problem: a course of 40 chapters that each teach one thing beats one of 10 that each teach four. There is no limit on the number of chapters, and you never trim the table to fit a feeling about length. Only the user cuts. When the user cuts a row, name the chapters that build on it and change their `builds on` or their example before anything is built.
4. Group them in stages (ช่วง), each with a name a learner understands. Stage length is guidance, not a count: group by meaning (about 3 to 8 chapters is usual, a short course may have stages of 2), and never put the whole course in one stage.
5. Give each row a small `under test`: something a beginner reads in one screen. A chapter that needs a big example to be interesting is two chapters.
   Each chapter has **one file the learner edits**, with the given code, the worked example and its exercise (`playground.md`), and **one command, one exercise**: the exercise practises the chapter's one thing. A subject with two sides (server and client) takes turns, as the table above says. When the user asks for a file per exercise, say so when you show the table, and propose one file per chapter with each exercise a marked section, which the checks can still run one at a time.
6. **Read each row as the learner.** Go down the table once, row by row, and for each row list what its `under test` and its `practises` use, then find the earlier row that teaches each one. A chapter whose `under test` is a function, a loop or a type that a later row teaches is in the wrong place or has the wrong example: change the example (use a variable at the top level, not a function) or the order, before anything is built. No script can see this; it is the check that cost a pilot round when it was skipped. Then count: a row whose `practises` lists signs, keywords or calls that can each be used alone (`===`, `!==` and `<`, `>`) holds two ideas: split it. `pilot_ramp.py` counts the items of `practises` against the chapters before it and marks a jump.
7. Say which chapters are the pilot (the first three, unless the user says more) and in one line what the pilot will not show: for example "no chapter that gives the other side ready-made before 07". The user may extend the pilot; it always grows from the start.
8. **Choose each chapter's kind** with one question: can the learner do something here that a check can fail? Write the answer as the row's reason when you show the table. A chapter that only repeats other chapters is not a chapter (a capstone where the learner produces the course's goal is). When more than a third of the chapters are `concept`, tell the user so (a note, not a refusal): the course is mostly slides.
9. Show the user the table and the stages, with one line on why the order is what it is, and with each row's `builds on` read the other way (the chapters that build on it), so the user sees what a cut would touch. Let them edit it, as often as they like. Nothing is built until they approve it.

When the outline is approved, run `python3 <skill>/scripts/course_md.py <course_dir>` once: it prints the outline as JSON when the file parses, and names the row and the cell when it does not.

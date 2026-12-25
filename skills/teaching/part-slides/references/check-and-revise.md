# Building, checking and revising

Read this after the slides are written, and again each time the user asks for a change.

## Handing the build to a worker

Writing, building and checking a Part of about 45 slides took a worker on a cheaper model more than an hour, and a turn with a one-hour limit stopped in the middle of its fixes twice. When a worker does this step for you, give it one turn per stage, each ending at a file you can check yourself, and start the next turn only when the file is there:
1. The slides are written and build: `part-NN.tsx`, its data file and its drawings, and `pnpm run build` passes.
2. The check page has no `problem`, the commands have been typed in order (`walk_part.py`, for a Part with shell commands), and the screenshots are taken. An edit made after the check, in this stage or a later one, needs the build and the check page again: report no `problem` only for a check run after your last edit.
3. The pictures are read: `<work>/picture-read.md`, and the slides that failed are fixed.
4. The newcomer read is done: `<work>/newcomer-read.md`, and what it names is fixed.

A turn that runs out of time has done part of its stage: read its files, and send the rest of that stage in the next turn, not the whole step again.

## Build

```bash
python3 <skill>/scripts/sync_listings.py <course_dir> --part <N>     # only for a Part of a course with a playground: its code, from the playground
python3 <skill>/scripts/scaffold.py <course_dir> --sync-count <N>   # keep slideCount right; N is the Part number, the count is worked out from the slide ids
pnpm --dir <course_dir>/web run build                                # tsc and vite: fix every error
# in a course-builder wave, other workers build at the same time: build into your own folder instead (course-builder references/waves.md)
pnpm --dir <course_dir>/web run preview --strictPort --port <a free port>   # in the background: http://localhost:<port>/
```

Read the `warnings` of `scaffold.py`'s report each time it runs (an unreadable or overlapping stage line in `course.md`), and fix `course.md`.

Start the preview on a free port from the first (ask the system for one: `python3 -c "import socket; s = socket.socket(); s.bind(('', 0)); print(s.getsockname()[1])"`), and use that port wherever an address below says 4173. Never assume 4173 is yours: another course's server may hold it, and nothing you can list is a safe way to tell whose it is. Stop only the server you started.

A build error is yours to fix: read it, correct the file. For a Part with a playground, `python3 <skill>/scripts/sync_listings.py <course_dir> --part <N> --check` writes nothing and names each listing whose code no longer matches the playground: run it again without `--check`. A prop the layout does not know, or a required prop you left out, is a compile error here.

## The check page

Open `http://localhost:4173/#/check/part-NN` and wait until `window.__reactSlidesCheck.done` is true (with a browser tool, evaluate it; otherwise load the page in headless Chrome with `--headless=new --virtual-time-budget=20000 --dump-dom`: the page holds a `findings` table and a `slides` table (`table[data-slides]`: slide, section, phase, title, chars; the findings are `table[data-findings]`), and its `.rs-check` element has `data-done="true"` once the check has run, so a dump without that attribute is too early: raise the budget). First check that its `course` and `part` are this course's slug and this Part: if they are not, another server answered, so go back to Build. It lays every slide out twice (1280 × 720 and a 390 × 844 phone) and reports:

- `findings`: the problems and notes. Fix every `problem`. A `prose-overflow` means the text does not fit: split the slide, do not shrink it. A `clipped-drawing` means a drawing runs past the slide's edge, most often on the phone: draw it smaller or with fewer rows. A `split-piece` means an `Anatomy` piece wraps inside its own box, most often on the phone, cutting the code mid-way: shorten the piece or split it into two. A `budget` problem means a slide's text is too long (split it into two slides: the coverage stays whole), a topic of a Part with several topics does not start with its divider, or the phases are out of order. A `budget` note on a topic of more than 12 slides asks whether it holds two topics; it never means to squeeze slides together or to leave an explanation out. A `clipped-code` problem means rows of a code or output box are cut off at the bottom (it says how many, and names a highlighted line that is hidden): show fewer lines with `lines`, shorten the output or drop the body. A `wide-line` problem means a line of code is wider than the box at 1280 × 720 (a run wraps instead) (it gives the line number, its length and what the box fits): excerpt it, or break it over several lines in the program and run it again. A `scrolling-block` note means a line scrolls sideways on the phone only, which a long line often does; check that the part that matters is in view. A `text-overlap` problem means two labels of one drawing sit on top of each other: move them apart. A `hidden-output` note means an `Example` shows its output under an excerpt that leaves out every line that prints it: add those lines to `lines`. A `small-label` note means a drawing's labels are drawn under 12 px, most often on the phone, where a drawing shrinks with its column (it names the smallest): look at it on the phone screenshot, and give the drawing larger text, a narrower viewBox or fewer labels. A `clipped-text` problem means text runs out of a Compare panel or the takeaway and is cut off (a long inline code, a run line): shorten it, show an excerpt of the output with `outputLines`, or break the line. A `slide-id` problem means a slide's text names a slide by its id, which the learner never sees: say what the thing is, or show it again. An `id-order` problem means a slide's id is not `<part>-<nnn>` or is not greater than the id before it: renumber the slides so the ids run in file order. A `struck-label` problem means a line of a drawing runs through a label's letters: an arrow under a label, or the border of a box narrower than its text. Move the label beside the arrow, or widen the box. A `broken-ref` problem means something the slide names is not there: an output or a listing with another name, `lines` past the end of the listing, a divider that is not in the Part's topic list, a `revisit` that goes back to the question or to no slide, or an answer that calls a choice by number (choices are lettered a, b, c). An `unknown-hash` problem means a drawing shows a commit hash that no code or output of the Part shows, most often from a run you have since repeated: take the hash from the output. `fallback` and `out-of-canvas` come from a picture.
- `slides`: every slide, with its section, phase, divider flag, title and text length: the real slide list.

The page does not see everything. A number badge on top of another, a label next to the wrong thing, text that runs over a drawing: only a screenshot shows these.

## Type the Part's commands

For a Part whose slides show shell commands, check that a learner who types them in order gets what the slides show:

```bash
python3 <skill>/scripts/walk_part.py --url http://localhost:4173 --part <N> [--setup <file>] [--skip <slide id> ...]
```

`walk_part.py` reads the check page, runs every shell box in slide order in one shell with a new, empty home folder and a terminal, and prints a line per slide: `ok`, or `differs` with the lines that differ (hashes, dates and times are not compared, and an excerpt passes). A `differs` most often means a step no slide shows: a `cd`, a file edit, the `git add` before a commit. Add the step to a slide, not to the setup. `--setup` is a bash file for what the learner already has when the Part starts (what earlier Parts made, the practice repo). `--skip` leaves out a slide that shows again a command an earlier slide ran. `not run` is code in another language, which you run yourself.

The commands really run, as you. Read them first, and do not use it on a Part whose commands install software, use an account, or name a path outside the home folder. Two Parts of a course must not create the same practice folder, which this cannot see: compare the folder names with `course-notes.md`.

## Look at the slides

Save every screenshot in `<work>/screenshots/`, named `<slide id>-desktop.png` or `<slide id>-phone.png`, and nowhere else. Take them with the app's own script, which needs Chrome or Chromium on the machine (or `CHROME=<path>`) and no browser tool:

```bash
node <course_dir>/web/scripts/screenshots.mjs --url http://localhost:4173 --part N --out <work>/screenshots [--frame phone|desktop] [slide id ...]
```

It takes each slide on a phone (390 × 844) and a desktop (1280 × 720) after the fonts have loaded and with the entry animations off, every slide of the Part when you name none. Do not use headless Chrome's `--screenshot` for the phone: it lays a page out at least 500 px wide, so `--window-size=390,844` gives a cropped, wrong picture. Look closely at:
- every slide the check page flagged,
- every distinct drawing,
- the divider, one `parts` slide, the example, and one slide per other layout the Part uses.

Look for: labels that collide or run off the picture, a highlight on the wrong thing or on most of the code, a drawing whose meaning you cannot read without the text, text over a picture, a divider with more than a name. Fix, rebuild, look again. Allow yourself two rounds per slide, then tell the user what is still wrong.

### Read the pictures in order

The check page and a look at each drawing alone miss what a learner sees: one picture after another. For each topic, put its picture slides side by side in the order they run (a contact sheet of the desktop screenshots: 2 across, 720 px wide each, at most 8 slides a sheet; it shows what changes from slide to slide, and a label too small to read on it is read on the full-size screenshot), read each slide's title and text, and ask of every picture:
1. **Does it show what the text says?** Every claim the text makes about the picture is visible in it: "above the line is +, below is −" needs a gap of each kind, labelled; "the 8 sizes" needs those 8 values marked, not the axis numbers next to them. When the thing is too small to see at its true scale, draw a magnified inset of it.
2. **Is it different from the slide before?** When it looks the same, the slide adds nothing the learner can see: draw the step the plan row names (the arrow, the new element, the highlight), or tell the user why the row was dropped.
3. **Is the highlight on the thing the slide names,** and on nothing else?
4. **Is every number in it this slide's number?** A label drawn for an earlier state (an earlier line's slope, a guessed value) is wrong on a later one: compute each label from the values the drawing is given.
5. **Does a picture of a failure show the failure?** On a slide about what goes wrong, the failing thing is drawn, in the danger colour, where the learner can see it. The topic's picture drawn the right way, with the failure only in the text, does not count.

Write the answers down, so a "looks fine" cannot pass for a look: `<work>/picture-read.md`, one row per picture slide, `| slide | new on this slide, in a few words | 1–5 |`. A row whose "new" cell is empty, "same", or names only a change the eye cannot see at the slide's size (a line a pixel thicker, a legend entry in bold) fails question 2. The divider and the first `know` slide count as two slides: the `know` slide must add the trace the plan names.

Fix each slide that fails, rebuild, and read the topic again.

## Read it as a newcomer

After the check page is clean, a reader that has not seen the subject, the research or the plan reads the Part's slides in order, assuming only what `brief.md` says the learner knows, and writes five lists in `<work>/newcomer-read.md`: (a) a word used before it is explained, (b) a jump, a step the previous slide did not prepare, (c) a slide after which the reader cannot say what it learned, (d) a stuck point of the plan's story that no slide answers, (e) a line that a later slide contradicts, or that is false for what the learner has seen for themselves; and under (a) also a name in a code excerpt that no slide so far has declared, and under (e) also an analogy or nickname used in place of the real name. Fix what the lists name and run the check page again. Do it every time, even if the check page is clean.

The reader is a subagent, on a model other than yours when you can choose a model (a subagent on the same model still reads with fresh eyes); give it only what the learner sees, the slide text and the code and output each slide shows (no plan, no research, none of a listing's hidden lines), and, for (d), the plan's list of where the learner gets stuck written as the questions a newcomer asks (not the slides that answer them): it says which of those questions the slides leave open. With no subagent, read the slides once more yourself with only what the learner sees open and write the same five lists.

## Give the user the link

Say, in the user's language: the address, the number of slides per topic, anything you could not verify (code you did not run, facts marked `unverified`), the pictures you are least sure of, and what you changed from the approved plan and why.

## Revise

The user reads the real slides and names what is hard ("slide 12 is confusing", "this example is too long", "I want a different picture here"):
1. Ask only what you need: what in the slide is the problem, if it is not clear. A reaction such as "I don't get it" is enough to try.
2. Change that slide, or split, merge, move or remove slides. Keep the ids in order; renumber when you insert (ids are `<part>-<nnn>` in order).
3. Run `scaffold.py --sync-count`, build, check, take a screenshot of the changed slides and show it.
4. When the structure changed, update `<work>/plan.md` (it is the approved proposal, not the truth, but keep it from lying). Ask for approval only when a change drops something the user asked for or an item of the coverage table.

## Course notes

In a course built by `course-builder` a chapter worker may not write outside its Part, so `course-notes.md` is the foreman's: it writes it after each chapter's review from the worker's reply. Otherwise, at the end of each Part write or update `<course_dir>/course-notes.md`, so the next Part does not re-explain and the pictures stay consistent:

```
# Course notes
Learner: … (from the briefs)
Language: th
## Taught
- Part 1 <title>: <the terms and ideas it explained, one line each>
## Words taught
- <term or command>: <its one line>
## Example data
- <the situation and values the code uses>
## Pictures
- <concept>: <role colour> · <the drawing component that shows it>
```

Read it before the next Part's interview, and do not ask what it already answers.

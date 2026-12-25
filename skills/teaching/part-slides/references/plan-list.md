# The plan list

Read this before you present the plan, and again when the user edits it.

The plan list is the one thing the user approves. It shows each slide in words, so the user can see the whole Part before any slide is built. It is the skeleton of the slides, not a document: after the build the slides are the truth and the check page lists them.

## What a Part looks like

The Part is a technical explanation of the real thing: its real names, its real code, what happens when it runs.

- **Opening:** a cover that says in one line each what the tool is and what this Part's subject is; then the words. **Words first.** One or two slides that give every term and command the Part leans on but does not teach (with `state`, `node`, `edge`, the calls that build and run them), each with one line of meaning and the line of code where it appears. A term an earlier Part taught is listed again in one line, because the learner reads this Part alone. No other glossary, and no setup list unless the Part needs real setup. A small Part (below) puts these on as few slides as hold them.
- **Each topic, a segment that always runs the same way.** It has as many slides as the topic needs to be explained in full, and no slide repeats another (the coverage table, below, is what keeps a topic complete):
  1. a **divider** (`Topic`): the topic's name, an optional tagline and **the topic's picture**. Nothing else. A Part of one topic has no divider.
  2. **know** (รู้จัก): what it is, in one plain sentence, on the topic's picture; then **Real code early.** Show the way to do this without it (the code the learner already writes) and the same thing with it, both as code, so the difference is visible line against line. When there is no "without it", show the smallest program that uses it, with its real output. Then trace the real values through the picture (`0`, then `1`, then `11`), the numbers the program really prints.
  3. **parts** (ส่วนประกอบ): one slide per argument, option, field or step: what it is, what you write, what happens when it runs, and **what happens when it is left out or given something else** (the value that is overwritten, the branch that ends, the real error message). For a subject with code, what happens is shown, not told: beside the picture slides, the topic's parts have `Example` slides, each the smallest program of one case with what it printed, and every sentence about a left-out or wrong case is on such a slide or the one right before it. Say the case you ran and no wider one: calling it with no argument shows nothing about what a value of the wrong type does. A part is never squeezed into another to save a slide.
  4. **example** (ตัวอย่าง): one working program, ending with **the whole program**: the file the learner could copy, run and get the shown output from, so it holds every function it calls, and every input it reads (the lines of a data file) is shown as its own listing before it. A helper shown on an earlier slide is written out again here: "the function from before" is not something the learner can copy. When the helpers make it too long for one slide, the whole program runs over the slides that follow each other, helpers first. Its real output is on the same `Example` slide when both fit. A program too long for one slide is first walked from top to bottom in pieces that follow each other; a program of up to about 9 lines is shown once, whole, with its output on one `Example` slide, never first in pieces and never cut into (1/2) and (2/2). A second, different example when the first shows only one path. For a subject with no code, one worked case with its real values.
  5. **check** (ทบทวน): off unless the user asks for it, except in a `concept` chapter of a course (no exercise): there, each hard idea ends with a `Question` that asks the learner to predict what happens, then its `Answer`, since nothing else makes them use the idea. Prediction before the answer is what makes the idea stick.

     **One prediction in any chapter.** A topic whose hardest idea the learner can guess at may have one `Question` right before the slide that would tell the answer, then its `Answer`, in any kind of Part and without the user asking. Both take the `phase` of the slides around them (`know` or `parts`), not `check`. The `Question` shows the topic's picture with the answer covered (`slides.md`, Pictures). Plan it only where a wrong guess teaches something; a topic with no such idea has none.
- **Closing:** a `Compare` or table of the choices the learner now has (this way against the way they knew), what the learner can now do, the bridge to the next Part, and one sources slide (the only place source names and URLs appear; it has a plain title such as "Sources" in the Part's language, and a note that a source was not opened goes in `research.md` and in your reply, never on the slide; each source must be about the idea this Part teaches). It leads on to the next Part and does not teach the playground: no steps, no command and no real run on the practice repo's branches belong here, since the repo's README says how to work in it. A Part that goes with a practice repo (`course-builder`) may end its summary with one line that names the chapter's folder.

**No warnings section.** There is no "common mistakes" phase and no "next:" slide that announces one. What a beginner would get wrong is a fact about how the thing behaves, so it is explained on the `parts` slide of the argument or step it belongs to, as "when you write X, Y happens". Show it as you show the rest: the code that does it and what it printed (`Example`), not the `Error` layout, whose symptom, cause and fix labels turn the slide back into a warnings page.

A topic that carries two ideas that each need their own picture (such as what a cache is, and when to clear it) is two topics: the know rhythm has room for one picture. A phase with nothing to say is left out, but an explanation the learner needs is never left out to make a topic shorter.

## A small Part

The smallest Part is the default: **one topic, one command or one idea**. It has one slide for the Opening (the cover, with "after this you can do X"), the topic's slides with no divider (the cover names the topic), and a short Closing: the summary (what you can do now and the bridge to the next Part) and the sources, one slide each; a Summary whose list needs a second slide gets one. A Part of several topics is for a subject whose topics cannot be told apart, and the plan row says why.

## Split first

Two pieces of content that can each be used alone are never taught in the same Part: split them, so that each gets its own Part, and a later Part teaches them used together (`git add`, then `git commit`, then "add and commit together"). The learner then learns each piece alone, and the last Part also shows that the pieces do not always come as a pair.

Ask of every pair: *if the learner knew only one of them, could they do something meaningful with it?*

| Answer | Decision |
|---|---|
| Yes, it works alone | Separate Parts, then a "used together" Part that names what is new when the pieces meet |
| No, the other cannot be tried without it (a socket's server and client) | One Part, taught one step at a time: the server alone, then the client, then both. The plan row says why |
| It is an option or flag of the same command | A slide inside the Part |

## Coverage

`research.md` ends with a **Must understand** list: what the learner needs to understand to use this topic (what it is, each part, each option the learner will meet, what happens when one is left out or wrong). `plan.md` has a `## Coverage` table with one row per item and the slide id that explains it. A plan with an item that has no slide is not complete, and an item is never dropped to make the Part shorter: say so to the user and add the slide. A slide that explains no listed item is either added to the list (it matters) or removed (it repeats).

## The budgets

The check page reports a `budget` finding for these. There is no limit on how many slides a topic, the Opening or a Part has.

<!-- budgets: topic note 12 · prose th 320 · prose other 440 -->

- A topic of more than 12 slides gets a note, not a problem: does it hold two topics? If it does, make it two Parts; if the topic really is that large, leave it.
- A slide's text is at most 320 characters in Thai and 440 in other languages. The room is for explaining in full sentences, not for a second idea: more than that is two slides. The text is the title and everything written beside the picture: the body, the items, a notice, a `Compare`'s left, right and takeaway, an `Error`'s symptom, cause and fix, a `Question`'s question and an `Answer`'s answer and why. It is not a code block, its output, an `Anatomy` strip, the links of a `Sources` slide (name each source in full: its page and its site), or the labels the template prints (such as "symptom"). Inline code in a sentence (`<C>`) counts: it is read with the sentence.
- Phases run in order: know, parts, example, check. A one-topic concept Part (no exercise) puts its predict-then-see `Question`/`Answer` pairs after the example, at the end of the topic. In a Part of more than one topic, each topic starts with its divider.
- Slide ids ascend in the order the slides run (an `id-order` finding when they do not).

## Rules for the content

- **Real names.** Call every thing what the code calls it (`Command`, `goto`, `super-step`) and say once, in plain words, what that name means. Use no analogy, story or nickname from daily life in place of the thing: the learner would have to translate it back, and it stops being true where they need it most.
- **Real situations.** A code example uses data from a real situation the learner knows (a shopping cart, an order), never `foo` and `bar`. The situation gives the values their meaning; the explanation is still about the code.
- **Nothing from nowhere.** Every name in a piece of code (a variable, a field, a function, a state declaration) and every input it reads (what is in the file it opens, the value it is given) is shown on that slide or on an earlier one. An excerpt that hides the declaration of something it uses is wrong: keep the lines, or show them on the slide before. Every word of the explanation that is a term is in the words-first slides or explained where it first appears.
- **Run every claim.** A sentence about how the code behaves ("the value is overwritten", "this order is kept", "it throws") is checked by running a program that would show it false, and the program and what it printed go in `research.md`. A slide that quotes an error message or a printed result shows the lines that produced it, on that slide or the one before. A claim you did not run is marked `unverified` there and in your reply, or left out. No path of your machine goes on a slide (a traceback names the folder you ran in, with your user name): catch the error and print it, or show only its last line.
- In a course with a playground, the chapter's `wrong_answers.py` list (`units/NN/wrong/`) names behaviours the `parts` slides must explain.
- **For the reader, not the author.** A slide never names another slide by its number or id (the learner cannot find it: say what the thing is, or show it again), and never talks about itself or how it was made ("this slide shows…", "output trimmed here").
- **Picture first.** A slide that explains how something works (`know`, `parts`, and a comparison in the Closing) is a picture slide unless you tried and nothing can be drawn. Before you write such a row, ask: what would I sketch on a whiteboard for someone who cannot picture this? Take a figure of `slides.md` when its shape fits, else plan your own drawing of the course's own example. Use plain text only for what has no shape (a rule, a condition, a definition), and say why in the picture column: `none: a rule, not a shape`. A code slide beside it does not replace the picture: show what the code does to the values and where the run goes. A learner who has to imagine it from text often cannot.
- **One picture per topic, and it grows.** The picture that first explains a topic is the one on its divider, and the same drawing comes back in the `parts` slides with the part under discussion highlighted, wherever the idea fits it. Draw it as one component with a prop for its state (`step`, `highlight`, `mode`), so it carries most of the topic: each slide adds one thing to it or lights one part of it (the nodes, then the edges, then the value in each as it runs), and the learner watches one picture change instead of meeting a new one on every slide. What goes wrong is the same picture with the failing thing in the danger colour. A comparison that needs the topic's picture is a `Compare` with that picture as its `visual`. Plan a new drawing only for an idea of a different shape. Name the picture on the divider row, and in each later row name it with its state (`Graph step=2, highlight=goto`), so the plan shows how it grows.
- **Slowly, one piece at a time.** Each part of a thing gets its own slide: the two fields of a form are two slides after the slide that shows the whole form, a value and what it is for are not crammed into one. A learner reading alone cannot ask you to slow down; the slide count can.
- **Code slides stay code slides.** They show the program and its real output, with a body that says in sentences what those lines do, and need no picture of their own: `Code`, `Example` and `Output` take no `visual`, so their `picture` cell says `the code` or `the output`.
- A term of this Part's own subject is explained on the first slide that needs it; the terms it leans on are on the words-first slides.
- One new idea per slide. The same picture is reused for the same idea, with the part under discussion highlighted.
- No source voice on slides ("X states that…"). Sources go on the last slide.
- Every claim, number and name is in `research.md`.

## The file

`<work>/plan.md`:

```
# Plan: Part <N> <title>
Status: draft
Learner: … · Goal: … · Language: th · Code: none
Assumed: …    Unverified: …

## Story
Start: what the learner already knows, and what they have never heard of.
Where they get stuck: a list, each with the reason (the question a newcomer asks first, a word they do not know, a step that looks like a jump).
Order: which idea needs which; a word is never used before the slide that explains it.
The example data: the one situation and its values that the code uses, reused through the course (`course-notes.md`).
Words first: the terms and commands the Part leans on, each with the slide that gives it.
The route of each hard idea: the picture of the real parts, then the code, then the real values traced through it, then what happens when it is left out or wrong.

## Opening
| # | phase | layout | title | what the text says | picture | notice |
|---|---|---|---|---|---|---|
| 1-001 | — | Cover | … | … | none | |

## <topic name>
| # | phase | layout | title | what the text says | picture | notice |
| 1-004 | — | Topic | … | tagline | … | |
| 1-005 | know | Explain | … | … | Flow: a, b, c | |
| 1-006 | parts | Explain | … | … | same picture, "b" highlighted | |
| 1-007 | example | Code | … | what these lines do | the code | |

## Closing
…

## Coverage
| must understand | slide |
|---|---|
| what a cache is | 1-003 |
| what happens when the key is missing | 1-006 |

| stuck point | slide that answers it |
|---|---|
| "why keep a copy at all?" | 1-002 |
```

`#` is the slide's id (`<part>-<nnn>`). Number the rows in the order the slides run, phase order inside each topic, with no gaps. When an edit adds, removes or moves a row, renumber the rows after it; once slides exist, renumber them the same way and update every `revisit` that names a renumbered id. `layout` is a component of `slides.md`. `notice` is the caveat the slide shows in its notice box, in the words the learner will read ("your version may print another number"), and is empty on most rows; never add a caveat to "what the text says". `picture` says in words what the picture is, so the user can see it: a figure and its labels, "a drawing of …", "the code line, cut in 3 pieces", "the code and its output", or `none: <why>` (a divider, the Opening and the Sources need no reason).

Choosing a layout:
- `Explain` is the default: a title, a short paragraph and a picture beside it, and the layout of a topic's first `know` slide. `Focus` is for a single point or a hook. `Steps` is for 2 to 6 numbered items; a how-to too long for one slide is split into slides whose titles end `(1/2)`, `(2/2)`; the second passes `start` (the number of its first step), so the numbers go on and it does not look like a leftover.
- `Anatomy` for one line of code or one formula cut into pieces. `Example` for code with its output (never a topic's first slide). `Code` or `Output` when only one of them is wanted.
- `Compare` for two things side by side, `Error` only in a Part whose subject is finding and fixing errors (give it a `visual`).
- `Topic` for a divider, `Summary`, `Sources`, `Cover`, `Objectives` for the Opening and Closing.

## Presenting it

0. Run `python3 <skill>/scripts/plan_check.py <work>/plan.md` before you show anything, and fix each `problem` it prints (a stuck point or a coverage row with no slide, a repeated or missing slide number, a phase before an earlier one in a topic, a topic with code whose `parts` rows show none, a `watchout` row in a draft). A `note` names a row whose title and text are already over a slide's budget: split it into two rows unless the slide will say less than the row. Run it again after every edit.
1. Tell the user, in their language, the story in a few sentences, then show each topic's table (id, phase, title, what it says, picture), the coverage table, and the counts: slides per topic and in total.
2. Name each phase once in plain words, so the user can read the tables.
3. Ask what to change. Accept any edit: add, remove, merge, split, move, reword, a different picture, a different example. Apply each edit to `plan.md`, show only the rows that changed, and keep the coverage table true (an edit that drops an item from the plan is said out loud, and the user decides).
4. When the user approves, change the line to `Status: approved` and go on to build. Do not build before that.

The one exception: a worker that was handed the build and has no user to ask. Whoever handed it over approves in the user's place, and the file says who:
- **A chapter in `course-builder`'s waves:** the course's `pattern.md` and its approved pilot Part stand in for the approval. The worker checks the plan against them, writes `Status: approved (pattern.md)` and goes on, and reports any departure from `pattern.md` to the foreman.
- **Any other delegated build:** the worker writes `plan.md`, runs `plan_check.py`, and ends its turn with the plan as its answer. The coordinator (the foreman, or the agent that started the worker) reads the plan, corrects it, and sends the approval; the worker then writes `Status: approved (<coordinator>)`. A message that says in advance that the plan needs no review is an approval too, once `plan_check.py` prints no `problem`. A worker never approves its own plan on its own word.

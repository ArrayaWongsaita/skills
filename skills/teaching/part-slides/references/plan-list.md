# The plan list

Read this before you present the plan, and again when the user edits it.

The plan list is the one thing the user approves. It shows each slide in words, so the user can see the whole Part before any slide is built. It is the skeleton of the slides, not a document: after the build the slides are the truth and the check page lists them.

## What a Part looks like

- **Opening:** a cover; what the learner will be able to do at the end, in their words; optionally one concrete situation. No glossary slide. No setup list unless the Part needs real setup. A small Part (below) has just the cover. **Then a bridge from what they know**, whenever they know something this Part builds on: one `Explain` slide that draws the known thing (the picture the previous Part ended on, or the way they do this today without the new tool) before anything new is named. The topic's picture then grows out of that drawing, so the first new idea is a change to a picture the learner already has.
- **Each topic, a segment that always runs the same way.** It has as many slides as the topic needs to be explained in full, and no slide repeats another (the coverage table, below, is what keeps a topic complete):
  1. a **divider** (`Topic`): the topic's name, an optional tagline and **the topic's picture**: the same drawing its `know` slide draws in full, shown here so the learner sees what the topic is about before it starts. Nothing else. A Part of one topic has no divider.
  2. **know** (รู้จัก), 1 or 2 slides, **the picture comes first**: the first slide draws the idea with the course's own example (what goes in, what comes out, what changes) and gives it its name, with no code on it. When the topic has code, a second `know` slide then shows the smallest program that does the same thing, with its real output. The picture explains; the code proves it. A code slide is never the learner's first meeting with an idea. The divider already shows this picture, so the `know` slide must add to it: trace one thing through it (one item highlighted on its way, and what happens to it), not the same picture again.
  3. **parts** (ส่วนประกอบ): one slide per part, each with its own picture or its own line of code (an `Example` slide, a function with its real output, is a `parts` slide too). An `Anatomy` slide cuts a call or a formula into numbered pieces. A part is never squeezed into another to save a slide; when a topic has so many parts that it is two topics, split it (next section).
  4. **example** (ตัวอย่าง): one working example. For code, the code and its real output on one slide.
  5. **watchout** (ระวัง): only for a mistake a beginner really makes at that point, and never about something not yet taught. Draw the mistake: the topic's picture with the wrong thing highlighted, or the wrong way next to the right way. The code and its output may come on the same slide.
  6. **check** (ทบทวน): off unless the user asks for it, except in a `concept` chapter of a course (no exercise): there, each hard idea ends with a `Question` that asks the learner to predict what happens, then its `Answer`, since nothing else makes them use the idea. Prediction before the answer is what makes the idea stick.
- **Closing:** what the learner can now do, the bridge to the next Part, and one sources slide (the only place source names and URLs appear; it has a plain title such as "Sources" in the Part's language, and a note that a source was not opened goes in `research.md` and in your reply, never on the slide; each source must be about the idea this Part teaches). It leads on to the next Part and does not teach the playground: no steps, no command and no real run on the practice repo's branches belong here, since the repo's README says how to work in it. A Part that goes with a practice repo (`course-builder`) may end its summary with one line that names the chapter's folder.

**Tell the learner what comes next.** A learner reading alone cannot see that one kind of slide has ended and another begun: after the explanations, a run of mistakes reads like more explanation, and a walk through a file reads like a new topic. So a phase that runs to more than one slide, and the Part's first `watchout` phase even when it has one slide, opens with one **intro slide** (a later one-slide `watchout` needs none: the learner has met the kind, and an intro before every single slide is noise): an `Explain` with the phase of the section it opens, a title that starts with the language's word for "next" (`ต่อไป:` in Thai), one line of text that says what the coming slides do and how many there are, and a picture of their map:
- before `parts`: the topic's picture with the parts numbered in the order the slides take them, or a `Flow` of their names;
- before an `example` of several slides: a `Flow` of what it walks through, or a map of the file;
- before `watchout`: how a watchout slide reads, a `Flow` of symptom → cause → fix in the Part's language (`อาการ → สาเหตุ → วิธีแก้`), the same words the `Error` layout prints.

An intro slide explains nothing new. It is a plan row like any other, and the coverage table does not need it.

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

`research.md` ends with a **Must understand** list: what the learner needs to understand to use this topic (what it is, each part, each option the learner will meet, the usual mistakes). `plan.md` has a `## Coverage` table with one row per item and the slide id that explains it. A plan with an item that has no slide is not complete, and an item is never dropped to make the Part shorter: say so to the user and add the slide. A slide that explains no listed item is either added to the list (it matters) or removed (it repeats).

## The budgets

The check page reports a `budget` finding for these. There is no limit on how many slides a topic, the Opening or a Part has.

<!-- budgets: topic note 12 · prose th 160 · prose other 220 -->

- A topic of more than 12 slides gets a note, not a problem: does it hold two topics? If it does, make it two Parts; if the topic really is that large, leave it.
- A slide's text is at most 160 characters in Thai and 220 in other languages. More than that is two slides, which is more coverage, not less. The text is the title and everything written beside the picture: the body, the items, a notice, a `Compare`'s left, right and takeaway, an `Error`'s symptom, cause and fix, a `Question`'s question and an `Answer`'s answer and why. It is not a code block, its output, an `Anatomy` strip, the links of a `Sources` slide (name each source in full: its page and its site), or the labels the template prints (such as "symptom"). Inline code in a sentence (`<C>`) counts: it is read with the sentence.
- Phases run in order: know, parts, example, watchout, check. A one-topic concept Part (no exercise) puts its predict-then-see `Question`/`Answer` pairs after the watchout, at the end of the topic. In a Part of more than one topic, each topic starts with its divider.
- Slide ids ascend in the order the slides run (an `id-order` finding when they do not).

## Rules for the content

- Concrete before abstract: show a thing, then name it.
- **Real situations.** A code example uses a real situation the learner knows (a shopping cart, an order), never `foo` and `bar`. The first `know` slide draws the comparison from the learner's world; the next traces one thing through it.
- **A `watchout` is a misunderstanding.** In a course with a playground, take the learner's classic mistakes from the chapter's `wrong_answers.py` list (`units/NN/wrong/`); otherwise from the story's "where they get stuck" list. A slip of typing is not a `watchout` for a chapter that teaches an idea.
- **Picture first.** A slide that explains or tells a story (`know`, `parts`, `watchout`, and a bridge in the Closing) is a picture slide unless you tried and nothing can be drawn. Before you write such a row, ask: what would I sketch on a whiteboard for someone who cannot picture this? Take a figure of `slides.md` when its shape fits, else plan your own drawing of the course's own example. Use plain text only for what has no shape (a rule, a condition, a definition), and say why in the picture column: `none: a rule, not a shape`. "The code shows it" is not a reason: the code is shown on its own slide, and the cause of a mistake can almost always be drawn. A learner who has to imagine it from text often cannot.
- **One picture per topic, and it grows.** The picture that first explains a topic is the one on its divider, and the same drawing comes back in the `parts` and `watchout` slides with the part under discussion highlighted, wherever the idea fits it. Draw it as one component with a prop for its state (`step`, `highlight`, `mode`), so it carries most of the topic: each slide adds one thing to it or lights one part of it (the points, then a line through them, then the distance from each point to the line), and the learner watches one picture change instead of meeting a new one on every slide. A mistake is the same picture with the wrong thing in the danger colour. A comparison that needs the topic's picture is a `Compare` with that picture as its `visual`. Plan a new drawing only for an idea of a different shape. Name the picture on the divider row, and in each later row name it with its state (`Houses step=line, highlight=70 m²`), so the plan shows how it grows.
- **Slowly, one piece at a time.** Each part of a thing gets its own slide: the two fields of a form are two slides after the slide that shows the whole form, a value and what it is for are not crammed into one. A learner reading alone cannot ask you to slow down; the slide count can.
- **Code slides stay code slides.** They show the program and its real output, after the picture that explains it, and need no picture of their own.
- A term is explained on the first slide that needs it, in the learner's words. No up-front glossary.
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
The running comparison: one example or comparison from the learner's world (the interview asks for it), reused through the course (`course-notes.md`), and where it stops fitting (that is a `watchout` slide).
The route of each hard idea: a picture of the comparison, then one thing traced through it, then the code or the real run if there is one, then where the comparison stops fitting.

## Opening
| # | phase | layout | title | what the text says | picture |
|---|---|---|---|---|---|
| 1-001 | — | Cover | … | … | none |

## <topic name>
| # | phase | layout | title | what the text says | picture |
| 1-004 | — | Topic | … | tagline | … |
| 1-005 | know | Explain | … | … | Flow: a, b, c |
| 1-006 | parts | Explain | … | … | same picture, "b" highlighted |

## Closing
…

## Coverage
| must understand | slide |
|---|---|
| what a cache is | 1-003 |
| the running comparison (the learner's world, and where it stops fitting) | 1-004, 1-009 |

| stuck point | slide that answers it |
|---|---|
| "why keep a copy at all?" | 1-002 |
```

`#` is the slide's id (`<part>-<nnn>`). Number the rows in the order the slides run, phase order inside each topic, with no gaps. When an edit adds, removes or moves a row, renumber the rows after it; once slides exist, renumber them the same way and update every `revisit` that names a renumbered id. `layout` is a component of `slides.md`. `picture` says in words what the picture is, so the user can see it: a figure and its labels, "a drawing of …", "the code line, cut in 3 pieces", "the code and its output", or `none: <why>` (a divider, the Opening and the Sources need no reason).

Choosing a layout:
- `Explain` is the default: a title, a short paragraph and a picture beside it, and the layout of a topic's first `know` slide. `Focus` is for a single point or a hook. `Steps` is for 2 to 6 numbered items; a how-to too long for one slide is split into slides whose titles end `(1/2)`, `(2/2)`; the second passes `start` (the number of its first step), so the numbers go on and it does not look like a leftover.
- `Anatomy` for one line of code or one formula cut into pieces. `Example` for code with its output (never a topic's first slide). `Code` or `Output` when only one of them is wanted.
- `Compare` for two things side by side, `Error` for a mistake with its cause and fix (give it a `visual`: the mistake drawn).
- `Topic` for a divider, `Summary`, `Sources`, `Cover`, `Objectives` for the Opening and Closing.

## Presenting it

0. Run `python3 <skill>/scripts/plan_check.py <work>/plan.md` before you show anything, and fix each `problem` it prints (a stuck point or a coverage row with no slide, a running comparison no row names, a repeated or missing slide number, a phase before an earlier one in a topic). A `note` names a row whose title and text are already over a slide's budget: split it into two rows unless the slide will say less than the row. Run it again after every edit.
1. Tell the user, in their language, the story in a few sentences, then show each topic's table (id, phase, title, what it says, picture), the coverage table, and the counts: slides per topic and in total.
2. Name each phase once in plain words, so the user can read the tables.
3. Ask what to change. Accept any edit: add, remove, merge, split, move, reword, a different picture, a different example. Apply each edit to `plan.md`, show only the rows that changed, and keep the coverage table true (an edit that drops an item from the plan is said out loud, and the user decides).
4. When the user approves, change the line to `Status: approved` and go on to build. Do not build before that.

The one exception: a worker building one chapter of a course for `course-builder`'s waves has no user to ask. The course's `pattern.md` and its approved pilot Part stand in for the approval: the worker checks the plan against them, writes `Status: approved (pattern.md)` and goes on, and reports any departure from `pattern.md` to the foreman.

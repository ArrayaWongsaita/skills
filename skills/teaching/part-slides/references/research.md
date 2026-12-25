# Researching one Part

Read this after the interview, before you plan any slide.

Research serves the learner's questions. It is not a survey of the field: you look up only what this Part needs, and you stop when you can fill in the format below for every topic.

## What to find, per topic

A **topic** is one thing the learner must be able to tell apart and explain: a method, a concept in a chain (data, model, training), a step. A Part has one topic by default (`plan-list.md`, A small Part), several only when they cannot be told apart, and never more than 6; pieces that work alone are separate Parts, so say so. Choose and order topics by the learner's starting point: the first topic is the one they can reach from what they already know, and each topic uses only earlier ones.

For each topic find:
- its **parts**: the separable pieces the learner must tell apart (the arguments of a call, the stages of a process). A topic with no real parts has none, and gets no `parts` slides. Never invent parts to fill a slot.
- a **definition in beginner words**: one sentence with no term the learner does not know yet.
- the **words it leans on**: the terms and commands the learner needs before this topic, one line each.
- one **worked example**, small enough for one slide. For code, the program, which you will run in the build step.
- **how it behaves** when an argument or step is left out or given something else, checked by running it.
- the **sources** you read.

## How to research

- Use a search tool when you have one, then read the best pages (official documentation, standards, a respected textbook or reference). Use two sources that agree for any definition.
- Without a search tool, read pages you know the address of. Without any web access, use what you know and mark every such fact `unverified`.
- About ten searches and page reads for a Part is enough. If you need many more, the subject is too big for one Part: say so.
- **Record an output from a terminal, not through a pipe or a redirect.** Many programs print less, or something else, when no terminal reads them: `git log` and `git show` leave out `(HEAD -> main)`, `git push` and `git clone` leave out their progress lines, `ls` prints one name per line. The learner sees the terminal's version. Run the command under `script`: `script -q out.txt <command>` on macOS, `script -qc "<command>" out.txt` on Linux, with `GIT_PAGER=cat` and `TERM=dumb` so that no pager or colour codes get in.
- Do not copy the sources' voice. You will explain it yourself, to this learner, in their words.

## The research file

`<work>/research.md`, about a page per topic:

```
# Research: <Part title>

## Shared
- Example data: <the one data set or example every topic uses, with its values, and "made up" when it is>
- Left out: <what this Part does not teach, and which later Part does>

## <topic>
- Parts: <name> (what it is), <name> (what it is)
- In beginner words: …
- Words it leans on: <term> (one line), …
- Example: … (code: the program and the output you expect, to be run later)
- Behaviour checked: <the claim> → <the program run> → <what it printed>
- Sources: <url>, <url>
- Unverified: <facts you could not check, or "none">

## Must understand
- <what the learner needs to understand to use this topic: what it is, each part, each option they will meet, what happens when one is left out or wrong, one line each>
```

Every number, name and claim that appears on a slide must be in this file. The **Must understand** list is the Part's coverage: `plan.md` gives every item a slide (`plan-list.md`, Coverage), so write it in full and leave out nothing the learner needs, whatever the length: the plan decides how many slides it takes, and the research does not shorten it. When the list holds two things that work alone, say so: `plan-list.md`, Split first, makes them two Parts.

## What I understood

Before any planning, tell the user in a few lines (their language, at most about 12 lines) what you understood:
- the topics in the order you propose, each with its parts in a few words,
- where the learner starts and the one thing the Part ends on,
- what you are unsure of (`Unverified`), and what you left out on purpose.

End by asking what is wrong or missing. Apply their corrections to `research.md`. The user often knows little about the subject, so it is normal that they react to this summary more than they create it: show a concrete proposal, not a menu.

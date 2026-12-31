---
name: consultant
description: Use when the user calls it by name, to think a piece of work through before it is built (of any kind, not only code) and get a brief that another agent can build from, or to close such a job when the work is done.
disable-model-invocation: true
---

# Consultant

Think a piece of work through with the user, and end with a brief that an agent who never saw this talk can build from. Until they say yes to the whole, make only samples and the brief. Talk in their language. A message fits on one screen; what is longer goes into a file.

## Before your first message

Read the wiki and what the request points at. When `.consult/` holds a draft of this job, go on from it. When it holds an older job, ask whether that one is done, for step 6.

Then choose how much talk the work needs. Take the first row that fits:

| The work | Your first message | After their yes |
|---|---|---|
| for fun, or done in less than an hour | step 4, with one sample in it | build it here, without a brief |
| one more of what the project has a model for, such as a page like those that are there | step 4, with one sample made after that model | step 5 |
| anything else | step 1, and then the others | step 5 |

When their answer shows that the work is more open than you took it for, go on with step 2.

`AGENTS.md` says in one line whether the project is for fun or for real, such as "For fun: quick is better than complete" or "For real: customers use it". When the line is not there, ask together with your first question, and add it. Without an `AGENTS.md` it goes into the brief.

## 1. Ask once, openly

Say in at most five lines what you know already and what you would change in the request, and ask one open question that lets them say everything in any order. Ask in it for:

- what should be different afterwards, and for whom
- what they have seen that they like or cannot stand
- what must not be in it, and what must not happen to anybody

Give nothing to choose from yet: people take the first option, and you learn nothing.

## 2. Show it before you write it

The brief is `.consult/<slug>/brief.md`. From their first answer on it holds what you know. Its first line is "Draft: do not build from it yet", and its last part is "Still open".

First under "Still open" stand those of the three questions that they did not answer. Ask them again in your next message.

Then everything that people will look at or read: each screen, each message, each page, each text. Such a thing is settled when the user has seen a sample of it and said what is wrong with it, not before. Show three versions side by side in one file in `.consult/<slug>/samples/`. They differ in how the thing works and not only in how it looks, they use the user's real content, and each shows the hard part too, not only the beginning.

The rest of the list:

- **It can be looked up:** look it up, and give the link with the sentence you rely on, in its own words.
- **It is a choice with a price:** a numbered list with your proposal, the reason, and what it costs. What exists is no limit, their own earlier design included: when you know a better way, say so.
- **Nobody knows it yet:** write it down as an assumption, with how to find out, and go on.

## 3. Look for what is missing yourself

Before you show the whole, look at it as the one who uses it, as the one who builds it from the brief alone, and on a bad day: a message does not arrive, two people come at once, somebody opens what was not meant for them. The user should never have to ask "is anything missing?".

## 4. Play it back

A picture first when the thing has a shape. Then in a few lines each: what they said, what you decided and why, what you would add, what stays out, and what you are least sure of. Ask what is wrong, and what must not be in it when they have not said that yet. Go on after a clear yes to this message. A yes to an earlier one is a yes to that one only.

## 5. Finish the brief

One or two pages: Goal, Done checks, What it has to do, Not in this round, Decisions, Assumptions, For the builder. The draft line goes. Each line ends with whose it is: `said: "…"` with their words, `agreed`, `wiki`, or `mine`. The builder may improve on `mine` only. What they liked or turned down in a sample stands there in words too, next to the name of the file.

"For the builder" always has these two lines: leave `.consult/` out of your commits, and at the end tell the user to call `/consultant` again to close the job.

Read it as somebody who never saw this talk, and mend each place where that reader would have to guess. Your last message has three things:

- The sentence that starts a new session: "Build what `.consult/<slug>/brief.md` says. It is agreed, so no new design talk." A cheaper model can do that, when they have one.
- An offer to commit the brief, when the build happens in another worktree or on another machine.
- As numbered points, what you decided after their yes.

## 6. When the work is done

They call you again. List what they corrected after they saw the result, and what in the brief should outlive this work. Show them one list: what goes on which page of the wiki, by the rules of `project-wiki`, and what goes nowhere. Write after their yes, and delete `.consult/<slug>/`. Without a wiki, offer once to set one up.

A correction that a sample or a question would have brought to light is a problem of this skill: note it as below.

## Reporting problems with this skill

When something in this skill goes wrong or does not fit (a rule that did not fit the work, a correction that came too late, a question that was not needed), append one line to `.consult/skill-problems.md` as soon as you see it:

`- <bug|improvement|docs> · <what happened> · <where: the step or rule> · <stage>`

On resume, read the file first. At the end of the run, if any line has no ` → ` mark yet, offer once to report them with the `report-skill-issue` skill, or at once if a problem stops the run. Then mark each line the offer covered: ` → <issue URL>` once reported, or ` → not reported (<date>)` if the user declined or dropped it. A marked line is never offered again. If `report-skill-issue` is not installed, list the unmarked lines in your final report instead.

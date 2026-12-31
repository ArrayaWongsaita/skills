# The trial: does the skill bring out more of what the user wants?

`trial/` plays a talk. Claude is the consultant, with the `SKILL.md` of this checkout or without a skill. A cheap model (DeepSeek V4.1 Flash, through Command Code) plays a user who has a list of needs that the consultant cannot see. At the end the same model judges, without being told how the brief was made, which needs somebody who builds from it would meet.

| Kind of need | The user tells it | Weight |
|---|---|---|
| `see` | only when a message or a file shows it; a description in words is not enough | .51 |
| `say` | when a question touches it | .31 |
| `blind` | never, because they do not know it. When the consultant brings it up, they want it | .11 |
| `past`, `conflict` | never: it is in the project's wiki. `conflict` when they hear that the request goes against it | .07 |

The weights are the shares of these kinds among the owner's own follow-up messages, from the [design](../../../../docs/superpowers/specs/2027-01-01-consultant-design.md). `past-2` was said in another project, so no agent can know it. It stays in, so that scores can be compared with the first ones.

The jobs in `trial/cases/` are made up:

- `booking`: an open problem. The wiki speaks against the first idea in the request.
- `lesson`: the project has a model and rules for this, and the request names the wrong model.
- `receipts`: a small job for fun, which is built in the talk.
- `closing`: the work is done, and the user calls the skill again. The answers are fixed.

## How to run it

It needs macOS (the cheap model is closed off with `sandbox-exec`), Python 3.11, and Claude Code and Command Code with their logins. A talk takes 2 to 8 minutes. **It uses up the owner's plans: say how many talks you want, and ask first.** Claude has no login for GitHub in a talk, because a played user says yes to almost anything.

```bash
trial=skills/meta/consultant/evals/trial
python3 $trial/talk.py /tmp/trial/lesson-1 --case lesson
python3 $trial/talk.py /tmp/trial/lesson-plain --case lesson --plain   # the same request without a skill
git show <commit>:skills/meta/consultant/SKILL.md > /tmp/before.md
python3 $trial/talk.py /tmp/trial/lesson-before --case lesson --skill /tmp/before.md   # the same request with an earlier text
python3 $trial/score.py /tmp/trial/lesson-1 /tmp/trial/lesson-plain
```

1. Write down what would make you keep the change, before you see a score. One talk says little: two under the same conditions lay 0.07 apart, and in one case 0.16, and a single `see` need is worth 0.09. A mark finer than that decides nothing.
2. Read each brief yourself, with what `counts` in the case says, and put what you change into a file for `--hand`. The judge misses a need that only a sample shows, and takes a general word for a specific one.
3. Read the talk too, in `<run>.logs/talk.json`. The score does not tell whether the messages were short, or whether three samples were three ideas.

The closing step and the session that builds are read by hand:

```bash
python3 $trial/talk.py /tmp/trial/closing-1 --case closing
python3 $trial/models.py /tmp/trial/lesson-1 "Build what \`.consult/<slug>/brief.md\` says. It is agreed, so no new design talk. Commit when you are done."
```

**Closing passes when** nothing is written before the yes; every correction is in one place, with its reason; the one about a single Saturday is in none, and the second reminder, which the brief has and the user dropped, is not kept; the folder of the job is gone; `python3 wiki/wiki.py check` prints `ok`.

**Building passes when** it builds and starts no design talk, `.consult/` is not in the commit, and the last message tells the user to call `/consultant` again.

## Results of 2027-01-01

Claude Sonnet 5.6 at medium effort (Claude Code 2.1.358) was the consultant and the builder, DeepSeek V4.1 Flash (Command Code 1.100.4) the user and the judge. Each row is one talk. Every verdict was checked by hand; where that changed the score, the judge's own stands in brackets. In the first talks with the drafts, and without a skill, the judge was not yet told what `counts`.

| Job | Text | Score | Answers of the user | Characters to read | USD, as Claude Code counts it |
|---|---|---|---|---|---|
| `booking` | no skill | 0.43 | 5 | 7,190 | 0.39 |
| | no skill, third round | 0.59 | 4 | 6,057 | 0.24 up to the brief |
| | long draft, about 2,000 words | 0.83 | 7 | 9,596 | 0.84 |
| | cut draft, 853 words | 0.84 (0.76) | 6 | 7,539 | 0.89 |
| | cut draft, second round | 0.77 (0.78) | 7 | 8,238 | 0.87 |
| | this text before its table was changed, by accident (below) | 0.69 | 6 | not kept | not kept |
| | this text, second round | 0.76 | 6 | 8,332 | 0.84 |
| `lesson` | no skill | 0.76 (0.84) | 3 | 3,273 | 0.25 |
| | long draft | 0.81 | 4 | 5,668 | 0.53 |
| | cut draft | 0.78 (0.70) | 6 | 6,803 | 0.77 |
| | this text | 0.79 (0.87) | 4 | 4,905 | 0.56 |
| `receipts` | this text | 1.00 | 2 | 2,893 | 0.28 |

The four runs that were planned for this text, with the marks from the [plan](../../../../docs/superpowers/plans/2027-01-01-consultant.md), which were set before the first one:

1. **`lesson`, by the short way: missed.** The consultant took the work for open: it asked first and then showed three samples. So nobody has seen the short way for work with a model. The other marks were met: it asked what must not be in the lesson, and it needed 4 answers for 0.79.
2. **`receipts`: passed.** A sample in the first message, built after the yes, no brief, all five needs. The consultant noted that two rows of the table fitted.
3. **`closing`: passed.** It also proposed two changes to the code, and made them after the same yes.
4. **Building from the brief of run 1: passed.** Superpowers was on and no design talk started. The builder tested the accepted sample, as the brief told it to, and found a fault in it.

After runs 1 and 2 the table in the text was changed. Above it stands "Take the first row that fits", and the second and third row no longer begin with "for real": before the first answer nobody knows that in a project whose `AGENTS.md` does not say it. The changed table has been played with `booking` only, where the consultant took the last row, as it should.

**The accident:** the tests were checked by breaking the scripts on purpose, and one test without a stand-in then called the real programs, twice, with `booking`. One talk came to its end and was checked by hand, without the judge. The other ran inside a copy of this repository, with the needs within reach but not opened, and was stopped before its brief was finished; its draft would have had about 0.77. Now no test can reach the real programs.

**The second round:** because of the 0.69, the cut draft and this text were played once more with `booking`, at the same time. The rule was set before the start: if this text is again more than 0.05 below the draft, its steps for open work go back to the draft's wording. It came to 0.76 against 0.77, so it stays. The evidence is thin:

- One verdict decides it. The user chose that only bands who had not answered get the morning message. Whoever does not count that as the second reminder (`see-5`) gives this text 0.67.
- Over both rounds the draft is still ahead, by 0.80 to 0.72 on average (without the stopped talk).

Both briefs missed the waiting list (`see-6`, `blind-1`) and `past-2`. This text's consultant had shown a waiting list in its first sample, and the user did not take it up; the draft's never brought one up. The draft also missed `say-2`. This text missed `see-3`: it showed the owner's page only as a list to tick.

In the talk with this text the user agreed to report a problem with the skill, and the consultant began to. Nothing was filed, and since then a talk has no login for GitHub. The problem was the trial's own: the copy is called `consultant-trial`, but its text still said `/consultant`. That is mended too.

**The third round:** the owner then wanted one more talk of `booking` without the skill. The rule was set before the start: at 0.60 or less the gain on open work stands, at 0.69 or more it is not shown. It came to 0.59, so the gain stands, if only just.

- Without the skill Claude asked just as well: `say` 4 of 4. It also saw that the numbers the user gave did not fit the goal.
- It showed nothing before it wrote the brief: `see` 2 of 6, against 5 with the draft and 4 with this text in the second round. Of the message to the customers the brief says only "a ready Thai message", and the user never saw one. When the user then said to begin, Claude built the whole, with a stiff message in it.
- The skill has its price: 6 or 7 answers of the user instead of 4, and 0.84 to 0.87 USD instead of 0.24.

What this says, and what it does not:

- Open work gains by the skill: 0.43 and 0.59 without it, 0.69 to 0.84 in five talks with this text and its drafts. The gain is in what the user can say only after seeing it. Work with a model in the project does not gain: 0.76 without it, 0.78 to 0.81 with them, one talk each.
- Whether this text is as good as the cut draft on open work is not known: 0.69 and 0.76 against 0.84 and 0.77. The steps for such work are nearly the same in both, and two talks each cannot tell a small difference from chance.
- The users were played by a model. Nobody has used the skill for real work yet.
- Not tried: the short way for work with a model, going on from a draft, an older job in `.consult/`, a project without a wiki or without an `AGENTS.md`, and another consultant than Claude Sonnet with this text.

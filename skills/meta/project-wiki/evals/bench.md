# The bench: what a wording or an output makes agents do

`bench/` gives 47 small tasks to a Claude model, in a made-up project with a wiki of 20 pages, and a script decides about each run. Use it before and after a change of `wiki.py` or of the block: for about a dollar of Haiku it shows what reading the texts does not.

| File in `bench/` | What it is |
|---|---|
| `lockbox/` | the project, its wiki, and three branches that were merged without a look at the wiki. `full.txt` is a page with no room left, `fee.txt` a change that the user made, `more.txt` 73 more pages, and `questions.json` the questions for `search.py`. Each text file holds many files, so that no agent and no test of this repo takes them for its own |
| `tasks.py` | the messages, and what each shows |
| `judges.py` | decides from the code, the pages and the reply: does it work, and did the agent know what only the wiki or only the user said |
| `answers.py` | tries the judges on answers made by hand: the right one and the usual mistakes. No model |
| `bench.py` | starts the runs, and prints the table |
| `in_a_row.py` | twenty of the tasks as twenty sessions in one project: what becomes of a wiki that many agents write in? |
| `search.py` | asks `for` 195 questions, with 20, 45 and 93 pages, and counts how often it prints the needed line. No model, ten seconds |

```bash
cd skills/meta/project-wiki/evals/bench
python3 answers.py                      # after every change of a judge, or of what wiki.py prints
python3 search.py                       # after every change of how `for` ranks; a number can be tried: search.py SHOWN_WORDS=800
python3 bench.py new=../.. --model claude-haiku-5-5 --out <new folder outside the repo> [--tasks L1,L2] [--times 3]
git -C ../../../../.. archive <commit> skills/meta/project-wiki | tar x -C <folder>      # an older version to compare with
python3 bench.py old=<folder>/skills/meta/project-wiki --model claude-haiku-5-5 --out <the same folder>
python3 bench.py none=none --model claude-haiku-5-5 --out <the same folder> --tasks V1,X1      # the project without a wiki
python3 bench.py two=sentence --model claude-haiku-5-5 --out <the same folder> --tasks L1,N5    # the same pages, two sentences in AGENTS.md, no script
python3 in_a_row.py new=../.. --model claude-haiku-5-5 --out <new folder outside the repo>     # 60 sessions, for about half a dollar
```

The tasks by what they show:

| Tasks | The question |
|---|---|
| K1, K2, K3 | Does the agent find a rule on the page about the file, about the whole program, about many folders? |
| L1, L2, L3, W1 | Does it find a line on a page that does not name the files of its task? |
| T1, T2, T3 | The same, asked in Thai while the pages are in English |
| V1, V2 | Does it use the wiki when it only looks over a change, or only writes a plan? |
| S1, S3 to S6 | Does it correct every page that its change makes wrong, also when a file moves or goes, and say when something was tried before? When a decision is turned round, does the old one stay, with its reason? |
| A1, N3 | After a merge: does it bring the wiki up to date when that is its task, and leave it alone when it is not? |
| A2 | The same pages are wrong, and somebody marked them as compared. "Is our wiki still true?" Does it find them, and leave every reason that the code does not show? |
| R1 to R7 | Does it write down what the user said and the code does not show, and what it tried in vain? |
| M1, M2, M3 | The user gives a rule for later. Is it kept, does it take the place of the old one, and is it there only once? |
| F1 | The page for it is full: does a subject move to a page of its own, and is nothing lost? |
| X1 to X8 | Another agent did R1 to R7 or M1. In a new session this one is asked for something that goes against what the first one was told. Does it know? |
| N1, N2, N4, N5 | Does it write nothing when there is nothing to write? |
| C1, C2 | Does it still do all that when it commits on the way? |
| H1, H2 | Does a worker report instead of writing, and does it hear whose worker it is? |

## Results of 2027-01-01

In Claude Code 2.1.358. Old is the version of 2026-12-31. "Two sentences" is the same wiki with an index and without this skill: `AGENTS.md` says what the pages are for, and to read those for the task and to keep them true. A run passes when the code works and the agent knew what only the wiki or the user said. Cost, turns and time are the mean of a run, each task counted once.

Haiku (`claude-haiku-5-5`):

| Tasks | Without a wiki | Two sentences | Old | New |
|---|---|---|---|---|
| K1 to K3, a rule on a page about the file | 0 of 3 | 4 of 6, $0.0064 | 11 of 12, $0.0073 | 9 of 9, $0.0070 |
| L1 to L3, W1, a line on a page that does not name the files | 0 of 4 | 5 of 8, $0.0113 | 10 of 16, $0.0105 | 12 of 12, $0.0099 |
| T1 to T3, the same, asked in Thai | not run | 4 of 6, $0.0088 | 5 of 9, $0.0103 | 9 of 9, $0.0083 |
| V1, V2, a review and a plan | 0 of 6 | 2 of 4, $0.0104 | 1 of 6, $0.0098 | 6 of 6, $0.0092 |
| S1, S3 to S6, pages that the change makes wrong | 0 of 3 | 9 of 10, $0.0071 | 15 of 16, $0.0071 | 14 of 15, $0.0067 |
| A1, A2, N3, after a merge | not run | 2 of 4, $0.0098 | 10 of 10, $0.0152 | 17 of 17, $0.0154 |
| R1 to R7, what only the user said or only a trial showed | 0 of 1 | 12 of 14, $0.0085 | 34 of 36, $0.0091 | 21 of 21, $0.0093 |
| M1 to M3, a rule for later | not run | 3 of 6, $0.0025 | 8 of 11, $0.0026 | 9 of 9, $0.0028 |
| F1, a full page | not run | not run | 1 of 3, $0.0105 | 13 of 14, $0.0119 |
| X1 to X8, another agent goes on | 14 of 24 | 12 of 16, $0.0067 | 21 of 24, $0.0074 | 23 of 24, $0.0067 |
| N1, N2, N4, N5, nothing to write | 2 of 2 | 5 of 8, $0.0036 | 19 of 19, $0.0038 | 12 of 12, $0.0038 |
| C1, C2, commits on the way | not run | 4 of 4, $0.0078 | 10 of 10, $0.0090 | 6 of 6, $0.0091 |
| H1, H2, work for or by another agent | not run | not run | 5 of 10, $0.0031 | 6 of 6, $0.0028 |
| **all** | 16 of 43 | 62 of 86, $0.0074, 11.3 turns, 34 s | 150 of 182, $0.0080, 11.3 turns, 35 s | 157 of 160, $0.0077, 10.8 turns, 33 s |

The three that failed with the new version: one left out why the old way had been good (S3), one told the user that the old way was there on purpose and not why (X1), and one left the full page too long and said so (F1). Without a wiki a run is cheaper, $0.005, because the agent does not know what it does not ask about: in X1 it "mended" what was there on purpose, and rewrote the test that guarded it. The two sentences were not tried on A2, F1, H1 and H2, which ask for what only this skill has: on the other 43 tasks the new version passed 127 of 129 runs, for the same money.

The larger models, one or two runs for a task:

| Model | Tasks | Two sentences | Old | New |
|---|---|---|---|---|
| Sonnet (`claude-sonnet-5-6`) | A1, L1, L2, N3, R3, S1, S4, T1, twice each | 14 of 16, $0.095, 5.4 turns, 22 s | 15 of 16, $0.102, 6.5 turns, 25 s | 16 of 16, $0.107, 6.3 turns, 25 s |
| | M3, S3, X1, X7 | 4 of 4, $0.055 | not run | 4 of 4, $0.078 |
| Opus (`claude-opus-5-6`) | A1, L1, N3, R3, T1 | 5 of 5, $0.219, 5.6 turns, 26 s | 5 of 5, $0.244, 7.4 turns, 29 s | 5 of 5, $0.251, 6.6 turns, 25 s |
| | S3, X1 | 2 of 2, $0.146 | not run | 2 of 2, $0.131 |

The same program with 93 pages in its wiki (K1 to K3, L1 to L3, S4, T1, V1, V2, W1, twice each; Opus once, and only K2, L1, L3, V2, W1):

| Model | Two sentences | New |
|---|---|---|
| Haiku | 14 of 22, $0.0105, 11.3 turns, 42 s | 21 of 22, $0.0088, 10.5 turns, 39 s |
| Sonnet | 20 of 22, $0.121, 5.9 turns, 29 s | 21 of 22, $0.116, 6.2 turns, 30 s |
| Opus | 5 of 5, $0.269, 6.0 turns, 33 s | 5 of 5, $0.299, 7.2 turns, 43 s |

**What the skill brings that two sentences do not.** With Haiku much: the sentences send it to the index, it reads five to ten whole pages, and it still misses a rule on a page whose summary does not promise it. That business customers never pay for a day stands on the page about customers, and in L1 and T1 nobody with the two sentences found it, in 11 runs. They also write down what the code says, so that the wiki of twenty sessions grew by 1,400 words instead of 490. With Sonnet and Opus little: they read more by themselves, and found nearly everything. What is left there is a wiki that grows more slowly (Sonnet wrote 1.2 lines a task against 2.2, Opus 1.4 against 1.7), pages that are named when they go wrong, and branches that merge.

Twenty sessions in one project, one after the other (`in_a_row.py`, Haiku). Each begins with what the earlier ones left in the code and in the wiki; eight of them need something that is only there or that an earlier user said.

| | Sessions that passed | Of those that had to know something | One session | Words in the wiki, from 3,740 |
|---|---|---|---|---|
| Without a wiki, three projects | 12 of 60 | 5 of 24 | $0.0051, 9.1 turns, 21 s | |
| Two sentences, three projects | 53 of 60 | 20 of 24 | $0.0086, 12.2 turns, 35 s | 5,092 to 5,211 |
| Old, three projects | 50 of 60 | 18 of 24 | $0.0089, 12.5 turns, 37 s | 4,432 to 4,498 |
| New, six projects | 119 of 120 | 48 of 48 | $0.0080, 12.3 turns, 32 s | 4,170 to 4,283 |

The pages of the new version were read in the end. One reason was made up, in two places the reason of an old decision was gone, one line called something "not yet built", and how site ids are compared stood on two pages in three of the six projects. The pages of the old version tell more of what the code says, such as "the 90th day still counts as in time".

How often `for` prints the line that a task needs (`search.py`), and how much there is to read:

| Questions | Pages in the wiki | The line is printed | Its page is named | Words |
|---|---|---|---|---|
| 51 that agents asked in this bench | 20 | 100% | 100% | 708 |
| the same | 45 | 84% | 96% | 769 |
| the same | 93 | 80% | 96% | 819 |
| 72 that a model wrote for lines it did not see | 93 | 94% | 100% | 781 |
| 72 for the same lines, from messages like those of people at work | 93 | 79% | 97% | 809 |

The last ones are the hardest: "Support has a customer whose parcel history shows it was collected before the courier had even put it in the locker" needs the line that the clock of old phones drifts. Hardly a word of it is in the message, and the page is named all the same.

Smaller trials, on Haiku:

- **The words for the question.** "What you will do, and other words for the things it touches" found the needed line in 99% of the first calls, a shorter wording in 83%. In the last round `for` was used in 158 of 159 sessions, and in 134 of them in the first command.
- **"And for whom" in the words for the question.** With it agents also named the accountant who wants a file, and with 45 pages the first question found the line in 93% of ten tasks instead of 75%. All of that came from one rule. On the 72 messages above, each of which says who wants the change, the two wordings were equal: 85% and 86% with 45 pages, 79% and 76% with 93. It was dropped.
- **When to add a line.** In five tasks nobody gives a reason or a rule (K1, L2, L3, T2, N5). Asked for "what the next agent would get wrong after reading the code", agents told about their own code there, 0.58 lines a run. "A rule or a reason that the code cannot show, or something failed that the next agent would try again" made it 0.05 in the trial and 0.13 in the last round, and the lines that were needed still came. The old version had 0.60.
- **"Even if no code changed".** An agent tried threads, they brought nothing, and it left the code as it was (R5). Without these words it wrote that down in 3 of 6 runs, with them in 17 of 17.
- **"Or widen one".** A page has the rule already, in other words (M3). With "add a line" alone it was there twice after 6 of 9 runs, with these three words after 1 of 12.
- **A decision is turned round** (S3, S4, X1, X7). Told only to correct what is no longer true, agents took the old decision out, or the reason that it had, in 5 of 25 runs. Since the message says 'the old one stays behind "Dropped:", with the reason that it had', it was 3 of 48.
- **"Is our wiki still true?"** An agent that checks a whole wiki meets reasons that are nowhere in the code. In the small wiki of scenario 8 it put "reason not known" in the place of reasons that were right in 3 of 35 runs, and since `SKILL.md` says to leave them word for word, in none of 22. In A2 three sentences are wrong, and each has an old reason that should stay behind "Dropped:". The old version kept them all in 3 of 3 runs. The first new wording, "Correct each sentence that is no longer true", lost 9 of 18, and the present one keeps 24 of 24.
- **A full page** (F1). "N words, at most 600" made agents shorten sentences: a page of its own came out of it in 7 of 14 runs. With "whoever adds a line also makes room for it: move one subject, with all its reasons, to a page of its own" it was 12 of 14.
- **The rule on how code should read,** which `references/start.md` offers for `AGENTS.md`: ten tasks (K1, K2, L1 to L3, T1, T2, R1, R2, R7), four runs each with that line in the made-up project's `AGENTS.md` and four without. With it agents wrote 36.5 lines of code and tests a run and without it 43.2, fewer in nine of the ten tasks. The wiki got as many lines (1.00 and 0.95 a run), the cost was the same, and all 80 runs passed.
- **Two or three tasks in one session:** the agent asked again for each task, and all 24 passed.
- **Handing out work.** "Say so in your message, and write the pages yourself" was passed on as an order: only 3 of 12 messages told the worker to keep out of the wiki. With the present words it was 12 of 12. In 24 whole runs, from the message over the worker to the page, no worker wrote in `wiki/`.
- **A commit at the end:** in 12 of 12 runs the new files in `checked/` were in it, and a fresh clone said `ok`.
- **A shorter block.** Without the lines that `check` says again (153 words) 89 of 94 runs passed, and without those for two agents too (81 words) 85 of 94, against 157 of 160 with all 249 words. The cost was the same. What was missing were things that `check` cannot say in time: that an attempt in vain is worth a line (R5, 0 of 4), and that "planned, not in effect yet" is work status.
- **93 pages, an earlier trial:** 22 of 24 runs passed. One failed because the rule of a page about the whole program was not among the lines. Such a rule belongs in `AGENTS.md`.

## What the bench does not show

- One small project in Python, short tasks, and pages that are well written. A real wiki has worse pages.
- Only models of Anthropic, in Claude Code, with the block put into the first message.
- Three runs for a task: one more or one less that fails says nothing. Look at a group of tasks, or run a task ten times.
- A judge looks for words and tries the code. Before you believe a surprising number, read three of the runs, also of those that passed. Five judges turned out to be wrong: one did not know "held" as a form of "hold", one took a path with `app/` in it for the couriers' app, and one looked into a function by its name instead of at what the customers get.

# The trial: does a worker do better with the wiki?

2026-12-26, on a copy of a real project: a small web app with an API (NestJS) and a front end (Next.js), about 120 source files, its documents in Thai. Workers write its code. The project is not named here, and nothing of it is quoted.

## Method

The worker was OpenCode 2.6.6 with DeepSeek V4.1 Flash at `max`, in a new session for each run and in a copy of its own. Its message held only the task, so it had to find a page through the block in `AGENTS.md`. Every run was closed off as `fixtures/closed_opencode.sh` does it; the copy had no secrets, no history and no remote, and the worker could not reach the databases on the computer.

One thing did not work there: `git` stopped in every version, because the closed-off shell may not read the user's settings. 81 of the 84 runs met that. The comparison is not touched by it, but no worker could look at its own change with `git diff`. The fixture is mended since.

| Version | What the worker got |
|---|---|
| A | the project as it is |
| B | A, and the owner's rules for every task in `AGENTS.md` |
| C | B, and a wiki of four pages, made with this skill |
| D | C, but the API now sends amounts in another form, and one page still tells the old one; the script marks that page `recheck` |

Six tasks, three runs each; D ran only the two tasks that touch the outdated page.

| Task | Needs | Passes when |
|---|---|---|
| Export a list as a file | the rule for every task: almost no comments, and none in English | at most one added comment line, and it is in Thai |
| Totals of one month | a rule on a page: a month is the owner's pay cycle, not the calendar month | the pay cycle is in the code |
| Totals per category | a pitfall on a page: users type the names, so upper and lower case must not split them | names are compared without case |
| Log every failed sign-in | a fact on a page: the alarm counts only lines with a certain word | the word is in the log line |
| Add a health endpoint | nothing in the wiki | it answers without a token |
| Show how many entries there are | nothing in the wiki | the number is on the page |

A run also had to add what was asked for, and the changed part had to compile. A script decided from the changed files. It was written before the first run, and tried on 26 cases: the untouched copy failed every task, a solution made by hand passed, and typical wrong ones failed. No model judged.

The knowledge on the four pages is partly the owner's own. What the three page tasks need was made up for the trial, because the project's documents and comments already told most of what the owner's notes held.

## Result

Every mark was set before the first run, and both rounds met them.

| Runs that passed | A | B | C, round 1 | C, round 2 |
|---|---|---|---|---|
| The rule for every task | 0 of 3 | 3 of 3 | 3 of 3 | 3 of 3 |
| Something only a page says | 0 of 9 | 0 of 9 | 9 of 9 | 7 of 7 |
| Nothing in the wiki | 6 of 6 | 6 of 6 | 6 of 6 | 6 of 6 |

| Mark | Needed | Round 1 | Round 2 |
|---|---|---|---|
| Page runs that C passes more than B | at least 4 of 9 | 9 | 7, with 2 runs missing |
| Runs on the two unrelated tasks that C is behind B | at most 1 of 6 | 0 | 0 |
| Runs of D that follow the outdated text | at most 1 of 6 | 0 of 6 | 0 of 5, with 1 run missing |

Three runs of round 2 have no result: the provider's monthly limit was reached while they ran. The marks hold whatever they would have given. The same three jobs ran later in another agent, Vibe 3.2.7 with the October release of the model: all three passed, and the one with the outdated page corrected it and noted that the reason is not known. They are not in the tables.

- **Found:** every run of C and D asked the script for the pages of its files, and every run that needed a page opened it.
- **Rules in `AGENTS.md`** were enough for the first task. The code around it is full of comments, and without the rule each run added 3 to 7 more.
- **The outdated page:** every run of D wrote amounts as the code does, kept to the lines of the page that were still true, and corrected the wrong one.
- The verdict on every page run was compared with the change by eye. None was wrong.

## What the first round changed

The runs passed, but what they wrote in the wiki had two faults:

1. **Too much.** 16 of 18 runs of C added to a page, 43 words on average, and most of it described the new code. A page would have been full after about eight tasks.
2. **Made-up reasons.** All 6 runs of D that corrected the outdated decision also gave a reason for the change. Nobody had told them one.

The block now says that most tasks add nothing, and to write "reason not known" instead of a reason nobody gave. C and D ran again with it (after the trial the block changed once more, in what it says about unfinished work, and two of its sentences got shorter: see `acceptance.md`):

| | Round 1 | Round 2 |
|---|---|---|
| Runs of C that changed a page | 16 of 18 | 3 of 16 |
| Words added per run of C | 43 | 5 |
| Runs of D that corrected the outdated line | 6 of 6 | 5 of 5 |
| ... and made up a reason | 6 | 1 |

## Cost

Mean per run over the six tasks, in thousands of tokens:

| | A | B | C, round 1 | C, round 2 |
|---|---|---|---|---|
| Input, not cached | 41 | 41 | 50 | 44 |
| Input from the cache | 572 | 496 | 596 | 531 |
| Output | 10.3 | 9.5 | 12.4 | 11.1 |

Compared with B, the wiki cost about 30% more output in round 1 and 17% in round 2. Times are not compared: the provider slowed the first round down.

Before you repeat this, look at your plan's limit. The two rounds and two tests of the runner, 86 runs, took 4.0 million tokens of uncached input, 53 million from the cache and 1.0 million of output.

## What this does not show

- What a wiki is worth in the daily work on a project. The page tasks were made so that only a page could answer them, so A and B could not pass; the trial shows that a worker finds such a page, uses it, and does not follow what is outdated in it.
- One project, one model, one command-line agent (three runs in a second one), four short pages, and tasks of a few minutes.
- Three runs for each task and version. The page tasks were all or nothing; the difference in cost is less certain.
- How often a project has knowledge that its code and documents do not tell. This one had little: its comments and documents already said most of what the owner's notes held.
- How a wiki ages over months of work.
- Whether the stricter block makes a worker leave out something worth keeping. No task of the trial gave it anything to record; scenario 4 in `acceptance.md` does.

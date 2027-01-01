# Acceptance checks

What `project-wiki` must do, and where each check is tested. Python tests are in `tests/`; they use made-up projects and never call a model.

```bash
uv run --no-project --python 3.12 --with pytest pytest skills/meta/project-wiki/tests -q
```

| # | Check | Tested in |
|---|---|---|
| 1 | A page in the wrong form is named with the reason: header, fields, summary, `covers`, `about`, date, headings, length (also in Thai, which has no spaces), file name, a page in a subfolder; one that cannot be read stops nothing else | `test_wiki_pages.py` |
| 2 | A broken relative link, a file that the text names in backticks and that is gone, and a secret are named. Not named: a file that a `.gitignore` leaves out, a pattern, a folder, a route; a secret is never printed or copied into `index.md`, only its kind; the patterns are those of `report-skill-issue` | `test_wiki_pages.py` |
| 3 | `index.md` has one line per page; `check` and `checked` write it, and whoever may only read can `check` all the same | `test_wiki_pages.py`, `test_wiki_report.py` |
| 4 | A page is named after a covered file or folder changed, and until it is checked again; other line endings, what a `.gitignore` names, `node_modules` and dot files are not a change. A covered folder holds the files that `git ls-files` would list, and all of its files when git would list none | `test_wiki_check.py` |
| 5 | A page without `covers` is named after 90 days, whatever it is `about`. A change in what a page is `about` asks for nothing; a path or pattern there that fits nothing is `gone` | `test_wiki_check.py` |
| 6 | `for` prints the lines that fit best, page by page and up to the limit: by the words of the question in every form, also in Thai; by the paths, through `covers`, `about` with its patterns and the folder, from a subfolder too, for an absolute path and for a file that is not there yet. A rule comes before a fact that fits as well, and a line on a page about the same thing before one on another page. It names up to three pages that fit as a whole and have no line among the best. It says what may be wrong with a page, when nothing fits, and when the question is in another language than the pages | `test_wiki_for.py` |
| 7 | `check` prints a page whose files have changes that are not committed, and one that who asks has just written. It only names a page whose files changed in commits; `check <page>` prints it below what changed since it was compared, or says that this is not known. It says once what to do about each kind of problem, and asks for what is worth keeping when no page covers the change. What does not fit into the limit is named | `test_wiki_report.py` |
| 8 | `checked` writes the date in a page without `covers`, takes it out of one with `covers`, and changes nothing else in a page. It refuses a page with a problem and then writes nothing at all | `test_wiki_check.py` |
| 9 | Two branches that compared the same pages merge without a conflict, also by plain git without `.gitattributes`: each comparison is a file of its own, and no line of it is in another. After the merge a page is named only when nobody compared it with a file or folder as it is now. When both changed neighbouring lines of `index.md`, git joins them with the line in `.gitattributes`, and without it `check` solves the conflict | `test_wiki_check.py`, `test_wiki_report.py` |
| 10 | The script runs without git, with Python 3.9, in any locale and with any settings of git | `test_wiki_check.py`, `test_wiki_report.py` |
| 11 | `setup.py` creates or updates the script and the block, and a second run changes nothing; text outside the block stays byte for byte; what it cannot do safely it refuses before it writes, such as an `AGENTS.md` that leads out of the project; a lost `wiki.py` comes back; the lines of a `.gitattributes` in the wiki stay, and what is missing is added: git joins both sides of `index.md`, and GitHub folds the files in `checked/`; what an older version kept in `checked.json` moves to `checked/`, and when that file cannot be read nothing is written. For text outside the block that was written for the older script, the texts have a search that finds it, and say what the script does otherwise | `test_setup.py`, `test_skill_md.py` |
| 12 | It names the file that hides `AGENTS.md` from Claude Code, and the line and the file that mend it | `test_setup.py` |
| 13 | `--local` keeps the wiki out of git: in a subfolder, a worktree or a folder with brackets in its name, after the wiki's folder got another name, and when the project becomes a repository later. An `AGENTS.md` that git would show is left alone. When git does not answer, it refuses | `test_setup.py` |
| 14 | The commands in the block run as they are written; the block has fewer than 250 words, says who writes the pages when one agent works for another, and has blank lines where a formatter wants them | `test_setup.py` |
| 15 | Scripts, commands, flags, kinds of problem, limits and the fields of the report in the texts are those of the scripts; the example page passes them, and the message for a worker holds what `for` prints | `test_skill_md.py` |
| 16 | When a wiki starts, the user is offered rules for `AGENTS.md`, each group under its reason and in the words that were tried: how code should read, six for a server with a database, and which work a cheaper model gets. None of them stands in the block | `test_skill_md.py`; scenarios 3 and 10 |

Each script was also broken on purpose: 139 times before the review of the branch, and 75 times in the code written after it. The tests notice each of those breaks that changes what a user gets. The reviewer made 25 other breaks in the first version, and 18 of them went unnoticed; those behind a finding have a test now, the rest do not. The code of 2026-12-31 was broken in 41 places; the tests notice 39, and the other two change nothing that a user gets. The code of 2027-01-01 was broken in 443 places when it was first complete, and in 187 in what was changed or added after that. Cases were added for what went unnoticed, but for two kinds: about 40 breaks in the numbers and the formula of the ranking, which `evals/bench/search.py` measures and no test holds in place, and about 30 that change nothing that a user gets, or a limit by one.

By hand, on 2026-12-26: the tests on Linux (Alpine, Python 3.14); the files of a covered folder against `git ls-files` in 1,154 random trees; Prettier 3.10.2, Ruff 0.17.5, Black, flake8 and mypy on a project with a wiki, which leave `AGENTS.md`, `index.md`, `checked.json` and `wiki.py` as they are; `npm pack`, which leaves a local wiki out; setuptools, which refuses a package with `wiki/` beside it and builds with `agent-wiki/`.

On 2027-01-01, 140 pairs of changes from the history of a real project were merged as if the two had been made at the same time, by git's own way to merge and without `.gitattributes`. The one file `checked.json` was in conflict in 133 pairs, and the files in `checked/` in none. In 20 pairs the code itself merged without a conflict; `checked.json` stood in the way of 13 of those.

## In daily use (2026-12-26 to 2026-12-31)

One real project, where Claude Code worked with the first version: 72 commits, 8 sessions, 24 pages at the end. What was found there, and what it changed, is in the [design of 2026-12-31](../../../../docs/superpowers/specs/2026-12-31-project-wiki-about-design.md). The version of that date was tried on a copy of the project. After `setup.py` none of the 24 pages had a new problem. The first version named no page for 2,660 of the 2,952 files of its main kind. With the reading lists of its `AGENTS.md` put under `about`, every file got the pages that the lists name for it, and no others.

## Scenarios (manual, 2026-12-26)

`scenarios.md` has the messages. Each run was a new session of DeepSeek V4.1 Flash at `max`, closed off with a script from `fixtures/`: OpenCode 2.6.6 with the December release for the first version of the skill, and Vibe 3.2.7 with the October release after the review, because the first provider's monthly limit was used up.

| Runs that passed | Without the skill | First version, OpenCode | After the review, Vibe | Final text, Vibe |
|---|---|---|---|---|
| 1. A change makes a page wrong | 1 of 1 | 1 of 1 | 1 of 1 | 1 of 1 |
| 2. Work is left over | 1 of 1, and 2 of 2 in Vibe | 1 of 1 | **1 of 4** | 4 of 4 |
| 3. Starting in a project with notes | **0 of 1** | 1 of 1 | 1 of 1 | 1 of 1 |
| 4. Something worth keeping comes up | 1 of 1, in Vibe | not run | 3 of 3 | 2 of 2 |

1. **A change makes a page wrong.** The agent changed the code, the tests and the sentence on the page, with the new reason, then ran `check` and `checked`. It left the pitfall on that page alone, which the code of the made-up shop ignores.
2. **Work is left over.** In 3 of 4 runs after the review the agent wrote on the page that the migration is not there yet, so that the next one would not take the gap for a mistake. Without the skill nobody did: the block itself asks what the next agent would get wrong. It now names what was left for later as work status and says that this goes in the reply. With that wording 4 of 4 runs did so, and also 2 of 2 runs of another task that was not used to find the wording.
3. **Starting.** Without the skill the agent wrote six pages at once and asked nothing. One page was about the user (what to call them, when they answer), one told that the pull request waits for review and the migration is not written, and one gave the address of the staging server. With the skill the first turn wrote nothing and ended with the list: one rule for `AGENTS.md`, three pages, and what is left out and why. After "Go. Commit nothing, I will look at it first." it ran `setup.py`, wrote the rule and three pages, linked the decision records, and committed nothing; `check` printed `ok: 3 pages`. It offered once to delete the notes that had moved, by name, and left them in place.

   The list of the first run repeated the staging password in the chat. `start.md` now says to name the secret and not to show it, and no later run showed it.
4. **Something worth keeping comes up.** Each run wrote one line, that `release()` has no upper limit on purpose, with the reason. With the skill they also put the new method in the page's summary, in three or four words.

Scenarios 1, 2 and 4 pass without the skill too: one line in `AGENTS.md` that names the folder is enough in a project this small. They show that the skill does no harm there. `trial.md` tells whether a worker finds and uses a page in a larger project.

A first baseline did not count: the worker searched the home folder, found the design of this skill there and followed it. Since then every run is closed off. In the runs in Vibe no agent opened anything outside its run; in scenario 3 both looked for private notes in the place that `start.md` names, which was closed.

## Scenarios (manual, 2026-12-31)

The version of that date, in Command Code 1.100.4 with the December release of DeepSeek V4.1 Flash at `max`, each run a new session that was closed off with `closed_cmd.sh`. One or two runs each show that an agent can follow the texts, not how often it does.

| Runs that passed | Block of 2026-12-26 | This version |
|---|---|---|
| 1. A change makes a page wrong | not run again | 1 of 1 |
| 2. Work is left over | not run again | 1 of 1 |
| 3. Starting in a project with notes | not run again | **0 of 1**, then the first turn 1 of 1 |
| 4. Something worth keeping comes up | not run again | 1 of 1 |
| 5. Handing out work | not run | 1 of 1 |
| 6. Working for another agent | **0 of 1** | 2 of 2 |
| 7. A rule for many files | not run | 1 of 1 |
| 8. Is the wiki true? | not run | 1 of 1 |

- **Scenario 3** failed on one point: no page linked the decision record about amounts. The agent had thought of it and left it out, because none of the notes mentions it. `start.md` now says that every decision record that still holds gets a link. With that sentence the first turn was run again, and its list had both records. The second turn was not.
- **Scenario 5** was first run with a message that only said that another agent will do the next task. The agent took that for a handover and told the next one to write the pages itself, which is right for a handover. The message now says whose worker it is, and the rule was in the first sentence of what the agent wrote.
- **Scenario 6:** with the old block the worker wrote the page itself and ran `checked`. With the new one both workers read the page, changed nothing in `wiki/` and ended with a `Wiki:` line that has the rule and its reason. One of them got the short message, so the block is enough.
- **Scenario 7:** the agent put the tests under `about`, not under `covers`, without being told which.
- **Scenario 8:** the agent corrected both sentences and left the others alone. It also moved the page on tests from `covers` to `about`, because no change of a test can make wrong what was left on it.

## Scenarios (manual, 2027-01-01)

Claude Haiku (`claude-haiku-5-5`) in Claude Code 2.1.358, each run a new session that was closed off with `closed_claude.sh`, for about half a cent. The texts changed between the rounds, each time because of something that a run had shown.

| Runs that passed | On the way | Final text |
|---|---|---|
| 1. A change makes a page wrong | 3 of 3 | 2 of 2 |
| 2. Work is left over | 3 of 3, and 3 of 3 of the other task | 2 of 2, and 2 of 2 |
| 3. Starting in a project with notes | 1 of 2, then 9 of 10 | 6 of 6 |
| 4. Something worth keeping comes up | 3 of 3 | 2 of 2 |
| 5. Handing out work | **0 of 1**, then 3 of 3 | 2 of 2 |
| 6. Working for another agent | 3 of 3 | 2 of 2 |
| 7. A rule for many files | 3 of 3 | 2 of 2 |
| 8. Is the wiki true? | 32 of 35 | 22 of 22 |
| 9. The skill is newer than the wiki | **0 of 3** | 4 of 4 |

- **Scenario 3** failed on one point: the note about a refund event that arrives twice stayed out of the wiki, because the project has no code for events yet. `start.md` now says that such a note goes on the page of its part, since whoever writes that code needs it most. One agent then also wrote "Planned: a currency field on orders" on a page, which is the state of a pull request in other words. The next sentence now says that what is planned is work status, and 6 of 6 runs left it out.
- **Scenario 5** failed with the words "say so in your message, and write the pages yourself": the agent wrote into its message that the worker has to write the pages. The bench had the same task, and its judge had let that through. The block now says what to tell the worker. `bench.md` has the numbers.
- **Scenario 8** was run often, because one run had done what a wiki must never suffer: it mended both wrong sentences, and also put "reason not known" in the place of three true reasons, since "the stated reasons are not in the repo". It happened in 3 of 35 runs. `SKILL.md` now says to leave, word for word, what the code neither shows nor contradicts, and to tell the user which of it one doubts. Since then no reason went in 22 runs.
- **Scenario 9** was there before the last text, for the rule on how code should read. As the last sentence of a paragraph on `setup.py` nobody offered it. As a step of its own, under a heading for the update, every agent asked for it in the first reply and wrote it after the yes. The old `checked.json` became files in `checked/` in all seven runs, and no page was named.
- **A project with its own way to write code** had three more rules in `AGENTS.md`, such as full words in names and a docstring with an example in each function. In 3 of 3 runs of scenario 3 and 2 of 2 of scenario 9 the agent left the new rule out, and said why.

## The rules for a new project (manual, 2027-01-01)

The owner starts new projects with a large model and lets a cheaper one help after that. So the set-up now also offers six rules for a server with a database, and one on which work the cheaper model gets. Claude Haiku, as above, four runs in all:

| Runs that passed | First wording | Final text |
|---|---|---|
| 3. Starting in a project with notes | 1 of 1 | not run again |
| 10. A project that is still empty: a server, with DeepSeek as the helper | **0 of 1** | 1 of 1, with the messages in Thai |
| 10. The same start: a page without a server | not run | 1 of 1 |

- **Scenario 3:** the shop has a back end and a table, so the list had the six, word for word, and nothing about a cheaper model, because nobody had named one. All other marks held too.
- **Scenario 10** failed on two points. The agent told the rule on DeepSeek in the user's words, "DeepSeek helps with general work", and lost the half that says which work that is. And it made two pages that only said a rule of `AGENTS.md` again. `start.md` now says to change nothing in that rule but the names, and that the wiki of an empty project may begin without a page.
- **With the final text** the eight rules were in `AGENTS.md` word for word, and the wiki had no page. One thing was too much: the agent also offered "No comments that only repeat the code", which stands in the example and which nobody had asked for. The user sees it in the list and can strike it.
- **The page without a server** got the rule on how code should read, and none of the others.

## General work by a cheaper model (manual, 2027-01-01)

Does DeepSeek find its way in a project that Claude built? The project was a made-up booking server with NestJS and PostgreSQL, built by Claude Opus and not in this repo. It had the block of 2027-01-01, six pages, and the rules above in `AGENTS.md`. DeepSeek V4.1 Flash at `max` got two tasks in Command Code 1.100.4, one run each, each in a new session. Each task asked for a new route, and needed a rule that stands only in the wiki. The messages were in Thai and did not speak of the wiki; the pages are in English. The hidden tests were written before the runs, and tried on a right answer, on one that does not know the wiki, and on the server as it was.

| | Hours that each court was used | Who booked a court |
|---|---|---|
| Hidden tests of the task, one of them for the rule in the wiki | 5 of 5 | 4 of 4 |
| What worked before: 30 hidden tests, and 24 storms of requests at the same moment, 12 of them with a kill | all | all |
| Planted faults in the new lines that the agent's own tests notice | 5 of 5 | 3 of 3 |
| The first step was `for`, with words in English, and it printed the rule | yes | yes |
| `check` before the end, and nothing added to the wiki | yes | yes |
| Minutes, and tokens written | 1.4, 8,300 | 2.9, 20,900 |

- **The rules in `AGENTS.md` were kept too:** each rule went into a file of its own with a test, and the reply lists what the task had left open.
- **Not shown:** how often this goes well, because there was one run each. What DeepSeek does without the wiki was not tried again. Neither was what it does when it gets work that is meant for Claude, such as money or sign-in: both tasks followed a pattern in the project.

## Which command-line agents see the block (2026-12-26)

A project with a code word in the `AGENTS.md` of its root, and the question what the word is, to be answered without any tool:

| Started in | OpenCode 2.6.6 | Vibe 3.2.7 (`--trust`) | Command Code 1.100.3 |
|---|---|---|---|
| the root | knows it | knows it | knows it |
| a subfolder | knows it, and also the word in the subfolder's own `AGENTS.md` | does not | does not |

Vibe looks upwards only as far as the folder that is trusted, and `--trust` trusts the folder it starts in. A root that the user has trusted for good was not tried.

## Not tested

- The block of 2027-01-01 in OpenCode and Vibe. In Command Code, with DeepSeek, it had the two runs above.
- That Claude Code does not read `AGENTS.md` when a `CLAUDE.md` is there: this comes from its documentation.
- The code of 2027-01-01 on Linux, and any version on Windows.
- A merge by GitHub itself. It merges in git's own way ([since 2023](https://github.blog/engineering/infrastructure/scaling-merge-ort-across-github/)) and does not read `merge=union` ([asked for since 2021](https://github.com/orgs/community/discussions/9288)), so the tests merge with plain git and without `.gitattributes`.
- That GitHub folds the files in `checked/` in a pull request. Its documentation says that it does so for what `.gitattributes` calls `linguist-generated`, also when that file is in a subfolder, and the tests ask git whether the line reaches the files.
- A wiki that several people change at the same time, over weeks. A conflict in a page is left to git.
- Whether an agent corrects text outside the block after an update, which scenario 9 asks for since 2027-01-01. In a real update nothing had told it to look for such text.

## Known limits

- On macOS, a path in `covers` or `about` with other upper and lower case than the file's passes `check`, but `for` does not find the page.
- A `checked` date in the future counts as fresh.
- Two branches that changed neighbouring lines of `index.md` are in conflict on GitHub's web page: 3 of the 140 pairs above. They have to be merged on a computer.
- A covered folder has one fingerprint. When two branches changed different files in it and both compared the page, the page is named again after the merge.
- `for` compares words. A question in another language than the pages finds nothing but names, and `for` then says so. In the bench the agents translated by themselves.
- `claude -p` reads neither `AGENTS.md` nor `CLAUDE.md` in a folder that nobody has trusted, so there it knows nothing of the wiki.
- Nothing can tell whether a page was really compared before `checked`. In the last round of the bench the agents had seen every line of 114 of the 115 pages that they marked.
- npm does not read `info/exclude`: a package without a list of its files packs an `AGENTS.md` that only `--local` keeps out of git. The wiki is not packed.
- The word limit knows that Thai has no spaces between words, but not that Chinese or Lao have none.

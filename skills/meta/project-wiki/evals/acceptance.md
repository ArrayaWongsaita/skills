# Acceptance checks

What `project-wiki` must do, and where each check is tested. Python tests are in `tests/`; they use made-up projects and never call a model.

```bash
uv run --no-project --python 3.12 --with pytest pytest skills/meta/project-wiki/tests -q
```

| # | Check | Tested in |
|---|---|---|
| 1 | A page in the wrong form is named with the reason: header, fields, summary, `covers`, `about`, date, headings, length (also in Thai, which has no spaces), file name, a page in a subfolder; one that cannot be read stops nothing else | `test_wiki_pages.py` |
| 2 | A broken relative link, a file that the text names in backticks and that is gone, and a secret are named. Not named: a file that a `.gitignore` leaves out, a pattern, a folder, a route; a secret is never printed or copied into `index.md`, only its kind; the patterns are those of `report-skill-issue` | `test_wiki_pages.py` |
| 3 | `index.md` has one line per page, and `check` says when it does not match | `test_wiki_pages.py` |
| 4 | A page is named after a covered file or folder changed, and until it is checked again; other line endings, what a `.gitignore` names, `node_modules` and dot files are not a change. A covered folder holds the files that `git ls-files` would list, and all of its files when git would list none | `test_wiki_check.py` |
| 5 | A page without `covers` is named after 90 days, whatever it is `about`. A change in what a page is `about` asks for nothing; a path or pattern there that fits nothing is `gone` | `test_wiki_check.py` |
| 6 | `for` names the pages of a file or folder, by `covers` and by `about` with its patterns, from a subfolder too, for an absolute path and for a file that is not there yet. It says which paths no page covers, and names the pages about other files in the same folder | `test_wiki_check.py` |
| 7 | `checked` writes the date in a page without `covers`, takes it out of one with `covers`, and changes nothing else in a page. It refuses a page with a problem and then writes nothing at all | `test_wiki_check.py` |
| 8 | A merge conflict in `checked.json` stops nothing: every page has to be checked again, and after either side was taken only the pages that do not fit it | `test_wiki_check.py` |
| 9 | The script runs without git, with Python 3.9 and in any locale | `test_wiki_check.py` |
| 10 | `setup.py` creates or updates the script and the block, and a second run changes nothing; text outside the block stays byte for byte; what it cannot do safely it refuses before it writes, such as an `AGENTS.md` that leads out of the project; a lost `wiki.py` comes back | `test_setup.py` |
| 11 | It names the file that hides `AGENTS.md` from Claude Code, and the line and the file that mend it | `test_setup.py` |
| 12 | `--local` keeps the wiki out of git: in a subfolder, a worktree or a folder with brackets in its name, after the wiki's folder got another name, and when the project becomes a repository later. An `AGENTS.md` that git would show is left alone. When git does not answer, it refuses | `test_setup.py` |
| 13 | The commands in the block run as they are written; the block has fewer than 250 words, says who writes the pages when one agent works for another, and has blank lines where a formatter wants them | `test_setup.py` |
| 14 | Scripts, commands, flags, kinds of problem, limits and the fields of the report in the texts are those of the scripts; the example page passes them, and the message for a worker holds what `for` prints | `test_skill_md.py` |

Each script was also broken on purpose: 139 times before the review of the branch, and 75 times in the code written after it. The tests notice each of those breaks that changes what a user gets. The reviewer made 25 other breaks in the first version, and 18 of them went unnoticed; those behind a finding have a test now, the rest do not. The code of 2026-12-31 was broken in 41 places; the tests notice 39, and the other two change nothing that a user gets.

By hand, on 2026-12-26: the tests on Linux (Alpine, Python 3.14); the files of a covered folder against `git ls-files` in 1,154 random trees; Prettier 3.10.2, Ruff 0.17.5, Black, flake8 and mypy on a project with a wiki, which leave `AGENTS.md`, `index.md`, `checked.json` and `wiki.py` as they are; `npm pack`, which leaves a local wiki out; setuptools, which refuses a package with `wiki/` beside it and builds with `agent-wiki/`.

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

## Which command-line agents see the block (2026-12-26)

A project with a code word in the `AGENTS.md` of its root, and the question what the word is, to be answered without any tool:

| Started in | OpenCode 2.6.6 | Vibe 3.2.7 (`--trust`) | Command Code 1.100.3 |
|---|---|---|---|
| the root | knows it | knows it | knows it |
| a subfolder | knows it, and also the word in the subfolder's own `AGENTS.md` | does not | does not |

Vibe looks upwards only as far as the folder that is trusted, and `--trust` trusts the folder it starts in. A root that the user has trusted for good was not tried.

## Not tested

- The wording of the block of 2026-12-31 in OpenCode and in Vibe, and with another model than DeepSeek V4.1 Flash.
- An agent that hands out work, gets a `Wiki:` line back and writes the page from it: scenarios 5 and 6 are the two halves before that.
- Claude Code as the agent of the scenarios. That it does not read `AGENTS.md` when a `CLAUDE.md` is there comes from its documentation.
- Windows.
- A wiki that several people change at the same time. The conflict in `checked.json` is tested, a conflict in a page is left to git.

## Known limits

- On macOS, a path in `covers` or `about` with other upper and lower case than the file's passes `check`, but `for` does not find the page.
- A `checked` date in the future counts as fresh.
- npm does not read `info/exclude`: a package without a list of its files packs an `AGENTS.md` that only `--local` keeps out of git. The wiki is not packed.
- The word limit knows that Thai has no spaces between words, but not that Chinese or Lao have none.

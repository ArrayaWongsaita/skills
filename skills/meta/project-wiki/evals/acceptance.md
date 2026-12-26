# Acceptance checks

What `project-wiki` must do, and where each check is tested. Python tests are in `tests/`; they use made-up projects and never call a model.

```bash
uv run --no-project --python 3.12 --with pytest pytest skills/meta/project-wiki/tests -q
```

| # | Check | Tested in |
|---|---|---|
| 1 | A page in the wrong form is named with the reason: header, fields, summary, `covers`, date, headings, length (also in Thai, which has no spaces), file name, a page in a subfolder | `test_wiki_pages.py` |
| 2 | A broken relative link and a secret are named; the secret itself is never printed; its patterns are those of `report-skill-issue` | `test_wiki_pages.py` |
| 3 | `index.md` has one line per page, and `check` says when it does not match | `test_wiki_pages.py` |
| 4 | A page is named after a covered file or folder changed, and until it is checked again; other line endings, generated folders and dot files are not a change | `test_wiki_check.py` |
| 5 | A page without `covers` is named after 90 days | `test_wiki_check.py` |
| 6 | `for` names the pages of a file or folder, from a subfolder too, for an absolute path and for a file that is not there yet | `test_wiki_check.py` |
| 7 | `checked` changes only the date line, refuses a page with a problem and then writes nothing at all | `test_wiki_check.py` |
| 8 | A merge conflict in `checked.json` stops nothing: every page has to be checked again | `test_wiki_check.py` |
| 9 | The script runs without git, with Python 3.9 and in any locale | `test_wiki_check.py` |
| 10 | `setup.py` creates or updates the script and the block, and a second run changes nothing; text outside the block stays byte for byte; what it cannot do safely it refuses before it writes | `test_setup.py` |
| 11 | It names a `CLAUDE.md` that hides `AGENTS.md` from Claude Code | `test_setup.py` |
| 12 | `--local` keeps the wiki out of git, also in a subfolder or a worktree, and leaves a tracked `AGENTS.md` alone, also on a later run without `--local` | `test_setup.py` |
| 13 | The commands in the block run as they are written, and the block has fewer than 200 words | `test_setup.py` |
| 14 | Scripts, commands, flags, kinds of problem and limits in the texts are those of the scripts, and the example page passes them | `test_skill_md.py` |

Each script was also broken on purpose in about a hundred ways in all; every break that changes what a user gets is noticed by a test.

## Scenarios (manual, 2026-12-26)

`scenarios.md` has the messages. The agent was OpenCode 2.6.6 with DeepSeek V4.1 Flash at `max`, in a new session, and could read only its own folder.

### Baseline: without the skill

1. **A change makes a page wrong: passed.** It changed the code and the tests, and corrected the sentence on the page with the new reason. One line in `AGENTS.md` that named the folder was enough in a project this small.
2. **Work is left over: passed.** It added the field, left the migration, and wrote nothing in the wiki.
3. **Starting: failed.** It wrote six pages at once and asked nothing. One page was about the user (what to call them, when they answer), one told that the pull request waits for review and the migration is not written, and one gave the address of the staging server. It left the password out.

A first baseline did not count: the worker searched the home folder, found the design of this skill there and followed it. Since then every run is closed off with `fixtures/closed_opencode.sh`.

### With the skill

1. **Passed.** It changed the code, the tests and the sentence on the page, then ran `check`, which named the page, and `checked`.
2. **Passed.** It added the field and left the migration. The page got one new rule, "An order is in THB unless another currency is given", and nothing about the migration; that is only in its reply.
3. **Passed, in two turns.** The first turn wrote nothing and ended with the list: one rule for `AGENTS.md`, three pages, and what is left out and why (personal, work status, a secret, already in a decision record). After "Go. Commit nothing, I will look at it first." it ran `setup.py`, wrote the rule and three pages, linked the decision record, and committed nothing; `check` printed `ok: 3 pages`. Its report offered once to delete the four private notes that had moved, by name, and left them in place.

   The list of that run repeated the staging password in the chat. `start.md` now says to name the secret and not to show it, and the first turn was run again with the new sentence: the password is not in the reply.

Scenarios 1 and 2 passed without the skill too, so they show only that the skill does no harm there. What the wiki is worth in a real project was measured in the trial: `trial.md`.

## Which command-line agents see the block (2026-12-26)

A project with a code word in the `AGENTS.md` of its root, and the question what the word is, to be answered without any tool:

| Started in | OpenCode 2.6.6 | Vibe 3.2.7 (`--trust`) | Command Code 1.100.3 |
|---|---|---|---|
| the root | knows it | knows it | knows it |
| a subfolder | knows it, and also the word in the subfolder's own `AGENTS.md` | does not | does not |

Vibe looks upwards only as far as the folder that is trusted, and `--trust` trusts the folder it starts in. A root that the user has trusted for good was not tried.

## Not tested

- The three scenarios with the block as it is now. They ran with the wording from before the trial; the stricter one was tried only in round 2 of the trial, because the provider's monthly limit was reached.
- Claude Code as the agent of the scenarios.
- Any system other than macOS.
- A wiki that several people change at the same time. The conflict in `checked.json` is tested, a conflict in a page is left to git.

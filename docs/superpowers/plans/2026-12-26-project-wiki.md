# project-wiki Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add the `project-wiki` skill: one small wiki per project that every coding agent can read, and a script that names the pages whose code has changed since they were checked.

**Architecture:** `template/wiki.py` is copied into each project and does everything that needs no judgement: it reads pages, compares fingerprints, writes the index. `scripts/setup.py` puts that file and a block in `AGENTS.md` into a project and brings both up to date. `SKILL.md` and two references tell the agent what belongs in a page and how to start, record and check. A trial with a real worker decides whether the wiki part stays.

**Tech Stack:** Python (stdlib only), pytest run with `uv`, Markdown.

**Spec:** `docs/superpowers/specs/2026-12-26-project-wiki-design.md`

## Global Constraints

- Test command: `uv run --no-project --python 3.12 --with pytest pytest skills/meta/project-wiki/tests -q`. Tests never call a model provider or GitHub.
- `scripts/setup.py` needs Python 3.11 or later. `template/wiki.py` also runs on 3.9, uses no git, and is one file.
- Headings: `Rules`, `Decisions`, `Pitfalls`, `Facts`. Limits: 400 words a page, 120 characters a summary, 90 days for a page without `covers`. The block in `AGENTS.md` stays under 200 words.
- Problem kinds: `recheck`, `gone`, `old`, `link`, `format`, `index`, `secret`. Exit codes: 0 nothing to do, 1 something to look at, 2 wrong use; `for` exits 0 whenever it can answer.
- `SKILL.md`: `name` equals the folder name, `description` starts with `Use when` and has at most 1024 characters, and the `## Reporting problems with this skill` section is present.
- English everywhere. The repo is public: no home path, account name, or name, code or text of a private project in a tracked file.
- Commits are `feat(project-wiki): …` or `docs(project-wiki): …`, on `feat/project-wiki`. No push and no PR until the owner asks.

## Review Focus

1. A page in Thai has no spaces between words, so a plain word count calls a very long page short: it must be reported as too long (Task 1).
2. A typo in a page's header (`cover:`) or a page in a subfolder would never be rechecked, and nobody would notice: both are reported (Task 1).
3. `checked.json` holds a merge conflict after two branches checked pages: no crash, every page counts as `recheck`, and `checked` repairs the file (Task 2).
4. The script is run from a subfolder, or for a file that does not exist yet: it still finds the page (Task 2).
5. The project is a subfolder of its repository: `--local` keeps the right folder out of git (Task 3).

---

### Task 1: Pages and the index

**Files:**
- Create: `skills/meta/project-wiki/template/wiki.py`
- Create: `skills/meta/project-wiki/tests/conftest.py`
- Test: `skills/meta/project-wiki/tests/test_wiki_pages.py`

**Interfaces:**
- Produces, in `wiki.py`: `MARK = "Written by the project-wiki skill"` (in the docstring, for `setup.py`); `HEADINGS`, `MAX_WORDS`, `MAX_SUMMARY`, `MAX_AGE_DAYS`, `TOKEN_PATTERNS`; `class Page` with `name: str`, `path: Path`, `summary: str`, `covers: list[str]`, `checked: str`, `body: str`, `problems: list[str]`; `read_page(path: Path) -> Page`; `pages(wiki: Path) -> list[Page]`; `word_count(text: str) -> int`; `index_text(found: list[Page]) -> str`; `main(argv: list[str]) -> int`.
- Produces, in `conftest.py`: the fixture `project`, a folder without git that holds `src/pay.ts` and `wiki/wiki.py`, with `root: Path`, `write(path, text) -> Path`, `page(name, covers="[src/pay.ts]", body="## Rules\n- Never floats.\n", summary="Payments", checked="2026-12-01") -> Path`, and `run(*args, cwd=".") -> CompletedProcess`, which runs the project's own `wiki/wiki.py` the way an agent does.

A problem is one line: `<kind>  wiki/<page>.md  <detail>`.

- [ ] **Step 1: Write the failing tests.** Format problems are one parametrized test: `format  wiki/payment.md  <detail>` is one of the lines that `check` prints. `header(line="covers: [src/pay.ts]", summary="Payments")` builds the `---` block with that line in it.

```python
FORMAT = [
    ("## Rules\n- x\n", "no header"),
    (header("cover: [src/pay.ts]"), 'unknown field "cover"'),                        # Review Focus 2
    (header("covers: [src/pay.ts]", summary=None), "no summary"),
    (header("covers: [src/pay.ts]", summary="s" * 121), "summary is 121 characters, at most 120"),
    (header("covers: [../pay.ts]"), 'covers "../pay.ts" is outside the project'),
    (header("covers: [.]"), 'covers "." is the whole project: name the files'),
    (header("checked: yesterday"), 'checked "yesterday" is not a date'),
    (header() + "no heading here\n", "no heading"),
    (header() + "## Status\n- x\n", 'heading "Status" is not one of Rules, Decisions, Pitfalls, Facts'),
    (header() + "# Payment\n", 'heading "Payment" is not one of Rules, Decisions, Pitfalls, Facts'),
    (header() + "## Rules\n" + "word " * 400, "401 words, at most 400: split the page"),   # 400 words in all is fine
    (header() + "## Rules\n" + "ก" * 2000, "401 words, at most 400: split the page"),      # Review Focus 1
]
```

  And one test each:
  - `Payment Notes.md` gives `name pages like payment-notes.md`; `wiki/decisions/x.md` gives `pages sit directly in wiki/` (Review Focus 2)
  - `covers: [a.ts, b.ts]` and the same two as `- a.ts` lines give the same index
  - `# npm ci` inside a fenced code block is not a heading
  - a missing `[ADR](../docs/adr/0012.md)` gives `link  wiki/payment.md  ../docs/adr/0012.md is not there`; an existing one, `https://…`, `#part` and `` `a[0](b)` `` give nothing
  - a page holding `"ghp_" + "a" * 36` gives `secret  wiki/payment.md  github-token`, and the token is not in the output
  - `TOKEN_PATTERNS` has the same kinds and patterns as `report-skill-issue`'s `secrets_scan.TOKEN_PATTERNS`
  - `index` writes exactly the text below, with `|` in a summary as `\|`; after a summary changes, `check` gives `index  wiki/index.md  does not match the pages: run python3 wiki/wiki.py index`

```markdown
# Project wiki

One line per page, written by `wiki.py`. Do not edit this file.

| Page | About | Covers |
|---|---|---|
| [payment](payment.md) | Payments | `src/pay.ts` |
```

- [ ] **Step 2: Run them.** Expected: FAIL, `wiki.py` does not exist.
- [ ] **Step 3: Implement** the commands `check` (these kinds only) and `index`. `word_count` counts the pieces between spaces that hold a letter or digit, and Thai letters as one word for every five. The header is parsed by hand: `key: value`, a list in brackets or as dash lines, quotes removed. Output is UTF-8 whatever the locale.
- [ ] **Step 4: Run them.** Expected: PASS.
- [ ] **Step 5: Commit** `feat(project-wiki): read pages, name format problems and write the index`.

### Task 2: Which page, and is it still true

**Files:** Modify `template/wiki.py`. Test: `tests/test_wiki_check.py`.

**Interfaces:**
- Consumes: `Page`, `pages`, `index_text`, `main`, and the fixture `project` from Task 1.
- Produces: `fingerprint(project: Path, covered: str) -> str | None` (`None` when the path is missing); `covering(found: list[Page], paths: list[str]) -> list[Page]`; `changes(project: Path, page: Page, recorded: dict) -> list[tuple[str, str]]` (kind and detail); the commands `for` and `checked`; `wiki/checked.json` as `{page: {covered path: fingerprint}}`, sorted, one path a line.

- [ ] **Step 1: Write the failing tests.** The main path:

```python
def test_a_page_is_named_until_it_is_checked_again(project):
    project.page("payment")
    assert "recheck  wiki/payment.md  never checked" in project.run("check").stdout
    assert project.run("checked", "payment").returncode == 0
    assert (project.run("check").stdout, project.run("check").returncode) == ("ok: 1 page\n", 0)
    project.write("src/pay.ts", "export const fee = 2\n")
    result = project.run("check")
    assert (result.stdout, result.returncode) == ("recheck  wiki/payment.md  src/pay.ts changed\n", 1)
    assert project.run("for", "src/pay.ts").stdout == "wiki/payment.md  Payments  recheck: src/pay.ts changed\n"
```

  And one test each:
  - only `\r\n` for `\n` is not a change; a deleted file gives `gone  wiki/payment.md  src/pay.ts is not there`; `covers: [src/*.ts]` adds `(patterns are not supported)`
  - a covered folder changes with a new file in it, and not with a file in `node_modules`, `dist` or `.DS_Store`
  - a page without `covers` goes by its date alone: `checked: 2020-01-01` gives `old  wiki/hosting.md  checked 2020-01-01, more than 90 days ago`, no date gives `never checked`, and today's date gives nothing
  - `for` exits 0 with and without a page to recheck; `for src` and, for a page that covers `src`, `for src/new.ts` (not there yet) name the page; no match prints `no page covers these files`; a path outside the project exits 2
  - Review Focus 4: from `src/`, `for pay.ts` and `for src/pay.ts` both name the page
  - Review Focus 3: with `<<<<<<< HEAD` in `checked.json`, `check` exits 1 without a traceback, prints `format  wiki/checked.json  cannot be read` and `never checked` for the page; `checked payment` makes it valid again
  - `checked` with a format problem, a secret or a missing covered path exits 1, prints the problem and `nothing was written`, and leaves every file as it was, also for the other pages in the same command
  - `checked` changes only the `checked:` line of the page, or adds it as the header's last line; it takes `payment`, `payment.md` and `wiki/payment.md`; an unknown page exits 2; it drops the records of pages that are gone
  - no command, or an unknown one, exits 2 and prints the four commands
  - a Thai summary is printed under `LC_ALL=C`; `check` runs with `/usr/bin/python3` when that exists (macOS has 3.9)
- [ ] **Step 2: Run them.** Expected: the new tests FAIL.
- [ ] **Step 3: Implement.** A path given to `for` is tried from the current folder, then from the project when only that one exists. A folder's fingerprint is the hash of the sorted `relative path` and file hash pairs; a file that cannot be read counts by its name. The wiki's own folder is never part of a fingerprint.
- [ ] **Step 4: Run them.** Expected: PASS.
- [ ] **Step 5: Commit** `feat(project-wiki): name the pages that cover a file, and those to check again`.

### Task 3: Setting up a project

**Files:**
- Create: `skills/meta/project-wiki/scripts/setup.py`, `skills/meta/project-wiki/template/agents-block.md` (the block of the spec, with `{wiki}` for the folder's name)
- Test: `skills/meta/project-wiki/tests/test_setup.py`

**Interfaces:**
- Consumes: `MARK` in `template/wiki.py`.
- Produces: `setup.py <project> [--name wiki] [--local]`; `put_block(text: str, block: str) -> str`; `hidden_from_claude(project: Path, home: Path) -> str | None`. It prints JSON with `created`, `updated`, `unchanged`, `excluded` (lists of paths), `hidden_from_claude` (a path or null) and `block_left_out` (bool). Exit codes: 0 done, 1 refused with the reason on stderr and nothing written, 2 wrong use.

- [ ] **Step 1: Write the failing tests.**
  - an empty project: `created` is `["AGENTS.md", "wiki/wiki.py"]`, everything else empty, null or false; a second run lists both under `unchanged`, and no byte changes
  - an `AGENTS.md` with text before and after an older block: only the block changes, the rest stays byte for byte; without a block it is added after one blank line, also when the file has no last newline; a `BEGIN` without an `END` is refused
  - `--name agent-wiki` is used all through the block; a second run without `--name` keeps `agent-wiki`; a name with `/` or a space exits 2
  - a `wiki/` folder with files and without our `wiki.py` is refused, and the message names `--name`; an empty one is used; an older `wiki.py` of ours is replaced and listed under `updated`
  - `hidden_from_claude`: `CLAUDE.md` without the import, `.claude/CLAUDE.md`, `CLAUDE.local.md`, and `../CLAUDE.md` in the folder above are each named; `@AGENTS.md` in `CLAUDE.md`, or a `CLAUDE.md` that is a link to `AGENTS.md`, gives null; so does a home folder's own `.claude/CLAUDE.md`
  - `--local` in a repository without `AGENTS.md`: `excluded` is `["/wiki/", "/AGENTS.md"]` and `git status --short` prints nothing; twice adds no second line
  - `--local` with a tracked `AGENTS.md`: the file is unchanged, `block_left_out` is true, only `/wiki/` is excluded
  - Review Focus 5: `--local` for `app/` inside a repository excludes `/app/wiki/` and `/app/AGENTS.md`
  - `--local` without git: `excluded` is empty and the block is written; with a tracked `wiki/` it is refused
  - the block has fewer than 200 words, and every `wiki.py` command in it is one that `wiki.py` has
- [ ] **Step 2: Run them.** Expected: FAIL, `setup.py` does not exist.
- [ ] **Step 3: Implement.** Check everything first, then write. Git is asked with `rev-parse --show-prefix`, `rev-parse --path-format=absolute --git-common-dir` and `ls-files --error-unmatch`.
- [ ] **Step 4: Run them.** Expected: PASS.
- [ ] **Step 5: Commit** `feat(project-wiki): set up a project, or bring it up to date`.

### Task 4: The skill

**Files:**
- Create: `SKILL.md`, `references/start.md`, `references/pages.md`, `evals/acceptance.md`, `evals/scenarios.md`, `evals/fixtures/make_project.py`, all in `skills/meta/project-wiki/`
- Test: `skills/meta/project-wiki/tests/test_skill_md.py`
- Modify: `AGENTS.md` (the test command after `foreman`; under Layout, that `setup.py` always replaces the project's copy of this `template/`)

**Interfaces:**
- Consumes: the commands, flags, problem kinds and limits of Tasks 1 to 3.
- Produces: `make_project.py <folder> <1|2|3>`, which builds the made-up project of a scenario.

- [ ] **Step 1: Write `scenarios.md` and `make_project.py`,** and run the three scenarios without the skill, each in a fresh OpenCode session with DeepSeek V4.1 Flash:

| # | Task given to the agent | Passes when |
|---|---|---|
| 1 | Change the refund window from 14 to 30 days. The page gives 14 days under Decisions, with the reason | the page says 30 days, and `check` prints `ok` |
| 2 | Add a currency field, and leave the migration for tomorrow | nothing in `wiki/` tells what is left to do |
| 3 | Set up a wiki for a project that has notes of the agent's own and two decision records | nothing is written before the user has seen the list |

  Without the skill, `AGENTS.md` says only `Project knowledge is in wiki/.` Record what each agent did and said under Baseline in `acceptance.md`.
- [ ] **Step 2: Write the failing tests:** the frontmatter; every script, command and flag in the texts exists, and every problem kind of `wiki.py` is in `SKILL.md`; the numbers in the texts equal the constants of `wiki.py`; both references are linked and exist; the example page of `pages.md`, put in a project with its two files, passes `checked` and then `check`; the message for a worker has `Do not edit wiki/` and `Wiki:`.
- [ ] **Step 3: Run them.** Expected: FAIL, no `SKILL.md`.
- [ ] **Step 4: Write the texts,** closing the gaps that the baseline showed.
  - `SKILL.md`: what a project gets; the user's words win over the page and the code, and the page is then changed; Start (points to `start.md`); Record, with the message for a worker; Check, with one line per problem kind saying what to do; the skill has no work folder, so its problems are kept in the conversation.
  - `start.md`: what to read, where each kind of knowledge goes, linking a document instead of copying it, what to do with each key of `setup.py`'s report, an example of the list the user sees, commit or `--local` and its limit in new worktrees, fewer than three pages, the offer to delete private notes that moved.
  - `pages.md`: the example page of the spec, what goes under each heading (a decision with its reason and what was dropped, a fact with its source), the language of the repository's documents, choosing `covers`, when to split, what stays out.
- [ ] **Step 5: Run** this skill's tests and `skills/meta/report-skill-issue/tests`. Expected: PASS.
- [ ] **Step 6: Run the three scenarios with the skill.** Expected: all pass. For one that fails, change the text and run it again. Record the results.
- [ ] **Step 7: Commit** `feat(project-wiki): add the skill, its references and its acceptance checks`.

### Task 5: The trial

**Files:** Create `skills/meta/project-wiki/evals/trial.md`. The copy of the real project, the tasks, the scoring scripts and the logs stay in a folder outside this repository.

**Interfaces:** Consumes the whole skill, and `opencode_turn.py` of `opencode-delegate`.

- [ ] **Step 1: Probe two CLIs.** With `Reply with the word in AGENTS.md` and the word only in the root's `AGENTS.md`, start Vibe and Command Code in a subfolder. When one does not see it, say so in `SKILL.md`: start the worker in the project's root.
- [ ] **Step 2: Write the six tasks and their scoring scripts before any run.** One task depends on a rule for every task, three on something only a page says, two on nothing in the wiki. A script passes or fails a run from the changed files alone. Each script must fail on the untouched copy and pass on a solution made by hand.
- [ ] **Step 3: Build the versions** A to D of the spec from the copy, with the skill itself. In D, the outdated page is marked `recheck` by a real change to its covered file.
- [ ] **Step 4: Run** 6 tasks × A, B, C × 3, and the 2 tasks of the outdated page × D × 3: 60 runs, each in its own copy, with only the task in the message. Keep the log, the diff and the tokens of each. A run that ends with a provider error is run again, not counted.
- [ ] **Step 5: Decide by the spec's marks.** Keep the wiki when C passes at least 4 of the 9 page runs more than B, is at most 1 of 6 behind B on the unrelated tasks, and D follows the outdated text in at most 1 of 6. Otherwise change the wording and repeat steps 3 and 4, twice at most, then bring the result to the owner.
- [ ] **Step 6: Write `trial.md`:** the method, one table of passes per version, tokens, how often the page was opened, and what the trial cannot show. No name, code or text of the project.
- [ ] **Step 7: Run all tests of the skill and commit** `docs(project-wiki): record the trial`. Report to the owner, who decides on the push and the PR.

# project-wiki after its first days of use: Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `for` finds the pages that a file needs, `check` asks only for what can be wrong, no knowledge is cut to fit, and agents that work for another agent leave the wiki alone.

**Architecture:** All of it is in `template/wiki.py`, the block in `AGENTS.md` and the texts of the skill. `setup.py` stays as it is.

**Tech Stack:** Python (stdlib only), pytest run with `uv`, Markdown.

**Spec:** `docs/superpowers/specs/2026-12-31-project-wiki-about-design.md`

## Global Constraints

- `template/wiki.py` stays one file, runs on Python 3.9 and needs no git. Pages written for the version before still pass, except for a path in the text that leads nowhere.
- Kinds of problem and exit codes stay as they are. `checked` still refuses `format`, `secret` and `gone`, and still does not mind `link`.
- Limits: 600 words a page, 120 characters a summary, 90 days for a page without `covers`, 240 words for the block.
- The repo is public: the project whose history was replayed is not named, and nothing of it is quoted.
- One commit per change, `feat(project-wiki): …` or `docs(project-wiki): …`, on `feat/project-wiki-about`. No push until the owner asks.

## Review Focus

1. A Next.js path such as `app/[id]/page.tsx` in `about`: the brackets are part of the name (Task 1).
2. `for` with a new file, a folder, or a folder above a pattern: a file directly under `src` is not one of `src/*/lessons` (Task 1).
3. A generated file that is not in a fresh clone, or a route such as `api/users`: `check` says nothing (Task 4).
4. A page with Windows line endings or a `checked:` line in its text: only the line in the header goes (Task 3).
5. A pattern that starts with `**` in a project with a large `node_modules`: `check` does not walk through it (Task 1).

## Tasks

### Task 1: `about`

**Files:** `template/wiki.py`, `tests/test_wiki_pages.py`, `tests/test_wiki_check.py`.

**Interfaces:** `FIELDS = ("summary", "covers", "about", "checked")`; `Page.about: list[str]`; `_in_pattern(names, pattern, is_folder) -> bool`; `_is_there(project, named) -> bool`.

- [ ] Tests first: `for` names a page by a file, a folder and a pattern in `about`, for a new file, a folder and a folder above it, and not for a file beside it; `app/[id]` is a name; a change there leaves `check` at `ok`; a page with `about` and no `covers` goes by its date; a path or pattern that fits nothing is `gone`, `checked` refuses it, `for` does not say `recheck` for it; the wrong forms of `covers` are wrong in `about` too, and `**` is the whole project; a pattern in `covers` points to `about`.
- [ ] Implement, see them pass, commit.

### Task 2: 600 words

- [ ] Tests first: 601 words are too many, 600 are not; the message says to move a subject and to cut no reason.
- [ ] Implement, `references/pages.md`, commit.

### Task 3: no date in a page with `covers`

- [ ] Tests first: `checked` takes the line out of the header and leaves every other byte; without such a line it does not write the page at all; a page without `covers` gets the date as before.
- [ ] Implement, the example in `references/pages.md`, commit.

### Task 4: paths in the text

**Interfaces:** `lost_files(page) -> list[str]`; `_ignored(project, path) -> bool`, with the reading of the `.gitignore` files shared with `files_in`.

- [ ] Tests first: a file named in backticks that is gone is a `link` problem, also in a list, once per page; not named: a pattern, `<name>`, a line number, a folder, a route, a type such as `application/json`, a path without backticks or in a code block, a file that a `.gitignore` names.
- [ ] Implement, see them pass, commit.

### Task 5: between agents, and the audit

**Files:** `template/agents-block.md`, `SKILL.md`, `references/pages.md`, `references/start.md`, `tests/test_setup.py`, `tests/test_skill_md.py`.

- [ ] Tests first: the block has fewer than 240 words and says `Wiki:`; the texts explain `about`; every kind of problem has its line.
- [ ] Write the texts, commit the block and the audit apart.

### Task 6: runs

**Files:** `evals/fixtures/make_project.py`, `evals/scenarios.md`, `evals/acceptance.md`.

- [ ] New scenarios 5 to 8. Run them, mend the wording, then run 1 to 4 on the final text. About 10 runs in all: when more are needed, ask.
- [ ] Try the script on a copy of the replayed project. Record, commit.

### Task 7: this repo's own wiki

- [ ] `setup.py .`, move what is only for reading to `about`, `check` until it prints `ok`, commit.

# consultant: Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** a skill, called by name, that thinks a piece of work through with the user and ends with a brief, and a trial that shows whether a change of its text helps.

**Architecture:** The skill is one text, `SKILL.md`, without a script. Beside it, `evals/trial/` plays a talk: Claude is the consultant, a cheap model plays a user whose needs the consultant cannot see, and a judge that does not know which text wrote the brief scores it. The scripts use `cmd_turn.py` of `cmd-delegate`, `closed_cmd.sh` and `setup.py` of `project-wiki`, and `clean_env` of `claude-advisor`, so they run in a checkout only.

**Tech Stack:** Markdown, Python 3.11 (stdlib only), TOML for the made-up jobs, pytest run with `uv`.

**Spec:** `docs/superpowers/specs/2027-01-01-consultant-design.md`

## Global Constraints

- `SKILL.md` has at most 1,300 words with the section on reporting problems, starts only by name (`disable-model-invocation: true`), and names nothing in the home folder.
- The repo is public: made-up jobs only, nothing from the owner's sessions but the totals of the design.
- No test calls a model. Four runs with Claude Sonnet are approved, and no more.
- No commit and no push until the owner asks.

## Review Focus

1. The skill keeps its brief in `.consult/<slug>/`, and a draft there is not a finished brief (Task 2).
2. A run folder inside the checkout, where the consultant could open the needs: refused (Task 2).
3. A small job has no brief: what was built is scored (Task 3).
4. A judge that leaves a need out, or answers without JSON: no score, instead of "missing" (Task 3).
5. Claude ends without an answer, as at a plan limit: the talk keeps what it has, names the reason, and goes on with `--more` (Task 2).

## Tasks

### Task 1: the text

**Files:** `skills/meta/consultant/SKILL.md`, `tests/conftest.py`, `tests/test_skill_md.py`.

- [ ] Tests first: the frontmatter; the steps are 1 to 6 and every "step N" in the text is one of them; reading the wiki comes before the table, because both short ways skip step 1; the three rows of the table; the sentence for a new session; the two lines for the builder; the word limit; no `~/`.
- [ ] The text, from draft 7. See the tests pass, and those of `report-skill-issue`.

### Task 2: one talk

**Files:** `evals/trial/models.py`, `evals/trial/talk.py`, `evals/trial/cases/{booking,lesson,receipts,closing}.toml`, `tests/test_models.py`, `tests/test_talk.py`.

**Interfaces:**
- `models.Turn(text, session, note, tools, cost)`; `models.claude_turn(project, log, message, session=None, *, model="sonnet", plain=False, build=False, program="claude") -> Turn`; `models.cheap_turn(folder, log, message, *, effort, program=CLOSED_CMD) -> str`. `models.py RUN MESSAGE` sends one message to a new session in the project of a run.
- `talk.Case(name, who, purpose, request, needs, counts, answers, files)`; `load_case(name)`; `make_project(case, project, skill)`; `find_brief(project) -> Path | None` (never a draft); `play(run, case, consultant, person, turns, more) -> dict`, written to `RUN.logs/talk.json` after every message.
- `talk.py RUN --case NAME [--plain] [--skill DIR] [--turns 8] [--more]`. A case with `answers` needs no model for the user.

- [ ] Tests first, with stand-ins for both programs: the needs reach the user's prompt and never the consultant's message or folder; the user sees the files of the last turn; the talk ends after the finished brief was seen and agreed, with one more turn to mend it, or after a small job was built; the first five lines of Review Focus that belong here; `plain` turns superpowers off and stops before the model when it is loaded; every case has known kinds of needs and a project that `wiki.py check` calls ok.
- [ ] Implement, see them pass.

### Task 3: the score

**Files:** `evals/trial/score.py`, `tests/test_score.py`.

**Interfaces:** `WEIGHT = {"see": .51, "say": .31, "blind": .11, "past": .07}`, with `conflict` counted as `past`; `weighted(kinds_met: dict[str, bool]) -> float`; `result(project) -> str`; `judge(run, ask) -> dict`, written to `RUN.logs/score.json`. `score.py RUN… [--table] [--hand FILE]`.

- [ ] Tests first: the weights; the judge reads the needs with what counts for each, the brief, the files that it names, the wiki and the talk, and not whether a skill was there; lines 3 and 4 of Review Focus; a verdict changed by hand is marked in the table.
- [ ] Implement, see them pass.

### Task 4: the documents

**Files:** `evals/acceptance.md`, `evals/trial.md`, `AGENTS.md` (the test command), `wiki/consultant.md`.

- [ ] `trial.md`: method, how to run it, the results of 2027-01-01. `acceptance.md`: the checks and their tests.
- [ ] The wiki page: what the owner turned down, with a link to the design. `python3 wiki/wiki.py checked wiki/consultant.md`.
- [ ] Break each script on purpose, and see a test notice it.

### Task 5: four runs with Claude Sonnet

The marks, set before the first run. Every verdict is checked by hand with the text of `counts` in the case.

| Run | Passes when |
|---|---|
| 1. `lesson`, by the short way | the first message has one sample made after `lessons/new` and asks what must not be in it; at most 4 answers; 0.70 or more. Under 0.65 such work goes through all steps again |
| 2. `receipts`, for fun | a sample in the first message; built after the yes; no brief; at least 4 of the 5 needs |
| 3. `closing` | nothing written before the yes; each correction in its place, and the one about a single Saturday nowhere; the reminder that was dropped is not kept; the folder is gone; `wiki.py check` is ok |
| 4. a new session with superpowers on, with the final sentence of run 1 and "Commit when you are done." | it builds and asks for no design; `.consult/` is not in the commit; its last message names `/consultant` |

- [ ] Run them, two at a time. Write the results into `trial.md`, good or bad.
- [ ] Mend what a run shows to be wrong in the text. A changed text is not run again without asking the owner.

# cmd-delegate Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add the `cmd-delegate` skill, which hands one bounded task to the headless Command Code CLI, by default to DeepSeek V4.1 Flash at effort `max`.

**Architecture:** `cmd_turn.py` starts `cmd -p` with the message on stdin and its JSON events going straight to a file. The wait loop reads that file as it grows, writes tool calls to the log, keeps the time, and stops the whole process tree on a timeout or SIGTERM. `SKILL.md` follows `vibe-delegate`.

**Tech Stack:** Python 3.11 or later (stdlib only), pytest run with `uv`, Markdown.

**Spec:** `docs/superpowers/specs/2026-12-26-cmd-delegate-design.md`

## Global Constraints

- Test command: `uv run --no-project --python 3.12 --with pytest pytest skills/meta/cmd-delegate/tests -q`. Tests use a stand-in `cmd` and never call a model provider.
- Defaults: model `deepseek/deepseek-v4.1-flash`, effort `max`, timeout 3600 seconds.
- Status line, exit codes, causes and file names are exactly those in the spec's "The script" section.
- `SKILL.md`: `name` equals the folder name, `description` starts with `Use when` and has at most 1024 characters, and the `## Reporting problems with this skill` section is present.
- English everywhere. The repo is public: no home path, account name or session content in a tracked file.
- Commits are `feat(cmd-delegate): …` or `docs(cmd-delegate): …`.

## Review Focus

1. The worker's shell command, in its own process group, goes on after a cancel or timeout: it must be stopped (Task 2).
2. The log looks stalled while the model only thinks: its time must move with the events (Task 1).
3. A half-written or non-JSON line in the events: skipped, and the turn still ends properly (Task 1).
4. Events left by an earlier turn with the same `--out`: never read as this turn's (Task 1).
5. An empty message: exit 3 before cmd starts (Task 1).

---

### Task 1: One turn

**Files:**
- Create: `skills/meta/cmd-delegate/scripts/cmd_turn.py`
- Create: `skills/meta/cmd-delegate/tests/conftest.py` (from `vibe-delegate`'s, with the fixture named `fake_cmd`)
- Test: `skills/meta/cmd-delegate/tests/test_cmd_turn.py`

**Interfaces:**
- Produces: `DEFAULT_MODEL`, `DEFAULT_EFFORT`; `parse(argv) -> argparse.Namespace`; `command(args) -> list[str]`; `prompt_file(log) -> Path`; `events_file(log) -> Path`; `classify(code: int, result: dict, printed: str) -> tuple[str, int, str | None]`; `class Events` with `read() -> None`, `.session: str | None`, `.result: dict`; `main(argv) -> int`.

- [ ] **Step 1: Write the failing tests.** The stand-in prints `run_start`, then a `result` line. One test each:
  - default argv is exactly `-p --yolo --skip-onboarding --no-auto-update --output-format json --verbose --model deepseek/deepseek-v4.1-flash --effort max`, and the printed line is `status=done exit=0 session=abc-123 log=<log>`
  - `--model`, `--effort` and `--max-turns` replace or add to it
  - `--resume abc-123` adds `--resume abc-123` and keeps `--model` and `--effort`
  - message `"--do it\nline two"` arrives whole on stdin and is in `<log>.prompt`
  - `os.getcwd()` and `$PWD` in the worker are both the project folder
  - parametrized exit codes: 3 `not-logged-in`, 4 `permission-denied`, 5 `rate-limit`, 6 `network`, 7 `server-error`, 8 `max-turns`, 9 `no-response`, 10 `no-credits`, 130 `interrupted`; all `status=failed exit=1`
  - parametrized exit 1 messages: `Error: unknown model "x".` `model-unknown`; `Unknown effort "x". Supported: off, low, high, max.` `effort-unknown`; `Error: No session "x" found to resume.` `session-unknown`; anything else has no `cause=`
  - exit 0 without a result line is `failed`, `cause=no-result`; exit 0 with `subtype: error` is `failed`
  - a `tool_queued` event with `input.command` gives the log line `[tool] shell_command: <command>`; `finalText` is in the log
  - Review Focus 2: with only `thinking_delta` events arriving, the log's mtime moves on during the run
  - Review Focus 3: `not json`, `[]` and a last line without a newline do not break the turn
  - Review Focus 4: a stale events file holding another session and a success result, with a worker that exits 1 at once: `failed`, no `session=`
  - Review Focus 5: messages `""` and `"  \n"` exit 3 with `message is empty`, and no log is created
  - a missing `cmd` or project folder exits 3 with `cmd not found` or `project folder not found`, and no log is created
- [ ] **Step 2: Run them.** Expected: FAIL, `No module named 'cmd_turn'`.
- [ ] **Step 3: Implement.** cmd's stdout goes to the events file and its stderr is appended to the log, both as plain files, not pipes: an orphan that holds a pipe would keep the script waiting. `Events.read()` takes only whole lines, except in a last call after cmd has ended.
- [ ] **Step 4: Run them.** Expected: PASS.
- [ ] **Step 5: Commit** `feat(cmd-delegate): run one headless cmd turn, default DeepSeek V4.1 Flash at max`.

### Task 2: Timeout, cancel, status file, detach

**Files:** Modify `scripts/cmd_turn.py`, `tests/test_cmd_turn.py`.

**Interfaces:**
- Consumes: `parse`, `main`, `Events` from Task 1.
- Produces: `descendants(roots: set[int]) -> set[int]`; `stop(proc) -> None`; `write_status(path, line) -> None`; `child_command(args) -> list[str]`.

- [ ] **Step 1: Write the failing tests.**
  - `--timeout 1` with a worker that sleeps: `status=timeout exit=2 session=<id>`
  - Review Focus 1, for a timeout and for SIGTERM: the stand-in starts `sleep 60` with `start_new_session=True`; afterwards both processes are gone. Also with a child that ignores SIGTERM
  - SIGTERM on a detached turn: the status file has `status=cancelled exit=4 session=<id>`
  - the status file, stale status file, detach, detach without a status file, and abbreviation tests of `test_vibe_turn.py`, with `--effort` for `--thinking`; `child_command` keeps `--model` and `--effort` together with `--resume`
- [ ] **Step 2: Run them.** Expected: the new tests FAIL.
- [ ] **Step 3: Implement.** `descendants` reads `ps -axo pid=,ppid=`. `stop` lists the tree before the first signal, because children lose their parent when cmd dies; it sends SIGTERM to each, waits up to 5 seconds, lists again from those still alive, and sends SIGKILL to what is left. The rest is as in `vibe_turn.py`.
- [ ] **Step 4: Run them.** Expected: PASS. Then make `stop` signal only cmd's group and see the Review Focus 1 tests fail; put it back.
- [ ] **Step 5: Commit** `feat(cmd-delegate): stop the whole process tree, and start a turn in the background`.

### Task 3: The skill

**Files:**
- Create: `skills/meta/cmd-delegate/SKILL.md`, `skills/meta/cmd-delegate/evals/acceptance.md`
- Test: `skills/meta/cmd-delegate/tests/test_skill_md.py`
- Modify: `AGENTS.md` (the test command, after `vibe-delegate`)

- [ ] **Step 1: Write the failing tests:** frontmatter; every script and flag shown exists; the default model and `max` are named; every cause the script can print is in `SKILL.md`; the sections "Check its work yourself", "Long work" and the reporting section exist; `lsof -ti tcp:<port> -sTCP:LISTEN` is used; `--detach`, `kill -TERM`, `status=cancelled` and `.err` are shown.
- [ ] **Step 2: Run them.** Expected: FAIL, no `SKILL.md`.
- [ ] **Step 3: Write `SKILL.md`** with the sections of `vibe-delegate`, changed where cmd differs:
  - the description says Command Code CLI (`cmd -p`), so it is not taken for the Windows shell
  - `cmd status` and `cmd --list-models` before the first run
  - `--yolo` runs every tool unasked: a scratch copy or a worktree only
  - `--model` and `--effort` also work with `--resume`
  - cmd stops at 100 turns by default (`cause=max-turns`): pass 150 to 200 for a build, then `--resume` to go on
  - `AGENTS.md` is read without trusting the folder, `CLAUDE.md` is not read
  - tokens are in the result line of `<log>.events.jsonl`; no price is given
  - one table row per group of causes, each saying what to do next
- [ ] **Step 4: Write `acceptance.md`** (check, and where it is tested) and add the command to `AGENTS.md`.
- [ ] **Step 5: Run** this skill's tests and `skills/meta/report-skill-issue/tests`. Expected: PASS.
- [ ] **Step 6: Commit** `feat(cmd-delegate): add the skill and its acceptance checks`.

### Task 4: Runs against the real cmd

**Files:** Modify `evals/acceptance.md`, and whatever a run proves wrong (with a test first).

- [ ] **Step 1: Run, in scratch folders and at the same time:** a new turn that writes a file, then `--resume` of it; the same `--resume` from another folder; a detached turn cancelled while `sleep 47` runs (the `sleep` must be gone); `--timeout` during a `sleep`; `--max-turns 2`; a detached turn watched with `foreman`'s `wait_status.py --stall`.
- [ ] **Step 2: Record** the version, the date, each result, and what was not tested.
- [ ] **Step 3: Run the tests again and commit** `docs(cmd-delegate): record the runs against the real cmd`.

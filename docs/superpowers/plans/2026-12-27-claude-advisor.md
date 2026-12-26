# claude-advisor Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A skill the user turns on in an OpenCode, Command Code or Vibe session, after which the working model asks Claude for read-only advice at fixed points, alone or beside `foreman`.

**Architecture:** `advise.py` is the only command. It reads the session through one reader per program (OpenCode, Command Code, Vibe), decides by pure rules whether and at which tier to ask, builds a masked and size-limited input, runs `claude -p` without write tools, checks who answered, and records the call.

**Tech Stack:** Python 3.11+ stdlib, git, pytest with stand-in `claude` and `opencode`.

**Spec:** `docs/superpowers/specs/2026-12-26-claude-advisor-design.md`

**Not in this plan:** the reader for Claude Code, and the trial. `history.py` is the seam: a reader only has to return a `Session`.

## Global Constraints

- Everything is in `skills/meta/claude-advisor/`. Stdlib only. Scripts put their own folder on `sys.path`.
- Tests never call a model or the network. Real runs need the owner's yes first.
- English in files; Conventional Commits with scope `claude-advisor`.
- Defaults: 5 consults, 1 `deep`; skip under 10 lines; call input 800 and output 1,500 characters; history 120,000; user message 10,000; diff 60,000; Claude stopped after 540 s; shell timeout 600,000 ms.
- Tiers: `quick` opus/medium, `standard` opus/high, `deep` opus/xhigh. Never Fable.
- Tests run with: `uv run --no-project --python 3.12 --with pytest pytest skills/meta/claude-advisor/tests -q` (called TEST below).

## Review Focus

- A project folder that is a subfolder of the repository, or a repository without a commit: the diff still works (Task 3).
- File names with spaces or Thai letters appear in the diff and the changed-file list unescaped (Task 3).
- `claude` prints an error and no result, or half a JSON line: a clear cause, no traceback, no consult counted (Task 5).
- An empty question on stdin: refused with `cause=no-question` before Claude is called (Task 6).
- The records file has a broken last line after a kill: the good lines still count (Task 2).

## Files

| File | Holds |
|---|---|
| `scripts/history.py` | `Session`, `Step`, shortening |
| `scripts/read_opencode.py` | export → `Session` |
| `scripts/find_session.py` | which program, which session; the marker |
| `scripts/read_cmd.py`, `scripts/read_vibe.py` | saved files → `Session` |
| `scripts/records.py` | config, records of a session |
| `scripts/rules.py` | pure decisions: lock, tier, skip, limits |
| `scripts/snapshot.py` | git snapshot and diff |
| `scripts/ask_claude.py` | environment, command, reading the stream |
| `scripts/secrets_scan.py` | copy from `report-skill-issue` |
| `scripts/advise.py` | command line, input, output |
| `references/brief.md` | the brief sent to Claude |
| `references/with-foreman.md` | the section for `foreman` jobs |
| `SKILL.md`, `evals/acceptance.md`, `tests/` | |

---

### Task 1: The session's history

**Files:** Create `scripts/history.py`, `scripts/read_opencode.py`, `tests/conftest.py`, `tests/test_history.py`

**Interfaces — Produces:**

```python
@dataclass(frozen=True)
class Step:
    kind: str            # "user" | "text" | "call"
    at: int              # ms since the epoch
    text: str = ""       # user or text
    name: str = ""       # call: tool name
    input: str = ""      # call: JSON
    output: str = ""     # call: output, or "ERROR: <message>"
    skills: tuple[str, ...] = ()   # user: ids of skills it loaded

@dataclass(frozen=True)
class Session:
    id: str; steps: tuple[Step, ...]; started_by_agent: bool

def cut_middle(text: str, limit: int) -> str      # keeps both ends, "… <n> characters left out …"
def render(steps, since: int, limits: Limits) -> str   # calls before `since` are one line each
@dataclass(frozen=True)
class Limits: call_in=800; call_out=1500; history=120_000; user=10_000
def read(session_id: str, opencode: str = "opencode") -> Session    # read_opencode.py; raises HistoryError
```

The export is `{"info": {...}, "messages": [...]}`. `info.parentID` set means started by an agent. Messages have `type` and `time.created`. `user`: `text`, optional `skills: [{"id"}]`. `assistant`: `content` parts: `text` (`text`), `reasoning` (dropped), `tool` (`name`, `state.input`, `state.content[].text`, or `state.error.message` when `state.status` is `error`; a running call has neither). Other types are ignored: `synthetic` is not the user.

- [ ] **Step 1: Write failing tests** in `test_history.py`, with a `fake_opencode` fixture as in `opencode-delegate/tests/conftest.py`:

```python
def test_reads_user_text_and_calls_without_reasoning(...)      # kinds == ["user", "text", "call"]; "secret thought" absent
def test_failed_call_keeps_its_error(...)                      # output == "ERROR: no such file"
def test_running_call_has_empty_output(...)
def test_loaded_skill_and_parent_are_read(...)                 # skills == ("claude-advisor",); started_by_agent is True
def test_synthetic_message_is_not_the_user(...)
def test_failed_export_raises_history_error(...)               # exit 1, and exit 0 with text that is not JSON
def test_cut_middle_keeps_both_ends(): r = cut_middle("a"*50 + "b"*50, 20); assert r[0] == "a" and r[-1] == "b" and "80" in r
def test_calls_before_since_are_one_line(...)
def test_over_the_limit_oldest_calls_shrink_first_and_no_step_is_lost(...)   # every tool name still present; newest call full
def test_when_one_line_each_does_not_fit_the_input_says_how_many_are_missing(...)  # "earlier steps left out"; every user message present
```

- [ ] **Step 2:** Run TEST. Expected: import errors.
- [ ] **Step 3:** Implement both files. One line for a call is its name plus the first 120 characters of its input.
- [ ] **Step 4:** Run TEST. Expected: pass.
- [ ] **Step 5:** Commit `feat(claude-advisor): read an OpenCode session's history`.

### Task 2: Config, records and rules

**Files:** Create `scripts/records.py`, `scripts/rules.py`, `tests/test_records.py`, `tests/test_rules.py`

**Interfaces — Consumes:** `Session`, `Step`. **Produces:**

```python
# records.py
@dataclass(frozen=True)
class Config: tiers: dict[str, tuple[str, str]]; max_calls=5; max_deep=1; skip_lines=10; deep_paths: tuple[str, ...]=(); limits: Limits; diff=60_000
def load_config(path: Path) -> Config           # missing file: defaults; unknown key or bad TOML: ConfigError naming it
def write_default_config(path: Path) -> bool    # False when the file exists
class Records:                                  # <root>/<session>/log.jsonl, one JSON object per line
    def __init__(self, root: Path, session_id: str)
    def add(self, kind: str, **fields) -> None  # kind: "on" | "limit" | "call"; adds at=<ms>
    def all(self) -> list[dict]                 # skips lines that are not JSON
    def save_advice(self, text: str) -> Path    # 001-<...>.md

# rules.py: no I/O
def turned_on(session: Session) -> bool
def limit_now(records: list[dict], config: Config) -> int
def may_raise(session: Session, records: list[dict]) -> bool
def is_follow_up(point: str, session: Session, records: list[dict]) -> bool
@dataclass(frozen=True)
class Decision: action: str; tier: str = ""; cause: str = ""    # action: "ask" | "skip" | "refuse"
def decide(point, asked_tier: str | None, session, records, config, changed: list[str] | None, lines: int | None) -> Decision
def proposal(parts: int) -> int
```

A `call` record has `point tier verdict status` plus Task 6's fields. Only `status="done"` counts.

- [ ] **Step 1: Write failing tests**

```python
# lock
loaded, or named in a user message -> True; named only in the model's own text -> False; started_by_agent -> False
# limit
def test_limit(): 5 by default; "12" sets 12; "+5" after it gives 17
def test_raise_is_free_before_the_first_call_and_needs_a_newer_user_message_after(...)
def test_one_raise_per_user_message(...)
# decide (each its own test)
first plan / done / stuck -> ask standard
plan or done after `change` of the same point, no user message since -> ask quick
stuck after `change` -> ask deep; with max_deep used -> ask standard
call after a follow-up -> ask standard
user message after `change` -> ask standard
done with changed=["src/auth/login.ts"], deep_paths=("auth",) -> ask deep; "src/authors.ts" -> ask standard
done after `go`, lines=9 -> skip; lines=10 -> ask; lines=9 under deep_paths -> ask; lines=9 with asked_tier -> ask; lines=None -> ask
first done with lines=1 -> ask
asked_tier="deep" with max_deep used -> ask standard
one call left: plan and stuck -> refuse "limit"; done -> ask. none left: done -> refuse "limit"
limit 0 -> refuse "limit"; failed calls are not counted
def test_proposal(): assert [proposal(n) for n in (1, 2, 3, 6)] == [4, 5, 6, 10]
# records
def test_broken_last_line_is_skipped(...)
def test_setup_never_overwrites(...)
def test_unknown_config_key_is_named(...)
```

- [ ] **Step 2:** Run TEST. Expected: import errors.
- [ ] **Step 3:** Implement. A `deep_paths` name matches a whole path component. A call record's `follow_up` field tells `is_follow_up` that a review has had its one follow-up.
- [ ] **Step 4:** Run TEST. Expected: pass.
- [ ] **Step 5:** Commit `feat(claude-advisor): decide when and at which tier to ask`.

### Task 3: Snapshot and diff

**Files:** Create `scripts/snapshot.py`, `tests/test_snapshot.py`

**Interfaces — Produces:**

```python
SECRET_FILES = (".env*", "*.pem", "*.key")
LOCK_FILES = ("pnpm-lock.yaml", "package-lock.json", "yarn.lock", "uv.lock", "Cargo.lock", "poetry.lock")
def top_folder(folder: Path) -> Path | None          # None without git
def take(top: Path) -> str                            # tree id of the files as they are now
def start_tree(top: Path) -> str                      # HEAD's tree, or the empty tree without a commit
def changed(top, old: str, new: str) -> list[str]
def line_count(top, old, new) -> int                  # added + removed; a binary file counts 1
def diff(top, old, new, limit: int) -> str            # lock files and files past the limit are named, not shown
```

- [ ] **Step 1: Write failing tests** with real git in `tmp_path`:

```python
def test_sees_committed_uncommitted_and_new_files(...)
def test_secret_files_are_in_neither_diff_nor_objects(...)      # .env, api/.env.local, a.pem; `git grep` in the tree finds no marker
def test_staging_area_is_unchanged(...)                          # `git status --porcelain` and the bytes of .git/index
def test_repository_without_a_commit(...)
def test_from_a_subfolder_the_whole_repository_is_seen(...)
def test_names_with_spaces_and_thai_letters(...)                 # "บันทึก งาน.md" in changed()
def test_big_file_is_named_and_later_small_file_still_shown(...)
def test_no_git_gives_none(...)
```

- [ ] **Step 2:** Run TEST. Expected: import error.
- [ ] **Step 3:** Implement. `take`: copy the index to a temporary file, set `GIT_INDEX_FILE`, `git add -A` with `:(exclude,glob)**/<name>` for each secret name, remove tracked secret files from that index with `git rm --cached --ignore-unmatch`, then `git write-tree`. Use `-c core.quotePath=false` and `-z`.
- [ ] **Step 4:** Run TEST. Expected: pass.
- [ ] **Step 5:** Commit `feat(claude-advisor): diff everything since the last review`.

### Task 4: Masking

**Files:** Create `scripts/secrets_scan.py` (byte copy of `skills/meta/report-skill-issue/scripts/secrets_scan.py`), `tests/test_secrets_copy.py`

- [ ] **Step 1:** Write `test_copy_is_the_same`: the bytes of both files are equal.
- [ ] **Step 2:** Run TEST. Expected: file not found.
- [ ] **Step 3:** Copy the file.
- [ ] **Step 4:** Run TEST. Expected: pass.
- [ ] **Step 5:** Commit `feat(claude-advisor): mask secrets with the report-skill-issue scanner`.

### Task 5: Asking Claude

**Files:** Create `scripts/ask_claude.py`, `tests/test_ask_claude.py`

**Interfaces — Produces:**

```python
@dataclass(frozen=True)
class Answer:
    status: str                      # "done" | "failed" | "timeout"
    exit: int; cause: str = ""; verdict: str = ""; points: tuple[dict, ...] = ()
    model: str = ""; tokens: dict = {}; cost: float = 0.0; seconds: float = 0.0; note: str = ""   # note: reset time or limit warning
def clean_env(environ: Mapping[str, str]) -> dict[str, str]
def command(claude: str, model: str, effort: str) -> list[str]
def ask(text: str, folder: Path, model: str, effort: str, claude="claude", timeout=540, environ=os.environ) -> Answer
```

`command` returns exactly: `-p --restricted --strict-mcp-config --tools Read,Grep,Glob --settings <json> --permission-prompts none --no-session-persistence --output-format stream-json --verbose --json-schema <json> --model <m> --effort <e>`. The deny rules are `Read(**/.env)`, `Read(**/.env.*)`, `Read(**/*.pem)`, `Read(**/*.key)`. The schema: `verdict` one of `go|change|stop`; `points`, at most 5, each with `problem`, `check` and optional `file`, `line`; `verdict` and `points` required.

The stream is one JSON object per line: `system`/`init` has `tools`; `assistant` has `message.model`; `rate_limit_event` has `rate_limit_info` (`status`, `utilization`, `resetsAt`, all optional but the first); `result` has `is_error`, `result`, `structured_output`, `usage`, `total_cost_usd`.

- [ ] **Step 1: Write failing tests** with a stand-in `claude` that prints given lines:

```python
def test_clean_env_keeps_only_two(...)   # ANTHROPIC_API_KEY, ANTHROPIC_BASE_URL, CLAUDECODE, CLAUDE_CODE_USE_BEDROCK gone; CLAUDE_CONFIG_DIR, CLAUDE_CODE_OAUTH_TOKEN, HOME, PATH stay
def test_command_is_exact(...)
def test_done(...)                       # verdict, points, model, cost; the text arrived on stdin; cwd is folder
def test_other_model_answered(...)       # message.model "deepseek-flash" -> failed, wrong-model, no points
def test_unexpected_tool(...)            # init tools has "Bash" -> failed, wrong-tools. Read, Grep, Glob, StructuredOutput, DeferredToolPlaceholder are fine
def test_usage_limit_keeps_the_reset_time(...)   # "You've hit your session limit · resets 3:45pm" -> usage-limit, note has "3:45pm"
def test_not_logged_in(...)              # "Not logged in · Please run /login"
def test_claude_not_found(...)
def test_error_without_a_result_or_half_a_line(...)   # failed, cause "no-answer"
def test_timeout_stops_the_child_too(...)             # stand-in starts a sleep; after timeout=1 neither process is alive
def test_limit_warning_is_noted(...)                  # allowed_warning, utilization 0.9 -> note has "90%"
```

- [ ] **Step 2:** Run TEST. Expected: import error.
- [ ] **Step 3:** Implement. Start in a new session and stop the process group. An alias (`opus`) matches a model id that contains it and starts with `claude-`; a full id must be equal.
- [ ] **Step 4:** Run TEST. Expected: pass.
- [ ] **Step 5:** Commit `feat(claude-advisor): ask Claude read-only and check who answered`.

### Task 6: The command

**Files:** Create `scripts/advise.py`, `references/brief.md`, `tests/test_advise.py`

**Interfaces — Consumes:** everything above. **Produces:** the command line of the spec, plus `--config`, `--records`, `--claude`, `--opencode` for tests. Exit 0 for `done` and `skipped`, 1 for `failed` and `timeout`, 2 for wrong arguments.

Input order: brief, `AGENTS.md`, `CLAUDE.md` (left out when it only imports `AGENTS.md`), history, diff, earlier advice, point and question. A `quick` consult has no history or diff from before the last review. Everything after the brief goes through `scrub`.

A `call` record: `point tier model effort verdict status cause follow_up tree tokens cost seconds advice`. `tree` is the snapshot, kept for the next diff; only a finished `done` moves the diff's start.

- [ ] **Step 1: Write failing tests** that run `advise.py` as a subprocess with stand-ins:

```python
def test_on_confirms(...)            # "advisor on, 0/5 used" and the next point; --limit 12 gives 0/12
def test_not_turned_on_never_starts_claude(...)   # the stand-in's call log stays empty
def test_no_session_id(...)          # cause=no-session
def test_empty_question(...)         # cause=no-question, Claude not started
def test_plan_end_to_end(...)        # advice, then status=done exit=0 point=plan tier=standard verdict=change calls=1/5 advice=<path>, then "Next:"
def test_first_consult_records_the_start_when_on_was_forgotten(...)
def test_input_order_and_masking(...)  # stdin seen by the stand-in: order as above; an sk-ant- key is masked
def test_done_covers_only_what_changed_since_the_last_done(...)
def test_quick_sends_no_old_history(...)
def test_small_edit_after_go_is_skipped(...)      # status=skipped, calls unchanged
def test_failure_is_not_counted(...)              # calls=0/5, exit 1, "not reviewed"
def test_without_git(...)            # diff=none in the status line
def test_raise_without_a_new_user_message_is_refused(...)
def test_summary(...)                # points with verdicts, skipped, failed, limit changes, files changed after the last review
def test_waiting_line_comes_before_the_answer(...)  # "Change no file until the answer is here"
def test_the_sent_input_is_not_kept(...)          # no file under --records holds the history's marker
```

- [ ] **Step 2:** Run TEST. Expected: failures.
- [ ] **Step 3:** Write `references/brief.md` from the spec's "The brief for Claude" and the three rows of "What Claude judges", then `advise.py`.
- [ ] **Step 4:** Run TEST. Expected: pass.
- [ ] **Step 5:** Commit `feat(claude-advisor): add the advise command`.

### Task 7: The skill

**Files:** Create `SKILL.md`, `references/with-foreman.md`, `evals/acceptance.md`, `tests/test_skill_md.py`. Modify `AGENTS.md` (test list).

- [ ] **Step 1: Write failing tests**

```python
def test_only_the_user_starts_it(): # frontmatter has disable-model-invocation: true, name: claude-advisor; description says the user starts it
def test_every_flag_named_exists(): # flags in the code blocks that call advise.py are in advise.py --help
def test_linked_files_exist()
def test_command_uses_a_quoted_heredoc_and_600000()
def test_foreman_page_names_only_real_foreman_files()   # brief.md, progress.md and the state `blocked` occur in skills/meta/foreman
def test_agents_md_lists_the_test_command()
```

- [ ] **Step 2:** Run TEST. Expected: failures.
- [ ] **Step 3:** Write `SKILL.md`, under 120 lines, in this order: what it is and when it pays (long tasks; not when Opus leads; history and diff go to Anthropic); turn on and confirm; the three points; the command; after the advice; the number of consults; causes; the final report; with `foreman` (one line and the link); the reporting section from `AGENTS.md`, with the list kept in the conversation. `with-foreman.md` is the spec's "With `foreman`" as instructions. `evals/acceptance.md` holds the first real consult and the trial from the spec, not run yet.
- [ ] **Step 4:** Run TEST, `pytest skills/meta/report-skill-issue/tests -q` the same way, and `python3 wiki/wiki.py check`. Expected: all pass.
- [ ] **Step 5:** Commit `feat(claude-advisor): add the skill`.

### Task 8: In the real OpenCode, with a stand-in model

- [ ] **Step 1:** In an isolated OpenCode (own XDG folders and port, only the provider `stub/fake`, free models off), have the stand-in model run `--on`, `plan` and `done` through the skill, with the stand-in `claude`.
- [ ] **Step 2:** Check: `calls=2/5`; the input held the session's user message and the new file's diff; without the user's mention the answer is `cause=not-turned-on`.
- [ ] **Step 3:** Stop what was started. Check that the owner's own OpenCode service and history are unchanged.
- [ ] **Step 4:** Fix what was found, test first, and commit.

### Task 9: Probe Command Code and Vibe

No product code. It settles what Tasks 10 and 11 build on. Use isolated settings folders and a local stand-in model; if a program cannot be pointed at a stand-in, stop and ask the owner before any real model run.

- [ ] **Step 1:** For each program, have the stand-in model run a shell command that prints a random word, then a second one that searches the program's history folder for the word (`~/.commandcode/projects/`, `~/.vibe/logs/session/`). Record: is the word there in the same turn, and in which file?
- [ ] **Step 2:** Record how a skill called by the user looks in the history, on the screen and headless; whether `disable-model-invocation: true` hides it; how a session started by an agent is marked; how long a shell command may run, and the option that extends it.
- [ ] **Step 3:** Save a small made-up history of the same shape for each in `tests/fixtures/`, with no real content. Put the findings in the spec's table "Which programs can lead". Commit `docs(claude-advisor): record how Command Code and Vibe save a session`.
- [ ] **Step 4:** If the word is not there in the same turn, drop that program: skip its task, let it end in `cause=no-session`, and tell the owner.

### Task 10: Finding the session by a marker, and Command Code

**Files:** Create `scripts/find_session.py`, `scripts/read_cmd.py`, `tests/test_find_session.py`, `tests/test_read_cmd.py`. Modify `scripts/advise.py`, `SKILL.md`.

**Interfaces — Produces:**

```python
# find_session.py
def new_marker() -> str                                     # "advisor-" + 16 hex characters
def find(environ, project: Path, home: Path, records_root: Path) -> Session   # raises HistoryError
# read_cmd.py and read_vibe.py
def candidates(home: Path, project: Path) -> list[Path]     # this project's sessions, newest first
def read(path: Path) -> Session
```

`OPENCODE_SESSION_ID` wins. Otherwise `--on` prints the marker and keeps it by project in the records root, and the next call takes the one candidate that holds it. The lock is checked at that call, since `--on` cannot see the session yet.

In Command Code's file, lines have `type`: `session` (`id`, `cwd`), `message` (`timestamp`, `message.role`, `message.content[]` of `text`, `thinking`, `tool_use` with `id`, `name`, `input`, and `tool_result` with `tool_use_id`, `content[].text`), `compaction` (ignored). A user message that holds only `tool_result` is not the user.

- [ ] **Step 1: Write failing tests**

```python
def test_opencode_id_wins(...)
def test_marker_finds_the_right_one_of_two_sessions_in_one_project(...)
def test_two_sessions_turned_on_in_one_project_keep_their_own_marker(...)
def test_no_marker_yet_or_none_found_is_no_session(...)       # the text says to run --on first
def test_session_of_another_project_is_never_taken(...)
def test_cmd_history(...)                                     # kinds, call joined with its result, no thinking
def test_cmd_tool_result_is_not_the_user(...)
def test_half_written_last_line_is_ignored(...)
def test_plan_end_to_end_in_cmd(...)                          # as Task 6, from the fixture
```

- [ ] **Step 2:** Run TEST. Expected: import errors.
- [ ] **Step 3:** Implement. Several markers can be kept for one project; a call matches the marker whose session was written to last.
- [ ] **Step 4:** Run TEST. Expected: pass.
- [ ] **Step 5:** Commit `feat(claude-advisor): work in Command Code`.

### Task 11: Vibe

**Files:** Create `scripts/read_vibe.py`, `tests/test_read_vibe.py`. Modify `scripts/find_session.py`, `SKILL.md`.

Vibe saves a folder per session: `meta.json` (`session_id`, `parent_session_id`, `environment.working_directory`) and `journal/*.jsonl` in numbered files. The reader takes user messages from `core_input` whose `payload.input.command.type` is `user_message`; model text and calls come from the records that Task 9's fixture shows.

- [ ] **Step 1: Write failing tests**

```python
def test_vibe_history_across_two_journal_files_in_order(...)
def test_vibe_parent_session_means_started_by_agent(...)
def test_vibe_repeated_context_is_not_read_twice(...)         # action_intent repeats earlier messages
def test_plan_end_to_end_in_vibe(...)
```

- [ ] **Step 2:** Run TEST. Expected: import error.
- [ ] **Step 3:** Implement. `SKILL.md` says that in Vibe the model may see the skill, and that only the user starts it.
- [ ] **Step 4:** Run TEST. Expected: pass.
- [ ] **Step 5:** Commit `feat(claude-advisor): work in Vibe`.

### Task 12: Both programs for real, with the stand-in model

- [ ] **Step 1:** Repeat Task 8's Steps 1 to 3 in Command Code and in Vibe, isolated as in Task 9.
- [ ] **Step 2:** Fix what was found, test first, and commit.
- [ ] **Step 3:** Run every test of this skill and of `report-skill-issue`, then one fresh review of the whole branch.
- [ ] **Step 4:** Ask the owner for the one real consult.

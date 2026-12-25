# cmd-delegate: design

Status: approved by the owner on 2026-12-26.

## Intent

An agent can hand a bounded task to the Command Code CLI (`cmd -p`) as a headless worker, the way `vibe-delegate` and `opencode-delegate` do for their CLIs. The default worker is DeepSeek V4.1 Flash at effort `max`.

## Goals

- One script, `scripts/cmd_turn.py`, runs one turn and prints one status line in the format of `vibe_turn.py`, so `foreman` and its `wait_status.py` work with it unchanged.
- A failed turn names its cause, so the caller knows whether to log in, wait, raise a limit or fix a name.
- When a turn is cancelled or times out, nothing the worker was running goes on.

## Non-goals

- No change to `vibe-delegate`, `opencode-delegate` or `foreman`.
- No cost limit: `cmd` reports tokens, not a price, and has no price flag.
- No `--trust`: `cmd` saves the approval for good, and it is not needed to read `AGENTS.md`.

## What was measured (cmd 1.100.3, macOS, 2026-12-26)

| Finding | Consequence |
|---|---|
| `--model deepseek/deepseek-v4.1-flash --effort max` works; the model takes `off, low, high, max` | These are the defaults |
| `--resume <id>` works together with `--model` and `--effort` | Send both on every turn, new or resumed |
| The prompt is read from stdin when no query is given; a message that starts with `-` arrives whole | The message goes in `<log>.prompt`, which is cmd's stdin |
| `--output-format json` prints one event per line. The first, `run_start`, holds `sessionId`; the last is `type: result` with `subtype`, `usage`, `finalText` | The session id is known even for a cancelled turn, which prints no result |
| A turn cap gives exit 8, `subtype: max_turns`; an unknown model, effort or session gives exit 1 and a message | Causes come from the exit code, then from the message |
| There is no time limit flag | The script keeps the time |
| A shell command runs in its own process group. After SIGTERM to cmd's group, `sleep 47` was still running | Stop the whole process tree, not the group, and find jobs that left the tree by a mark in their environment |
| A background server does not hold cmd open, and outlives a turn that ends normally | `SKILL.md` says to look for it by its listening socket |
| `AGENTS.md` is read in a folder cmd does not know | Nothing to pass |

Documented by Command Code, not measured: headless mode blocks file writes and shell commands without `--yolo`; exit 3 not logged in, 4 permission denied, 5 rate limit, 6 network, 7 server error, 9 no response, 10 no credits.

## Approaches

1. **A script of its own beside the two siblings (picked).** Same shape and status line. It repeats some code, but each skill is installed alone, so they cannot share a module.
2. **`SKILL.md` only.** Less to maintain, but no time limit, and no dependable cancel or background start.
3. **One script for all three CLIs.** No repeated code, but it means rebuilding two skills that work.

## Decided by the owner

The `cmd` CLI, and DeepSeek V4.1 Flash at `max`. The owner approved the name `cmd-delegate`, `--yolo`, the options below, and events kept apart from the log. Work is on a branch, with no push or PR until the owner asks.

## The script

`cmd_turn.py --out LOG [--dir PROJECT] [--resume ID] [--model ID] [--effort LEVEL] [--max-turns N] [--timeout 3600] [--status-file FILE] [--detach] [--cmd PATH] MESSAGE`

- **Status line:** `status=<done|failed|timeout|cancelled> exit=<n> [cause=<cause>] [session=<id>] log=<path>`. Exit codes: 0 done, 1 failed, 2 timeout, 3 could not start, 4 cancelled.
- **Causes:** `not-logged-in`, `permission-denied`, `rate-limit`, `network`, `server-error`, `max-turns`, `no-response`, `no-credits`, `interrupted`, `model-unknown`, `effort-unknown`, `session-unknown`, `no-result` (exit 0 without a result line), `not-started` (the system cannot run cmd, exit 3), `script-error` (the script itself broke, and stopped cmd).
- **Files:** `<log>.prompt` is the message; `<log>.events.jsonl` is cmd's stdout; `<log>` has cmd's stderr, one line per tool call, the final answer, and the status line.
- **A live log:** the log's age must show that the worker is alive, because `wait_status.py --stall` reads it. Whenever the events file grows, the log's time is updated, also while the model only thinks.

## Left to the builder

Function names, test layout, and the wording of `SKILL.md`, which follows `vibe-delegate`.

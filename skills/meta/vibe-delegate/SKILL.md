---
name: vibe-delegate
description: Use when a bounded task could be handed to the Mistral Vibe CLI (`vibe -p`) as a headless worker, for example to build or test something with a cheaper model such as DeepSeek V4.1 Flash, to run another skill against a real model, or to split off separable work; also when a `vibe` turn needs a session to continue, a time limit, or a model alias that vibe rejects as unknown.
---

# Vibe delegate

Vibe is a coding agent you can drive from the command line (`vibe -p`). You give it one bounded task in a project folder, it works alone, and you check what it did. You stay the judge: its report is a claim, not evidence.

All paths below are relative to this skill's base directory, written `<skill>/…`.

## Hand it a task, or keep it

Hand over a task that is bounded, that you can check with a command you run yourself (tests, a build, a file that must exist), and that is cheap to redo. Running another skill against a real model to see whether it holds up is a good fit.

Keep a decision that belongs to the user, anything outside the project folder, a push or a merge, anything with secrets, and anything destructive. The script runs vibe with `--auto-approve`, which runs every tool call without asking, so use it only in a folder where everything vibe can do is acceptable: a scratch copy or a worktree, never the user's only copy.

## Before the first run

- `vibe --version`, then `vibe --help` for any flag not named here. The CLI changes between versions; this was checked on 3.1.5.
- A model is an alias from `~/.vibe/config.toml` (its `models` list) or from vibe's catalog. The script's default is `deepseek-v4-1-flash-1017` (DeepSeek V4.1 Flash) with thinking `max`. If vibe says `Unknown model`, its message lists the aliases that exist: pass one with `--model`, or add the default to the user's `models` list.
- Thinking levels: `off`, `low`, `medium`, `high`, `xhigh`, `max`, or a level the model lists.

## One turn

```bash
python3 <skill>/scripts/vibe_turn.py --dir <project> --out <log> \
  [--resume <session-id>] [--model <alias>] [--thinking <level>] [--max-turns <n>] [--max-price <usd>] \
  [--timeout 3600] [--status-file <file>] [--detach] "<message>"
```

It runs `vibe -p` in `<project>` with `--auto-approve`, writes everything vibe prints to `<log>`, and prints one line: `status=<done|failed|timeout|cancelled> exit=<n> [cause=<cause>] [session=<id>] log=<path>`.

- **The session id is vibe's, not yours.** A new turn prints `session=<id>`. Send every follow-up turn with `--resume <id>`. vibe rejects `--model` and `--thinking` on a resumed session (`--model only applies to a new session`), so the script leaves them out when you pass `--resume`; the session keeps the model it started with.
- **The message goes in a file** (`<log>.prompt`), so a message that starts with `-` or runs long is safe. vibe's export (`export.json` with the outcome, token usage and cost, plus the session journal) is in `<log>.export/`.
- **Exit codes:** 0 finished, 1 vibe failed, 2 timed out, 3 could not start (no `vibe`, no such folder), 4 cancelled.
- **`cause`:** `cause=model-unknown` means the alias does not exist and nothing was done; read the log for the aliases that do. `cause=outcome-<name>` is any other outcome vibe reports besides `finished`, such as a turn, token or price limit you set: the work may be partly done, so read the files.
- **`--timeout`** is the turn's time limit, given to vibe as `--time-limit` so it writes its export and stops. The script stops vibe and what it started 30 seconds later if it still runs. `--max-turns` and `--max-price` stop a worker that loops.
- **Background jobs:** vibe exits by itself when its work is done, so a turn does not hang on a preview server. A server the worker detached itself (`nohup … &`, `setsid`) can outlive the turn, so check `lsof -ti tcp:<port> -sTCP:LISTEN` afterwards and stop what you find (without `-sTCP:LISTEN`, lsof also lists every process connected to that port, such as another worker reading the page, and a `kill` stops them too).
- **`--dir`:** becomes vibe's `--workdir`, and the process also starts there.
- **Long turns:** start with `--detach --status-file <file>`. The call returns at once with `started status-file=… log=… pid=…`, and the turn runs on in its own session. The status file gets the `status=…` line when the turn ends, in one step, so it either does not exist or is whole. Nothing else tells you, so do not count on the harness to wake you: read the status file yourself, or wait on it with the `foreman` skill's `wait_status.py` if that skill is installed. Use one status file per turn. The log is created empty at once, so its age says when the turn began, and a child that crashes leaves its traceback in `<status-file>.err`. `kill -TERM <pid>` cancels the turn: vibe and what it started stop, and the file says `status=cancelled exit=4`.

## Two rounds: plan, then build

1. Ask for a plan only, with no files written. Read it and correct it.
2. Send "approved, build it" with your corrections, with `--resume <id>` from the first turn.

A cheaper model does much better with a plan you corrected than with a task it plans and builds in one go.

## The message

It has none of your context. State the goal, the files and folders it may touch, what "done" is as a command it can run, and what it must not do. Vibe reads the project's `AGENTS.md`, so a rule that every task needs can live there. To let it use a skill, check in the log that it read the skill's `SKILL.md`.

## Check its work yourself

- Run the build, the tests or the check, and open the output. A worker that says it looked at everything may have missed something.
- `<log>.export/export.json` gives the outcome, steps, token usage and cost; the session journal beside it shows the commands it ran.
- The log's last lines are vibe's own answer: read them, then verify them.

## When it goes wrong

| Symptom | Cause | Fix |
|---|---|---|
| `status=failed … cause=model-unknown` | The alias is not in `~/.vibe/config.toml` or the catalog | Use an alias from the log's list, or add the model to `models` |
| `Error: --model only applies to a new session` | `--model` or `--thinking` sent with `--resume` | Use `vibe_turn.py`: it omits them on `--resume` |
| `status=timeout` | The turn used its whole `--timeout` | The work may be partly done: read the files, then `--resume` with a narrower task |
| `status=failed … cause=outcome-<name>` | A limit you set (`--max-turns`, `--max-price`) or another stop reason | The work may be partly done: read the files before you send the task again |
| A page or a check shows another project's content | An earlier run's server still holds the port | `lsof -ti tcp:<port> -sTCP:LISTEN` before you start; stop what you find |
| Files changed outside the task's folder | It ran in the user's only copy | Run in a scratch copy or a worktree |
| It says "done" and the result is wrong | Nobody ran the check | Check it yourself, then send the failure back with `--resume` |

## Reporting problems with this skill

When something in this skill goes wrong or does not fit (a script error, a flag that changed, a brief that misled a subagent, a limit or rule that did not fit real content), append one line to a list you keep in the conversation as soon as you see it:

`- <bug|improvement|docs> · <what happened> · <where: the script, brief or rule> · <stage>`

A subagent's `Skill problem:` line goes in too. At the end of the run, if any line has no ` → ` mark yet, offer once to report them with the `report-skill-issue` skill, or at once if a problem stops the run. Then mark each line the offer covered: ` → <issue URL>` once reported, or ` → not reported (<date>)` if the user declined or dropped it. A marked line is never offered again. If `report-skill-issue` is not installed, list the unmarked lines in your final report instead.

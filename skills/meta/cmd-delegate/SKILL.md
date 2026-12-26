---
name: cmd-delegate
description: Use when a bounded task could be handed to the Command Code CLI (`cmd -p`, from commandcode.ai, not the Windows shell) as a headless worker, for example to build or test something with a cheaper model such as DeepSeek V4.1 Flash, to run another skill against a real model, or to split off separable work; also when a `cmd -p` turn needs a time limit, a session to continue or a clean cancel, or ends with an exit code nobody can explain.
---

# Cmd delegate

Command Code is a coding agent you can drive from the command line (`cmd -p`). You give it one bounded task in a project folder, it works alone, and you check what it did. You stay the judge: its report is a claim, not evidence.

All paths below are relative to this skill's base directory, written `<skill>/…`.

## Hand it a task, or keep it

Hand over a task that is bounded, that you can check with a command you run yourself (tests, a build, a file that must exist), and that is cheap to redo. Running another skill against a real model to see whether it holds up is a good fit.

Keep a decision that belongs to the user, anything outside the project folder, a push or a merge, anything with secrets, and anything destructive. The script runs cmd with `--yolo`, because a headless cmd may not write files or run shell commands without it. That runs every tool call without asking, so use it only in a folder where everything cmd can do is acceptable: a scratch copy or a worktree, never the user's only copy. Do not put the copy inside the folder it was copied from.

## Before the first run

- `cmd --version`, then `cmd --help` for any flag not named here. The CLI changes between versions; this was checked on 1.100.3.
- `cmd status` says whether the user is logged in. If not, ask them to run `cmd login`.
- The default model is `deepseek/deepseek-v4.1-flash` (DeepSeek V4.1 Flash) at effort `max`. The id has no date and follows the latest release, DeepSeek-V4.1-Flash-1214 on 2026-12-26. `cmd --list-models` lists the other ids for `--model`.
- The default model takes the efforts `off`, `low`, `high` and `max`. Another model can take others: a wrong one is refused with the list of right ones, and nothing is done.

## One turn

```bash
python3 <skill>/scripts/cmd_turn.py --dir <project> --out <log> \
  [--resume <session-id>] [--model <id>] [--effort <level>] [--max-turns <n>] \
  [--timeout 3600] [--status-file <file>] [--detach] -- "<message>"
```

It prints one line: `status=<done|failed|timeout|cancelled> exit=<n> [cause=<cause>] [session=<id>] log=<path>`. Keep `<log>` outside the project, or the worker finds it there.

- **Exit codes:** 0 finished, 1 cmd failed, 2 timed out, 3 could not start (no `cmd`, one that does not run, no such folder, an empty message), 4 cancelled. For `cause`, see "When it goes wrong".
- **Follow-up turns:** pass the printed id as `--resume <id>`, with the same `--dir`: a session is found only from the folder it began in. The script sends the model and the effort on every turn, so repeat `--model` and `--effort` if you changed them.
- **`<log>`** has cmd's own messages, one `[tool]` line per tool call, the answer and the status line. Its age tells a slow worker from a stalled one: it moves on also while the model only thinks. `<log>.events.jsonl` has every event, and `<log>.prompt` the message.
- **`--max-turns`:** cmd stops at 100 turns if you do not pass it. Pass 150 to 200 for a build. There is no price limit; this and `--timeout` are what stop a worker that loops.
- **`--timeout`** is kept by the script, because cmd has no time limit. On a timeout or a cancel, cmd and the commands it was running are stopped, and so are jobs a shell started with `&`. One kind can go on, on macOS: such a job made only of system programs, for example a loop of `sleep` in `sh`. If the worker may have started one, look for it with `ps`.
- **Servers:** a server the worker left running does not hold up the turn, and goes on after it. Check `lsof -ti tcp:<port> -sTCP:LISTEN` afterwards and stop what you find (without `-sTCP:LISTEN`, lsof also lists every process connected to that port, and a `kill` stops them too).
- **Long turns:** start with `--detach --status-file <file>`. The call returns at once with `started status-file=… log=… pid=…`. The status file gets the `status=…` line when the turn ends, in one step, so it either does not exist or is whole. Nothing else tells you: read the status file yourself, or wait on it with the `foreman` skill's `wait_status.py` if that skill is installed. Use one log and one status file per turn. A child that crashes leaves its traceback in `<status-file>.err`. `kill -TERM <pid>` cancels the turn, and the file then says `status=cancelled exit=4`.

## Two rounds: plan, then build

1. Ask for a plan only, with no other file written, and say "write the plan once, completely, and stop". Read it and correct it.
2. Send "approved, build it" with your corrections, with `--resume <id>` from the first turn.

A cheaper model does much better with a plan you corrected than with a task it plans and builds in one go.

## Long work

A session's context grows with every step. Split long work: give each stage its own turn (build, then check and fix), each ending at a file or a command you can check. Start a stage as a new session whose message names the files to read, not with `--resume` of a session that is already large.

A turn whose log has not changed for about 20 minutes is stalled. Cancel it with `kill -TERM <pid>`, read the files, and send what is left in a new session.

## The message

It has none of your context. State the goal, the files and folders it may touch, what "done" is as a command it can run, and what it must not do. Cmd reads the project's `AGENTS.md`, also in a new scratch copy, but not `CLAUDE.md`: put the rules from there in the message. To let it use a skill, name the skill's `SKILL.md`, and check in the log that it read the file.

## Check its work yourself

- Run the build, the tests or the check, and open the output. A worker that says it looked at everything may have missed something.
- The `[tool]` lines in the log show the commands it ran. The last line of `<log>.events.jsonl` has the token usage; cmd gives no price.
- The log ends with cmd's own answer: read it, then verify it.

## When it goes wrong

A failed, stopped or cancelled turn may have done part of the work: read the files before you send the task again.

| `cause` or symptom | Meaning | Fix |
|---|---|---|
| `model-unknown`, `effort-unknown` | The name is wrong, and nothing was done | Take a model from `cmd --list-models`, or an effort from the log's list |
| `session-unknown` | No such session in this folder, and nothing was done | Use the `--dir` of the first turn, or start a new session |
| `not-logged-in`, `no-credits` | The account cannot run the model | Stop and tell the user: only they can log in (`cmd login`) or add credits |
| `rate-limit`, `network`, `server-error` | The service failed, at any point of the turn | Wait about a minute, then `--resume` with "continue". If that fails too, start a new session that names the files that exist |
| `max-turns` | The turn used all its turns | `--resume` with "continue" and a higher `--max-turns`, or a narrower task |
| `no-response`, `no-result` | The model gave no answer, or cmd ended without reporting one | Read the log and the files, then send the task once more |
| `permission-denied` | cmd refused a tool in spite of `--yolo` | Read in the log which one, and change the task or ask the user |
| `interrupted` | Something other than the script stopped cmd | Send it again with `--resume` |
| `not-started` | The system could not run the `cmd` file, and nothing was done | Read the error on stderr (`<status-file>.err` when detached); `cmd --version` shows whether the install works |
| `script-error` | `cmd_turn.py` itself broke, and it stopped cmd | Read the traceback on stderr (`<status-file>.err` when detached), then send the rest with `--resume`. Report it (last section) |
| `status=failed` with no cause | Any other error | Read the end of the log |
| `status=timeout` | The turn used its whole `--timeout` | `--resume` with a narrower task |
| A page or a check shows another project's content | An earlier run's server still holds the port | `lsof -ti tcp:<port> -sTCP:LISTEN` before you start; stop what you find |
| It says "done" and the result is wrong | Nobody ran the check | Check it yourself, then send the failure back with `--resume` |

## Reporting problems with this skill

When something in this skill goes wrong or does not fit (a script error, a flag that changed, a brief that misled a subagent, a limit or rule that did not fit real content), append one line to a list you keep in the conversation as soon as you see it:

`- <bug|improvement|docs> · <what happened> · <where: the script, brief or rule> · <stage>`

A subagent's `Skill problem:` line goes in too. At the end of the run, if any line has no ` → ` mark yet, offer once to report them with the `report-skill-issue` skill, or at once if a problem stops the run. Then mark each line the offer covered: ` → <issue URL>` once reported, or ` → not reported (<date>)` if the user declined or dropped it. A marked line is never offered again. If `report-skill-issue` is not installed, list the unmarked lines in your final report instead.

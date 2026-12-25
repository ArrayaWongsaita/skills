# Acceptance checks

What `cmd-delegate` must do, and where each check is tested. Python tests are in `tests/` and use a stand-in `cmd` script, so they never call a model.

```bash
uv run --no-project --python 3.12 --with pytest pytest skills/meta/cmd-delegate/tests -q
```

| # | Check | Tested in |
|---|---|---|
| 1 | The frontmatter `name` is the folder name, the description starts with "Use when" and names Command Code and `cmd -p`; `SKILL.md` has the reporting section | `test_skill_md.py` |
| 2 | The usage block in `SKILL.md` shows exactly the flags the script takes (but `--cmd`) | `test_skill_md.py` |
| 3 | A new turn runs `cmd -p --yolo … --model deepseek/deepseek-v4.1-flash --effort max` in the project folder, with `$PWD` set to it; `--model`, `--effort` and `--max-turns` replace or add to that | `test_cmd_turn.py`, `test_skill_md.py` |
| 4 | `--resume <id>` sends the session together with the model and the effort | `test_cmd_turn.py` |
| 5 | The message arrives whole on stdin, also when it starts with `-`; an empty one exits 3 | `test_cmd_turn.py` |
| 6 | The session id is printed, also for a turn that ended without a result line; events left by an earlier turn are never read | `test_cmd_turn.py` |
| 7 | Every documented exit code, and an unknown model, effort or session, gives its `cause`; exit 0 without a success result is a failure; every cause has a row in `SKILL.md` | `test_cmd_turn.py`, `test_skill_md.py` |
| 8 | The log has cmd's messages, the tool calls, the answer and the status line, and stays fresh while the model only thinks; lines that are not events are skipped | `test_cmd_turn.py` |
| 9 | A timeout (exit 2), SIGTERM, SIGINT or SIGHUP (`status=cancelled exit=4`) stops cmd and a command in a process group of its own, also one that ignores SIGTERM, and jobs whose shell has ended; under `nohup` a hangup is ignored; a turn that ends by itself leaves its jobs running | `test_cmd_turn.py` |
| 10 | A missing `cmd` or project folder exits 3 before any process starts | `test_cmd_turn.py` |
| 10b | A `cmd` that cannot start gives `exit=3 cause=not-started`; when the script itself breaks, cmd is stopped and the status is `cause=script-error`; both reach the status file. Half an emoji in an event, or a log removed during the turn, does not break it | `test_cmd_turn.py` |
| 11 | The status file is written in one step, and one from an earlier turn is gone while the next runs | `test_cmd_turn.py` |
| 12 | `--detach` returns at once, needs `--status-file`, and passes every other argument on | `test_cmd_turn.py` |
| 13 | `SKILL.md` says where the worker may run, to check the work itself, how to split long work, and how to find a leftover server | `test_skill_md.py` |

The tests were also run against a deliberate break: stopping only cmd and not its process tree fails check 9. The checks for jobs whose shell has ended, a script that breaks, and a `cmd` that cannot start were each seen to fail before the fix.

## Runs against the real cmd (1.100.3, macOS, manual, 2026-12-26)

All with the defaults, DeepSeek V4.1 Flash at `max`, in scratch folders.

1. A new turn whose message starts with `-` created a file: `status=done exit=0 session=<uuid>`. `--resume <uuid>` from the same folder answered from the earlier context, with the same session id.
2. `--resume` of a session from another folder: `status=failed exit=1 cause=session-unknown`.
3. A detached turn was cancelled with `kill -TERM` while its `sleep 471` was seen running: `status=cancelled exit=4 session=<uuid>`, the `sleep` was gone, and the file it would have made did not exist. Before the script stopped the whole tree, a probe that signalled only cmd's process group left such a `sleep` running.
4. `--timeout 25` on a `sleep 472`: `status=timeout exit=2 session=<uuid>`, and the `sleep` was gone.
5. `--max-turns 2` on a longer task: `status=failed exit=1 cause=max-turns`, with the first file written.
6. `foreman`'s `wait_status.py --stall 30` on the detached turn said `running log-age=0s`, then returned the status line once the turn was cancelled.
7. A server started as a background task (run with `cmd -p` itself): cmd exited 0 after 27 seconds, and the server still held its port.
8. `AGENTS.md` in a new folder was followed (run with `cmd -p` itself).
9. After the review: the worker started a server with `nohup … &`, whose parent was then pid 1. `kill -TERM` on the turn gave `status=cancelled exit=4`, and nothing listened on the port. In an earlier try the turn ended by itself first, and the server went on, as `SKILL.md` says.
10. Not tested: the causes for login, credits, rate limit, network, server and permission, which follow the exit codes in Command Code's documentation; other models, other cmd versions, Linux; an agent using the skill on its own.

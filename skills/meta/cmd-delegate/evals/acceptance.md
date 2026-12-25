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
| 9 | A timeout (exit 2), SIGTERM or SIGINT (`status=cancelled exit=4`) stops cmd and a command in a process group of its own, also one that ignores SIGTERM | `test_cmd_turn.py` |
| 10 | A missing `cmd` or project folder exits 3 before any process starts | `test_cmd_turn.py` |
| 11 | The status file is written in one step, and one from an earlier turn is gone while the next runs | `test_cmd_turn.py` |
| 12 | `--detach` returns at once, needs `--status-file`, and passes every other argument on | `test_cmd_turn.py` |
| 13 | `SKILL.md` says where the worker may run, to check the work itself, how to split long work, and how to find a leftover server | `test_skill_md.py` |

The tests were also run against a deliberate break: stopping only cmd and not its process tree fails check 9.

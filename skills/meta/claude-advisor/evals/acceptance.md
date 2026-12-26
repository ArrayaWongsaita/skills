# Acceptance checks

What `claude-advisor` must do, and where each check is tested. The tests use stand-ins for `claude` and the agent programs and never call a model.

```bash
uv run --no-project --python 3.12 --with pytest pytest skills/meta/claude-advisor/tests -q
```

| # | Check | Tested in |
|---|---|---|
| 1 | Claude is not called unless a user message in this session loaded or named the skill, and never in a session an agent started | `test_rules.py`, `test_advise.py` |
| 2 | Claude gets only Read, Grep and Glob, no API key and no other provider's address; an answer from another model or with other tools is thrown away | `test_ask_claude.py` |
| 3 | The input holds the user's words, the history, the diff since the last `done` (committed, uncommitted and new files) and the question, with secrets masked and within the size limits | `test_history.py`, `test_snapshot.py`, `test_advise.py` |
| 4 | The staging area is not touched and what was sent is not kept | `test_snapshot.py`, `test_advise.py` |
| 5 | The script picks the tier, gives a review one follow-up, skips small edits after a `go` and keeps the last consult for `done` | `test_rules.py` |
| 6 | After the first consult, a raise needs a new message from the user | `test_rules.py`, `test_advise.py` |
| 7 | A failure has a cause, is not counted, and is reported as "not reviewed" | `test_ask_claude.py`, `test_advise.py` |
| 8 | A timeout or a stop also stops Claude | `test_ask_claude.py`, `test_advise.py` |
| 9 | In Vibe the session is found by the word `--on` printed, in Command Code by the id in `COMMANDCODE_SCRATCHPAD`; an older session, another project's or a worker's is never used | `test_find_session.py`, `test_advise.py` |

## With real models

The owner approves these runs before the first one. The plan of the trial, and when to merge, is in "The trial" of the [design](../../../../docs/superpowers/specs/2026-12-26-claude-advisor-design.md).

Done on 2026-12-27, on a made-up task of two files:

- **OpenCode 2.6.6 with DeepSeek V4.1 Flash, and one real consult** (`done`, Opus, medium): the plan login works with `--restricted`, Claude had only Read, Glob, Grep and the tool for its answer, and the verdict was `go` with no points. It took 8 seconds and about 24,500 input tokens, which the CLI prices at $0.12. The warning about the plan's limit was printed but not passed on by the model, so it is now in the summary too.
- **Command Code 1.100.3 with DeepSeek V4.1 Flash, and a stand-in for `claude`**: `/claude-advisor` in `cmd -p` turned the skill on, the marker was found in the same turn, and `plan` and `done` both ran.

- **Command Code again, after the session is found by its id** (stand-in for `claude`): the advisor answered while a second `cmd` worked in the same project; "add 5 more" worked in the first step of a resumed session; on the interactive screen, `/new` gave a session with its own count and history.

Still open:

1. Four long tasks, with and without the skill.
2. One `foreman` job of two or three units.
3. Turning it on in an interactive Vibe session, and Vibe with a second `vibe` in the same project: the newest session wins there, so the advisor may answer `no-session`.
4. A real consult from inside Command Code.

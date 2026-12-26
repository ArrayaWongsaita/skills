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
| 9 | In Command Code and Vibe the session is found by the word `--on` printed; an older session, another project's or a worker's is never used | `test_find_session.py`, `test_advise.py` |

## With real models: not run yet

The owner approves these runs before the first one. The plan of the trial, and when to merge, is in "The trial" of the [design](../../../../docs/superpowers/specs/2026-12-26-claude-advisor-design.md).

0. Command Code with the owner's login: it does not start without one, so it was never run here, not even with a stand-in model. Check that the word is in the history in the same turn and that `/claude-advisor` turns the skill on.
1. One consult from inside OpenCode with a stand-in model leading. It shows whether the plan login works with `--restricted`, how long a consult takes, and how much of the limits it uses.
2. Four long tasks, with and without the skill.
3. One `foreman` job of two or three units.

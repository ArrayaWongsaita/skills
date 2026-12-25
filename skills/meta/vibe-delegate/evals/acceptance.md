# Acceptance checks

What `vibe-delegate` must do, and where each check is tested. Python tests are in `tests/` and use a stand-in `vibe` script, so they never call a model.

```bash
uv run --no-project --python 3.12 --with pytest pytest skills/meta/vibe-delegate/tests -q
```

| # | Check | Tested in |
|---|---|---|
| 1 | The frontmatter `name` is the folder name, the description starts with "Use when" and names `vibe`; `SKILL.md` has the reporting section | `test_skill_md.py` |
| 2 | Every script and flag that `SKILL.md` shows exists in `vibe_turn.py` | `test_skill_md.py` |
| 3 | A new turn runs `vibe --auto-approve --prompt-file … --output-dir … --time-limit …` in the project folder with `--model deepseek-v4-1-flash-1017 --thinking max`; `--model`, `--thinking`, `--max-turns` and `--max-price` replace or add to that; `SKILL.md` names the default | `test_vibe_turn.py`, `test_skill_md.py` |
| 4 | `--resume <id>` sends the session and no `--model` or `--thinking`, which vibe rejects on a resumed session | `test_vibe_turn.py`, `test_skill_md.py` |
| 5 | The message is passed in `<log>.prompt`, so a message starting with `-` or spanning lines arrives whole | `test_vibe_turn.py` |
| 6 | The session id is read from vibe's `export.json` and printed as `session=<id>`; an export left by an earlier turn is never read | `test_vibe_turn.py` |
| 7 | `outcome=finished` is `done`, `deadline` is `timeout` (exit 2), an unknown model is `failed` with `cause=model-unknown`, any other outcome is `failed` with `cause=outcome-<name>`, a crash without an export fails by its exit code | `test_vibe_turn.py` |
| 8 | A turn that does not end within `--timeout` plus the backstop is stopped with its process group and exits 2 | `test_vibe_turn.py` |
| 9 | A missing `vibe` or project folder exits 3 with a message, before any process starts | `test_vibe_turn.py` |
| 10 | With `--status-file`, the status line is also written to the file in one step; a file from an earlier turn is removed when the next starts | `test_vibe_turn.py` |
| 11 | `--detach` returns at once with `started status-file=… log=… pid=…`, needs `--status-file`, and the child is built from parsed arguments | `test_vibe_turn.py` |
| 12 | SIGTERM stops vibe and what it started, writes `status=cancelled exit=4`, and `SKILL.md` shows `--detach`, the status file, `kill -TERM` and `.err` | `test_vibe_turn.py`, `test_skill_md.py` |
| 13 | `SKILL.md` says to check the work itself, and to find a leftover server by its listening socket | `test_skill_md.py` |
| 14 | `--trust` reaches vibe only when it is passed, on new, resumed and detached turns; `SKILL.md` says `AGENTS.md` is read only in a trusted folder | `test_vibe_turn.py`, `test_skill_md.py` |
| 15 | `SKILL.md` covers a provider failure (new session, not `--resume`), turn limits for the two rounds, long work and a stalled turn, and Turbopack with a linked `node_modules` | `test_skill_md.py` |

## Runs against the real vibe (3.1.5, manual, 2026-11-30)

1. A new turn with the defaults created a file and printed `status=done exit=0 session=<uuid>`.
2. `--resume <uuid>` on the same session answered from the earlier context (`status=done`, same session id).
3. `vibe --resume … --model …` fails with `--model only applies to a new session` and `outcome=usage_error` in the export; an unknown alias fails with `Unknown model: … Available: …`. Both are `exit 1`.
4. `--time-limit 15` on a `sleep 60` task ended with vibe exit 3 and `outcome=deadline`.
5. A task that starts a server with `nohup`: vibe exited on its own (`outcome=finished`), with no hang.
6. Not tested: other models, other vibe versions, a turn cancelled with SIGTERM against the real vibe.

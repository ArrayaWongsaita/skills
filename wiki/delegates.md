---
summary: The scripts that run OpenCode, Vibe and Command Code as headless workers, and how each stops a turn
covers: [skills/meta/opencode-delegate/scripts/opencode_turn.py, skills/meta/vibe-delegate/scripts/vibe_turn.py, skills/meta/cmd-delegate/scripts/cmd_turn.py]
about: [skills/meta/*-delegate]
---
## Decisions
- Three scripts that repeat some code, and no shared module: each skill is installed alone. See "Approaches" in the [cmd-delegate design](../docs/superpowers/specs/2026-12-26-cmd-delegate-design.md).

## Pitfalls
- Stopping the process group is not enough for `cmd`: it runs each shell command in a group of its own, so `cmd_turn.py` stops the whole process tree. Do not simplify it to the `killpg` of the other two scripts.
- `vibe_turn.py` stops only the process group, and a cancel was never tried against the real Vibe. Before you rely on it, cancel a turn while its `sleep` runs and see whether the `sleep` is gone. For OpenCode 2.4.1 this was tried and works.

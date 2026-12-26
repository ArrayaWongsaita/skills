---
summary: The project-wiki skill: changing the block for AGENTS.md, and what is known about search in a wiki
covers: [skills/meta/project-wiki/template/agents-block.md, skills/meta/project-wiki/template/wiki.py, skills/meta/project-wiki/scripts/setup.py]
checked: 2026-12-26
---
## Rules
- After every change of the block's wording, run the [scenarios](../skills/meta/project-wiki/evals/scenarios.md) again. The unit tests do not notice what a wording makes agents do: one version made them write unfinished work into the wiki in 3 of 4 runs.

## Facts
- If the wiki ever gets a search: SQLite FTS5 with `unicode61` or `porter unicode61` found 0 of 5 Thai words, with `trigram` 5 of 5 (tried on 2026-12-26).
- Do not cite arXiv 2605.18490 for "a wiki gives better supported citations": its version 3 withdrew that claim after an error in its scorer was corrected (<https://arxiv.org/abs/2605.18490>).

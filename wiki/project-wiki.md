---
summary: The project-wiki skill: changing the block, why a header has two lists, what is known about search in a wiki
about: [skills/meta/project-wiki]
checked: 2026-12-31
---
## Rules
- After every change of the block's wording, run the [scenarios](../skills/meta/project-wiki/evals/scenarios.md) again. The unit tests do not notice what a wording makes agents do: one version made them write unfinished work into the wiki in 3 of 4 runs.

## Decisions
- A header has two lists, `covers` with an alarm and `about` without. Quieter rules for one list were tried on the history of a real project and dropped: "Approaches to the first change" in the [design of 2026-12-31](../docs/superpowers/specs/2026-12-31-project-wiki-about-design.md).

## Facts
- If the wiki ever gets a search: SQLite FTS5 with `unicode61` or `porter unicode61` found 0 of 5 Thai words, with `trigram` 5 of 5 (tried on 2026-12-26).
- Do not cite arXiv 2605.18490 for "a wiki gives better supported citations": its version 3 withdrew that claim after an error in its scorer was corrected (<https://arxiv.org/abs/2605.18490>).

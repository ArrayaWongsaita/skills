---
summary: The project-wiki skill: changing the block or the output of wiki.py, how to try a wording, how the search works
about: [skills/meta/project-wiki]
checked: 2027-01-01
---
## Rules
- After every change of the block's wording, or of what `wiki.py` prints, run the [bench](../skills/meta/project-wiki/evals/bench.md) on Haiku and the [scenarios](../skills/meta/project-wiki/evals/scenarios.md) again. The unit tests do not notice what a wording makes agents do: one version made them write unfinished work into the wiki in 3 of 4 runs.

## Decisions
- A header has two lists, `covers` with an alarm and `about` without. Quieter rules for one list were tried on the history of a real project and dropped: "Approaches to the first change" in the [design of 2026-12-31](../docs/superpowers/specs/2026-12-31-project-wiki-about-design.md).
- `for` ranks single lines in plain Python, without an index, a model or a service. Thai is cut into pieces of three letters: with SQLite FTS5, `unicode61` and `porter unicode61` found 0 of 5 Thai words and `trigram` 5 of 5 (tried on 2026-12-26).
- Before you try to make `for` or `check` better, read "Approaches to the first change" and "Tried and dropped" in the [design of 2027-01-01](../docs/superpowers/specs/2027-01-01-project-wiki-for-agents-design.md): embeddings, more words, a second search, hooks and the change beside the page are there, with the reason or what each brought. `skills/meta/project-wiki/evals/bench/search.py` measures the search in ten seconds, without a model.
- The rule on how code should read is offered to the user in the owner's words and does not stand in the block, so that each project can change it: change 9 in the same design.
- The set-up also offers six rules for a server with a database, and one on which work a cheaper model gets. New projects are started with Claude, and DeepSeek helps after that (the owner, 2027-01-01), so both have to find these rules in the project before the first code. They are here and not in `arch-core`, because every new project gets a wiki and not every one gets the architecture. Dropped: a page of the wiki for them, because a page is only read when a task is about it.

## Pitfalls
- An agent passes over what it shall do when that is the last sentence of a paragraph on something else. The offer of that rule came in 0 of 3 updates, and as a numbered step of its own in 4 of 4.
- The example list in `start.md` is copied, also where it does not fit: one agent offered the rule about comments in a project where nobody had asked for it. What has to come word for word needs that said: "the rule on which work it gets" was told in the agent's own words, without the half that matters.
- An agent that hands out work passes the block's words on as an order. "Say so in your message, and write the pages yourself" made 9 of 12 tell their worker to write the pages. A sentence for the one who hands out work has to name who does what.
- A judge of model runs that looks for words lets wrong answers through: one passed messages that told the worker to write the pages. Try a new judge on wrong answers first, in `skills/meta/project-wiki/evals/bench/answers.py`, and read some of the runs that it passed.

## Facts
- `claude -p` reads neither `AGENTS.md` nor `CLAUDE.md` in a folder that nobody has trusted, and does not say so (tried on 2027-01-01 with 2.1.358). `skills/meta/project-wiki/evals/fixtures/claude_run.py` puts the text into the first message instead.
- Do not cite arXiv 2605.18490 for "a wiki gives better supported citations": its version 3 withdrew that claim after an error in its scorer was corrected (<https://arxiv.org/abs/2605.18490>).

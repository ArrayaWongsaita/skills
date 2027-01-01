---
summary: Trying a skill on a real model: what the agent gets to read, and how a judge of the runs goes wrong
about: [skills/meta/project-wiki, "skills/*/*/evals"]
checked: 2027-01-01
---
## Pitfalls
- A judge of model runs that looks for words lets wrong answers through: one passed messages that told the worker to write the pages. Try a new judge on wrong answers first, in `skills/meta/project-wiki/evals/bench/answers.py`, and read some of the runs that it passed.

## Facts
- `claude -p` reads neither `AGENTS.md` nor `CLAUDE.md` in a folder that nobody has trusted, and does not say so (tried on 2027-01-01 with 2.1.358). `skills/meta/project-wiki/evals/fixtures/claude_run.py` puts the text into the first message instead.

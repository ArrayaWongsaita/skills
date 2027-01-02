---
summary: Skills that are gone (arch-*, consultant, readable-code), why, and how new projects start without them
about: [docs/superpowers]
checked: 2027-01-01
---
## Decisions
- No architecture skills. `arch-core`, `arch-domain`, `arch-application`, `arch-prisma`, `arch-nestjs`, `arch-nextjs` and their contract were removed on 2027-01-01, because the owner no longer uses them. Their last version is at commit b674310.
- New projects are started with Claude, and DeepSeek helps after that (the owner, 2027-01-01). The short rules that `project-wiki` offers are enough for Claude, as the next line shows. What a project gives up without the architecture skills is the one layout for all.
- The trial of the architecture skills against short instructions, on 2027-01-01: a booking server was built from nothing nine times, and every build passed the hidden tests. Claude Opus did as well with one sentence and six points as with five of the skills (one build each). DeepSeek (two builds each) did so only on top of the project that `arch-core` prepared: without it, its tests noticed 76 % of the planted faults, and 94 % with the skills.
- No skill for readable code. `readable-code` was removed on 2027-01-01: in trials of its redesign on general TypeScript, one sentence in the request, "Write code that is short, easy to read, and says what it means.", saved 61 % (DeepSeek) and 78 % (Claude) of the lines that the skill saved, and Claude needed 47 % more tokens with the skill. Dropped: the redesign, on the branch `feat/readable-code-redesign` (PR #95).
- No skill for interviews about requirements. `consultant` was removed on 2027-01-01, because the owner does not use it. Its last version is at commit b674310, with the trials in `evals/trial.md` of that version.
- No pages with the owner's wishes in the home folder, and no rule in a global `CLAUDE.md`: the owner works on several machines and decides differently from project to project. This and the other ways that were dropped: "Approaches" in the [consultant design](../docs/superpowers/specs/2027-01-01-consultant-design.md).

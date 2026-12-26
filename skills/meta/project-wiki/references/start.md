# Starting a wiki

## 1. Read, and write nothing

- `AGENTS.md` and `CLAUDE.md` at every level of the project.
- Its documents: the README, `docs/`, decision records, a glossary, an architecture contract.
- Your own private notes about this project. Claude Code keeps them in `~/.claude/projects/<path of the project, with dashes>/memory/`.

Open code only to see which files a note is about, and whether the note is still true. A note is a claim from the past: a decision may have been reversed, and a "pending" may have been merged.

## 2. Sort

Give each thing one place, by the table "What goes where" in `SKILL.md`. Personal is what says something about the user and not about the project: a name, a habit, when they answer. When in doubt about one thing, put it in the list as a question.

Group what is left into pages, one for each part of the project. With fewer than three pages to write, do not make a wiki: propose only the rules for `AGENTS.md`, and say why. Make one all the same when the user asked for it.

## 3. Show one list, and wait

This is the only round of questions, so everything you need is in it. Say which secret you leave out, never what it is. End your turn after the list.

```
This is what I would write. Nothing is written yet.

AGENTS.md, for every task
- No comments that only repeat the code

wiki/payment.md, about src/payment/webhook.ts and src/payment/refund.ts
- Pitfall: the same event can arrive twice
- Decision: a webhook and not polling. Links to docs/adr/0004

wiki/stock.md, about src/stock.ts
- Pitfall: reserve a piece before payment, not after

Left out
- PR #12 waits for review: work status
- When you answer messages: personal
- The staging password: a secret

Questions
1. The repository is public. Commit the wiki, or keep it on this computer only? My proposal: …
2. CLAUDE.md hides AGENTS.md from Claude Code. May I add the line `@AGENTS.md` to it?
```

- **Commit or not:** ask when the repository is public or is handed to others, such as students, or when you cannot tell. Otherwise the wiki is committed with the project. A wiki that is kept out of git (`--local`) does not follow into a new worktree or clone, and other people's agents never see it.
- **`CLAUDE.md`:** Claude Code reads `AGENTS.md` only when no `CLAUDE.md` is in the project or above it. Ask when one is there and does not import `AGENTS.md`.

## 4. After the answer

1. Run `python3 <skill>/scripts/setup.py <project>`, with `--local` when the user wants the wiki on this computer only, and with `--name agent-wiki` when the project already has another `wiki` folder. It prints a report:

   | In the report | What to do |
   |---|---|
   | `created`, `updated` | Nothing. `AGENTS.md` got the block; its other text is as it was |
   | `hidden_from_claude` | With the user's yes, add the line `@AGENTS.md` to the file it names. When that file is above the project, make a `CLAUDE.md` in the project that holds only this line. Never make a `CLAUDE.local.md` |
   | `excluded` | The lines that keep the wiki out of git, in `.git/info/exclude`. To share the wiki later, delete them and run `setup.py` again |
   | `block_left_out` | Git tracks `AGENTS.md`, so a local wiki is not mentioned there and no agent will look for it. Ask the user: share the wiki after all, or tell each agent about it themselves |

   When it refuses, it says why and has written nothing.
2. Write the rules in `AGENTS.md`, outside the block.
3. Write the pages as `pages.md` says. Compare each with its files, then run `python3 wiki/wiki.py checked <page>`.
4. Run `python3 wiki/wiki.py check` until it prints `ok`.

## 5. Report

Say which pages there are and what was left out. Then offer once to delete the private notes that moved, by name: two copies drift apart. Delete them only after a yes, and leave the notes that did not move.

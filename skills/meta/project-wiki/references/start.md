# Starting a wiki

## 1. Read, and write nothing

- `AGENTS.md` and `CLAUDE.md` at every level of the project.
- Its documents: the README, `docs/`, decision records, a glossary, an architecture contract.
- Your own private notes about this project. Claude Code keeps them in `~/.claude/projects/<path of the project, with dashes>/memory/`.

Open code only to see which files a note is about, and whether the note is still true. A note is a claim from the past: a decision may have been reversed, and a "pending" may have been merged.

## 2. Sort

Give each thing one place, by the table "What goes where" in `SKILL.md`. Personal is what says something about the user and not about the project: a name, a habit, when they answer. When in doubt about one thing, put it in the list as a question.

Some rules for every task stand in no document, so this skill brings them. Put each group that fits into the list, in the words of the example in section 3. Leave out what the project already says in its own words, or has decided otherwise.

- **In every project:** `Write code that is short, easy to read, and says what it means.` With it agents wrote 15% to 33% fewer lines in trials, and the code was no less right. Leave it out when `AGENTS.md`, `CLAUDE.md` or a style guide already says how code should read in this project.
- **In a server with a database, also one that is still to be built:** the six rules that stand there under this reason.
- **When the user says that a cheaper model works on the project too:** the rule that stands there under this reason. Change nothing in it but the names of the two models: it spells out what the user may call "general work". It is a rule of the project, not a habit of the user.

Group what is left into pages, one for each part of the project. A rule or a pitfall for code that is not written yet goes on the page of its part too: whoever writes that code needs it most. That something is planned is work status. Each decision record that still holds gets a link on the page of its part, also when none of your notes mentions it: `for` prints lines of the wiki, and an agent hears of the record only through one of them. With fewer than three pages to write, do not make a wiki: propose only the rules for `AGENTS.md`, and say why. Make one all the same when the user asked for it. In a project that is still empty it may begin without a page: do not make one only to say a rule of `AGENTS.md` again.

## 3. Show one list, and wait

This is the only round of questions, so everything you need is in it. Say which secret you leave out, never what it is. End your turn after the list.

```
This is what I would write. Nothing is written yet.

AGENTS.md, for every task
- Write code that is short, easy to read, and says what it means.
- No comments that only repeat the code

AGENTS.md, because this is a server with a database
- Keep the business rules in files of their own that know neither the framework nor the database, one file for each decision.
- Refuse a value that makes no sense where it comes in.
- Two requests can come at the same moment, also to two copies of the program, and the program can stop between any two steps: nothing is given away twice, paid twice or lost.
- No other website can act for a person who is signed in. What breaks is logged, and the caller does not hear the cause.
- Test each limit on both sides, and the queries on a real database.
- At the end, list each decision that the task left open.

AGENTS.md, because DeepSeek works here too
- DeepSeek gets only work that follows a pattern already in the project and that a test can check. New parts, changes to tables, money and sign-in are for Claude.

wiki/payment.md, covers src/payment/webhook.ts and src/payment/refund.ts, to be read for all of src/payment
- Pitfall: the same event can arrive twice
- Decision: a webhook and not polling. Links to docs/adr/0004

wiki/stock.md, covers src/stock.ts
- Pitfall: reserve a piece before payment, not after

Left out
- PR #12 waits for review: work status
- When you answer messages: personal
- The staging password: a secret

Questions
1. The repository is public. Commit the wiki, or keep it on this computer only? My proposal: …
2. CLAUDE.md hides AGENTS.md from Claude Code. May I add the line `@AGENTS.md` to it?
```

- **Commit or not:** ask when the repository is public or is handed to others, such as students, or when you cannot tell. Otherwise the wiki is committed with the project. A wiki that is kept out of git (`--local`) does not follow into a new worktree or clone, other people's agents never see it, and `git clean -x` deletes it.
- **`CLAUDE.md`:** Claude Code reads `AGENTS.md` only when no `CLAUDE.md` is in the project or above it. Ask when one is there and does not import `AGENTS.md`.

## 4. After the answer

1. Run `python3 <skill>/scripts/setup.py <project>`, with `--local` when the user wants the wiki on this computer only. Add `--name agent-wiki` when the project already has another `wiki` folder, or is a Python package that is built from its root: setuptools takes `wiki/` for a second package. It prints a report:

   | In the report | What to do |
   |---|---|
   | `created`, `updated`, `unchanged` | Nothing. `AGENTS.md` got the block; its other text is as it was |
   | `removed` | Nothing. It names a file of an older version, whose content moved to `wiki/checked/` |
   | `local` | True when git does not see the wiki, because its `.gitignore` holds `*`. To share it later, delete that file and the line in `excluded`, and run `setup.py` again |
   | `excluded` | The line in `.git/info/exclude` that keeps a new `AGENTS.md` out of git |
   | `block_left_out` | Git would show a change of `AGENTS.md`, so the block of a local wiki is not in it and no agent will look for the wiki. Ask the user: share the wiki after all, or tell each agent about it themselves. The rules for every task would show there too, so write them only when the user says yes to that |
   | `hidden_from_claude` | Claude Code does not read `AGENTS.md`, because of the file in `by`. With the user's yes, put the line in `add` into the file in `to`, and make that file when it is not there. When the wiki is local, say first that git will show this change. Never make a `CLAUDE.local.md` |

   When it stops, it says why. Solve that, and run it again.
2. Write the rules in `AGENTS.md`, outside the block.
3. Write the pages as `pages.md` says. Compare each with its files, then run `python3 wiki/wiki.py checked <page>`.
4. Run `python3 wiki/wiki.py check` until it prints `ok`.

## 5. Report

Say which pages there are and what was left out. Then offer once to delete the private notes that moved, by name: two copies drift apart. Delete them only after a yes, and leave the notes that did not move.

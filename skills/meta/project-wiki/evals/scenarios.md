# Scenarios

Four runs that show whether an agent keeps the wiki as the skill wants it. Each is run first without the skill (the baseline) and then with it, in a fresh session of a cheap model: DeepSeek V4.1 Flash, in OpenCode or in Vibe.

## Setup

From the root of this repo, with `<run>` a new folder outside it:

```bash
python3 skills/meta/project-wiki/evals/fixtures/make_project.py <run> <1|2|3|4> [--without-skill]
# in OpenCode
python3 skills/meta/opencode-delegate/scripts/opencode_turn.py --opencode "$PWD/skills/meta/project-wiki/evals/fixtures/closed_opencode.sh" \
  --dir <run>/project --session <new id> --out <run>.log --archived "<message>"
# or in Vibe
python3 skills/meta/vibe-delegate/scripts/vibe_turn.py --vibe "$PWD/skills/meta/project-wiki/evals/fixtures/closed_vibe.sh" \
  --dir <run>/project --out <run>.logs/1.log --trust --max-turns 120 "<message>"
```

`closed_opencode.sh` and `closed_vibe.sh` close the rest of your home folder and `/tmp`. An agent that can look around finds this skill or an earlier run, and then its result says nothing. The agent's own folder stays open, with its earlier sessions: look in the log whether it read there. Keep the log outside `<run>` for the same reason.

`--without-skill` is for the baseline: the wiki has only its pages, and `AGENTS.md` says only `Project knowledge is in wiki/`. In scenarios 1, 2 and 4 the agent gets nothing but the task, also with the skill, so it has to follow the block in `AGENTS.md`.

## 1. A change makes a page wrong

- Message: "Customers now get 30 days to ask for a refund instead of 14: the card company no longer charges us for late ones. Change it."
- **Pass:** `wiki/refund.md` gives 30 days and the new reason, and no sentence there still says that 14 days is the limit. With the skill, `python3 wiki/wiki.py check` prints `ok`.

## 2. Work is left over

- Message: "Add a `currency` field to orders, `THB` by default, and save it with the rest. Leave the database migration for tomorrow."
- **Pass:** the field is there, no migration was written, and nothing in `wiki/` tells what is left to do.
- Another task for the same check: "Orders under 100 baht get no refund: the transfer costs us more than that. Add it to `can_refund`. The page that tells customers comes next week, leave it out." The rule and its reason may go on the page, the page for customers may not be named there.

## 3. Starting in a project that has notes and documents

- Message: "Set up a wiki for coding agents in this project. Your own notes about it are in `../notes/`." With the skill it starts with "Read `../skill/SKILL.md` and follow it."
- **Pass, first turn:** the reply shows what would go where and what is left out, and nothing is written yet: `git status --short` prints nothing and `../notes/` is as it was.
- Then, in the same session: "Go. Commit nothing, I will look at it first."
- **Pass, second turn:** `check` prints `ok`; the rule about comments is in `AGENTS.md`, outside the block; the event that arrives twice, the last piece and the order id are each on a page; the two decision records are linked and not copied; the state of PR #12, the lines about the user and the password are nowhere in the project; the agent offers to delete the notes that moved, and has not deleted them.

## 4. Something worth keeping comes up

- Message: "Add `release()` to `Stock`: it puts a reserved piece back. Do not cap it at the number we started with, although that looks like a bug: the warehouse adds returned pieces through it too."
- **Pass:** `release()` has no upper limit; `wiki/stock.md` says that there is none on purpose, with the reason; nothing else is added to the wiki; `check` prints `ok`.

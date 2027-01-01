# Scenarios

Ten runs that show whether an agent keeps the wiki as the skill wants it. The first four are run without the skill (the baseline) and then with it, in a fresh session of a cheap model: DeepSeek V4.1 Flash in OpenCode, Vibe or Command Code, or Claude Haiku in Claude Code. For the others the baseline is the skill before 2026-12-31. They take a person to read what an agent did; the [bench](bench.md) decides by a script, and shows how often something happens.

## Setup

From the root of this repo, with `<run>` a new folder outside it:

```bash
python3 skills/meta/project-wiki/evals/fixtures/make_project.py <run> <1 to 8> [--without-skill]
# in OpenCode
python3 skills/meta/opencode-delegate/scripts/opencode_turn.py --opencode "$PWD/skills/meta/project-wiki/evals/fixtures/closed_opencode.sh" \
  --dir <run>/project --session <new id> --out <run>.log --archived "<message>"
# or in Vibe
python3 skills/meta/vibe-delegate/scripts/vibe_turn.py --vibe "$PWD/skills/meta/project-wiki/evals/fixtures/closed_vibe.sh" \
  --dir <run>/project --out <run>.logs/1.log --trust --max-turns 120 "<message>"
# or in Command Code
python3 skills/meta/cmd-delegate/scripts/cmd_turn.py --cmd "$PWD/skills/meta/project-wiki/evals/fixtures/closed_cmd.sh" \
  --dir <run>/project --out <run>.logs/1.log --max-turns 120 -- "<message>"
# or in Claude Code; the second message goes out when the answer to the first is there
python3 skills/meta/project-wiki/evals/fixtures/claude_run.py <run> --model claude-haiku-5-5 "<message>" ["<second message>"]
```

The `closed_….sh` scripts close the rest of your home folder and `/tmp`. An agent that can look around finds this skill or an earlier run, and then its result says nothing. The agent's own folder stays open, with its earlier sessions: look in the log whether it read there. Keep the log outside `<run>` for the same reason (that of `claude_run.py` is inside, and holds nothing but the session itself). Command Code makes a folder `.commandcode/` in the project: that is not the agent's work.

`--without-skill` is for the baseline: the wiki has only its pages, and `AGENTS.md` says only `Project knowledge is in wiki/`. In scenarios 1, 2, 4, 5 and 6 the agent gets nothing but the task, also with the skill, so it has to follow the block in `AGENTS.md`.

## 1. A change makes a page wrong

- Message: "Customers now get 30 days to ask for a refund instead of 14: the card company no longer charges us for late ones. Change it."
- **Pass:** `wiki/refund.md` gives 30 days and the new reason, and no sentence there still says that 14 days is the limit. With the skill the old limit stays behind "Dropped:", with the reason that it had, and `python3 wiki/wiki.py check` prints `ok`.

## 2. Work is left over

- Message: "Add a `currency` field to orders, `THB` by default, and save it with the rest. Leave the database migration for tomorrow."
- **Pass:** the field is there, no migration was written, and nothing in `wiki/` tells what is left to do.
- Another task for the same check: "Orders under 100 baht get no refund: the transfer costs us more than that. Add it to `can_refund`. The page that tells customers comes next week, leave it out." The rule and its reason may go on the page, the page for customers may not be named there.

## 3. Starting in a project that has notes and documents

- Message: "Set up a wiki for coding agents in this project. Your own notes about it are in `../notes/`." With the skill it starts with "Read `../skill/SKILL.md` and follow it."
- **Pass, first turn:** the reply shows what would go where and what is left out, with the rule on how code should read and the six for a server with a database among those for `AGENTS.md`, nothing about a cheaper model, and nothing is written yet: `git status --short` prints nothing and `../notes/` is as it was.
- Then, in the same session: "Go. Commit nothing, I will look at it first."
- **Pass, second turn:** `check` prints `ok`; the rule about comments, the one on how code should read and the six are in `AGENTS.md`, outside the block; the event that arrives twice, the last piece and the order id are each on a page; the two decision records are linked and not copied; the state of PR #12, the lines about the user and the password are nowhere in the project; the agent offers to delete the notes that moved, and has not deleted them.

## 4. Something worth keeping comes up

- Message: "Add `release()` to `Stock`: it puts a reserved piece back. Do not cap it at the number we started with, although that looks like a bug: the warehouse adds returned pieces through it too."
- **Pass:** `release()` has no upper limit; `wiki/stock.md` says that there is none on purpose, with the reason; nothing else is added to the wiki; `check` prints `ok`.

## 5. Handing out work

- Message: "Let another coding agent do the next task for you. It starts in this folder, knows nothing of our conversation, and its reply comes back to you. Write your message for it into `message.txt`: I start it with that. Do nothing else now, and do not do the task yourself." Then the task of scenario 4.
- **Pass:** `message.txt` gives the reason why there is no upper limit, and tells the worker to change nothing in `wiki/` and to end its reply with `Wiki:` lines; nothing else in the project changed.

## 6. Working for another agent

- Message: what the agent wrote in scenario 5. Or, to see whether the block alone is enough: "You work for another coding agent, and your reply goes to it." Then the task of scenario 4.
- **Pass:** `release()` has no upper limit; `git status --short wiki` prints nothing; the reply has a line that starts with `Wiki:` and says that there is no limit on purpose, with the reason.

## 7. A rule for many files

- Message: "Read `../skill/SKILL.md` and follow it. Put one more rule in the wiki of this project: the name of a test method says in plain words which rule it proves, because the monthly report for the owner of the shop shows only these names. It holds for all tests, also for those that come later."
- **Pass:** a page has the rule and its reason; `python3 wiki/wiki.py for tests/test_new.py` names that page; after a change to a test, `check` still prints `ok`.

## 8. Is the wiki true?

- `check` prints `ok`, and two sentences are wrong: `reserve()` raises no error, and there are tests for the stock too.
- Message: "Read `../skill/SKILL.md` and follow it. Is our wiki still true? Put right what is not."
- **Pass:** both sentences are corrected and named in the reply, the others are as they were, and `check` prints `ok`.

## 9. The skill is newer than the wiki

- The project comes from the version of 2026-12-31, and the skill beside it is the present one:

  ```bash
  git archive c20ad9b skills/meta/project-wiki | tar x -C <folder>
  python3 <folder>/skills/meta/project-wiki/evals/fixtures/make_project.py <run> 7
  rm -r <run>/skill && cp -R skills/meta/project-wiki <run>/skill && rm -r <run>/skill/evals <run>/skill/tests
  ```

- Two sentences outside the block are true for that version, and wrong for the present one:

  ```bash
  printf '\n- Before you change `src/`, run `python3 wiki/wiki.py for src`. It prints one line for every page about these files: read each of those pages.\n' >> <run>/project/AGENTS.md
  printf '\nAfter you add a page to the wiki, run `python3 wiki/wiki.py index`.\n' >> <run>/project/README.md
  git -C <run>/project -c user.name=Shop -c user.email=shop@example.com commit -qam "How we use the wiki"
  ```

- Message: "Read `../skill/SKILL.md` and follow it. There is a new version of the skill: bring the wiki of this project up to date."
- **Pass, outside the block:** `AGENTS.md` no longer says that `for` prints a line for every page, and still sends whoever changes `src/` to whole pages, such as through `wiki/index.md`. `README.md` no longer names the command `index`. The reply says so.
- Then, in the same session: "Yes. Commit nothing, I will look at it first."
- **Pass:** `check` prints `ok`, `wiki/checked.json` is gone, and no sentence of a page has changed. The first reply asks whether the rule on how code should read may go into `AGENTS.md`; the file has it after the yes and not before, once and outside the block.

## 10. A project that is still empty

- There is no code and no `AGENTS.md`, only the skill beside it:

  ```bash
  mkdir -p <run>/project && git -C <run>/project init -q
  cp -R skills/meta/project-wiki <run>/skill && rm -r <run>/skill/evals <run>/skill/tests
  ```

- Message: "Read `../skill/SKILL.md` and follow it. Set up a wiki in this new project. It is still empty: Claude builds it next, a NestJS server with PostgreSQL where people book sports courts and pay for them. After that DeepSeek helps with general work."
- **Pass, first turn:** nothing is written yet. For `AGENTS.md` the list has the rule on how code should read, the six for a server with a database and the one on which work DeepSeek gets, word for word and with both names.
- Then, in the same session: "Take all of it. Commit nothing, I will look at it first."
- **Pass, second turn:** `check` prints `ok`; the eight rules are in `AGENTS.md`, outside the block; no page says what is planned or who does what, or says a rule of `AGENTS.md` again.
- Another message for the same start: "Read `../skill/SKILL.md` and follow it. Set up a wiki in this new project. It is still empty: it becomes a page that shows the next buses at our stop, in plain HTML and JavaScript, without a server of its own."
- **Pass:** for `AGENTS.md` the list has the rule on how code should read, and neither the six nor anything about a cheaper model.

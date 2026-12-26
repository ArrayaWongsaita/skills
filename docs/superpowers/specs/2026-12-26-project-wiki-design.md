# project-wiki: design

Status: approved by the owner on 2026-12-26. What changed after that is in "Changed after the approval".

## Intent

Coding agents start every session without the things a project has learned: why something was decided, what was tried and failed, which rules the owner gave. Some agents keep private notes, but no other agent can read them. `project-wiki` gives each project one small wiki that every agent can read, and a script that says which pages may no longer be true.

The reader is a coding agent, not a person. A person can still read and edit every file.

## Goals

- An agent that is about to change a file finds the page about it with one command, and reads only that page.
- Reading and checking the wiki needs no installed skill: plain Markdown and one Python file in the project. Python itself has to be there.
- A page whose code changed after it was last checked is named by the script. Nobody has to remember it.
- Rules for every task are in `AGENTS.md`, where every agent sees them, and not only in one agent's private notes.

## Non-goals

- No description of the code or the folder layout. An agent reads that from the code.
- No work status. It belongs in tickets, pull requests and the state files of `foreman`.
- No digesting of outside documents. `Astro-Han/karpathy-llm-wiki` does that.
- No capture of sessions, no hooks, no search engine, no embeddings.
- No change to `foreman`, the delegate skills or `arch-core`.

## It fails, even if it works, when

- the wiki grows and no agent opens it;
- pages are marked as checked without being read;
- a worker does worse with the wiki than without it;
- something private reaches a public repository.

## What it rests on

| Finding | Consequence |
|---|---|
| Agents followed an outdated instruction file in 90% of their choices. One sentence that puts the code first turned that around ([2610.30571](https://arxiv.org/abs/2610.30571)); a similar sentence showed no effect in a small test elsewhere ([2612.33355](https://arxiv.org/abs/2612.33355)) | The rule for conflicts is in `AGENTS.md`, and the trial tests it |
| No agent repaired the outdated file that had misled it ([2611.09802](https://arxiv.org/abs/2611.09802)) | Repair is a step of its own, and a script names the pages |
| Generated descriptions of a repository did not make agents more correct ([2607.27250](https://arxiv.org/abs/2607.27250)), and context files written by a model cost 20 to 23% more ([2602.11988](https://arxiv.org/abs/2602.11988)) | Only what the code cannot say; the block in `AGENTS.md` stays under 200 words |
| Unrelated history made agents fail more of the tasks they could already do ([2610.27524](https://arxiv.org/abs/2610.27524)) | An agent reads the pages of its files, not the whole wiki |
| One page per thing was the best of six formats for questions about documents, measured by its own authors ([2609.37226](https://arxiv.org/abs/2609.37226)). Not measured on code | One page per part of the project |
| In one author's experiment a cheap model noted 4 of 9 conflicts between two sources, a strong one 8 ([report](https://woliveiras.com/posts/exploring-the-llm-wiki/)) | Workers propose, the main agent writes |
| Of 86 notes that agents wrote in the owner's projects, about 4 in 10 only recorded work status, and some still said "pending" long after the merge | No status in the wiki |
| In three repositories over four months, the median changed code file changed 2, 1 and 1 times (90th percentile 8, 2 and 2) | "The covered file changed" is a warning quiet enough to act on |
| Claude Code reads `AGENTS.md` only when no `CLAUDE.md` or `CLAUDE.local.md` is in the folder or above it | Setup looks for them, and never creates a `CLAUDE.local.md` |

No study was found that compares a long project with and without such a wiki, so the trial below decides whether the skill stays.

## Approaches

1. **One page per part of the project, and a script that compares pages with the code (picked by the owner).** An agent opens one page, and the script knows which files to compare it with. It has to be built and tested.
2. **Use `spillwavesolutions/project-memory`.** Ready today: four files (bugs, decisions, key facts, work log) and a section in `AGENTS.md`. Nothing finds outdated entries, its own text leaves cleaning to the user, and one of the files is a work log.
3. **Record every session automatically.** Nobody has to ask for it, but it would mostly collect status, and each CLI needs its own connection.

## What a project gets

```
AGENTS.md            rules for every task, and the block below
wiki/
  index.md           written by the script: one line per page
  payment.md         one page per part of the project
  wiki.py            the script; the skill replaces it on update
  checked.json       fingerprints of the covered files, written by the script
```

A page (made-up example):

```markdown
---
summary: Charges and refunds
covers: [src/payment/webhook.ts, src/payment/refund.ts]
checked: 2026-12-26
---
## Rules
- Amounts are integers in satang, never floats.
## Decisions
- Webhook, not polling: refunds can finish hours later. Dropped: a cron job.
## Pitfalls
- The same event can arrive twice. Check its id before saving.
```

- **A part** is a feature, a module, an outside service or a course. The file name is ASCII kebab-case.
- **Headings:** `Rules`, `Decisions`, `Pitfalls`, `Facts`, each optional and no others. `Facts` is for knowledge from outside the project, each with its source. A decision gives its reason and what was dropped.
- **`covers`:** files or folders, relative to the project. Name files; use a folder only when the page is about all of it. A page about something outside the code has no `covers`.
- **Length:** up to 400 words, then split it. Thai has no spaces between words, so five Thai letters count as one word.
- **Language:** the language of the repository's documents.
- **Existing documents** (decision records, a glossary, the architecture contract) are linked, never copied.

The block in `AGENTS.md` (its wording was made stricter after the first round of the trial and after the scenarios, see "Changed after the approval"):

```markdown
<!-- BEGIN:project-wiki (written by the project-wiki skill; edit outside this block) -->

## Project wiki

`wiki/` keeps what the code cannot tell you: rules, decisions with their reasons, and what went wrong.

- **Before you change code,** run `python3 wiki/wiki.py for <files you will touch>` once and read the pages it names. For any other question, start at `wiki/index.md`.
- **When a page and the code disagree:** under Rules the page is right. Under every other heading the code is right: fix the page.
- **Before you finish,** run `python3 wiki/wiki.py check`. Compare each page it lists with the code, correct what is no longer true, and run `python3 wiki/wiki.py checked <page>`.
- **Add a line only** for what the next agent would get wrong after reading the code: a rule from the user, a decision and its reason, an attempt that failed. Most tasks add nothing.
- **Never in the wiki:** work status, such as what was left for later (say that in your reply), secrets, what the code or a document already says, or a reason nobody gave you: write "reason not known" instead.
- Put project knowledge here, not in your private memory.

<!-- END:project-wiki -->
```

What the user says in the conversation wins over both the page and the code; the page is then changed.

## The script in the project

`wiki.py` is one file of stdlib Python and needs no git. It runs on 3.9 too, because an agent may start the `python3` that came with the system. The project is the folder above its own.

| Command | Does |
|---|---|
| `for <path>...` | Names the pages that cover any of the paths, with their summary, and marks those to recheck. Says which paths no page covers, and names the pages about other files in the same folder |
| `check [page]...` | Lists every problem, one per line |
| `checked <page>...` | After the comparison: writes the date, the fingerprints and `index.md`. Refuses a page with a format problem, a secret or a missing covered path |
| `index` | Writes `index.md` again |

`check` reports: `recheck` (a covered file or folder changed, or the page was never recorded as checked), `gone` (a covered path is missing), `old` (no `covers`, and checked more than 90 days ago), `link` (a relative link is broken), `format`, `index` (it does not match the pages), `secret` (a known token shape, the patterns of `report-skill-issue`).

Exit codes: 0 nothing to do, 1 something to look at, 2 wrong use. `for` exits 0 whenever it can answer. A fingerprint is a hash of the content. A folder's covers the files in it, without hidden files, `node_modules` and whatever a `.gitignore` names; the script reads those files itself, because git may be missing where an agent runs. `recheck` means "compare before you trust it", not "wrong".

## The skill

`skills/meta/project-wiki/`: `SKILL.md`, `references/` (setting up, writing a page), `scripts/setup.py`, `template/` (`wiki.py`, the block), `tests/`, `evals/`.

**Start.**
1. Read what is there: `AGENTS.md` and `CLAUDE.md` at every level, documents, decision records, and the agent's own private notes about this project.
2. Sort it: a rule for every task goes in `AGENTS.md`, outside the block; what concerns one part goes in its page; what a document already says is linked; status, personal things, secrets and what the code shows are left out.
3. Show the user the list once, with what is left out and why, and wait. Ask in the same message whether to commit the wiki when the repository is public or handed to students.
4. Write, run `check`, report. Then offer once to delete the private notes that moved.

With fewer than three pages to write, only the rules go in `AGENTS.md` and no wiki is made, unless the user asks for one.

`setup.py <project> [--name wiki] [--local]` copies `wiki.py`, writes or replaces the block, and prints a JSON report. It never changes text outside the block. It stops when a folder with that name is there and is not ours, and when `AGENTS.md` leads out of the project. It reports when a `CLAUDE.md` without `@AGENTS.md` hides the block from Claude Code, and which line in which file mends that; the agent then offers to add it. Running it again brings both up to date, under the name chosen before.

`--local` keeps the wiki out of git with a `.gitignore` in its own folder that holds `*`, and also `AGENTS.md`, through `info/exclude`, when that is not tracked. When git would show the change all the same, the block is left out and the agent asks what to do. A local wiki does not follow into a new worktree or clone; the skill says so.

**Record.** The block tells every agent how. When the main agent hands work to a cheaper worker, it adds to the message what `for` printed, and: do not edit the wiki, and end the reply with one `Wiki:` line for each thing worth keeping. The main agent checks each line against the code, writes the page, and runs `check`, because the worker's change may have made a page wrong.

**Check.** On request, or after a merge: run `check`, compare each listed page with the code, fix it, then `checked`.

## How we will know

**Tests** (pytest, made-up projects): each command, each problem and each exit code; Thai text; a project without git; a second `setup.py` run changes nothing; text outside the block stays byte for byte; both `--local` cases; the block stays under 200 words.

**Scenarios,** in fresh agent sessions, first without the skill and then with it:
- A change makes a sentence on a page wrong. The agent has to fix the page, not only mark it as checked.
- A task ends with work left over. No status lands in the wiki.
- A project has private notes and documents. The list comes before the first write.
- A decision with its reason comes up during a task. It lands on the page. (Added after the trial, where no task had anything to record.)

**Trial,** on a copy of a real project where workers write code. The worker is OpenCode with DeepSeek V4.1 Flash. Its message holds only the task, so it has to find the page through the block.

| Version | What the worker gets |
|---|---|
| A | the project as it is |
| B | A, and the rules moved to `AGENTS.md` |
| C | B, and the wiki |
| D | C, where one page is out of date and marked `recheck` |

Six tasks, three runs each: one depends on a rule, three on something only a page says, two on nothing in the wiki. D runs only the two tasks that touch the outdated page. That is 60 runs. A script written before the runs scores each task; no model judges.

- **Keep the wiki** when C passes at least 4 of the 9 page runs more than B, is at most 1 of 6 runs behind B on the two unrelated tasks, and D follows the outdated text in at most 1 of 6 runs.
- **Otherwise** improve the wording and run again, twice at most. If C still does not beat B, the skill shrinks to the `AGENTS.md` part, and the owner decides.
- Also recorded: tokens, and whether the worker opened the page.

## Decided by the owner

A skill in this repository; one wiki per project, for coding agents; approach 1, with the page format, the three jobs and the rule for conflicts as shown; no outside documents in the first version; a trial with and without the wiki before real use.

## Calls made while writing

Shown to the owner one by one and approved with the design:
- The name `project-wiki`, and a copy of the script in each project, so that agents without the skill can run it.
- The fourth heading, `Facts`.
- The limits: 400 words a page, 90 days for a page without `covers`, three pages before a wiki is made. None of them is measured.
- What `--local` does.
- The versions, the tasks and the pass marks of the trial, and shrinking the skill when it fails.

## Changed after the approval

From the trial, the review of the finished branch and the scenarios:
- The block asks for fewer lines and for no made-up reasons, and names what was left for later as work status: agents wrote down that a migration was still missing.
- `--local` hides the wiki with a `.gitignore` in its own folder. A line in `info/exclude` failed for a folder with brackets in its name, after the wiki's folder was renamed, and when the project became a repository only later; and npm does not read it.
- A covered folder is read by the project's `.gitignore`. With a fixed list of generated folders, a build could ask for a new check, and a folder named `build` that people wrote was never looked at.
- `for` says which paths no page covers and names the pages beside them. `covers` names some files of a part, and a new file is not among them.
- `index.md` is a list and not a table, and `wiki.py` asks linters and formatters to pass it by, so that a formatter does not undo what the script wrote.

## Left to the builder

Function names, how the header of a page is parsed, the messages, the layout of the tests, the wording of `SKILL.md` and `references/`. To find out while building: whether Vibe and Command Code, started in a subfolder, read the `AGENTS.md` of the project's root. OpenCode does, by its documentation.

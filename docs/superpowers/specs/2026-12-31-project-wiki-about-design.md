# project-wiki after its first days of use: design

Status: approved by the owner on 2026-12-31: the five changes, and about 10 runs of a cheap model. What was decided while writing is under "Calls made while writing". It changes parts of the [first design](2026-12-26-project-wiki-design.md).

## Why

The history of one real project was replayed: five days, 72 commits, 8 sessions of Claude Code, 24 pages at the end. The core works. Agents read 36 of the 45 pages that `for` named, 43 of 45 sentences compared with the code were right, and nobody wrote private notes there any more. What did not work:

| Found | Change |
|---|---|
| `for` answered "no page covers" for all 2,590 files of two kinds of content. The pages to read for them had to be listed by hand in `AGENTS.md`. `covers` is the only way for a page to be found, and it also raises the alarm | 1 |
| So folders stood in `covers` only to be found. `check` asked 146 times for another look at a page, and about 15 of these led to a correction. 100 only got a new mark, 45 of 370 marks without a sign that the page had been opened | 1 |
| Pages hit the limit of 400 words 24 times. 18 times the agent cut words until the page fitted, and at least 3 reasons and dropped alternatives are gone | 2 |
| Four sessions gave work to other agents. None had loaded this skill, so none knew its message for them. Two of the workers marked pages as checked | 3 |
| In a real merge seven files of the wiki were in conflict, three of them only by their `checked:` line. The script does not use that date for a page with `covers` | 4 |
| `check` said ok while two sentences were wrong, and while two paths in the text led nowhere for four commits | 5 |

This is one project, one kind of agent and five days. Whether an alarm led to a correction was judged by eye.

## The changes

1. **`about`, a second list in the header.** `covers` names the files whose change can make the page wrong. `about` names the files, folders and patterns the page should be read for: `for` names the page, and a change there asks for nothing.
2. **600 words.** The message asks to move one subject to a page of its own, and to cut no reason to fit.
3. **The block in `AGENTS.md` says what holds between agents.** The one that got the work changes nothing in the wiki and ends its reply with `Wiki:` lines. The one that gave it says in its message that it is an agent, and writes the pages.
4. **No `checked:` line in a page with `covers`.** `checked` takes an old one out. A page without `covers` keeps it, because it goes by that date.
5. **A file that the text names is looked for, and there is an audit.** `check` names a path in the text that leads nowhere. When the user asks whether the wiki is true, the agent compares every sentence with the code, because `check` sees only what changed since the last mark.

## Approaches to the first change

1. **A second list, filled by whoever writes the page (picked).** With five folders moved to it, the same history has 90 alarms and all 15 corrections. Those folders were chosen with the history in view, so a new project will gain less.
2. **One list, and an alarm that is quieter by a rule.** Only single files raise it: 54 alarms, 12 corrections. Folders only up to 10 files: 83 and 13. Folders only when the change touches a name on the page: 96 and 15, but the script would need the old text of every file. No rule fixed beforehand was clearly good, and none lets `for` find more.
3. **Rules with paths, as Claude Code, Cursor and Copilot have them.** They are found by path and raise no alarm, but each works in one tool only.

## It fails, even if it works, when

- a page goes out of date in silence, because a path that can make it wrong was put under `about`;
- `for` names so many pages for a file that an agent reads none;
- a worker that should leave the wiki alone does not read it either.

## Not in this change

- `index.md` still lists what a page covers, and `for` still names pages about other files in the same folder. Both could go, but the owner was not asked.
- A check for names of functions that are gone: it found nothing in 72 commits.
- Everything under "Non-goals" of the first design.

## Calls made while writing

- In `about` only `*` (any part of a name) and `**` (any folders) are special, so that `app/[id]` stays the name of a folder. `covers` takes no patterns, as before.
- A path or pattern of `about` that fits nothing is reported as `gone`, or a renamed folder would take its pages out of `for` without a word.
- A path in the text counts when it stands in backticks, ends in a file name with an extension, begins with a folder of the project and is not left out by a `.gitignore`. On the 72 commits this rule complained twice, both times rightly. A file that is meant to be missing is written without backticks, and the message says so.
- The block may have up to 250 words instead of 200, for change 3. It is the only text of the skill that those four sessions had read.
- Nothing rewrites old pages at once. `SKILL.md` says to move folders from `covers` to `about` after an update.

## How we will know

- Tests for each command and message, first seen to fail.
- The four scenarios of the first design again, because the block changed, and new ones: an agent writes the message for a worker; a worker gets exactly that message, with the old block and with the new one; a rule for many files goes under `about`; an audit finds a wrong sentence that `check` cannot see. About 10 runs in Vibe with Mistral 5 Flash.
- The replayed project, on a copy: no page there gets a new `format` problem, and a file that no page covered gets its pages once they have `about`.

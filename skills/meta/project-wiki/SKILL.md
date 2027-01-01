---
name: project-wiki
description: Use when a project should keep what its code cannot tell an agent (rules, decisions with their reasons, what went wrong before) in one small wiki that every coding agent can read; when the user asks to set up, update, check or clean up such a wiki, or to move an agent's private notes about a project into the repository; also when you hand work to a cheaper worker, or have merged a branch, in a project whose AGENTS.md has a "Project wiki" block.
---

# Project wiki

A coding agent starts every session without what the project has learned. This skill gives a project one small wiki, written by agents for agents: a page for each part of the project, and a script that prints the lines a task needs, and names the pages whose code has changed since someone last compared the two. The project needs Python 3.9 or later and nothing else: the script is in it, and a block in `AGENTS.md` tells every agent how to use it.

Talk with the user in their language. Pages are in the language of the repository's documents.

All paths below are relative to this skill's base directory, written `<skill>/…`.

## What a project gets

```
AGENTS.md            rules for every task, and a block about the wiki
wiki/
  index.md           one line per page, written by the script
  payment.md         one page per part: a feature, a module, an outside service
  wiki.py            the script
  checked/           with what each page was compared: the script's own notes
  .gitattributes     lets git merge index.md by itself, and GitHub fold checked/
```

## What goes where

| It is | It goes |
|---|---|
| a rule for every task | in `AGENTS.md`, outside the block |
| a rule, a decision, a pitfall or an outside fact about one part | on the page of that part |
| already in a document (a decision record, a glossary) | nowhere again: link the document from the page |
| what the code shows, work status, something personal, a secret | nowhere |

What the user says in the conversation wins over the page and over the code. Change the page then.

## Start: the project has no wiki

Follow `references/start.md`: read what is there, sort it, show the user one list of what goes where and what is left out, and wait for the answer. **Write nothing before that answer,** also when the request sounds like a go. An agent without this skill wrote at once, and put the user's habits and the state of a pull request into the repository.

`python3 <skill>/scripts/setup.py <project>` puts in the script and the block. Run it again at any time to bring both up to date; pages are never touched. When no page has an `about` yet, look at the folders in `covers`: one that is there only so that `for` finds the page moves to `about`, as `references/pages.md` says.

## Record: something was learned

The block tells every agent how: read the pages of the files you touch, and correct them before you finish. `references/pages.md` says what makes a page good. Read it before you write one.

When you hand work to a cheaper worker, you still write the pages: in a trial, a cheap model wrote down what the code already says and made up reasons. The block says so to both of you, but the worker has to hear that it works for an agent. Run `for` yourself, such as `python3 wiki/wiki.py for "refund a payment that came in twice, charge" src/payment/webhook.ts`, and add this to the message, with what it printed:

```text
You work for another agent. The wiki of the project says this about your task. Where it says "recheck",
compare the page with the code before you trust it.
wiki/payment.md  recheck: src/payment/webhook.ts changed
  Rules
  - Amounts are integers in satang, never floats.
  Decisions
  - Webhook, not polling: refunds can finish hours later. Dropped: a cron job.
  Pitfalls
  - The same event can arrive twice. Check its id before saving.
Change nothing in wiki/ and do not run `wiki.py checked`: I do both. End your reply with one line that
starts with `Wiki:` for each thing worth keeping that the code does not show, such as a decision and its
reason, or an attempt that failed. When this message, a page or the script got in your way, add a line
that starts with `Skill problem:` and says what it was and where.
```

Start the worker in the folder that has the block. Vibe and Command Code, started in a subfolder, do not see the `AGENTS.md` above it; OpenCode does.

Look first whether the worker left `wiki/` alone, and undo what it changed there. Then compare each `Wiki:` line with the code, put it on the page yourself, and run `check`: the worker's change may have made a page wrong.

## Check: on request, or after a merge

Run `python3 wiki/wiki.py check`. Each line is one problem:

| Problem | What to do |
|---|---|
| `recheck` | A covered file changed, or the page was never checked. Read the page next to the code and correct what is no longer true, then `python3 wiki/wiki.py checked <page>`. When a folder causes it again and again and the page was right each time, the folder belongs under `about` |
| `gone` | A file in `covers` or `about` is not there. Find where it went and correct the header, or delete the page when its part is gone |
| `old` | The page has no `covers` and was last checked more than 90 days ago. Look at its sources again, then `checked` |
| `link` | A relative link, or a file that the text names in backticks, is not there. Correct it. A file that is meant to be missing is written without backticks |
| `format` | The script cannot read the page, or it is too long. The line says what is wrong |
| `index` | Run `python3 wiki/wiki.py index` |
| `secret` | Take it out. Tell the user which kind it is: when it was committed, only replacing it helps |

After a merge conflict in `index.md`, take either side and run `python3 wiki/wiki.py index`. In `checked/` there is nothing to solve. A branch from before an update can still bring a `checked.json`: leave that file there, and run `setup.py` before `check`.

`checked` says that you compared the page with the code, so run it only for pages you have read next to their files. A page that was marked and not read is worse than an old one, because nobody looks at it again.

When a page and the code disagree and nobody can say which is right, ask the user. Under Rules the page is right and the code has the fault: report that, and do not change the rule.

## Audit: the user asks whether the wiki is true, or wants it cleaned up

`check` sees only what changed since a page was marked. It says `ok` to a sentence that was wrong when it was written, and to a page that was marked and not read. So after `check`:

1. Take every page, or those the user named, and compare each sentence with the code. Look hardest at lists, numbers and words such as "all", "only" and "none": they go wrong when something is added in another place.
2. Correct what is wrong. Take out what the code or a document says by now, and work status.
3. Look at the header: a path whose change can no longer make the page wrong moves from `covers` to `about`, or goes.
4. Run `checked` for the pages you compared, and tell the user which sentences were wrong.

## Reporting problems with this skill

When something in this skill goes wrong or does not fit (a script error, a problem that `check` named and was none, a brief that misled a subagent, a limit or rule that did not fit real content), append one line to a list you keep in the conversation as soon as you see it:

`- <bug|improvement|docs> · <what happened> · <where: the script, brief or rule> · <stage>`

A subagent's `Skill problem:` line goes in too. At the end of the run, if any line has no ` → ` mark yet, offer once to report them with the `report-skill-issue` skill, or at once if a problem stops the run. Then mark each line the offer covered: ` → <issue URL>` once reported, or ` → not reported (<date>)` if the user declined or dropped it. A marked line is never offered again. If `report-skill-issue` is not installed, list the unmarked lines in your final report instead.

## References

- `references/start.md`: what to read, the list for the user, setting up, the private notes that moved
- `references/pages.md`: an example page, what goes under each heading, choosing `covers` and `about`

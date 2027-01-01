# project-wiki, tried on agents: design

Status: built on 2027-01-01. The owner asked for it in one sentence: find ideas that make the skill suit agents better and work better, try them one after another, and stop when nothing better turns up. Claude models could be used for the tests, but not Fable. No single change was approved beforehand. It changes parts of the designs of [2026-12-26](2026-12-26-project-wiki-design.md) and [2026-12-31](2026-12-31-project-wiki-about-design.md).

## Why

The version of 2026-12-31 was put before agents in a made-up project with 20 pages and, in the end, 47 small tasks (the [bench](../../../skills/meta/project-wiki/evals/bench.md)), and its script was replayed on 20 commits of a real project. The last three rows were seen later, when the first changes were in.

| Found in that version | Change |
|---|---|
| `for` knows only files. When the rule stood on a page that does not name the files of the task, `for` did not name that page, and nobody looked for it: 0 of 4 runs, 0 of 3 when the task was asked in Thai, and 1 of 6 when the agent had to look over a change or to write a plan. In the real project it found 17 of the 49 lines that the commits needed | 1 |
| `for` names pages, and pages are long. For one file of the real project that is about 3,500 words to read | 1 |
| `check` names pages and leaves the rest to the agent, who opens each, looks for what changed and decides what to do | 2 |
| After a merge `check` named eleven pages. An agent with a small task of its own then corrected the pages of others, in two of two runs on Sonnet, for three times the cost | 3 |
| Two branches that both ran `checked` were in conflict in `checked.json`, in 133 of 140 pairs of changes of the real project. In 13 of the 20 pairs whose code merged by itself this file stood in the way. After such a conflict every page was "never checked" | 4 |
| An agent that handed out work told its worker "you work for me, so write the wiki pages yourself" in 3 of 5 runs. The block said "say so in your message, and write the pages yourself", and that was passed on as an order | 5 |
| Agents also wrote down what their own new code says, 12 lines in 20 runs. Nobody had asked, and a line like that is read again with each later task | 5 |
| When the user gave a rule that a page had already, in other words, agents wrote it a second time in 2 of 3 runs. When an attempt had brought nothing and the code stayed as it was, they wrote nothing in 2 of 3 | 5 |
| When a decision was turned round, the sentence about the old one was "no longer true" and went, and with it the reason that it had: in 5 of 25 runs. That reason often still holds, and the next agent would propose the same again | 6 |
| Asked whether the wiki is true, an agent put "reason not known" in the place of reasons that were right, because "they are not in the repo", in 3 of 35 runs. What is nowhere else is what the wiki is for | 7 |
| A page over the limit was made shorter word by word, and the next line made it too long again. Agents took a second page for a step that needs leave | 8 |

## The changes

1. **`for` takes words, and prints lines.** `for "<what you will do, and other words for the things it touches>" [files]` ranks every line of every page by the words (BM25) and by how near its page is to the files, with rules first, and prints the best ones up to 600 words, page by page. A page that fits as a whole, and of which no line is among the best, is named with its summary. Words count in every form, `camelCase` names are split, and Thai is cut into groups of three letters, because it has no spaces.
2. **`check` prints the page, and says what to do.** A page whose files have changes that are not committed is printed: whoever made the change knows it, and needs only the sentences. Below stands what to do, once for each kind of problem. The same sentence asks for what is worth keeping, also when no page covers the change.
3. **`check` only names what changed in commits.** Most of the time that was somebody else. `check <page>` prints it below the change, for whoever has the wiki as a task.
4. **Branches have nothing to join.** Each comparison of a page is a new small file in `checked/`, and the older one goes. After a merge a page can have two of them, and it is right when one of them knows the file as it is now. No line of such a file is in another one: git takes a new file with lines of a deleted one for the same file with a new name, and then there is a conflict after all. `setup.py` moves what an older version knew, and puts it beside what was compared since: a branch that began before the update still brings the old file when it is merged. It also writes two lines for git into the wiki's folder: both sides of `index.md` are joined, and GitHub folds the files in `checked/` in a pull request, because nobody reads them.
5. **The block is written by what agents did with it.** Ask before a question too, not only before a change; give other words for the things; tell a worker to keep out of the wiki, and write down also what the user said. A line is added, or one is widened, for a rule or a reason that the code cannot show, or for what failed and would be tried again, even if no code changed. For everything else the place is a comment in the code. `check` asks for the same, in the same words.
6. **An old decision stays behind "Dropped:", with the reason that it had.** `check` says so at the moment when the page is corrected, and so does `pages.md`.
7. **An audit leaves what it cannot prove.** What the code contradicts is corrected, and what the code or a document says by now goes. A rule, a reason or a fact from outside that the code neither shows nor contradicts stays word for word, and the user hears which of them the agent doubts.
8. **Whoever adds a line to a full page also makes room for it,** and moves one subject with all its reasons to a page of its own. The message says that, and not only how many words there are.
9. **The user is offered a rule on how code should read,** "Write code that is short, easy to read, and says what it means.", when a wiki starts and when an older one is brought up to date. This is the owner's wish of the same day: in the trials of a skill for readable code, this sentence alone gave most of what the skill gave. It goes into `AGENTS.md` outside the block, after a yes, so that a project can change it, and it is left out where the project has such rules of its own.
10. **The bench stays in the repo,** so that the next change of a wording can be tried for less than a dollar.

`index` is gone: `check` and `checked` write `index.md`.

## Approaches to the first change

1. **Words and files together, whole lines, one limit (picked).** On the 20 commits it finds 32 of 49 lines in about 700 words. The first form found 27 or 28, and with the files alone 18 to 20.
2. **The files find the page, the agent reads it.** What there was. It depends on somebody having thought of every file.
3. **A search over embeddings.** It would find a line in other words or in another language, but the script would need a model or a service. Today the agent brings the other words, and does it well: asked for them, it found the needed line in 99% of the tries on the bench, against 83% without.

## Is it worth more than two sentences?

The owner measures a skill against a short sentence. So the same pages were also tried with an index, without the script, and with two sentences in `AGENTS.md`: what the pages are for, and to read those for the task and to keep them true.

- **Haiku:** 62 of 86 runs passed with the two sentences, 127 of 129 with this version on the same tasks, for the same money. In twenty sessions in a row it was 53 of 60 against 119 of 120, and the wiki grew three times as fast. The version of 2026-12-31 was hardly better than the two sentences: 50 of 60.
- **Sonnet and Opus:** 25 of 27 against 27 of 27, for a tenth to a sixth less money, and with 93 pages 25 of 27 against 26 of 27.

So the skill pays where cheaper models do some of the work, where a wiki lives long, and where branches are merged. Who works alone with a large model and has a few pages does nearly as well with two sentences.

## Tried and dropped

- **The change beside the page, in `check`.** The agent knows its own change, the answer got long, and 91 of 160 calls cut it with `tail`. Without it the same tasks needed fewer second calls.
- **The summary of a page above its lines:** it took a tenth of the answer with 20 pages and a quarter with 93. The same room now holds more lines: 31 of 49 instead of 27.
- **More words from the best lines, to search a second time:** 26 or 27 of 49 lines instead of 28.
- **At most three to six lines of a page, or room that is kept for pages near the files:** fewer needed lines, or as many.
- **One file for what was compared, and `merge=union` for it:** git then keeps the lines of both sides, but only on a computer. GitHub's web page [does not read that line](https://github.com/orgs/community/discussions/9288), and the owner merges there.
- **One file for each page:** in conflict in as many pairs as one file for all.
- **A fingerprint for each file of a covered folder:** a fifth fewer pages are named again after a merge, for records four times as long.
- **No `index.md`:** it is the only file left that branches can be in conflict about (3 of 140 pairs). But 28 of 317 agents opened it by themselves, to see whether another page fits.
- **Words from the names inside the files, a score below which nothing is shown, other scales for nearness, longer questions:** no better, or worse, on the real commits.
- **Other weights for rules, facts and whole pages, more room for the pages that fit best, a question that also says for whom:** tried last, on 260 questions of agents, 72 messages like those of people at work and the real commits. Each was within one point of what is there, or worse.
- **More than 600 words:** with 700 it is 33 of 49 lines instead of 32. With 500 it is 29.
- **"This is all, do not open the pages":** agents open a page in the same command as the code, before they have read the sentence.
- **"3 of 12 lines" beside a page:** it invites to read the other nine.
- **Other words for when to add a line.** "What the next agent would get wrong after reading the code" brought 0.58 lines a run where nobody had given a reason. "Only for what the user told you or what went wrong" brought none, and a reason that was needed was missing. The same with "or a decision" in it, or with one more sentence that sends the agent's own choices into the code, still brought 0.15 and 0.20.
- **"What a page or a document already says" under "Never in the wiki",** against a rule that is written twice: it still was, in 5 of 6 runs. "Or widen one" says what to do instead.
- **Other words for a decision that was turned round.** "What was decided before, and why, stays in it", "keep the old one with its reason" and "with what it was good for" kept it in 70 of 76 runs, and the words that were picked in 22 of 22 of the same trial. The same sentence once more in the steps of an audit changed nothing: there the agents read it in `pages.md`.
- **Saying how the words of a page are counted,** because agents count with `wc -w` and get more: the page was mended in 7 of 14 runs, against 12 without it.
- **A shorter block.** What `check` prints says much of it again, so the lines on who is right, when to add a line and what never belongs in the wiki were left out (153 words), and then also those for two agents (81 words). On the 47 tasks 89 and 85 of 94 runs passed, against 157 of 160 with 249 words, and the cost was the same. An attempt that had brought nothing was not written down in any of 4 runs, "planned, not in effect yet" came onto a page, and there were two to four times as many lines that nobody needs.
- **Hooks that run the script:** they work in one tool only.
- **A sentence for workers in what `check` prints:** they left the wiki alone in 15 of 15 runs, and forgot to report the reason more often.

## It fails, even if it works, when

- an agent takes the printed lines for everything the wiki knows, and a rule that uses other words stays unseen. `for` says how many lines are left, and says so when it hardly knows the words of the question;
- the pages are in one language and the agent asks in another. It helps that agents translate: asked in Thai about English pages they found the line in 9 of 9 runs;
- a page is marked as compared and was not. Nothing in the script can see that.

## Not in this change

- Anything that starts by itself.
- `check` could show the lines that went from a page, so that no reason is lost unseen. With the new words the old reason is still there nearly every time, and a line that was only widened would be shown too.
- Where a rule goes that a linter could hold. It came up, and nobody has tried it.
- Wikis with hundreds of pages. Agents were tried with 93, and the script alone with 200 pages and 20,000 files, where each command but `checked` takes less than a second.

## How we know

- The bench, before and after, on Haiku, Sonnet and Opus, and the search alone on 195 questions: the numbers are in [bench.md](../../../skills/meta/project-wiki/evals/bench.md).
- The scenarios of [scenarios.md](../../../skills/meta/project-wiki/evals/scenarios.md) again, because the block changed.
- Twenty sessions one after the other in one project, with the old version, with the new one, with two sentences and without a wiki, and the pages that they left.
- Sessions of two and three tasks, and the whole way of a task that is handed out: the lead writes the message, the worker does the work and reports, the lead writes the page.
- The way of a line from one agent to the next: one session hears the reason, and a new one is asked for something that goes against it.
- The records of comparisons on 140 pairs of changes of the real project, merged as if they had been made at the same time, and on runs that end with a commit and a fresh clone.
- Tests for each message, first seen to fail, and the new code broken on purpose, one place at a time.

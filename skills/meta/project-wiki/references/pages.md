# Writing a page

```markdown
---
summary: Charges and refunds
covers: [src/payment/webhook.ts, src/payment/refund.ts]
about: [src/payment]
---
## Rules
- Amounts are integers in satang, never floats.
## Decisions
- Webhook, not polling: refunds can finish hours later. Dropped: a cron job.
## Pitfalls
- The same event can arrive twice. Check its id before saving.
```

Before you write a sentence, ask: would an agent that has read the code still get this wrong? If not, leave it out.

## Under each heading

Use only these four, and only those you need.

- **Rules:** what someone demanded and the code could break. When the two disagree, the page is right, so nothing goes here that is only how the code is now.
- **Decisions:** what was chosen, why, and what was dropped. Without the reason, the next agent opens the question again. Take the reason from the user, a commit or a document. When there is none, write "reason not known": one that you made up looks just like a real one.
- **Pitfalls:** what went wrong, or was tried and failed, and what to do instead.
- **Facts:** what comes from outside the project, each with its source: a link, a document, who said it.

One line is one thing, in one or two sentences that a reader can act on. `for` prints single lines and finds them by their words, so each line says by itself what it is about, with the word that people use for it and the name it has in the code. Name a file by its path in the project, in backticks: `check` says when it is gone. A file that was dropped, or that nobody may add, stands there without backticks.

## The header

- **`summary`:** what the page is about, up to 120 characters. `for` finds the lines by its words too, and prints it when it can only name the page: an agent decides by it whether to open the page.
- **`covers`:** the files whose change could make a sentence on the page wrong, relative to the project. After each such change `check` prints the page. A folder only when the page depends on all of it. In a folder, hidden files, `node_modules`, linked folders and whatever a `.gitignore` names do not count: name such a file itself. One file can be on two pages. A page that no file can make wrong has no `covers`; it is named after 90 days instead.
- **`about`:** the files and folders the page should be read for, although a change there leaves it true: the folder of the part, or all the tests for a page on how tests are written. For work on them `for` puts the lines of this page first, and `check` stays quiet. Patterns work here and not in `covers`: `*` is any part of a name and `**` any folders, as in `about: [src/*/lessons, "**/*.test.ts"]`.
- **`checked`:** a date that `wiki.py` writes in a page without `covers`. Never write it yourself.

For each path, ask what a change there does. It can make the page wrong: `covers`. It only needs somebody who knows the page: `about`. When `check` shows a page again and again for a folder and the page was right each time, move that folder to `about`. Never move a file that the page tells something about, or nobody hears when that is no longer true. What has to be known for every file is a rule for `AGENTS.md`.

## Keep it short

- Change the sentence that is no longer true. Do not add a line below it, a date or "updated": git has the history.
- When a decision was turned round, the old one stays in the line behind "Dropped:", with the reason that it had. That reason may still hold, and the next agent would propose the same again.
- When a line nearly says the new thing, widen that line. Two lines about one thing are both read, and one day only one of them is corrected.
- No work status: what is left to do, what waits for review, who does what. It is wrong within days, and nobody comes back for it.
- Link a document instead of repeating it, under the heading its content belongs to: `Why a webhook: [ADR 4](../docs/adr/0004.md)`.
- Up to 600 words. Whoever adds a line to a full page also makes room for it: move one subject, with all its reasons, to a page of its own that has the same `about`. Do not shorten sentences until the page fits: what goes first is a reason or a dropped alternative, and nobody can find those again.
- The file name says the part, in lower-case English letters with dashes, such as `payment.md` or `print-export.md`.

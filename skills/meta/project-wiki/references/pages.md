# Writing a page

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

Before you write a sentence, ask: would an agent that has read the code still get this wrong? If not, leave it out.

## Under each heading

Use only these four, and only those you need.

- **Rules:** what someone demanded and the code could break. When the two disagree, the page is right, so nothing goes here that is only how the code is now.
- **Decisions:** what was chosen, why, and what was dropped. Without the reason, the next agent opens the question again. Take the reason from the user, a commit or a document. When there is none, write "reason not known": one that you made up looks just like a real one.
- **Pitfalls:** what went wrong, or was tried and failed, and what to do instead.
- **Facts:** what comes from outside the project, each with its source: a link, a document, who said it.

One line is one thing, in one or two sentences that a reader can act on.

## The header

- **`summary`:** what the page is about, up to 120 characters. An agent chooses the page by it.
- **`covers`:** the files whose change could make the page wrong, relative to the project. A folder only when the page is about all of it, because every change in it asks for the page to be checked again. In a folder, hidden files, `node_modules`, linked folders and whatever a `.gitignore` names do not count: name such a file itself. Patterns such as `*` do not work. One file can be on two pages. A page about something outside the code has no `covers`; it is named after 90 days instead.
- **`checked`:** written by `wiki.py`. Leave it out of a new page.

## Keep it short

- Change the sentence that is no longer true. Do not add a line below it, a date or "updated": git has the history.
- No work status: what is left to do, what waits for review, who does what. It is wrong within days, and nobody comes back for it.
- Link a document instead of repeating it, under the heading its content belongs to: `Why a webhook: [ADR 4](../docs/adr/0004.md)`.
- Up to 400 words. When a page grows over that, split it by part, not by heading.
- The file name says the part, in lower-case English letters with dashes, such as `payment.md` or `print-export.md`.

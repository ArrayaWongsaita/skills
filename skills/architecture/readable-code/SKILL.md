---
name: readable-code
description: Use when writing, naming or reviewing TypeScript in `domain/` or `application/` of an architecture project, when a condition is hard to read aloud, when a name has no unit or two names mean the same thing, or when ESLint reports a symbol, a name or a comment there.
---

# Readable code

Code in `domain/` and `application/` reads as sentences, also for someone who does not know what `!` or `=== null` means. `pnpm check` reports symbols, short forms and comments there, and each message says what to write instead: follow it. This skill covers what no checker can judge: whether the names say the right thing. It is the owner's house style, not a finding of research (see Evidence).

## What it looks like

```typescript
import { accept, reject, type Result } from "#shared/result";
import { not } from "#shared/words";
import { daysAfter, type Loan } from "./loan.entity";

export const RENEWAL_DAYS = 14;
export const MOST_RENEWALS = 2;

export type RenewalRejection = "loan-is-overdue" | "no-renewals-left";

export function renewalOf(loan: Loan, today: Date): Result<Loan, RenewalRejection> {
  if (isOverdue(loan, today)) return reject("loan-is-overdue");
  if (hasNoRenewalsLeft(loan)) return reject("no-renewals-left", { mostRenewals: MOST_RENEWALS });
  return accept({ ...loan, dueAt: daysAfter(loan.dueAt, RENEWAL_DAYS), renewals: loan.renewals + 1 });
}

function isOverdue({ dueAt }: Loan, today: Date): boolean {
  return today > dueAt;
}

function hasRenewalsLeft({ renewals }: Loan): boolean {
  return renewals < MOST_RENEWALS;
}

function hasNoRenewalsLeft(loan: Loan): boolean {
  return not(hasRenewalsLeft(loan));
}
```

The function that decides holds no comparison: each refusal is one line, and the last line is the result. The use case that calls it is `renewLoan(request, needs)`.

## The names

| Rule | Write | Instead of |
|---|---|---|
| A condition that decides something has a name, even a single comparison | `if (isOverdue(loan, today))` | `if (today > loan.dueAt)` |
| When the business has a word for the opposite, write that function and define it with `not(...)` from the positive one | `if (hasNoRenewalsLeft(loan))` | `if (not(hasRenewalsLeft(loan)))` |
| The name says what is true when the condition holds. Read the line aloud to check | `isNoticeTooShort` | `isWithinNoticeLimit` for a notice that is too short |
| A number has its unit in the name | `priceCents`, `windowDays` | `amount`, `window` |
| A moment is a `Date`, not a number | `paidAt: Date`, `today: Date` | `paidAt: number`, `now: number` |
| One word for one thing in the whole module. A reason to refuse is a `Rejection`, as in `#shared/result` | `RenewalRejection` | `RefusalReason` in one file and `Rejection` in another |
| Two things never share a name. A use case is named after the request, a rule after what it decides | `renewLoan` in `application/`, `renewalOf` in `domain/` | `renewLoan` in both, and an import with `as` |

`isMissing`, `isPresent`, `isBlank`, `isEmpty` and `not` come from `src/shared/words.ts`. Import them; do not define them again.

## When a message is in the way

- `Unknown word` for a real word of the business: add it to `architecture/words.txt`, one per line. A short form is never a word of the business: write the whole word.
- A rule that makes the code worse: write the clearest code that passes, leave the configuration alone, and report the rule (see below).

In the other folders a framework may decide how the code looks. Use the same names there.

## Evidence

- Experimental support: full-word names, explaining variables, names that match behaviour.
- Mixed results: comments (studies range from fewer to more defects), small-function extraction.
- No experiment: that `isMissing(x)` or `not(x)` reads easier than `!x`. It is a convention the owner chose.

## Reporting problems with this skill

When something in this skill goes wrong or does not fit (a message from the check that was wrong, a rule that did not fit real code), add one line to a list you keep in the conversation as soon as you see it:

`- <bug|improvement|docs> · <what happened> · <where: the message or rule> · <stage>`

On resume, read the list first. At the end of the run, if any line has no ` → ` mark yet, offer once to report them with the `report-skill-issue` skill, or at once if a problem stops the run. Then mark each line the offer covered: ` → <issue URL>` once reported, or ` → not reported (<date>)` if the user declined or dropped it. A marked line is never offered again. If `report-skill-issue` is not installed, list the unmarked lines in your final report instead.

---
name: readable-code
description: Use when writing, naming or reviewing TypeScript in `domain/` or `application/` of an architecture project, when a condition is hard to read aloud, when a name has no unit or two names mean the same thing, or when ESLint reports a symbol, a name or a comment there.
---

# Readable code

Code in `domain/` and `application/` reads as sentences, also for someone who does not know what `!` or `=== null` means. `pnpm check` reports symbols, short forms and comments there: do what its messages say. This skill covers what no checker can judge: whether the names say the right thing. It is the owner's house style, not a finding of research.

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
| The name says what it means here, not what the operator does | `isTaken(court, hours)`, `hasStarted(show, now)` | `isLaterThan(now, startsAt)`, `startsAtOrBefore` |
| When the business has a word for the opposite, write that function and define it with `not(...)` from the positive one | `if (hasNoRenewalsLeft(loan))` | `if (not(hasRenewalsLeft(loan)))` |
| The name says what is true when the condition holds. Read the line aloud to check | `isNoticeTooShort` | `isWithinNoticeLimit` for a notice that is too short |
| A number has its unit in the name, and stands as the business says it, so that a search finds it | `KEPT_HOURS = 24`, `priceCents` | `KEPT_DAYS = 1` for 24 hours, `amount` |
| A moment is a `Date`, compared as it is and moved in words. Only `===` does not work: it asks whether both are one object | `now > timeAfter(paidAt, { hours: 2 })` | `now.getTime() > paidAt.getTime() + 2 * 3_600_000` |
| A question to a list is one line with `find`, `some`, `every` or `filter` | `lines.some(isGift)`, `sales.find(takesSeat)` | a function with a `for` that returns the one it meets |
| One word for one thing in the whole module, from the request to the table and the view. A reason to refuse is a `Rejection`, as in `#shared/result` | `borrowerId` everywhere | `personId` in the request, `borrowerId` in the table |
| Two things never share a name, or a word that a reader has to keep apart. A use case is named after the request, a rule after what it decides | `renewLoan` in `application/`, `renewalOf` in `domain/`; `courtReserved` beside `hasStarted` | `renewLoan` in both, and an import with `as`; `bookingStarted` for one that is being paid, beside `hasStarted` for the play |

`isMissing`, `isPresent`, `isBlank`, `isEmpty`, `not`, `timeAfter` and `timeBefore` come from `src/shared/words.ts`. Import them; do not define them again.

## When a message is in the way

When a rule makes the code worse, write the clearest code that passes, leave the configuration alone, and report the rule (see below).

In the other folders a framework may decide how the code looks. Use the same names there.

## Reporting problems with this skill

When a script, a check or a rule here is wrong or does not fit, note at once what happened and where. At the end, offer once to report the notes with the `report-skill-issue` skill, or list them in your report when it is not installed.

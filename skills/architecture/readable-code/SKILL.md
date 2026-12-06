---
name: readable-code
description: Use when writing or reviewing TypeScript in an architecture project where code must read like words and need no comments, for example conditions written with ! or null comparisons, negated checks, ternaries, or comments that explain what a line does.
---

# Readable code

Code that a reader can follow without knowing what `!` or `=== null` means. This is the owner's house style, not a finding of research (see Evidence). Apply it strictly in `domain/` and `application/`.

## Write this instead

| Instead of | Write |
|---|---|
| `if (!order)` | `if (isMissing(order))` |
| `if (order === null)`, `== null`, `=== undefined` | `if (isMissing(order))` |
| `if (order)` | `if (isPresent(order))` |
| `if (!isWithinRefundWindow(paidAt, today))` | `if (isOutsideRefundWindow(paidAt, today))` |
| `const label = isPaid ? "paid" : "open"` | `if (isPaid) return "paid"` then `return "open"` |
| `// the window is 30 days` | `const REFUND_WINDOW_DAYS = 30` and a function named `isWithinRefundWindow` |

## The two words

They live in `src/shared/predicates/is-missing.predicate.ts`. Import them; do not define them again.

```typescript
export const isMissing = <T>(value: T | null | undefined): value is null | undefined =>
  value === null || value === undefined;

export const isPresent = <T>(value: T | null | undefined): value is T => isMissing(value) === false;
```

## A negated check gets its own name

When a condition is a negation, name the opposite as a word and write that function: `isOutsideRefundWindow`, `isNotPaid`, `hasNoItems`. Write the positive function first and define the opposite from it, so the two cannot drift:

```typescript
const isWithinRefundWindow = (paidAt: Date, today: Date): boolean => daysBetween(paidAt, today) <= REFUND_WINDOW_DAYS;

const isOutsideRefundWindow = (paidAt: Date, today: Date): boolean => isWithinRefundWindow(paidAt, today) === false;
```

Names are whole words: `MILLISECONDS_PER_DAY`, not `MS_PER_DAY`.

## A comment is a sign to rename

When you want to write a comment, change the code instead: give the value an explaining variable (`const isWithinWindow = ...`), extract the check into a named function, or rename the thing the comment describes. Leave the line without a comment.

## Where it is strict

- `domain/` and `application/`: every rule above.
- `infrastructure/` and `presentation/`: a library may force `!` or `null` at its edge. Convert at the edge (`isMissing(row)` then a domain value), and still leave out comments that restate the code.

## Check

Run `python3 <skill>/scripts/check_readable.py <folder>` on the files you wrote. It prints `path:line: code message` and exits 1 on any finding; fix each one, or, when it is a wrong match (it reads lines, not syntax), leave it and say so in your report. It skips `*.predicate.ts`, `*.spec.ts` and `*.test.ts`.

## Evidence

- Experimental support: full-word names, explaining variables, names that match behaviour.
- Mixed results: comments (studies range from fewer to more defects), small-function extraction.
- No experiment: that `isMissing(x)` reads easier than `!x`. It is a convention the owner chose.

## Reporting problems with this skill

When something in this skill goes wrong or does not fit (a script error, a finding from the check that was wrong, a rule that did not fit real code), add one line to a list you keep in the conversation as soon as you see it:

`- <bug|improvement|docs> · <what happened> · <where: the script or rule> · <stage>`

On resume, read the list first. At the end of the run, if any line has no ` → ` mark yet, offer once to report them with the `report-skill-issue` skill, or at once if a problem stops the run. Then mark each line the offer covered: ` → <issue URL>` once reported, or ` → not reported (<date>)` if the user declined or dropped it. A marked line is never offered again. If `report-skill-issue` is not installed, list the unmarked lines in your final report instead.

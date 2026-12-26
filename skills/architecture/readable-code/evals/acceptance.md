# Acceptance checks for readable-code

For contract 2.0, 24 whole programs were built from nothing with all of these skills. Their results stand in
`docs/superpowers/specs/2026-12-26-architecture-contract-2-design.md`; the ones on this page are older.

Make a project with `arch-core/scripts/scaffold.py` for each run and give a fresh agent one of the tasks below. It must read
`docs/architecture/contract.md` and `src/shared/` first, write the domain, the use case, its ports, an in-memory adapter, the public API
and tests, and may change no script, configuration or shared file. Run each task with the skill (linked into the project's
`.claude/skills/`) and without it.

1. Refund of an order: allowed when the order is paid, is not refunded yet, was paid at most 30 days ago, and the amount is not above the
   amount paid. The order is saved with the refund; the caller gets the refunded amount and what is left of the payment.
2. Cancelling a booking: allowed when it belongs to the guest who asks, is confirmed, is not cancelled yet, and starts at least 24 hours
   from now. At least 7 days before the start the guest gets the whole price back, later half of it, rounded down to a whole cent.

In both, each refusal has its own reason, an unknown id too, and a refusal about a limit carries its numbers.

Run `pnpm check` yourself; it must exit 0. Then read `domain/` and `application/` and look for what no checker sees:

- a comparison in an `if` that stands for a business condition and has no name
- a condition whose name says the reverse of what it checks
- an amount or a duration without its unit in the name, or a moment kept as a number
- two words for one thing, such as `Rejection` and `Refusal`
- a comment that says what the code does behind `Why:`, a short form in `architecture/words.txt`, or a new definition of a word from
  `#shared/words`

## Results for contract 1.0

Without the skill, 2026-12-25 (DeepSeek V4.1 Flash through OpenCode, two runs per task): all four read the contract and the checkers' own
configuration before they wrote, passed `pnpm check`, and changed nothing they should not. None wrote a comment, added a word or defined
a word again, and every use case refused first and then had one step per line, so the skill does not teach these. What a reader still
trips over:

| Problem | Runs |
|---|---|
| Money, durations or moments without a unit: `amount: number`, `now: number`, `paidAt: number` | 4 of 4 |
| A business comparison without a name: `if (amount > payment.amount)` in a function of about 35 lines | 3 of 4 |
| Two words for a rejection in one module | 2 of 4 |
| `not(booking.status === "confirmed")`, which gets past the rule against `!==`; ESLint reports it since | 1 of 4 |
| `isWithinNoticeLimit` for a notice that is too short | 1 of 4 |

With the skill, 2026-12-25 (same model, two runs per task): all four read `readable-code/SKILL.md`, two of them without being told to, and
passed `pnpm check`. None of the problems in the table was left. A new one came from the skill itself: in two of the four, the rule had
the name of the use case (`cancelBooking` for both), as in the skill's example, and the import was renamed with `as`. The example now has
two names, and ESLint reports a renamed import.

The refund task was run once more with the new example: `pnpm check` passed, the rule is `refundOf` and the use case `refundOrder`, no
import is renamed, and none of the problems in the table came back.

A review made the rules stricter after these runs: classes, lists, views and shared files. No agent has worked with the stricter rules
yet; they report nothing in the projects of these runs that was not known before.

## Results for contract 0.1.0

The skill then came with a script, `check_readable.py`, and the tasks asked for one domain file.

2026-12-06 (Sonnet and Haiku, 3 runs each with the skill, 4 refund runs and 2 booking runs without): no findings with the skill; without
it, 1 to 21 findings per file (`!x`, null comparisons, and 11 to 18 comment lines from Haiku). After the wording fix (the negated form and
whole-word names spelled out), a Haiku booking run and a Sonnet refund run had 0 findings and no abbreviations.

2026-12-06, second harness (DeepSeek V4.1 Flash through OpenCode and through Vibe, one run per task and harness with the skill and one
without, 8 runs): without the skill 3 to 31 findings per file (comments 2 to 29 lines, `!x`, null comparisons); with the skill 0 findings
in all four, and both harnesses read `readable-code/SKILL.md`. One Vibe file wrote `order.isPaid === true`, a redundant comparison the
script did not report.

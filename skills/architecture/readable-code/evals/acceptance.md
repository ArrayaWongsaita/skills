# Acceptance checks for readable-code

Give a fresh agent the skill and each task below, one TypeScript file per task, in a scratch folder. Run
`python3 scripts/check_readable.py <folder>`; every file must exit 0. Then read each file: conditions are words
(`isMissing`, a named opposite), there are no comments, no abbreviations such as `MS`, and the rule still does what the task says.

Tasks (made-up, domain layer, a missing input, a reason as data, no throwing):

1. Refund: allowed when the order is paid, not already refunded, paid within 30 days, and the amount is not above the amount paid.
2. Booking cancellation: allowed when the booking is confirmed, not cancelled, and starts at least 24 hours from now.

Run each on two model sizes and compare with a run without the skill on the same task: the checker should report findings for the run
without the skill and none for the run with it.

Result on 2026-12-06 (Sonnet and Haiku, 3 runs each with the skill, 4 refund runs and 2 booking runs without): no findings with the
skill; without it, 1 to 21 findings per file (`!x`, null comparisons, and 11 to 18 comment lines from Haiku). After the wording fix (the negated form and whole-word names spelled out), a Haiku booking run and a Sonnet refund run had 0 findings and no abbreviations.

Second harness, 2026-12-06 (DeepSeek V4.1 Flash through OpenCode and through Vibe, one run per task and harness with the skill and one without,
8 runs): without the skill 3 to 31 findings per file (comments 2 to 29 lines, `!x`, null comparisons); with the skill 0 findings in all four,
and both harnesses read `readable-code/SKILL.md`. One Vibe file wrote `order.isPaid === true`, a redundant comparison the checker does not report.

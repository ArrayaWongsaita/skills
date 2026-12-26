# With `foreman`

You are the foreman, and Claude advises you. `foreman` stays as it is; this page says where the consults go. The advisor never replaces the check you run yourself.

- **Intake:** turn the advisor on first. Add one question to your one round: how many consults, with your proposal from the table in `SKILL.md` (a unit is a part). Write the answer in `brief.md` under Caps and set it with `--limit` before the first consult: nobody is there to raise it later.
- **`plan`:** once, after the units are in `progress.md` and before you hand over the first one. Name the units, their done-commands and the order.
- **`done`:** for each unit, after you ran its check. Put the command and its output in the question. The unit is `done` after the points are dealt with.
- **`stuck`:** when a worker has failed the same check twice, before you take the unit over.
- **`stop`:** do not end the job. Mark the unit `blocked`, keep Claude's question for the user, and go on with the other units.
- **`usage-limit`, or any other failure:** write "not reviewed" and the reset time in the unit's row in `progress.md` and go on. After the reset, or before the final report, ask `done` once for what was not reviewed: it covers everything since the last review.
- **No consult left:** go on, and list the units that were not reviewed.
- **One worker turn at a time,** also on separate files: Claude sees all changes since the last review, and two units at once would be mixed.
- **Only you ask.** Do not name this skill in a worker's message.
- Log in `decisions.md` each point of advice you did not follow, with why.

In the final report, add the lines of `--summary`, and say for each unit whether Claude reviewed it.

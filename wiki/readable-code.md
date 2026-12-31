---
summary: The readable-code skill: what was tried and dropped, and how to measure a change of its text
covers: [skills/coding/readable-code/SKILL.md]
about: [skills/coding/readable-code]
---
## Decisions
- One sentence of the request is one line of code, numbers and conditions stand where they are used, and the reply ends with the request and the code side by side, which a script prints from the code and from real calls: "Approaches" in the [design](../docs/superpowers/specs/2027-01-01-readable-code-design.md).
- The script asks and never fails a build. Fixed limits stop good code too.
- The two side by side are what the skill is for. One sentence about style alone makes code nearly as short, so each further rule has to prove itself in a trial: "Results" in the design.

## Pitfalls
- Workers copy the example and skip the list. To change what they write, change the example first. Without the list small programs stay the same, and larger ones get more functions.
- A rule against something makes them hide it: after "no `let` that changes", one put the count into a `.reduce` with side effects.
- What a writer fills in by hand is told from memory: five programs gave no price back, and all five tables that their writers wrote by hand had a price as the outcome. So the script makes the calls and looks the lines up. Do not go back to a table by hand to make the skill shorter.
- A name can switch a step off: with `proof.ts` half of the workers left the step out ("counts as a test, and the task wants none"), with `sentences.ts` nobody did. A list is told again in other words, a block of printed text is copied.
- Read the thoughts of workers whose programs fail before you believe a difference between two versions. Nine programs counted as faulty for a while, because "from the 15th day after it was ready" has two readings and the hidden test knew one.
- A question of the script pushes. The one about long functions turned a flow of 36 lines into four functions, so it starts at 40 own lines. The one about decisions that no sentence names turned `?? refuse(…)` into `!`, so the block names those lines for the reader and the writer is not asked. The one about a long way to a call made workers hide what they called behind a name. Let the script settle what it can before you add a question.
- Advice pushes too: "a reason and its status" as an example of a table made six workers put every status of an HTTP service into one, away from the lines that refuse.
- What makes the block dear is thinking up calls and answers for the script, not copying it. The text says to run the scripts without opening them, because workers that opened them planned for the questions.
- Read the block as somebody who has nothing else. `cancel(1)  →  950` could not be checked for 41 versions, because the price stood only in the file that is deleted.
- The block can be green while the code is wrong: it holds what its writer thought of. Four fresh reviewers all found the fault that a writer's block did not show, two with the skill and two without.
- An example that you add after a run comes easily from the task of that run, and then the measure flatters the text. Take examples from subjects that no task has, and measure the last version with tasks that no version has seen.
- To compare two versions of the text, count the lines that a reviewer has to read for each sentence. Not useful: a model that ranks programs, small local models, planted faults for a strong model. See "What showed nothing" in the design.

# consultant: design

Status: approved by the owner on 2027-01-01, and built the same day. What came of the runs named at the end is in [trial.md](../../../skills/meta/consultant/evals/trial.md). The trials behind the design ran on 2027-01-01 too, each round with the owner's yes.

## Why

The owner wants to think a piece of work through with an agent before it is built, so that both see the same goal, and wants a skill of their own for it that gets better with each job. `superpowers:brainstorming`, used until now, keeps its records in a structure of its own that is not linked with the project's wiki, and it changes with somebody else's releases.

The owner's own sessions on one machine show what to answer. 249 follow-up messages from 41 sessions were read and sorted by hand:

| Share of the messages | Answer |
|---|---|
| 51% could be said only when there was a result to look at | samples before the brief |
| 31% a question would have brought out | one open question, which also asks what must not happen |
| 11% asked the agent to look again for what is missing | it does so before it shows the whole |
| 7% had been said before | the project's wiki, and the skill itself for how to work with the owner |

15 wishes came back 62 times: 35 times in the same project, 15 times in another one about how to work with the owner, and 12 times in another one about one kind of content. The last kind is said once more in the new project and is then in its wiki.

## What was tried

Two made-up jobs, each with 16 hidden needs. A simulated user tells a need only when it is asked for, or when it sees the thing. The score is the share of needs that somebody who builds from the brief would meet, weighted by the shares above. Claude Sonnet was the consultant.

| | No skill | Long draft, about 2,000 words | Cut draft, 853 words |
|---|---|---|---|
| Fewer no-shows in a rehearsal room: an open problem | 0.43 | 0.83 | 0.84 |
| A spreadsheet lesson: the project has a model and rules for it | 0.76 | 0.81 | 0.78 |
| Answers the user had to give | 5 and 3 | 7 and 4 | 6 and 6 |

- **The gain is the samples.** Without a skill Claude wrote the brief after one or two answers and made no sample unless asked, so it never heard what people say only on seeing something.
- **What Claude does by itself is not in the skill:** it read the wiki first and objected on its ground, numbered its proposals, and marked its own assumptions.
- **With a model in the project the skill brought nothing that can be measured,** and took twice the answers. So there is a short way for such work.
- **DeepSeek V4.1 Flash is no consultant:** no skill 0.62, superpowers 0.60, two drafts 0.66 and 0.70, and it misread a study it cited. The talk needs the stronger model. Whether a cheaper one builds well from such a brief was not tried.

Limits: one run for each number, simulated users, two jobs. The rule for going on was written before the last two runs: 0.75 or more on average. The cut draft reaches 0.81 after a check by hand, and only 0.73 with the automatic judge alone. Two of its verdicts were changed, by a yardstick older than these runs: two links in one message count like a page with both buttons, and the gentle hints stand in the sample that the brief names. One verdict was changed against "no skill", from 0.64 to 0.60 on average.

## The skill

`skills/meta/consultant/SKILL.md`, one file of about 1,200 words with the section on reporting problems, and no script. It starts only when the user calls it by name.

How much it talks depends on the work:

| The work | First message | After the yes |
|---|---|---|
| for fun, or done in less than an hour | the playback, with one sample | built at once, without a brief |
| for real, with a model for it in the project | the playback, with one sample made after the model | the brief |
| for real, and open | all steps | the brief |

`AGENTS.md` says in one line whether the project is for fun or for real. When it does not, the skill asks once and adds the line.

1. **Ask once, openly.** At most five lines on what is known, then one question with nothing to choose from: what should be different and for whom, what they have seen that they like or cannot stand, what must not be in it and must not happen to anybody. What they leave unanswered is asked again. A draft from an earlier session is continued.
2. **Show it before writing it.** Everything people will look at or read stays open until the user has seen a sample of it: three versions side by side that differ in how the thing works, with the user's real content and the hard part in each. What can be looked up is looked up and linked. A choice with a price is a numbered proposal, and an earlier design of the user is no limit. What nobody knows is an assumption, with how to find out.
3. **Look for what is missing,** as the user, as the builder, and on a bad day.
4. **Play it back:** a picture, what they said, what the agent decided, what it would add, what stays out, where it is least sure. Only a clear yes to this message counts.
5. **Finish the brief.** Each line says whose it is: said, agreed, wiki or the agent's own. The builder may improve only on the last kind. The final message has the sentence that starts a new session, and offers to commit the brief when the build happens in another worktree or on another machine.
6. **When the work is done,** the user calls it again, and the builder has reminded them to. What should outlive the job goes to the wiki by the rules of `project-wiki`, after one list and a yes, and the folder of the job is deleted.

| Place | What it holds |
|---|---|
| `.consult/<slug>/` in the project | the brief and the samples of one job, until step 6 |
| the project's wiki, or `AGENTS.md` for what every task needs | what should outlive the job |

Nothing is kept in the home folder.

## Approaches

1. **Stay with superpowers, and tell it in `AGENTS.md` to read and write the wiki.** Free, and possible today. But how it asks and shows stays as it is, nobody closes the job, and an update can undo it.
2. **A talk mode in `project-wiki`.** One skill less. But that skill would have two jobs, and a project without a wiki could not use it.
3. **A small skill of its own that uses the wiki when there is one (chosen).** Every part can be changed, and it works for lessons, texts and code. It has to be looked after, and one more name has to be remembered. The owner said yes to it after the test without a skill.

Dropped on the way: pages with the owner's wishes in the home folder, and rules in the global `CLAUDE.md`. The owner works on several machines and decides differently from project to project.

## It fails, even if it works, when

- it asks and shows so much that the owner stops calling it;
- the three samples are one idea in three colours, and nobody learns anything from them;
- jobs are never closed, so the folders pile up and the wiki learns nothing;
- the session that should build starts the design talk again, because superpowers is on there.

## Not in this version

- Starting by itself, or in the place of superpowers. The owner decides that after two or three real jobs.
- Taking rules over from another project's wiki. One sentence to the agent does it.

## Calls made while writing

- The name, and the place under `meta/`.
- "For fun" or "for real" stands in `AGENTS.md` and not on a page, because `project-wiki` puts there what every task needs. A project without `AGENTS.md` gets the line in the brief.
- Git does not ignore `.consult/`, so that removing a worktree warns before the brief is lost. The skill commits it only when asked, and the brief tells the builder to leave it out. It holds the owner's words, so in a public repository that is for the owner to decide each time.
- The simulated user, the judge and the made-up jobs move to `evals/`, so that a later change can be tried before it is used. They call models, so no unit test runs them.
- Not tried yet, because it came in after the runs or had no job for it: both short ways, asking an unanswered question again (the lesson lost "no score and no quiz" that way), going on from a draft, the last lines of the brief and of the final message, and the shorter text of step 6.

## How we will know

- The repository's checks for every `SKILL.md`, and a run of the simulated user with a stand-in for the model.
- Before the merge, four runs with Claude Sonnet. The approval of this document is the yes to them:
  1. the lesson again, by the short way;
  2. a small job for fun;
  3. the closing step;
  4. a new session with superpowers on that gets the final sentence. It should build without a new design talk, leave `.consult/` out of its commit, and remind the user to close the job.
- In use: the follow-up messages in the first three real jobs. Until now the median was four in a session. One that a question or a sample would have brought out is a fault of the skill and is filed with `report-skill-issue`.

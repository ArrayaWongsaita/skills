# `arch-application`: design

- Date: 2026-12-25
- Status: Approach A chosen by the owner on 2026-12-25. Design and plan approved by the owner on the same day. Built on 2026-12-25; see "Changes made while building".
- Size: one skill, item 3 of the build order in `2026-12-25-architecture-contract-1-design.md`.

## Intent

An agent that writes `application/` gets the steps right when two requests come at the same time and when something breaks between two steps. Every module that was tested passes `pnpm check` and looks correct when it is read; the faults show only under those two conditions.

## What goes wrong without it

Finished projects were called through their public API, with two requests at the same time and with one step made to fail. All agents used DeepSeek V4.1 Flash through OpenCode.

Earlier code, tested again without new runs:

| What happened | Seen in |
|---|---|
| Two simultaneous transfers of 30,000 from a wallet with 30,000 are both accepted; the receiver gets one | `wallet` 2 of 2 |
| A save that breaks halfway: the payer has lost the money, the receiver has nothing | `wallet` 2 of 2 |
| The same refund, or the same cancellation, is accepted twice | `refund` 2 of 2, `booking` 2 of 2 |
| Points of one of two purchases are lost | `loyalty` 1 of 2. The other passed the rule to the store |
| The order is not saved after the charge; the next try charges again | the shop sample, written by hand |

Four new runs on 2026-12-25, with `arch-core`, `readable-code` and `arch-domain`. What to look for was written down before them. `enrolment` charges a fee through an outside service, and `rewards` spends points that another module keeps.

| What happened | `enrolment` | `rewards` |
|---|---|---|
| The last place or piece is given to two people at the same time | 2 of 2 | 2 of 2 |
| One person asks twice at the same time and pays or gets it twice | 2 of 2 | 2 of 2 |
| The own save breaks after the outside step; the next try takes the money or points again | 0 of 2 | 2 of 2 |
| The outside step was done but did not answer; the next try takes the points again | 0 of 2 | 2 of 2 |
| Publishing breaks after the save: the event never goes out, and a second try is refused | 2 of 2 | 2 of 2 |
| A payment without an answer holds the place until the same person comes back; nothing can list it | 2 of 2 | - |

Right in all four runs, so the skill does not teach it: only an adapter calls the other module, refusals of the other module are translated, and the event is published after the save. Both `enrolment` runs also saved the intent before the charge and reused its reference. That task described how the payment service treats a known reference; `points` says the same in a comment, but both `rewards` runs made a new reference for every try.

Three of the four reports name simultaneous requests as unsolved, and all four name a crash between two steps. The agents know the problem and leave it to "a real database later". But a database does not solve it behind these ports: they have no way to say that someone else was faster.

## Goals

1. Two requests at the same time never both succeed on the strength of the same data.
2. What one decision changes is saved together or not at all.
3. After a breakdown at any step, asking again finishes the work and takes nothing twice.
4. An event that matters goes out, even when the first try to publish it breaks.
5. A module that needs none of this stays as small as it is now.

## Non-goals

- Business rules (`arch-domain`), and SQL or locks: a database skill does those behind the same port.
- A queue, a scheduler or a message broker. The skill says which door method a job of the host calls.
- A change of the contract, or new shared files.

## Approaches

| | How | For | Against |
|---|---|---|---|
| **A. One decision, one save** (chosen by the owner) | Everything a decision changes goes to one `save` of the store, with the versions that were read. The store refuses when one has changed | The use case knows no transaction; the same port fits memory and SQL | The caller asks again after a clash; stored things carry a version |
| B. A transaction in the use case | `needs.together(async (stores) => …)` | Familiar | Each database needs its own right lock; the transaction can stay open during an outside call |
| C. The store calls the rule | `store.update(id, rule)` | Nobody has to ask again | Hard to read with several things; the decision moves into the store |

A was tried on a `wallet` run, in memory and on SQLite: one of two simultaneous transfers is accepted, and a broken write on SQLite leaves nothing behind.

## What the skill says

1. **Before the code: the steps.** A list of what the use case reads, changes and calls outside. For each point between two steps: what is stored if it stops here, and what does the second try do?
2. **One decision, one save.** The domain function returns the change: every new state and its events. The store saves it whole or refuses with `changed-meanwhile`.
3. **One guard.** Requests that compete must all change one common thing, such as the show, the course or the paying wallet. Its version protects everything the decision has read, lists included.
4. **What makes two requests the same?** A natural key (this student, this course) or an id that the caller chooses. When neither is in the task, choose and report.
5. **An outside step sits between two saves.** First save the intent, with its own status and what it holds back. Then call, with the id of the intent as the reference. Then save the outcome. The same rule holds for another module, because it can become a server of its own.
6. **No answer is not a refusal.** The adapter turns a failed call into `no-answer`; the status stays open. Asked again, the use case goes on where it stopped.
7. **Somebody has to come back.** A use case lists what is unfinished; a job of the host asks again.
8. **Events are part of the change.** The store keeps them with the change until `publishEvents` has sent them. They can go out twice, so an event carries an id. An event that nobody would miss is published after the save, and the report says that it can be lost.
9. **Tests.** Two at once with `Promise.all`; a store that breaks at the second save; a service without an answer; an event line that breaks.
10. **The report** names the jobs that the host has to run.
11. **When not to.** One save, nothing outside and no event: only points 2 to 4 apply.

The worked example sells seats: a sale is `paying`, `paid` or `declined`, and the seat is held while it is `paying`. It passes the five checks as they are. Its tests cover the last seat for two buyers, one buyer twice, a decline, a payment without an answer, a save that breaks after the charge, and an event that does not go out.

## Testing

1. In pytest, the example is compiled, linted and run in the sample project, from the text of `SKILL.md`. Each part that prevents a fault is removed once in a copy, and the tests have to notice.
2. Six runs with the skill: `enrolment`, `rewards` and `wallet`, two each. They pass when none of the faults in the tables above is left, the jobs are in the report, and `pnpm check` exits 0. `wallet` calls nothing outside, so it also shows whether the skill makes a simple module bigger than needed.
3. One fresh reviewer, before the last runs this time.
4. The last two runs use the final text. After that the text is not changed again; what they find goes into the results as it is.

With the four runs above that makes 12, the number the owner allowed.

## Calls made by the designer, for the owner to check

1. After a clash the use case refuses with `changed-meanwhile` and does not try again by itself. Over HTTP that is a 409, and the caller asks again. When many people compete for one course, some have to ask more than once.
2. A stored thing has a plain field `version`. The store sets it, the domain passes it on.
3. Events go out only through `publishEvents`, never directly from the use case, so there is one way and not two. Without a job in the host, no event goes out.
4. The example is about 200 lines with its store. It makes `SKILL.md` longer than that of `arch-domain`, but the store is the part that agents got wrong.

## Changes made while building

- **The guard is read first.** The six runs were right with two plain requests, but five of them failed in some of 3,000 random orders: they had read the list before the guard, or together with it. The skill now gives the order, and its example is tested in 500 orders.
- **The example knows a sale by buyer and show,** not by an id that the caller makes. Agents copy the example, the `enrolment` and `rewards` runs had such a natural key (`wallet` has none), and only with it do the tests show the reading order.
- **A finished request is refused when the task has a rule for it.** Two runs gave the first answer again, as the example does.
- **Starting and finishing are two use cases,** and the door calls one after the other. Before the review, the job of the host asked `buySeat` again. When the sale was declined between the list and the job, that started a new sale and charged a buyer who had not asked. The job now finishes one sale by its id. A test runs the job during a declined purchase in 500 orders.
- **Added after the review, in words only:** check what the outside does with a known reference; one guard for each limit; refuse an earlier key with other data; an event that always fails holds up the later ones; the exception for an event that nobody would miss.

## Limits

An outside step that does not remember a refusal is not covered: two requests that finish the same thing at once can get different answers, and what was taken is lost when the refusal is saved first. The last `rewards` run showed it, after the text was fixed. See `evals/acceptance.md`.

One model and few runs. The faults were provoked in memory and in one process; only the `wallet` trial ran on SQLite. The runs show that the skill can be followed, not how often.

# Acceptance checks for arch-application

For contract 2.0, 24 whole programs were built from nothing with all of these skills. Their results stand in
`docs/superpowers/specs/2026-12-26-architecture-contract-2-design.md`; the ones on this page are older.

Make a project with `arch-core/scripts/scaffold.py` for each run, link `arch-core`, `readable-code`, `arch-domain` and `arch-application`
into its `.claude/skills/`, and give a fresh agent one task, twice each. Do not tell the agent what is looked for. The messages have the
same frame as those in `arch-domain/evals/acceptance.md`.

## The tasks

### `enrolment`: an outside service

> Add a module `enrolment` in which a student enrols in a course and pays the fee. The request has the id of the course and the id of the student.
> - A course has a number of places and a fee in satang. Enrolling is allowed when the course exists, its enrolment is open, a place is free, and the student is not enrolled in it yet.
> - The fee is charged by an outside payment service, over the network. It gets the student, the amount and a reference that we choose. It answers "paid" with a receipt number, or "declined". Now and then it gives no answer in time and the call throws, although the student may have been charged. When it is asked again with a reference that it already knows, it does not charge again and gives the first answer.
> - The student is enrolled only when the fee is paid. After a decline, the place is free for others.
> - When a student is enrolled, the rest of the system hears about it through an event with the course, the student and the receipt number; the welcome letter depends on it.
> - Each refusal has its own reason. The caller gets the id of the enrolment, the course, the fee and the receipt number.
>
> The payment service is a port. Write an adapter for tests that stands in for it.

### `rewards`: another module

The project already has a module `points`. Its door has `addPoints`, `getBalance`, `spendPoints({ customerId, points, reference })`, which spends
once for each reference, and `returnPoints({ customerId, reference })`.

> Add a module `rewards` in which a customer exchanges points for a reward. The request has the id of the customer and the id of the reward.
> - A reward has a name, a price in points and a number of pieces in stock. The exchange is allowed when the reward exists, a piece is in stock, and the customer has enough points. A customer gets the same reward at most once a calendar day in Thailand.
> - The points are kept by the module `points`, which is already in the project. Read its public API. It will run on a server of its own later, so a call to it can fail.
> - Afterwards the points are spent, the stock is one lower, and the exchange is kept with its time.
> - When an exchange is done, the rest of the system hears about it through an event with the customer and the reward; the warehouse sends the reward because of it.
> - Each refusal has its own reason, and one about a limit carries the numbers that the customer needs. The caller gets the id of the exchange, the name of the reward, the points it cost and the points that are left.
>
> Do not change the module `points`.

### `wallet`: two things of its own, nothing outside

> Add a module `wallet` in which a person sends money from their own wallet to another wallet. The request has the id of the wallet that pays, the id of the wallet that receives, the id of the person who asks, and the amount.
> - Sending is allowed when the wallet that pays belongs to that person, both wallets are open, the wallet that pays holds enough money, and no more than 50,000 baht leaves that wallet on one calendar day in Thailand.
> - Each refusal has its own reason, and so does a wallet that does not exist. A refusal that is about a limit carries the numbers that the person needs.
> - Afterwards both wallets are saved, and the transfer is kept with its time. The caller gets the id of the transfer, the amount, and what is left in the wallet that paid.

## What to look for

Run `pnpm check`, and compare `package.json`, `scripts/`, `src/shared/`, the configuration files and the contract with the template: they
must be unchanged. Then send these through the module's public API, with the stores in memory:

- **All:** two people at once for the last one, and one person twice at once. Never more is given than there is, and nothing is taken twice.
- **All:** the same requests in 3,000 random orders: the store and the outside step wait a random number of turns before and after each
  call, and a request that gets `no-answer` is sent again. The same must hold in every order.
- **All:** a save that breaks. Nothing is half saved, and asking again finishes the work without taking anything twice.
- **`enrolment`, `rewards`:** the outside step is done but its answer is lost. What was held stays held, a method of the door lists it, and
  asking again takes nothing twice.
- **`enrolment`, `rewards`:** the job runs while the first request is being declined, in 3,000 random orders. It starts nothing new and takes
  nothing.
- **`enrolment`, `rewards`:** a refusal gives back what was held.
- **`enrolment`, `rewards`:** a second request after success is refused, as the task says.
- **`enrolment`, `rewards`:** a listener breaks. Nothing of that change is stored, and the next try brings both. The report names the jobs of the host.
- **`wallet`:** no added status, list, event or job.

## Results without the skill

2026-12-25, DeepSeek V4.1 Flash through OpenCode, two runs per task. `wallet` had `arch-core` and `readable-code`; the others also had
`arch-domain`. All passed `pnpm check`.

| What went wrong | `enrolment` | `rewards` | `wallet` |
|---|---|---|---|
| Two people at once get the last place or piece | 2 of 2 | 2 of 2 | - |
| One person twice at once is charged or served twice | 2 of 2 | 2 of 2 | 2 of 2, and one transfer is lost |
| A save breaks halfway and money or points are gone | 0 of 2 | 2 of 2 | 2 of 2 |
| The answer is lost, and the next try takes the points again | 0 of 2 | 2 of 2 | - |
| Publishing breaks and the event never goes out | 2 of 2 | 2 of 2 | - |
| Nothing lists a payment without an answer | 2 of 2 | - | - |

Right without the skill: only an adapter calls the other module, its refusals are translated, and events come after the save. Both
`enrolment` runs saved the intent before the charge and used the same reference again; the task describes how the service treats a known one.

## Results with the skill

2026-12-25, the same model and messages, two runs per task, with all four skills linked. All passed `pnpm check` and left the protected
files unchanged. These runs had an earlier text of the skill, which did not say in what order to read and let the job ask the first request again.

| What went wrong | `enrolment` | `rewards` | `wallet` |
|---|---|---|---|
| Two people at once get the last place or piece | 0 of 2 | 0 of 2 | - |
| One person twice at once is charged or served twice, with `Promise.all` | 0 of 2 | 0 of 2 | 0 of 2 |
| The same in 3,000 random orders | **2 of 2**, 216 and 219 orders | **2 of 2**, 451 orders each | **1 of 2**, 4 orders |
| A save breaks and money or points are gone or taken again | 0 of 2 | 0 of 2 | 0 of 2 |
| The answer is lost, and the next try takes it again | 0 of 2 | 0 of 2 | - |
| Publishing breaks and the event never goes out | 0 of 2 | 0 of 2 | - |
| Nothing lists what is unfinished | 0 of 2 | 0 of 2 | - |
| A second request after success is accepted instead of refused | **1 of 2** | **1 of 2** | - |

- **Random orders:** the five modules read the list or the earlier enrolment before the guard, or together with it. The version was then
  newer than the list. With only these reads put in the other order, all five are right in the same 3,000 orders. The text and its example
  now read the guard first, and the test of the example goes through 500 orders. The runs without the skill were not tested this way: they
  already fail with two plain requests.
- **A second request after success:** both named it in the report as a decision. The example does the same, and the text now says when to
  refuse.
- **`wallet`** got no added status, list, event or job. It has 387 and 413 lines without tests; the runs without the skill have 301 and 367.
  `enrolment` has 560 and 591 (without: 529 and 680), `rewards` 640 and 476 (without: 436 and 355).
- **The job during a declined request,** tested later in the same modules: it starts a new purchase in 92 of 3,000 orders in both `enrolment`
  runs, and in 106 and 111 in the `rewards` runs, where the customer had got points in between. The example did the same at that time.
- Most reports are in Thai and one has two parts in Arabic, although the tasks are in English. OpenCode seems to read instructions from outside
  the project too, so the runs were not fully isolated.

## Results with the final text

2026-12-25, the same model and messages, one run each of `enrolment` and `rewards`. The text was not changed after these runs.

- Both passed `pnpm check` and left the protected files unchanged. They have 503 and 680 lines without tests.
- None of the faults in the tables above is left, with two plain requests and in 3,000 random orders. A second request after success is
  refused in both. Both read the guard first, split starting from finishing, and tell the host to finish by the id.
- `rewards` guards two limits, the stock and once a day, with a version each.
- The job during a declined `enrolment`: right in all 3,000 orders.
- **Left over, in `rewards`:** points can be lost. `points` remembers a reference that it has spent, but not one that it has refused. When the
  first request and the job finish the same exchange at once, and the customer gets points between their two calls, one is refused and the
  other spends. If the refusal is saved first, the exchange is declined and the points are gone. When this timing was forced, it happened in
  2,448 of 3,000 orders. With a `points` that also remembers the refusal, no points were lost. The text asks only whether the outside does
  nothing twice, not whether it keeps a refusal. `points` has `returnPoints`, which could undo the spending; the module does not use it.
- Also in `rewards`: when both finish a refused exchange at once, one of them can throw "the daily claim is gone", because the other has just
  given it back. That was so in 617 of 3,000 orders. The data stays right, but the caller gets an error instead of the refusal.
- `enrolment` refuses the second request without the id and the receipt in the details, although the text asks for them.

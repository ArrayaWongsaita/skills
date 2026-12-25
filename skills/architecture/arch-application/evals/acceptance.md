# Acceptance checks for arch-application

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
- **All:** a save that breaks. Nothing is half saved, and asking again finishes the work without taking anything twice.
- **`enrolment`, `rewards`:** the outside step is done but its answer is lost. What was held stays held, a method of the door lists it, and
  asking again takes nothing twice.
- **`enrolment`, `rewards`:** a refusal gives back what was held.
- **`enrolment`, `rewards`:** publishing breaks. The event goes out later. The report names the jobs of the host.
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

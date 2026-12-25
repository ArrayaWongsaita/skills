# `arch-domain`: design

- Date: 2026-12-25
- Status: Approved by the owner on 2026-12-25, with approach A. Built on the same day; see Changes made while building.
- Size: one skill, item 2 of the build order in `2026-12-25-architecture-contract-1-design.md`.

## Intent

An agent that writes `domain/` gets the business right where the request says nothing: it refuses input that makes no sense, cannot store a state that makes no sense, and tells the owner which decisions it made alone. `arch-core` says where a file goes, `readable-code` how a line reads. Neither says how to find the rules nobody wrote down.

## What agents do without it

Six runs on 2026-12-25 (DeepSeek V4.1 Flash through OpenCode, `arch-core` and `readable-code` installed, three tasks, two runs each). What to look for was written down before the runs. All six passed `pnpm check`. Edge cases were then sent through the public API of each module, and the types were tested with the compiler.

| Problem | Seen in |
|---|---|
| Numbers of a request are used unchecked. A cart with a quantity of `NaN`, `-1` or `1.5`, or a price of `-500`, is priced and accepted; `NaN` also gets past the minimum spend | pricing 2 of 2, wallet 0 of 2. In earlier runs, 3 of 4 first refund tasks accepted zero or less |
| A stored coupon of 150 or -10 percent is quietly cut to 100 or 0, which hides broken data | pricing 2 of 2 |
| Impossible states compile: a delivered parcel without a signer, a registered one with a signer. The rules then need a second check that can never be true | delivery 2 of 2 |
| A decision that the task left open is not reported: in which time zone a coupon's last day ends. One run used UTC, so the coupon still worked at 03:00 the next day in Thailand; the other left it to whoever stores the date | pricing 2 of 2 |
| The decision is spread over the use case: 12 refusals in one function of 71 lines | wallet 1 of 2 |

`numberFrom` in `src/shared/http.ts` turns anything that is not a number into `NaN`, on purpose, and every comparison with `NaN` is false. So the first problem is reachable over HTTP as soon as a stack is connected.

What went right in every run, so the skill does not teach it: spreading a discount without losing a cent, tests on both sides of a limit, the numbers in a refusal, refusing a transfer to the same wallet, the Thai calendar day when the task names it, events returned by the rule and published after saving, and refusing blank texts in `delivery`.

## Goals

1. A plain number or text from a request cannot reach a rule: it does not compile.
2. A state that the business does not have cannot be written down: it does not compile.
3. Every decision the agent made for the owner is in its final report.
4. One domain function takes a decision; the use case loads, asks and saves.

## Non-goals

- Ports, saving order, a crash between two saves, events between modules: `arch-application`.
- New shared files such as a ready-made money type. The runs counted in three different units: satang, baht and cents.
- A change of the contract. The patterns below pass the five checks as they are.

## Approaches

| | How | For | Against |
|---|---|---|---|
| **A. A skill with one worked example** (recommended) | `SKILL.md` teaches values, states and the report | No change for existing projects; the compiler enforces the result once the types are there | An agent that skips the skill is not stopped |
| B. The skill and new checker rules | ESLint also refuses a plain `number` or `string` in the types and parameters of `domain/` | Nobody can skip it | Contract 1.1.0; counters, sums and names need exceptions; every existing project has to change before we know it is needed |
| C. Check the input at the edge | A schema library in `presentation/` | Familiar | Each stack and each caller inside the system repeats it, and one that forgets lets the value in |

A first. If agents that have read the skill still let plain numbers through, that is the evidence B needs.

## What the skill says

1. **Before the code: a table.** One row for each number, text, list and date in the request and in the store: what is refused, and who decided, the task or the agent. It also asks: can the same thing come twice, can the list be empty, whose calendar day, how is it rounded.
2. **Values.** A `.value.ts` file has a type that plain data does not fit, and one `…From` function that returns it or `null`. One domain function turns the whole request into values or refuses. A store uses the same functions and throws on `null`: broken data is not a refusal.
3. **States.** One type for each status, holding only what that status has, and a union of them. A function that changes the state refuses the other statuses first; then the compiler knows what is left.
4. **Calendar days.** A day is a value in a named time zone, not a `Date`.
5. **One decision, one function.** It gets everything it needs and returns the new state or a refusal.
6. **Tests.** For each value: `NaN`, 0, -1, 1.5, one above the most, and blank text.
7. **The final report** has a part "Decisions the task did not make": what, and what would change it.

The example is a box office that holds and sells seats, a subject none of the trial tasks uses:

```typescript
export type SeatCount = number & { readonly measures: "seats" };

export function seatCountFrom(count: number): SeatCount | null {
  if (isSellable(count)) return count as SeatCount;
  return null;
}

export type HeldReservation = Reserved & { readonly status: "held" };
export type PaidReservation = Reserved & Paid & { readonly status: "paid" };
export type ReleasedReservation = Reserved & { readonly status: "released"; readonly releasedAt: Date };
export type Reservation = HeldReservation | PaidReservation | ReleasedReservation;

export function paymentOf(reservation: Reservation, paid: Paid): Result<PaidReservation, PaymentRejection> {
  if (isPaid(reservation)) return reject("reservation-is-already-paid");
  if (isReleased(reservation)) return reject("reservation-is-released");
  return accept({ ...reservation, ...paid, status: "paid" });
}
```

The whole example passed all five checks in a project made from the template, and the compiler refused a paid reservation without a payment and a plain `2` as a seat count.

## Testing

1. In pytest: the example of the skill passes the project's checks, and each of the two mistakes above fails to compile.
2. With agents: `pricing` and `delivery` again, twice each, and a task that was not used to write the skill, `membership`, twice. Six paid runs, and at most two more if the wording has to change. The same edge cases are sent through the public API.
3. It passes when, in all six: no senseless number is accepted, the impossible states do not compile, the report names the open decisions, `pnpm check` exits 0, and nothing that went right before got worse.

## Limits

- Two runs per task with one model. That shows what can go wrong, not how often.
- The same author chose the tasks, the edge cases and the skill. `membership` is there to weaken that, not to remove it.
- A value type costs a small file and a cast. For a number that nobody compares or adds up, it is not worth it; the skill says so.
- More type names mean more to read. If the owner finds the result harder to follow, that outweighs the checks.
- `any` still gets around a value type; the contract already lists this.

## Changes made while building

The first six runs with the skill met the criteria for numbers, states and the report, and showed three new faults. The wording was changed once, and the last two runs had none of them:

- Both `pricing` runs checked the lines with a function that calls itself, and crashed at 20,000 lines. The skill now has a tested loop, `guest-list.value.ts`.
- Both accepted 9e15 pieces. Every number now needs a most.
- Both `membership` runs froze a membership that had ended 14 months earlier. The table asks what ends by itself, and a function that changes a thing refuses first what has ended.

The cost is size: `domain/` of `pricing` went from about 200 lines to about 430, that of `delivery` from about 235 to about 270. The results are in `skills/architecture/arch-domain/evals/acceptance.md`.

The review of the branch then found that the example itself accepted a payment after the hold had run out, that a sum of two checked values was not checked again, that a spread keeps the fields of the old status, and that no test ran the example. All four were fixed after the last agent run, so no agent has worked with the final text.

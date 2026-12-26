---
name: arch-domain
description: Use when a module of an architecture project gets its first rules in `domain/`, when a request brings a number, a text or a day of a kind that no rule checks yet, when something gets a status, or when a task leaves a business decision open.
---

# Domain

`domain/` decides from values that are already checked, about things that can only be in a state the business has. `pnpm check` cannot see whether a rule accepts nonsense: a cart with `-1` pieces passes every check. This skill makes such a mistake a compile error, and makes the decisions that the task left open visible to the owner.

The contract, `docs/architecture/contract.md`, says where a file goes. `readable-code` covers names and conditions.

## 1. Before the code: the table

List every number, text, list and date that comes in with a request or out of a store. Fill in each row before you write a type:

| Comes in | Refused or broken | Decided by |
|---|---|---|
| `seats` | not a whole number, below 1, above 8 | the task: at most 8. Me: whole, at least 1 |
| `guestName` | blank, more than 100 characters | the task. Me: the most |
| the moment of paying | more than 15 minutes after the hold | the task |
| "the day of the show" | nothing | me: the day in Bangkok, where the hall is |

Then ask of each request:

- Can the list be empty? Can the same thing be in it twice, or on both sides?
- Whose calendar day is it, and does the last day still count?
- What ends or runs out by itself, only because time passes?
- What is left after rounding, and who gets it?

Every "me" goes into your final report (step 6).

## 2. A checked value has its own type

A route table reads a field with `number`, which gives `NaN` for anything that is not a number, and `<`, `>` and `===` with `NaN` are always false, so `if (seats > MOST_SEATS)` lets it pass. Say what is allowed, in one `…From` function:

```typescript
// seat-count.value.ts
const MOST_SEATS = 8;

export type SeatCount = number & { readonly measures: "seats" };

export function seatCountFrom(count: number): SeatCount | null {
  if (isSellable(count)) return count as SeatCount;
  return null;
}

export function seatsTogether(first: SeatCount, second: SeatCount): SeatCount | null {
  return seatCountFrom(first + second);
}

function isSellable(count: number): boolean {
  return Number.isSafeInteger(count) && count >= 1 && count <= MOST_SEATS;
}
```

- Every number has a most, also when the task names none. Above 9,007,199,254,740,991 whole numbers are no longer exact, so choose a most that keeps every sum and product far below it.
- Rules and entities use `SeatCount`, never `number`, for what came from outside. A plain number then does not compile.
- One unit has one type: `Satang` for a price, a fee and what is paid back, in `src/shared/` when several modules use it. With a type for each use, the code casts one into the other.
- Arithmetic gives a plain number again. The function that calculates stands in the file that owns the type of the result, and knows only the arithmetic, such as `halfOf(price)`. When half goes back is said by a rule, with its limit. When the result has a limit, as 5 + 5 seats has, it goes through `…From` again, as in `seatsTogether`. When it has none, such as a total or a fee, the function casts it: the mosts of its parts keep it exact, and a refusal that can never come is one more line to think about.
- A text that a person writes, such as a name or a reason, is checked the same way: not blank, and not longer than a most. An `Identifier` needs no check: one that does not exist is not found.
- One function in the domain turns the whole request into values or refuses, as `seatsHeld` does below.
- A limit judges once, on the way in. What the module's own store has saved is only cast when it comes back, so it stays readable when the limit becomes stricter. What others write, such as a file or a table that is filled by hand, comes in like a request: the adapter sends it through `…From` and throws when it does not fit. Never cut it to fit. What another module of the program gives was judged there, so its limits do not stand here a second time.

A list is checked in a loop, and the refusal says which line it was. The array that the function makes for itself may grow. A function that calls itself for each line crashes on a long list:

```typescript
// guest-list.value.ts
import { accept, reject, type Result } from "#shared/result";
import { isBlank, isEmpty } from "#shared/words";

export type GuestName = string & { readonly names: "a guest" };
export type GuestListRejection = "guest-list-is-empty" | "guest-name-is-blank";

export function guestListFrom(names: readonly string[]): Result<readonly GuestName[], GuestListRejection> {
  if (isEmpty(names)) return reject("guest-list-is-empty");
  const guests: GuestName[] = [];
  for (const [index, name] of names.entries()) {
    if (isBlank(name)) return reject("guest-name-is-blank", { line: index + 1 });
    guests.push(name as GuestName);
  }
  return accept(guests);
}
```

## 3. Every status has its own type

A type holds only what its status has. No field is there "for later", as `null`:

```typescript
// reservation.entity.ts
import type { Identifier } from "#shared/identifier";
import type { SeatCount } from "./seat-count.value";

export type ReservationId = Identifier<"Reservation">;
export type ShowId = Identifier<"Show">;
export type PaymentReference = Identifier<"Payment">;

type Reserved = { readonly id: ReservationId; readonly showId: ShowId; readonly seats: SeatCount; readonly heldAt: Date };
export type Payment = { readonly paidAt: Date; readonly payment: PaymentReference };

export type HeldReservation = Reserved & { readonly status: "held" };
export type PaidReservation = Reserved & Payment & { readonly status: "paid" };
export type ReleasedReservation = Reserved & { readonly status: "released"; readonly releasedAt: Date };
export type Reservation = HeldReservation | PaidReservation | ReleasedReservation;

export function isPaid(reservation: Reservation): reservation is PaidReservation {
  return reservation.status === "paid";
}

export function isReleased(reservation: Reservation): reservation is ReleasedReservation {
  return reservation.status === "released";
}
```

```typescript
// seats-held.rule.ts
import { accept, reject, type Result } from "#shared/result";
import { isMissing } from "#shared/words";
import type { HeldReservation, ReservationId, ShowId } from "./reservation.entity";
import { seatCountFrom } from "./seat-count.value";

export type SeatRequest = { readonly showId: ShowId; readonly seats: number };

export function seatsHeld(id: ReservationId, request: SeatRequest, heldAt: Date): Result<HeldReservation, "seat-count-is-invalid"> {
  const seats = seatCountFrom(request.seats);
  if (isMissing(seats)) return reject("seat-count-is-invalid");
  return accept({ status: "held", id, showId: request.showId, seats, heldAt });
}
```

```typescript
// reservation-paid.rule.ts
import { accept, reject, type Result } from "#shared/result";
import { timeAfter } from "#shared/words";
import { isPaid, isReleased, type HeldReservation, type PaidReservation, type Payment, type Reservation } from "./reservation.entity";

export type PaymentRejection = "reservation-is-already-paid" | "reservation-is-released" | "hold-has-run-out";

const HOLD_MINUTES = 15;

export function reservationPaid(reservation: Reservation, payment: Payment): Result<PaidReservation, PaymentRejection> {
  if (isPaid(reservation)) return reject("reservation-is-already-paid");
  if (isReleased(reservation)) return reject("reservation-is-released");
  if (hasRunOut(reservation, payment.paidAt)) return reject("hold-has-run-out", { holdMinutes: HOLD_MINUTES });
  return accept({ ...reservation, ...payment, status: "paid" });
}

function hasRunOut(held: HeldReservation, moment: Date): boolean {
  return moment > timeAfter(held.heldAt, { minutes: HOLD_MINUTES });
}
```

Refuse the other statuses first, each with its own reason. After that the compiler knows which one is left, and `paid` cannot be forgotten. When all other statuses have the same reason, ask for the right one instead: `if (isHeld(reservation)) return accept(…)`, and refuse on the last line.

Spread the old thing when the step adds fields. When it takes one away, take that one out by name and spread the rest, as `heldAgain({ releasedAt, ...reservation }: ReleasedReservation)` does. `{ ...released, status: "held" }` compiles too, but the object still has its `releasedAt`, and a store would save it. Never list the fields that stay: every new one would have to be added there.

Some things change without a step: a hold runs out, a contract ends. Nobody saves that, so the stored status still says `held`. Give every function that changes the thing the current moment or day, and refuse what has ended, as `hasRunOut` does above. When the end moves other things too, such as a kept copy that goes to the next one in line, one function brings all that was found up to date for a moment, and every decision begins with it. A decision that leaves it out is right only when a job has just come by.

Start from the shortest history: what is known when the thing is created, then what each step adds.

## 4. A calendar day is not a moment

"The last day", "per day" and "today" need a time zone. Make the day a value that names it, and compare days with days:

```typescript
// calendar-day.value.ts
export type CalendarDay = string & { readonly names: "a day in Bangkok" };

const DAY_IN_BANGKOK = new Intl.DateTimeFormat("en-CA", { timeZone: "Asia/Bangkok", dateStyle: "short" });

export function dayOf(moment: Date): CalendarDay {
  return DAY_IN_BANGKOK.format(moment) as CalendarDay;
}

export function calendarDayFrom(text: string): CalendarDay | null {
  if (isRealDay(text)) return text as CalendarDay;
  return null;
}

function isRealDay(text: string): boolean {
  const midnight = new Date(`${text}T00:00:00Z`);
  return Number.isFinite(midnight.getTime()) && midnight.toISOString().startsWith(`${text}T`);
}
```

`new Date("2026-02-30")` does not fail: it moves on to March. That is why `isRealDay` compares the day with the text it came from.

## 5. One decision, one function, one file

The domain function gets everything the decision needs, and returns the new state or the refusal. The use case turns ids into things, asks once, and saves. A use case with a row of business refusals holds a decision that belongs here.

Each decision has a `.rule` file that is named after it, as `reservationPaid` above, with its rejections, its limits and the questions that only it asks. The `.entity` file says what a thing is: its types, and the questions that several rules ask, such as `isPaid`. So the names of the files show what the module decides, and a new decision leaves the old files as they are.

When two ways lead to the same outcome, such as a payment that is declined and a ticket that is given back, which both free a seat, both call the one function that decides it. Written twice, the two drift apart, and each has tests that pass. In the same way a number is either stored, such as the seats that are left, or counted from what is stored. When a rule does both, it has to prove each time that they agree.

## 6. Tests and the report

The spec of a rule is a table that a reader can hold against the task without opening the rule: when, and what comes out. What it is about comes from the examples of the module, one for each status:

```typescript
// reservation.examples.ts
import type { HeldReservation, PaidReservation, ReleasedReservation } from "./reservation.entity";
import type { SeatCount } from "./seat-count.value";

const reserved = { id: "reservation-1", showId: "opera", seats: 2 as SeatCount, heldAt: new Date("2026-05-01T10:00:00Z") };

export const held: HeldReservation = { ...reserved, status: "held" };
export const paid: PaidReservation = { ...reserved, status: "paid", paidAt: reserved.heldAt, payment: "payment-1" };
export const released: ReleasedReservation = { ...reserved, status: "released", releasedAt: reserved.heldAt };
```

```typescript
// reservation-paid.rule.spec.ts
import { expect, it } from "vitest";
import { accept } from "#shared/result";
import { timeAfter } from "#shared/words";
import { held, paid, released } from "./reservation.examples";
import { reservationPaid } from "./reservation-paid.rule";

const lastMoment = timeAfter(held.heldAt, { minutes: 15 });

it("is paid until the last moment of the hold", () => {
  const payment = { paidAt: lastMoment, payment: "payment-1" };
  expect(reservationPaid(held, payment)).toEqual(accept({ ...held, ...payment, status: "paid" }));
});

it.each([
  { when: "the hold has run out", reservation: held, paidAt: timeAfter(lastMoment, { milliseconds: 1 }), reason: "hold-has-run-out" },
  { when: "it is paid already", reservation: paid, paidAt: lastMoment, reason: "reservation-is-already-paid" },
  { when: "it was released", reservation: released, paidAt: lastMoment, reason: "reservation-is-released" },
])("is refused when $when", ({ reservation, paidAt, reason }) => {
  expect(reservationPaid(reservation, { paidAt, payment: "payment-1" })).toMatchObject({ reason });
});
```

- Every spec of the module uses these examples, also that of its door. A row changes what it is about, `{ ...paid, showId: "circus" }`, and shows each value that its answer is worked out from.
- There is a row for each refusal, for the last value that passes a limit and the first that does not, for each status that the step does not allow, and for what has ended by itself. A moment is written from the limit, as `lastMoment` is.
- For every `…From` function, a table of what it refuses: `NaN`, `Infinity`, `0`, `-1`, `1.5` and one above the most for a number, blank for a text, 30 February for a day.

End your final report with this part. When there is nothing to list, write "none":

```
Decisions the task did not make
- <what I decided> - <where it is in the code> - <what changes if you want it otherwise>
```

## When not to

- A value that is only passed on, and that no rule reads, needs no type of its own.
- A thing without statuses needs no union. A module without rules has no `domain/`.
- Existing code that the task does not touch stays as it is. Say in the report where it accepts unchecked values.

## Reporting problems with this skill

When a script, a check or a rule here is wrong or does not fit, note at once what happened and where. At the end, offer once to report the notes with the `report-skill-issue` skill, or list them in your report when it is not installed.

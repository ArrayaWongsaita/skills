---
name: arch-application
description: Use when writing or changing use cases, ports, an in-memory store or the public API of a module in an architecture project, when one request changes or saves several things, when a use case calls a payment service, an outside API or another module, or when a module publishes events.
---

# Application

`application/` tells the steps. Read from top to bottom, a use case looks right even when two requests at the same time both get the last seat, or when a crash between two steps takes money for nothing. `pnpm check` sees neither. This skill makes every step safe to clash, to break and to be asked again.

The contract, `docs/architecture/contract.md`, says where a file goes. `arch-domain` covers the rules, `readable-code` the names.

## 1. Before the code: the table of steps

Write down each step that changes something or calls something outside, and what happens when it goes wrong:

| Step | It breaks here | The next try with the same request |
|---|---|---|
| save the sale as `paying`, which takes a seat | nothing is stored | starts again |
| charge, with the sale id as reference | the sale is `paying`, the money may be taken | charges with the same reference: taken once |
| save the sale as `paid`, with its event | the sale is `paying`, the money is taken | gets the first receipt, saves |

Then answer:

- **What makes two requests the same?** Something that is already in them, such as this buyer and this show, or an id that the caller makes and sends along. By it the next try finds what the first one left. When that was made with other data, such as another amount or quantity, refuse with a reason of its own: its answer would be wrong for this request. When a second request may just as well be a new one, such as sending the same amount again, say so in the report.
- **What does the decision depend on?** The show for its seats, the student for a limit of three courses. Step 2 needs these names.
- **Who comes back** when the caller does not? (step 4)

## 2. One decision, one change

A use case that reads, decides and saves by itself leaves room for another request in between, and both get the last seat. So it hands the decision to the store:

```typescript
const started = await sales.change({ showId, buyerId }, (found) => saleStarted({ id: ids.nextSaleId(), showId, buyerId }, found));
```

- **The first part names what the decision depends on.** Requests with a name in common wait for each other, so each one decides on what the one before it has saved. Every limit has its own name: with places per course and three courses per student, an enrolment names the course and the student.
- **`found` is what is stored about these names now.** The decision relies on nothing else that can change, and least of all on what the use case has read before. A count behind a limit includes the unfinished ones. A list in it has no order: who is first is a rule of the domain, by a moment or a number that is stored.
- **The decision is a function of the domain.** It gives back the whole change, or a refusal and nothing is saved. It cannot wait, so no payment and no other module is called while other requests are waiting.
- **All decisions of a module save in the same way:** a change lists the things as they are afterwards, the ids of those that are gone, and the events. Most of them also ask the same, so they share one `change`. A new use case then brings a function of the domain and its steps, and the store stays as it is.
- **No name in the first part is optional.** A list that nobody has loaded looks empty, and a taken seat looks free. A decision that has other names, such as one about all sales of a show, gets a function of its own beside `change`, with its own `found` and the same way to save.
- Two `change` calls for one decision are a fault: the process can stop between them.
- When a request has only an id, read the thing first, to learn the names that never change. `finishSale` takes the show and the buyer from the sale. It refuses only that the thing is missing: whose it is and in which state is said by the decision, and nowhere else.

What nobody competes for, such as a new show, needs no decision: the store has a plain `add` for it.

A module with a database has this one store and no second one in memory: that one would repeat every query, and its tests pass where the database refuses. Only a module without a database keeps its data in memory. Its `change` finds, decides and saves without an `await` in between.

## 3. An outside step stands between two changes

A payment service, an outside API and another module are all outside: they cannot be saved together with your own data, and another module can become a server of its own.

1. **Save the intent.** A status such as `paying`, which already takes what is needed: the seat, the piece in stock.
2. **Call,** with the id of the intent as the reference.
3. **Save the outcome,** decided on what is stored by then. A job or a second request may have been faster: then nothing changes, and everyone gets the stored outcome. After a refusal the sale is `declined` and takes no seat any more.

Never call first and save afterwards. When there are several outside steps, each has its own status. A call that only reads needs no intent.

**Check what the outside does with a reference that it already knows,** in the task, its documentation or its code. Asking again is safe only when it does nothing twice, also while the first call is still open, because a job does not see that somebody is waiting for it. The comment on the port makes this promise. When it does not promise that, ask it what became of the reference before you call again. When it cannot tell either, no job may repeat the call: list the open ones for a person, and say so in the report.

**No answer is not a refusal.** The adapter catches a failed call, logs the cause, and returns `no-answer`. Without the log a wrong key looks like a slow service for ever. The status stays open and what it takes stays taken, because the step may have happened. A refusal that your module cannot explain is broken: the adapter throws.

The example sells one seat to a buyer. Plain numbers keep it short; `arch-domain` gives them types of their own.

```typescript
// domain/sale.entity.ts
import type { Identifier } from "#shared/identifier";

export type ShowId = Identifier<"Show">;
export type BuyerId = Identifier<"Buyer">;
export type SaleId = Identifier<"Sale">;
export type ReceiptNumber = Identifier<"Receipt">;

export type Show = { readonly id: ShowId; readonly seats: number; readonly priceSatang: number };

export type SaleKey = { readonly id: SaleId; readonly showId: ShowId; readonly buyerId: BuyerId };
type SaleDetails = SaleKey & { readonly priceSatang: number };
export type PayingSale = SaleDetails & { readonly status: "paying" };
export type PaidSale = SaleDetails & { readonly status: "paid"; readonly receipt: ReceiptNumber };
export type DeclinedSale = SaleDetails & { readonly status: "declined" };
export type Sale = PayingSale | PaidSale | DeclinedSale;

export type BuyerAtShow = { readonly show: Show | null; readonly seatsTaken: number; readonly salesOfBuyer: readonly Sale[] };
export type SeatSold = { readonly name: "seat-sold"; readonly saleId: string; readonly showId: string; readonly buyerId: string };
export type TicketsEvent = SeatSold;
export type SaleChange = { readonly sale: Sale; readonly events: readonly TicketsEvent[] };

export function isPaid(sale: Sale): sale is PaidSale {
  return sale.status === "paid";
}

export function isDeclined(sale: Sale): sale is DeclinedSale {
  return sale.status === "declined";
}

export function isSettled(sale: Sale): sale is PaidSale | DeclinedSale {
  return isPaid(sale) || isDeclined(sale);
}
```

```typescript
// domain/sale-started.rule.ts
import { accept, reject, type Result } from "#shared/result";
import { isMissing, isPresent, not } from "#shared/words";
import { isDeclined, type BuyerAtShow, type Sale, type SaleChange, type SaleKey, type Show } from "./sale.entity";

export type StartRejection = "show-is-unknown" | "show-is-sold-out";

export function saleStarted(key: SaleKey, { show, seatsTaken, salesOfBuyer }: BuyerAtShow): Result<SaleChange, StartRejection> {
  const earlier = salesOfBuyer.find(takesSeat);
  if (isPresent(earlier)) return accept({ sale: earlier, events: [] });
  if (isMissing(show)) return reject("show-is-unknown");
  if (isSoldOut(show, seatsTaken)) return reject("show-is-sold-out");
  return accept({ sale: { status: "paying", ...key, priceSatang: show.priceSatang }, events: [] });
}

function takesSeat(sale: Sale): boolean {
  return not(isDeclined(sale));
}

function isSoldOut(show: Show, seatsTaken: number): boolean {
  return seatsTaken >= show.seats;
}
```

```typescript
// domain/sale-settled.rule.ts
import { accept, isAccepted, reject, type Rejected, type Result } from "#shared/result";
import { isMissing } from "#shared/words";
import { isSettled, type BuyerAtShow, type ReceiptNumber, type Sale, type SaleChange, type SaleId, type SeatSold } from "./sale.entity";

export type ChargeRejection = "payment-declined" | "no-answer";

export function saleSettled(saleId: SaleId, charge: Result<ReceiptNumber, ChargeRejection>, { salesOfBuyer }: BuyerAtShow): Result<SaleChange, "sale-is-unknown"> {
  const sale = salesOfBuyer.find(({ id }) => id === saleId);
  if (isMissing(sale)) return reject("sale-is-unknown");
  if (isSettled(sale)) return accept({ sale, events: [] });
  if (isAccepted(charge)) return accept({ sale: { ...sale, status: "paid", receipt: charge.value }, events: [seatSold(sale)] });
  if (isRefused(charge)) return accept({ sale: { ...sale, status: "declined" }, events: [] });
  return accept({ sale, events: [] });
}

function isRefused(charge: Rejected<ChargeRejection>): boolean {
  return charge.reason === "payment-declined";
}

function seatSold({ id, showId, buyerId }: Sale): SeatSold {
  return { name: "seat-sold", saleId: id, showId, buyerId };
}
```

```typescript
// application/tickets.ports.ts
import type { ListenersOf } from "#shared/events";
import type { Result } from "#shared/result";
import type { BuyerAtShow, BuyerId, PayingSale, ReceiptNumber, Sale, SaleChange, SaleId, ShowId, TicketsEvent } from "../domain/sale.entity";
import type { ChargeRejection } from "../domain/sale-settled.rule";

export type StoredEvent = { readonly position: number; readonly event: TicketsEvent };

export type Sales = {
  /**
   * Finds what is stored about the show and the buyer, and saves what `decide` accepts, whole or not at all.
   * Until then every other request about the same show or the same buyer waits.
   */
  change<Decision extends Result<SaleChange, string>>(about: { readonly showId: ShowId; readonly buyerId: BuyerId }, decide: (found: BuyerAtShow) => Decision): Promise<Decision>;
  saleOf(saleId: SaleId): Promise<Sale | null>;
  unfinishedSales(): Promise<readonly PayingSale[]>;
  unpublishedEvents(): Promise<readonly StoredEvent[]>;
  markPublished(stored: StoredEvent): Promise<void>;
};

export type Payments = {
  /** Charges once for each reference: asked again, also while the first call is open, it gives the first answer. "no-answer" says nothing about the money. */
  charge(payment: { readonly reference: SaleId; readonly priceSatang: number }): Promise<Result<ReceiptNumber, ChargeRejection>>;
};

export type SaleIds = { nextSaleId(): SaleId };

export type TicketsNeeds = { readonly sales: Sales; readonly payments: Payments; readonly listeners: ListenersOf<TicketsEvent>; readonly ids: SaleIds };
```

```typescript
// application/start-sale.use-case.ts
import { accept, isRejected, type Result } from "#shared/result";
import type { BuyerId, ShowId } from "../domain/sale.entity";
import { saleStarted, type StartRejection } from "../domain/sale-started.rule";
import type { StartedSaleView } from "./sale.view";
import type { TicketsNeeds } from "./tickets.ports";

export type StartSaleRequest = { readonly buyerId: BuyerId; readonly showId: ShowId };

export async function startSale({ buyerId, showId }: StartSaleRequest, { sales, ids }: TicketsNeeds): Promise<Result<StartedSaleView, StartRejection>> {
  const started = await sales.change({ showId, buyerId }, (found) => saleStarted({ id: ids.nextSaleId(), showId, buyerId }, found));
  if (isRejected(started)) return started;
  return accept({ saleId: started.value.sale.id });
}
```

```typescript
// application/finish-sale.use-case.ts
import { accept, isRejected, reject, type Result } from "#shared/result";
import { isMissing } from "#shared/words";
import { isDeclined, isPaid, isSettled, type Sale, type SaleId } from "../domain/sale.entity";
import { saleSettled, type ChargeRejection } from "../domain/sale-settled.rule";
import type { SaleView } from "./sale.view";
import type { TicketsNeeds } from "./tickets.ports";

export type FinishSaleRequest = { readonly saleId: SaleId };
export type FinishSaleRejection = "sale-is-unknown" | ChargeRejection;

export async function finishSale({ saleId }: FinishSaleRequest, { sales, payments }: TicketsNeeds): Promise<Result<SaleView, FinishSaleRejection>> {
  const sale = await sales.saleOf(saleId);
  if (isMissing(sale)) return reject("sale-is-unknown");
  if (isSettled(sale)) return answerFor(sale);

  const charge = await payments.charge({ reference: saleId, priceSatang: sale.priceSatang });
  const settled = await sales.change(sale, (found) => saleSettled(saleId, charge, found));
  if (isRejected(settled)) return settled;
  return answerFor(settled.value.sale);
}

function answerFor(sale: Sale): Result<SaleView, ChargeRejection> {
  if (isPaid(sale)) return accept({ saleId: sale.id, showId: sale.showId, priceSatang: sale.priceSatang, receipt: sale.receipt });
  if (isDeclined(sale)) return reject("payment-declined");
  return reject("no-answer");
}
```

One use case saves the intent, the other calls and saves the outcome. No use case calls another, so the door of the module puts them together:

```typescript
// tickets.public-api.ts
import { isRejected } from "#shared/result";
import { finishSale, type FinishSaleRequest } from "./application/finish-sale.use-case";
import { listUnfinishedSales } from "./application/list-unfinished-sales.use-case";
import { publishEvents } from "./application/publish-events.use-case";
import { startSale, type StartSaleRequest } from "./application/start-sale.use-case";
import type { TicketsNeeds } from "./application/tickets.ports";

export type Tickets = ReturnType<typeof createTickets>;

export function createTickets(needs: TicketsNeeds) {
  return {
    async buySeat(request: StartSaleRequest) {
      const started = await startSale(request, needs);
      if (isRejected(started)) return started;
      return finishSale(started.value, needs);
    },
    finishSale: (request: FinishSaleRequest) => finishSale(request, needs),
    listUnfinishedSales: () => listUnfinishedSales(needs),
    publishEvents: () => publishEvents(needs),
  };
}
```

The type of the door follows from its functions, so a new function stands in the door once.

`saleStarted` goes on with the sale that an earlier try left, so `buySeat` can be asked again after any breakdown, and twice at once. A sale that is already paid gives its first answer here, because the box office has no rule against asking twice. When the task has one, such as once per customer or not enrolled yet, the domain refuses a finished one with that reason, with its id and receipt in the details, and only an unfinished one goes on.

After a decline, asking `buySeat` again is a new purchase. Say so in the report.

## 4. Somebody has to come back

A sale without an answer holds its seat until someone asks again, and the buyer may never do that. Give the module a use case that lists what is unfinished, such as `listUnfinishedSales`. A job of the host calls `finishSale` for each of them, by its id. It must not ask `buySeat`: when the sale was declined a moment ago, that would start a new one and charge a buyer who did not ask.

What time ends by itself, such as a copy that is kept until noon, needs a job too, but no request may depend on it: every decision first brings what it found up to date (`arch-domain`, section 3). The job is for the case that nobody asks. It lists what is due and calls `change` for each, with a decision that does only this, so that the next one in line hears of it. A list that shows such a thing gives what the port found to the same function, and counts afterwards. Otherwise it says that a copy is left, and the next request is refused.

A moment that somebody has to hear of, such as a loan that becomes late or a visit that is over, goes the same way. The job lists what has reached it and was not told yet, and the decision marks the thing as told, in a field such as `toldAt` and not in a status of its own, and brings the event, in one change. So it is told once, however often the job runs and on however many copies of the program.

## 5. An event is part of the change

An event that is published after the change is lost when publishing breaks, and the next try finds the work done. So the store keeps the events of a change together with it, and one use case sends all of them, whatever their kind:

```typescript
// application/publish-events.use-case.ts
import { tell } from "#shared/events";
import type { TicketsNeeds } from "./tickets.ports";

export async function publishEvents({ sales, listeners }: TicketsNeeds): Promise<void> {
  for (const stored of await sales.unpublishedEvents()) {
    await tell(listeners, stored.event);
    await sales.markPublished(stored);
  }
}
```

A new kind of event is one more type in `TicketsEvent` and one more line among the listeners of the host, without which it does not compile. The table, the job and this use case stay as they are. An event leaves the module, so it is plain data: an id is a `string`, and a moment is ISO text.

An event can go out twice, when marking it breaks. The receiver knows it by its name and `saleId`, so the same name must not come twice for one sale; otherwise give each event an id of its own. A job of the host calls `publishEvents`; no other use case publishes. One event that always fails holds up all later ones: when that can happen, the adapter puts it aside for a person.

### Connect it to another module

| The other module | Connect it by |
|---|---|
| gives something that this use case needs for its answer or its decision, such as a price | a call through a port (step 3 when it changes something) |
| does something that follows from what happened, and may do it a moment later, such as points for a sale | an event |

By event, neither module knows the other. The file in `src/hosts/` that builds the modules has one line for each kind of event, so what follows from what is read in one place:

```typescript
// src/hosts/box-office.modules.ts
import { createRewards } from "#modules/rewards/rewards.public-api";
import { createTickets } from "#modules/tickets/tickets.public-api";

type Stores = Omit<Parameters<typeof createTickets>[0], "listeners"> & Parameters<typeof createRewards>[0];

export function createBoxOffice({ points, ...stores }: Stores) {
  const rewards = createRewards({ points });
  const tickets = createTickets({
    ...stores,
    listeners: {
      "seat-sold": ({ saleId, buyerId }) => rewards.addPoints({ reference: saleId, customerId: buyerId }),
    },
  });
  return { rewards, tickets };
}
```

- The receiver remembers the reference together with its change. The same reference again is accepted and changes nothing, because an event can come twice.
- The line hands the event on and returns the answer; what to do with it is for the receiver. `tell` throws when the answer is a refusal, so the event stays and goes out again.
- Two receivers of one event stand in one line, with `Promise.all([…, …])`. When one of them fails, both get the event again.

### An event that may be lost

The one exception: when nobody would miss a lost event, the use case publishes it after the save. Its adapter then catches a failure, so that finished work does not break, and the report says that the event can be lost.

## 6. Tests and the report

`<module>.public-api.spec.ts` runs on the store that the program uses. What is outside, such as the payment, is a few lines in the test. It has these tests and no others, because the domain has shown what it refuses:

- Each function of the door once, when all goes well.
- Twenty requests at once with `Promise.all`: twenty people for the last one, and twenty times the same request. Count the references that were charged and what is left, not only the answers, and never the calls: a job may ask again at any moment. A test that hangs has a `change` that asks the database outside its transaction.
- A store that throws at the change after the outside step. Ask again: taken once, finished.
- A call without an answer: what was taken stays taken, the list shows it, asking again finishes it.
- A refusal, while the job runs: what was taken is free again, and nothing new was started.
- What time has ended, asked for before a job has come by.
- A listener that throws: the event goes out later.

End your final report with this part, next to the one that `arch-domain` asks for. When there is nothing to list, write "none":

```
Jobs that the host has to run
- <method of the public API> - <how often> - <what stays undone without it>
```

## When not to

- A use case that only reads needs none of this.
- One change, nothing outside and no event: only step 2 applies, and the answer about same requests from step 1. Add no status, no list and no job.
- Existing code that the task does not touch stays as it is. Say in the report which of its use cases save twice or call before they save.

## Reporting problems with this skill

When a script, a check or a rule here is wrong or does not fit, note at once what happened and where. At the end, offer once to report the notes with the `report-skill-issue` skill, or list them in your report when it is not installed.

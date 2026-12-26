---
name: arch-application
description: Use when a module of an architecture project gets its first use case, store, job or event, or one unlike those that it has, such as one request that saves several things, also in two modules, a limit that two requests can reach at once, a call to a payment service or an outside API, or something that ends only because time passes.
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
- **What does the decision depend on?** The show for its seats, the student for a limit of three courses. Section 2 needs these names.
- **Who comes back** when the caller does not, and until when? A booking that is still `paying` when its hour is over must not end as `paid`. (section 5)

## 2. One decision, one change

A use case that reads, decides and saves by itself leaves room for another request in between, and both get the last seat. So it hands the decision to the store:

```typescript
const reserved = await sales.change({ showId, buyerId }, (found) => seatReserved({ id: ids.nextSaleId(), showId, buyerId }, found));
```

- **The first part names what the decision depends on.** Requests with a name in common wait for each other, so each one decides on what the one before it has saved. Every limit has its own name: with places per course and three courses per student, an enrolment names the course and the student.
- **`found` is what is stored about these names now.** The decision relies on nothing else that can change, and least of all on what the use case has read before. A count behind a limit includes the unfinished ones. A list in it has no order: who is first is a rule of the domain, by a moment or a number that is stored.
- **The decision is a function of the domain.** It gives back the whole change, or a refusal and nothing is saved. It cannot wait, so no payment is made while other requests are waiting.
- **All decisions of a module save in the same way:** a change lists the things as they are afterwards, the ids of those that are gone, and the events. So two functions are mostly enough: `change` for what begins, with all that it depends on, and `changeSale` for what goes on with one sale. A new use case then brings a function of the domain and its steps, and the store stays as it is.
- **No name in the first part is optional.** A list that nobody has loaded looks empty, and a taken seat looks free. A decision that has other names, such as one about all sales of a show, gets a function of its own beside `change`, with its own `found` and the same way to save.
- Two `change` calls for one decision are a fault: the process can stop between them.
- **Ask once whether a thing is there.** With only an id in the request, the use case reads the thing first and refuses when there is none. After that it is there, and the types say so: `changeSale(sale, (found) => saleReturned(found, buyerId))` gives the rule a `Sale` and never `null`. Whose it is and in which state is said by the rule, and nowhere else. Only for a thing that somebody can delete, `found` may be `null`.

What nobody competes for, such as a new show, needs no decision: the store has a plain `add` for it.

A module with a database has no second store in memory: that one would repeat every query, and its tests pass where the database refuses. Only a module without a database keeps its data in memory, and its `change` finds, decides and saves without an `await` in between.

## 3. Two modules, one change

All modules of a program share one database. What belongs together is stored in one transaction, also when it lies in two modules: then nothing has to be remembered, repaired or given back. A module that is to run as a program of its own is outside, as in section 4.

| The other module | Connect it by |
|---|---|
| tells what may be a moment old, such as a price | a call through a port, before the change |
| has to agree, because it changes too or because something there must still hold, such as the voucher that pays for a seat | `together`. It decides in a `change` of its own, and can refuse |
| does what follows, such as points for a sale | an event. It cannot refuse |

**`together`** stands among the needs, as `Together<{ readonly sales: SaleStore; readonly vouchers: Vouchers }>` from `#shared/together`. It hands out both on one transaction. When one of them refuses or breaks, nothing is stored:

```typescript
const reserved = await together(async ({ sales, vouchers }) => {
  const changed = await sales.change({ showId, buyerId }, (found) => seatReserved(asked, found));
  if (isRejected(changed)) return changed;
  const used = await vouchers.useVouchers({ codes: changed.value.vouchersToUse });
  if (isRejected(used)) return used;
  return changed;
});
```

- **The decision says what the other module has to do,** here with the list `vouchersToUse`. It is empty when an earlier try of the same request has left the sale.
- **First your own store, then the other module,** everywhere in this order. Of two that wait for each other all the same, PostgreSQL ends one, and all of it runs again.
- So use only what `together` hands out there, one call after another, and nothing that is outside of the program.

**An event** says what happened, and the decision brings it as a part of the change. The store tells it to the listeners in the same transaction, so what follows is stored with the change, once, or neither is. The two modules do not know each other. The host has a line for each kind of event and does not compile without it, so what follows from what is read in one place:

```typescript
const rewardsOn = (source: Database | Transaction) => createRewards({ points: prismaPoints(source) });
const salesOn = (source: Database | Transaction) =>
  prismaSales(source, (transaction) => ({
    "seat-sold": [({ buyerId }) => rewardsOn(transaction).addPoints({ customerId: buyerId })],
  }));
```

- An event is plain data: an id is a `string`, and a moment is ISO text.
- **What a listener calls gives nothing back,** `Promise<void>`, and one that can refuse does not compile: the sale may be paid already, and nobody hears the refusal. What cannot be done, such as a mail to a person without an address, is stored for somebody to see.
- A listener only stores. A mail that has to go out waits in a table of its module, and a job of that module sends it (section 4).

## 4. An outside step stands between two changes

A payment service or another program cannot take part in your transaction.

1. **Save the intent.** It is the thing itself with a status such as `paying`, and no second thing with a type and a table of its own. It already takes what is needed: the seat, or with `together` the pieces in another module.
2. **Call,** with the id of the intent as the reference.
3. **Save the outcome,** decided on what is stored by then. A job or a second request may have been faster: then nothing changes, and everyone gets the stored outcome. After a refusal the sale is `declined` and takes no seat any more, and what another module holds for it goes back by an event of this change. It is not deleted: the same request may be under way a second time, get what the first one was refused, and pay for something that is gone.

Never call first and save afterwards. A call that only reads needs no intent. **Several outside steps** are taken one at a time: each has a status of its own, and its outcome, also a refusal, is saved before the next one begins.

**Check what the outside does with a reference that it already knows,** in the task, its documentation or its code. Asking again is safe only when it does nothing twice, also while the first call is still open, because a job does not see that somebody is waiting for it. The comment on the port makes this promise. When it does not promise that, ask it what became of the reference before you call again. When it cannot tell either, no job may repeat the call: list the open ones for a person, and say so in the report.

**No answer is not a refusal.** The adapter calls the service with `askOutside`, which waits 10 seconds at most, logs the cause, and gives `no-answer`. The status stays open and what it takes stays taken, because the step may have happened. A refusal that your module cannot explain is broken: the adapter throws.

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

export const STATUSES_THAT_TAKE_A_SEAT: readonly Sale["status"][] = ["paying", "paid"];

export function takesSeat({ status }: Sale): boolean {
  return STATUSES_THAT_TAKE_A_SEAT.includes(status);
}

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
// domain/seat-reserved.rule.ts
import { accept, reject, type Result } from "#shared/result";
import { isMissing, isPresent } from "#shared/words";
import { takesSeat, type BuyerAtShow, type SaleChange, type SaleKey, type Show } from "./sale.entity";

export type SeatRejection = "show-is-unknown" | "show-is-sold-out";

export function seatReserved(key: SaleKey, { show, seatsTaken, salesOfBuyer }: BuyerAtShow): Result<SaleChange, SeatRejection> {
  const earlier = salesOfBuyer.find(takesSeat);
  if (isPresent(earlier)) return accept({ sale: earlier, events: [] });
  if (isMissing(show)) return reject("show-is-unknown");
  if (isSoldOut(show, seatsTaken)) return reject("show-is-sold-out");
  return accept({ sale: { status: "paying", ...key, priceSatang: show.priceSatang }, events: [] });
}

function isSoldOut(show: Show, seatsTaken: number): boolean {
  return seatsTaken >= show.seats;
}
```

```typescript
// domain/sale-settled.rule.ts
import { accept, isAccepted, type Accepted, type Rejected, type Result } from "#shared/result";
import { isSettled, type ReceiptNumber, type Sale, type SaleChange, type SeatSold } from "./sale.entity";

export type ChargeRejection = "payment-declined" | "no-answer";

export function saleSettled(sale: Sale, charge: Result<ReceiptNumber, ChargeRejection>): Accepted<SaleChange> {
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
import type { Result } from "#shared/result";
import type { BuyerAtShow, BuyerId, PayingSale, ReceiptNumber, Sale, SaleChange, SaleId, ShowId } from "../domain/sale.entity";
import type { ChargeRejection } from "../domain/sale-settled.rule";

export type SaleStore = {
  /**
   * Finds what is stored about the show and the buyer, saves what `decide` accepts, and tells the listeners its events: all of it or nothing.
   * Until then every other request about the same show or the same buyer waits.
   */
  change<Decision extends Result<SaleChange, string>>(about: { readonly showId: ShowId; readonly buyerId: BuyerId }, decide: (found: BuyerAtShow) => Decision): Promise<Decision>;
  /** The same for one sale, as it is stored by then. It waits for the same requests. */
  changeSale<Decision extends Result<SaleChange, string>>(sale: Sale, decide: (found: Sale) => Decision): Promise<Decision>;
  unfinishedSales(): Promise<readonly PayingSale[]>;
};

export type Payments = {
  /** Charges once for each reference: asked again, also while the first call is open, it gives the first answer. "no-answer" says nothing about the money. */
  charge(payment: { readonly reference: SaleId; readonly priceSatang: number }): Promise<Result<ReceiptNumber, ChargeRejection>>;
};

export type SaleIds = { nextSaleId(): SaleId };

export type TicketsNeeds = { readonly sales: SaleStore; readonly payments: Payments; readonly ids: SaleIds };
```

```typescript
// application/buy-seat.use-case.ts
import { isRejected, type Result } from "#shared/result";
import type { BuyerId, ShowId } from "../domain/sale.entity";
import type { ChargeRejection } from "../domain/sale-settled.rule";
import { seatReserved, type SeatRejection } from "../domain/seat-reserved.rule";
import { finishSale } from "./finish-sale.step";
import type { SaleView } from "./sale.view";
import type { TicketsNeeds } from "./tickets.ports";

export type BuySeatRequest = { readonly buyerId: BuyerId; readonly showId: ShowId };

export async function buySeat({ buyerId, showId }: BuySeatRequest, needs: TicketsNeeds): Promise<Result<SaleView, SeatRejection | ChargeRejection>> {
  const { sales, ids } = needs;
  const reserved = await sales.change({ showId, buyerId }, (found) => seatReserved({ id: ids.nextSaleId(), showId, buyerId }, found));
  if (isRejected(reserved)) return reserved;
  return finishSale(reserved.value.sale, needs);
}
```

```typescript
// application/finish-sale.step.ts
import { accept, reject, type Result } from "#shared/result";
import { isDeclined, isPaid, isSettled, type Sale } from "../domain/sale.entity";
import { saleSettled, type ChargeRejection } from "../domain/sale-settled.rule";
import type { SaleView } from "./sale.view";
import type { TicketsNeeds } from "./tickets.ports";

export async function finishSale(sale: Sale, { sales, payments }: TicketsNeeds): Promise<Result<SaleView, ChargeRejection>> {
  if (isSettled(sale)) return answerFor(sale);

  const charge = await payments.charge({ reference: sale.id, priceSatang: sale.priceSatang });
  const settled = await sales.changeSale(sale, (found) => saleSettled(found, charge));
  return answerFor(settled.value.sale);
}

function answerFor(sale: Sale): Result<SaleView, ChargeRejection> {
  if (isPaid(sale)) return accept({ saleId: sale.id, showId: sale.showId, priceSatang: sale.priceSatang, receipt: sale.receipt });
  if (isDeclined(sale)) return reject("payment-declined");
  return reject("no-answer");
}
```

```typescript
// infrastructure/external/payments.adapter.ts
import { askOutside } from "#shared/outside";
import { accept, isRejected, reject } from "#shared/result";
import type { Payments } from "../../application/tickets.ports";

/** The card company, in its own words. */
export type CardService = {
  charge(payment: { readonly reference: string; readonly amount: number }): Promise<{ readonly receipt: string } | { readonly declined: true }>;
};

export function cardPayments(cards: CardService): Payments {
  return {
    async charge({ reference, priceSatang }) {
      const asked = await askOutside(`charge ${reference}`, () => cards.charge({ reference, amount: priceSatang }));
      if (isRejected(asked)) return asked;
      if ("declined" in asked.value) return reject("payment-declined");
      return accept(asked.value.receipt);
    },
  };
}
```

**A service outside has one stand-in,** which keeps its promises. The program uses it until the real service is there, and so do all tests, through the adapter: replace what is outside the program, and never a port or an adapter of your own.

```typescript
// infrastructure/external/pretended-cards.adapter.ts
import type { CardService } from "./payments.adapter";

type Answer = Awaited<ReturnType<CardService["charge"]>>;

/** Answers each reference once and for all. A test says how the service behaves from now on. */
export function pretendedCards() {
  const answers = new Map<string, Answer>();
  const cards = {
    now: "accepts" as "accepts" | "declines" | "breaks after the charge",
    charged: () => [...answers.values()].filter((answer) => "receipt" in answer).length,
    async charge({ reference }: { readonly reference: string }): Promise<Answer> {
      const answer = answers.get(reference) ?? (cards.now === "declines" ? { declined: true } : { receipt: `receipt-${reference}` });
      answers.set(reference, answer);
      if (cards.now === "breaks after the charge") throw new Error("the line is down");
      return answer;
    },
  };
  return cards;
}
```

The use case saves the intent. What goes on with the stored sale is a `.step`: it gets the sale and not its id, so there is nothing to look up and nothing to refuse that cannot happen. The use case calls it at once, and a job calls it again for each sale that was left open:

```typescript
// application/finish-open-sales.use-case.ts
import { forEachInTurn } from "#shared/jobs";
import { finishSale } from "./finish-sale.step";
import type { TicketsNeeds } from "./tickets.ports";

export async function finishOpenSales(needs: TicketsNeeds): Promise<void> {
  await forEachInTurn(await needs.sales.unfinishedSales(), (sale) => finishSale(sale, needs));
}
```

The door has one line for each use case, also for a job, and under the same name: so the name among the routes or the jobs leads to the file.

```typescript
// tickets.public-api.ts
import { buySeat, type BuySeatRequest } from "./application/buy-seat.use-case";
import { finishOpenSales } from "./application/finish-open-sales.use-case";
import type { TicketsNeeds } from "./application/tickets.ports";

export type Tickets = ReturnType<typeof createTickets>;

export function createTickets(needs: TicketsNeeds) {
  return {
    buySeat: (request: BuySeatRequest) => buySeat(request, needs),
    finishOpenSales: () => finishOpenSales(needs),
  };
}
```

`seatReserved` goes on with the sale that an earlier try left, so `buySeat` can be asked again after any breakdown, and twice at once. A sale that is already paid gives its first answer here, because the box office has no rule against asking twice. When the task has one, such as once per customer or not enrolled yet, the domain refuses a finished one with that reason, with its id and receipt in the details, and only an unfinished one goes on.

## 5. Somebody has to come back

A sale without an answer holds its seat until someone asks again, and the buyer may never do that. So a job of the host calls `finishOpenSales`, which goes on with every sale that the store lists as unfinished; one that fails does not hold up the others. It calls `finishSale` and never `buySeat`: when the sale was declined a moment ago, that would start a new one and charge a buyer who did not ask.

**Until when** is said by the rule of the outcome. An hour that is over is of no use to anybody as `paid`: the rule takes `now`, ends the booking as `cancelled`, and what was charged goes back like any other refund.

**What the answer does not need, only the job does.** A buyer who gives a seat back is owed the money: the request saves that and answers, and only the job pays it back. Tried in the request as well, a breakdown there answers 500 for something that is stored.

What time ends by itself, such as a copy that is kept until noon, needs a job too, so that the next one in line hears of it when nobody asks. No request depends on that job: every decision first brings what it found up to date (`arch-domain`, section 3), and so does every list that shows such a thing, before it counts. Otherwise it says that a copy is left, and the next request is refused.

A moment that somebody has to hear of, such as a loan that becomes late or a visit that is over, goes the same way. The job lists what has reached it and was not told yet, and the decision marks the thing as told, in a field `toldAt: Date | null` and not in a status of its own, and brings the event, in one change. So it is told once, however often the job runs and on however many copies of the program.

## 6. Tests and the report

`<module>.public-api.spec.ts` runs on the store that the program uses, with the stand-in for what is outside. Another module that it uses is built for real, as the host does it. It has these tests and no others, because the domain has shown what it refuses, and the adapter what it finds:

- **For each limit, twenty requests at once** with `Promise.all`: twenty people for the last seat, one person for twenty different things when each may have only so many, and twenty times the same request, one a millisecond after the other with `await setTimeout(number)`: those that keep in step never meet one that is further on. Count what was accepted, what was charged, what the listeners heard and what is left. Nobody knows who wins, and a job may call again at any moment, so name no winner and count no calls.
- A store that throws at the change after the outside step. Ask again: taken once, finished.
- A call without an answer: what was taken stays taken, and the job finishes it.
- A refusal, while the job runs: what was taken is free again, and nothing new was started.
- What time has ended, asked for before a job has come by.
- A listener that fails, or the other module that refuses: nothing is stored, and the next try brings both.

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

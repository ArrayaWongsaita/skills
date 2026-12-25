---
name: arch-application
description: Use when writing or changing use cases, ports, an in-memory store or the public API of a module in an architecture project, when one request changes or saves several things, when a use case calls a payment service, an outside API or another module, or when a module publishes events.
---

# Application

`application/` tells the steps. Read from top to bottom, a use case looks right even when two requests at the same time both get the last seat, or when a crash between two steps takes money for nothing. `pnpm check` sees neither. This skill makes every step safe to clash, to break and to be asked again.

The contract, `docs/architecture/contract.md`, says where a file goes. `arch-domain` covers the rules, `readable-code` the names.

## 1. Before the code: the table of steps

Write down each step that reads, saves or calls something outside, and what happens when it goes wrong:

| Step | It breaks here | The next try with the same request |
|---|---|---|
| save the sale as `paying`, one seat less | nothing is stored | starts again |
| charge, with the sale id as reference | the sale is `paying`, the money may be taken | charges with the same reference: taken once |
| save the sale as `paid`, with its event | the sale is `paying`, the money is taken | gets the first receipt, saves |

Then answer:

- **What makes two requests the same?** A natural key, such as this student and this course, or an id that the caller sends along. The next try has to find what the first one left. An id made anew for each try cannot do that.
- **Which requests compete, and what do they all change?** That thing is the guard (step 2).
- **Who comes back** when the caller does not? (step 4)

## 2. One decision, one save

A domain function returns everything that the decision changes, as one value. The store saves it whole or not at all, and refuses when a part of it was saved by someone else since it was read:

- Every stored thing has a `version`. The store raises it at each save; the domain only passes it on.
- Two `save` calls after one decision are a fault: the process can stop between them.
- **The guard:** requests that compete must all save the same thing, even when only its version changes: the show for its seats, the course for its places, the paying wallet for its limit per day. Then the version also protects the lists that the decision has read. Two requests that each only add a new sale would not notice each other.
- The refusal is `changed-meanwhile`, and it goes to the caller, who asks again. The use case does not try again by itself.

A store in memory checks the versions too, with no `await` between the check and the last change. Otherwise the tests cannot show a clash.

## 3. An outside step stands between two saves

A payment service, an outside API and another module are all outside: they cannot be saved together with your own data, and another module can become a server of its own.

1. **Save the intent.** A status such as `paying`, which already holds back what is needed: the seat, the piece in stock.
2. **Call,** with the id of the intent as the reference.
3. **Save the outcome.** After a refusal, give back what was held.

Never call first and save afterwards. When there are several outside steps, each has its own status.

**No answer is not a refusal.** The adapter catches a failed call and returns `no-answer`. The status stays open and nothing is given back, because the step may have happened. A refusal that your module cannot explain is broken: the adapter throws.

The example sells one seat. Plain numbers keep it short; `arch-domain` gives them types of their own.

```typescript
// domain/sale.entity.ts
import type { Identifier } from "#shared/identifier";
import { accept, reject, type Rejected, type Result } from "#shared/result";
import { isMissing } from "#shared/words";

export type ShowId = Identifier<"Show">;
export type SaleId = Identifier<"Sale">;
export type ReceiptNumber = Identifier<"Receipt">;

export type Show = { readonly id: ShowId; readonly seatsLeft: number; readonly priceSatang: number; readonly version: number };

type SaleDetails = { readonly id: SaleId; readonly showId: ShowId; readonly priceSatang: number; readonly version: number };
export type PayingSale = SaleDetails & { readonly status: "paying" };
export type PaidSale = SaleDetails & { readonly status: "paid"; readonly receipt: ReceiptNumber };
export type DeclinedSale = SaleDetails & { readonly status: "declined" };
export type Sale = PayingSale | PaidSale | DeclinedSale;

export type SeatSold = { readonly name: "seat-sold"; readonly saleId: SaleId; readonly showId: ShowId };
export type SaleChange<Changed extends Sale> = { readonly sale: Changed; readonly shows: readonly Show[]; readonly events: readonly SeatSold[] };

export type StartRejection = "show-is-unknown" | "show-is-sold-out";
export type ChargeRejection = "payment-declined" | "no-answer";

export function saleStarted(id: SaleId, show: Show | null): Result<SaleChange<PayingSale>, StartRejection> {
  if (isMissing(show)) return reject("show-is-unknown");
  if (isSoldOut(show)) return reject("show-is-sold-out");
  const sale: PayingSale = { status: "paying", id, showId: show.id, priceSatang: show.priceSatang, version: 0 };
  return accept({ sale, shows: [{ ...show, seatsLeft: show.seatsLeft - 1 }], events: [] });
}

export function salePaid(sale: PayingSale, receipt: ReceiptNumber): SaleChange<PaidSale> {
  return { sale: { ...sale, status: "paid", receipt }, shows: [], events: [{ name: "seat-sold", saleId: sale.id, showId: sale.showId }] };
}

export function saleDeclined(sale: PayingSale, show: Show): SaleChange<DeclinedSale> {
  return { sale: { ...sale, status: "declined" }, shows: [{ ...show, seatsLeft: show.seatsLeft + 1 }], events: [] };
}

export function isPaying(sale: Sale): sale is PayingSale {
  return sale.status === "paying";
}

export function isPaid(sale: Sale): sale is PaidSale {
  return sale.status === "paid";
}

export function isUnanswered(charge: Rejected<ChargeRejection>): boolean {
  return charge.reason === "no-answer";
}

function isSoldOut(show: Show): boolean {
  return show.seatsLeft < 1;
}
```

```typescript
// application/tickets.ports.ts
import type { Result } from "#shared/result";
import type { ChargeRejection, PayingSale, ReceiptNumber, Sale, SaleChange, SaleId, SeatSold, Show, ShowId } from "../domain/sale.entity";

export type Sales = {
  showOf(showId: ShowId): Promise<Show | null>;
  /** Throws when the show is gone: that is broken data. */
  showOfSale(sale: Sale): Promise<Show>;
  saleOf(saleId: SaleId): Promise<Sale | null>;
  /** Saves the whole change or nothing, and gives the sale as it is stored now. Refuses when someone else saved a part of it since it was read. */
  save<Changed extends Sale>(change: SaleChange<Changed>): Promise<Result<Changed, "changed-meanwhile">>;
  unfinishedSales(): Promise<readonly PayingSale[]>;
  unpublishedEvents(): Promise<readonly SeatSold[]>;
  markPublished(event: SeatSold): Promise<void>;
};

export type Payments = {
  /** Charges once for each reference: asked again, it gives the first answer. "no-answer" says nothing about the money. */
  charge(payment: { readonly reference: SaleId; readonly priceSatang: number }): Promise<Result<ReceiptNumber, ChargeRejection>>;
};

export type Announcements = { publish(event: SeatSold): Promise<void> };

export type TicketsNeeds = { readonly sales: Sales; readonly payments: Payments; readonly announcements: Announcements };
```

```typescript
// application/buy-seat.use-case.ts
import { identifierFrom } from "#shared/identifier";
import { accept, isAccepted, isRejected, reject, type Result } from "#shared/result";
import { isMissing, isPresent } from "#shared/words";
import { isPaid, isPaying, isUnanswered, saleDeclined, salePaid, saleStarted } from "../domain/sale.entity";
import type { ChargeRejection, PaidSale, PayingSale, Sale, SaleId, StartRejection } from "../domain/sale.entity";
import type { SaleView } from "./sale.view";
import type { TicketsNeeds } from "./tickets.ports";

export type BuySeatRequest = { readonly saleId: string; readonly showId: string };
export type BuySeatRejection = "sale-id-is-blank" | StartRejection | ChargeRejection | "changed-meanwhile";

export async function buySeat(request: BuySeatRequest, needs: TicketsNeeds): Promise<Result<SaleView, BuySeatRejection>> {
  const saleId = identifierFrom<"Sale">(request.saleId);
  if (isMissing(saleId)) return reject("sale-id-is-blank");

  const begun = await begunSale(saleId, request, needs);
  if (isRejected(begun)) return begun;
  if (isPaid(begun.value)) return accept(viewOf(begun.value));
  if (isPaying(begun.value)) return settledSale(begun.value, needs);
  return reject("payment-declined");
}

async function begunSale(saleId: SaleId, request: BuySeatRequest, { sales }: TicketsNeeds): Promise<Result<Sale, BuySeatRejection>> {
  const earlier = await sales.saleOf(saleId);
  if (isPresent(earlier)) return accept(earlier);

  const showId = identifierFrom<"Show">(request.showId);
  if (isMissing(showId)) return reject("show-is-unknown");
  const started = saleStarted(saleId, await sales.showOf(showId));
  if (isRejected(started)) return started;
  return sales.save(started.value);
}

async function settledSale(sale: PayingSale, { sales, payments }: TicketsNeeds): Promise<Result<SaleView, BuySeatRejection>> {
  const charge = await payments.charge({ reference: sale.id, priceSatang: sale.priceSatang });
  if (isAccepted(charge)) {
    const paid = await sales.save(salePaid(sale, charge.value));
    if (isRejected(paid)) return paid;
    return accept(viewOf(paid.value));
  }
  if (isUnanswered(charge)) return charge;

  const declined = await sales.save(saleDeclined(sale, await sales.showOfSale(sale)));
  if (isRejected(declined)) return declined;
  return charge;
}

function viewOf({ id, showId, priceSatang, receipt }: PaidSale): SaleView {
  return { saleId: id, showId, priceSatang, receipt };
}
```

```typescript
// infrastructure/in-memory/sales.adapter.ts
import { accept, reject } from "#shared/result";
import type { Sales } from "../../application/tickets.ports";
import { isPaying, type Sale, type SaleChange, type SaleId, type SeatSold, type Show, type ShowId } from "../../domain/sale.entity";

export function inMemorySales(initialShows: readonly Show[] = []): Sales {
  const shows = new Map<ShowId, Show>(initialShows.map((show) => [show.id, show]));
  const sales = new Map<SaleId, Sale>();
  const unpublished = new Set<SeatSold>();

  function isStale({ sale, shows: changedShows }: SaleChange<Sale>): boolean {
    const storedVersion = sales.get(sale.id)?.version ?? 0;
    return storedVersion !== sale.version || changedShows.some((show) => shows.get(show.id)?.version !== show.version);
  }

  return {
    showOf: async (showId) => shows.get(showId) ?? null,
    async showOfSale(sale) {
      const show = shows.get(sale.showId);
      if (show === undefined) throw new Error(`The show of sale ${sale.id} is gone`);
      return show;
    },
    saleOf: async (saleId) => sales.get(saleId) ?? null,
    async save(change) {
      if (isStale(change)) return reject("changed-meanwhile");
      const sale = { ...change.sale, version: change.sale.version + 1 };
      sales.set(sale.id, sale);
      for (const show of change.shows) shows.set(show.id, { ...show, version: show.version + 1 });
      for (const event of change.events) unpublished.add(event);
      return accept(sale);
    },
    unfinishedSales: async () => [...sales.values()].filter(isPaying),
    unpublishedEvents: async () => [...unpublished],
    async markPublished(event) {
      unpublished.delete(event);
    },
  };
}
```

`begunSale` finds what an earlier try left, so `buySeat` can be asked again after any breakdown and goes on where it stopped.

## 4. Somebody has to come back

A sale without an answer holds its seat until someone asks again, and the buyer may never do that. Give the module a use case that lists what is unfinished, such as `listUnfinishedSales`. A job of the host asks `buySeat` again for each of them. A use case does not call another one.

## 5. An event is part of the change

An event that is published after the save is lost when publishing breaks, and the next try is refused because the work is done. So the store keeps the events of a change together with it, and one use case sends them:

```typescript
// application/publish-events.use-case.ts
import type { TicketsNeeds } from "./tickets.ports";

export type PublishEventsRequest = Readonly<Record<string, never>>;

export async function publishEvents(_request: PublishEventsRequest, { sales, announcements }: TicketsNeeds): Promise<void> {
  for (const event of await sales.unpublishedEvents()) {
    await announcements.publish(event);
    await sales.markPublished(event);
  }
}
```

An event can go out twice, when marking it breaks. It carries an id, here `saleId`, by which the receiver knows it. A job of the host calls `publishEvents`; no other use case publishes.

When nobody would miss a lost event, publish it after the save instead, and say in the report that it can be lost.

## 6. Tests and the report

Through the public API, with the store in memory:

- Two requests at once with `Promise.all`: two people for the last one, and the same request twice. Count what was charged and what is left, not only the answers.
- A store that throws at the save after the outside step. Ask again: taken once, finished.
- A call without an answer: what was held stays held, the list shows it, asking again finishes it.
- A refusal: what was held is back, once.
- An event line that throws: the event goes out later.

End your final report with this part, next to the one that `arch-domain` asks for. When there is nothing to list, write "none":

```
Jobs that the host has to run
- <method of the public API> - <how often> - <what stays undone without it>
```

## When not to

- A use case that only reads needs none of this.
- One save, nothing outside and no event: only step 2 applies, and the answer about same requests from step 1. Add no status, no list and no job.
- Existing code that the task does not touch stays as it is. Say in the report which of its use cases save twice or call before they save.

## Reporting problems with this skill

When something in this skill goes wrong or does not fit (a message from the check that was wrong, a rule that did not fit real code), add one line to a list you keep in the conversation as soon as you see it:

`- <bug|improvement|docs> · <what happened> · <where: the message or rule> · <stage>`

On resume, read the list first. At the end of the run, if any line has no ` → ` mark yet, offer once to report them with the `report-skill-issue` skill, or at once if a problem stops the run. Then mark each line the offer covered: ` → <issue URL>` once reported, or ` → not reported (<date>)` if the user declined or dropped it. A marked line is never offered again. If `report-skill-issue` is not installed, list the unmarked lines in your final report instead.

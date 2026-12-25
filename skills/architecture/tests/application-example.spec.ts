// The example of arch-application/SKILL.md, run in the sample project by test_template_checks.py.
import { expect, it } from "vitest";
import { accept, reject, type Result } from "#shared/result";
import type { Payments, Sales } from "./application/tickets.ports";
import type { ChargeRejection, ReceiptNumber, SaleId, SeatSold, Show, ShowId } from "./domain/sale.entity";
import { inMemorySales } from "./infrastructure/in-memory/sales.adapter";
import { createTickets, type Tickets } from "./tickets.public-api";

function boxOffice({ seatsLeft = 5, answers = [] as string[] } = {}) {
  const show = (id: string): Show => ({ id: id as ShowId, seatsLeft, priceSatang: 5000, version: 0 });
  const sales = inMemorySales([show("opera"), show("circus")]);
  const known = new Map<string, Result<ReceiptNumber, ChargeRejection>>();
  const published: SeatSold[] = [];
  const payments: Payments = {
    async charge({ reference }) {
      const answer = answers.shift();
      const first = known.get(reference) ?? (answer === "declined" ? reject("payment-declined") : accept(`receipt-${reference}` as ReceiptNumber));
      known.set(reference, first);
      return answer === "silent" ? reject("no-answer") : first;
    },
  };
  let lastNumber = 0;
  const ids = { nextSaleId: () => `sale-${(lastNumber += 1)}` as SaleId };
  const door = (changed: Partial<Sales> = {}, publish = async (event: SeatSold) => void published.push(event)) =>
    createTickets({ sales: { ...sales, ...changed }, payments, announcements: { publish }, ids });
  const seats = async (id = "opera") => (await sales.showOf(id as ShowId))?.seatsLeft;
  return { sales, door, published, seats, charged: () => [...known.values()].filter((answer) => answer.accepted).length };
}

const told = (results: readonly Result<unknown, string>[]) => results.map((result) => (result.accepted ? "accepted" : result.reason));
const buy = (tickets: Tickets, buyerId = "ann", showId = "opera") => tickets.buySeat({ buyerId, showId });

/** The same store, but every call waits a random number of turns before and after it. */
function slowed(sales: Sales, seed: number): Sales {
  let state = seed + 1;
  const wait = async () => {
    state = (state * 48271) % 2147483647;
    for (let turns = state % 12; turns > 0; turns -= 1) await null;
  };
  const slow = <Asked extends readonly unknown[], Answer>(call: (...asked: Asked) => Promise<Answer>) => async (...asked: Asked) => {
    await wait();
    const answer = await call(...asked);
    await wait();
    return answer;
  };
  return {
    ...sales,
    showOf: slow(sales.showOf),
    showOfSale: slow(sales.showOfSale),
    saleOf: slow(sales.saleOf),
    saleOfBuyer: slow(sales.saleOfBuyer),
    unfinishedSales: slow(sales.unfinishedSales),
    save: slow(sales.save) as Sales["save"],
  };
}

it("sells the last seat once, and charges nobody else", async () => {
  const { door, seats, charged } = boxOffice({ seatsLeft: 1 });
  expect(told(await Promise.all([buy(door(), "ann"), buy(door(), "bob")]))).toEqual(["accepted", "changed-meanwhile"]);
  expect(told([await buy(door(), "bob")])).toEqual(["show-is-sold-out"]);
  expect([await seats(), charged()]).toEqual([0, 1]);
});

it("sells one seat to one buyer, asked twice at once and once more", async () => {
  const { door, seats, charged } = boxOffice();
  expect(told(await Promise.all([buy(door()), buy(door())]))).toEqual(["accepted", "changed-meanwhile"]);
  expect(await buy(door())).toMatchObject({ accepted: true, value: { receipt: "receipt-sale-1" } });
  expect([await seats(), charged()]).toEqual([4, 1]);
});

it("sells one seat to one buyer in whatever order the store answers", async () => {
  for (let seed = 0; seed < 500; seed += 1) {
    const { door, seats, charged, sales } = boxOffice();
    const tickets = door(slowed(sales, seed));
    const untilSettled = async () => {
      for (let tries = 0; tries < 5; tries += 1) if ((await buy(tickets)).accepted) return;
    };
    await Promise.all([untilSettled(), untilSettled()]);
    expect([seed, await seats(), charged()]).toEqual([seed, 4, 1]);
  }
});

it("gives the seat back after a decline, and the buyer can try again", async () => {
  const { door, seats, charged } = boxOffice({ answers: ["declined"] });
  expect(told([await buy(door())])).toEqual(["payment-declined"]);
  expect(await seats()).toBe(5);
  expect(told([await buy(door())])).toEqual(["accepted"]);
  expect([await seats(), charged()]).toEqual([4, 1]);
});

it("gives the seat back later when the show changed during the decline", async () => {
  const { door, seats, sales } = boxOffice({ answers: ["declined"] });
  const showOfSale: Sales["showOfSale"] = async (sale) => {
    const show = await sales.showOfSale(sale);
    await buy(door(), "bob");
    return show;
  };
  expect(told([await buy(door({ showOfSale }))])).toEqual(["changed-meanwhile"]);
  expect(told([await buy(door())])).toEqual(["payment-declined"]);
  expect(await seats()).toBe(4);
});

it("keeps the seat while the payment has no answer, and finishes the sale later", async () => {
  const { door, seats, charged } = boxOffice({ answers: ["silent"] });
  expect(told([await buy(door())])).toEqual(["no-answer"]);
  expect(await seats()).toBe(4);
  const [unfinished] = await door().listUnfinishedSales();
  if (unfinished === undefined) throw new Error("the sale is not on the list");
  expect(told(await Promise.all([door().finishSale(unfinished), door().finishSale(unfinished)]))).toEqual(["accepted", "changed-meanwhile"]);
  expect([await seats(), charged(), await door().listUnfinishedSales()]).toEqual([4, 1, []]);
});

it("never starts a new sale when the job comes during a declined one", async () => {
  for (let seed = 0; seed < 500; seed += 1) {
    const { door, seats, charged, sales } = boxOffice({ answers: ["declined"] });
    const tickets = door(slowed(sales, seed));
    const job = async () => {
      for (let rounds = 0; rounds < 10; rounds += 1) for (const unfinished of await tickets.listUnfinishedSales()) await tickets.finishSale(unfinished);
    };
    await Promise.all([buy(tickets), job()]);
    await job();
    expect([seed, await seats(), charged(), await sales.unfinishedSales()]).toEqual([seed, 5, 0, []]);
  }
});

it("does not charge again when saving broke after the charge", async () => {
  const { door, seats, charged, sales } = boxOffice();
  const save: Sales["save"] = async (change) => {
    if (change.sale.status === "paid") throw new Error("the disk is full");
    return sales.save(change);
  };
  await expect(buy(door({ save }))).rejects.toThrow("the disk is full");
  expect(told([await buy(door())])).toEqual(["accepted"]);
  expect([await seats(), charged()]).toEqual([4, 1]);
});

it("keeps an event until it is out", async () => {
  const { door, published } = boxOffice();
  await buy(door());
  const noLine = async () => {
    throw new Error("the line is down");
  };
  await expect(door({}, noLine).publishEvents()).rejects.toThrow("the line is down");
  await door().publishEvents();
  await door().publishEvents();
  expect(published).toEqual([{ name: "seat-sold", saleId: "sale-1", showId: "opera", buyerId: "ann" }]);
});

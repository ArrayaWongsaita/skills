// The example of arch-application/SKILL.md, run in the sample project by test_template_checks.py.
import { expect, it } from "vitest";
import { accept, isAccepted, reject, type Result } from "#shared/result";
import type { Payments, Sales } from "./application/tickets.ports";
import type { ReceiptNumber, SeatSold } from "./domain/sale.entity";
import type { ChargeRejection } from "./domain/sale-settled.rule";
import { inMemorySales } from "./infrastructure/in-memory/sales.adapter";
import { createTickets, type Tickets } from "./tickets.public-api";

function boxOffice({ seats = 5, answers = [] as string[] } = {}) {
  const sales = inMemorySales(["opera", "circus"].map((id) => ({ id, seats, priceSatang: 5000 })));
  const known = new Map<string, Result<ReceiptNumber, ChargeRejection>>();
  const published: SeatSold[] = [];
  const payments: Payments = {
    async charge({ reference }) {
      const answer = answers.shift();
      const first = known.get(reference) ?? (answer === "declined" ? reject("payment-declined") : accept(`receipt-${reference}`));
      known.set(reference, first);
      return answer === "silent" ? reject("no-answer") : first;
    },
  };
  let lastNumber = 0;
  const ids = { nextSaleId: () => `sale-${(lastNumber += 1)}` };
  const door = (changed: Partial<Sales> = {}, publish = async (event: SeatSold) => void published.push(event)) =>
    createTickets({ sales: { ...sales, ...changed }, payments, listeners: { "seat-sold": publish }, ids });
  const seatsTaken = async (showId = "opera") => {
    let taken = 0;
    await sales.change({ showId, buyerId: "nobody" }, (found) => ((taken = found.seatsTaken), reject("only-looking")));
    return taken;
  };
  return { sales, door, published, seatsTaken, charged: () => [...known.values()].filter(isAccepted).length };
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
  return { ...sales, change: slow(sales.change) as Sales["change"], saleOf: slow(sales.saleOf), unfinishedSales: slow(sales.unfinishedSales) };
}

it("sells the last seat to one of twenty buyers, and charges nobody else", async () => {
  const { door, seatsTaken, charged } = boxOffice({ seats: 1 });
  const answers = told(await Promise.all(Array.from({ length: 20 }, (_, number) => buy(door(), `buyer-${number}`))));
  expect(answers.toSorted()).toEqual(["accepted", ...Array(19).fill("show-is-sold-out")]);
  expect([await seatsTaken(), charged()]).toEqual([1, 1]);
});

it("sells one seat to a buyer who asks twenty times at once, and once more", async () => {
  const { door, seatsTaken, charged } = boxOffice();
  expect(told(await Promise.all(Array.from({ length: 20 }, () => buy(door()))))).toEqual(Array(20).fill("accepted"));
  expect(await buy(door())).toMatchObject({ accepted: true, value: { receipt: "receipt-sale-1" } });
  expect([await seatsTaken(), charged()]).toEqual([1, 1]);
});

it("refuses a show that does not exist", async () => {
  expect(told([await buy(boxOffice().door(), "ann", "nothing")])).toEqual(["show-is-unknown"]);
});

it("gives the seat back after a decline, and the buyer can try again", async () => {
  const { door, seatsTaken, charged } = boxOffice({ answers: ["declined"] });
  expect(told([await buy(door())])).toEqual(["payment-declined"]);
  expect(await seatsTaken()).toBe(0);
  expect(told([await buy(door())])).toEqual(["accepted"]);
  expect([await seatsTaken(), charged()]).toEqual([1, 1]);
});

it("keeps the seat while the payment has no answer, and finishes the sale later, asked twice at once", async () => {
  const { door, seatsTaken, charged, published } = boxOffice({ answers: ["silent"] });
  expect(told([await buy(door())])).toEqual(["no-answer"]);
  expect(await seatsTaken()).toBe(1);
  const [unfinished] = await door().listUnfinishedSales();
  if (unfinished === undefined) throw new Error("the sale is not on the list");
  expect(told(await Promise.all([door().finishSale(unfinished), door().finishSale(unfinished)]))).toEqual(["accepted", "accepted"]);
  await door().publishEvents();
  expect([await seatsTaken(), charged(), await door().listUnfinishedSales(), published.length]).toEqual([1, 1, [], 1]);
});

it("never starts a new sale when the job comes during a declined one, in whatever order the store answers", async () => {
  for (let seed = 0; seed < 500; seed += 1) {
    const { door, seatsTaken, charged, sales } = boxOffice({ answers: ["declined"] });
    const tickets = door(slowed(sales, seed));
    const job = async () => {
      for (let rounds = 0; rounds < 10; rounds += 1) for (const unfinished of await tickets.listUnfinishedSales()) await tickets.finishSale(unfinished);
    };
    const [bought] = await Promise.all([buy(tickets), job()]);
    await job();
    expect([seed, told([bought]), await seatsTaken(), charged(), await sales.unfinishedSales()]).toEqual([seed, ["payment-declined"], 0, 0, []]);
  }
});

it("does not charge again when saving broke after the charge", async () => {
  const { door, seatsTaken, charged, sales } = boxOffice();
  let changes = 0;
  const change = (async (about, decide) => {
    if ((changes += 1) === 2) throw new Error("the disk is full");
    return sales.change(about, decide);
  }) as Sales["change"];
  await expect(buy(door({ change }))).rejects.toThrow("the disk is full");
  expect(told([await buy(door())])).toEqual(["accepted"]);
  expect([await seatsTaken(), charged()]).toEqual([1, 1]);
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

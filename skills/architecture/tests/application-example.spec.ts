// The example of arch-application/SKILL.md, run in the sample project by test_template_checks.py.
import { expect, it } from "vitest";
import { accept, reject, type Result } from "#shared/result";
import type { Payments, Sales } from "./application/tickets.ports";
import type { ChargeRejection, ReceiptNumber, SeatSold, Show, ShowId } from "./domain/sale.entity";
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
  const door = (changed: Partial<Sales> = {}, publish = async (event: SeatSold) => void published.push(event)) =>
    createTickets({ sales: { ...sales, ...changed }, payments, announcements: { publish } });
  const seats = async (id = "opera") => (await sales.showOf(id as ShowId))?.seatsLeft;
  return { sales, door, published, seats, charged: () => [...known.values()].filter((answer) => answer.accepted).length };
}

const told = (results: readonly Result<unknown, string>[]) => results.map((result) => (result.accepted ? "accepted" : result.reason));
const buy = (tickets: Tickets, saleId = "ann", showId = "opera") => tickets.buySeat({ saleId, showId });

it("sells the last seat once, and charges nobody else", async () => {
  const { door, seats, charged } = boxOffice({ seatsLeft: 1 });
  expect(told(await Promise.all([buy(door(), "ann"), buy(door(), "bob")]))).toEqual(["accepted", "changed-meanwhile"]);
  expect(told([await buy(door(), "bob")])).toEqual(["show-is-sold-out"]);
  expect([await seats(), charged()]).toEqual([0, 1]);
});

it("sells one seat for one sale id, asked twice at once and once more", async () => {
  const { door, seats, charged } = boxOffice();
  expect(told(await Promise.all([buy(door()), buy(door())]))).toEqual(["accepted", "changed-meanwhile"]);
  expect(await buy(door())).toMatchObject({ accepted: true, value: { receipt: "receipt-ann" } });
  expect([await seats(), charged()]).toEqual([4, 1]);
});

it("keeps to the first show when an id comes again with another one", async () => {
  const { door, seats, charged } = boxOffice();
  await buy(door());
  expect(await buy(door(), "ann", "circus")).toMatchObject({ value: { showId: "opera" } });
  expect([await seats("circus"), charged()]).toEqual([5, 1]);
});

it("gives the seat back once after a decline", async () => {
  const { door, seats } = boxOffice({ answers: ["declined"] });
  expect(told([await buy(door()), await buy(door())])).toEqual(["payment-declined", "payment-declined"]);
  expect(await seats()).toBe(5);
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
  expect(told(await Promise.all([door().buySeat(unfinished), door().buySeat(unfinished)]))).toEqual(["accepted", "changed-meanwhile"]);
  expect([await seats(), charged(), await door().listUnfinishedSales()]).toEqual([4, 1, []]);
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
  expect(published).toEqual([{ name: "seat-sold", saleId: "ann", showId: "opera" }]);
});

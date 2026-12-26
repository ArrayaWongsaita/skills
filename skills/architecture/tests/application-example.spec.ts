// The example of arch-application/SKILL.md, run in the sample project by test_template_checks.py.
import { beforeEach, expect, it, vi } from "vitest";
import { reject, type Result } from "#shared/result";
import type { SaleStore } from "./application/tickets.ports";
import type { SeatSold } from "./domain/sale.entity";
import { cardPayments } from "./infrastructure/external/payments.adapter";
import { pretendedCards } from "./infrastructure/external/pretended-cards.adapter";
import { inMemorySales } from "./infrastructure/in-memory/sales.adapter";
import { createTickets, type Tickets } from "./tickets.public-api";

beforeEach(() => void vi.spyOn(console, "error").mockImplementation(() => undefined));

function boxOffice({ seats = 5 } = {}) {
  const told: SeatSold[] = [];
  const listener = { hears: async (event: SeatSold): Promise<void> => void told.push(event) };
  const sales = inMemorySales(["opera", "circus"].map((id) => ({ id, seats, priceSatang: 5000 })), { "seat-sold": [(event) => listener.hears(event)] });
  const cards = pretendedCards();
  let lastNumber = 0;
  const ids = { nextSaleId: () => `sale-${(lastNumber += 1)}` };
  const door = (changed: Partial<SaleStore> = {}, payments = cardPayments(cards)) => createTickets({ sales: { ...sales, ...changed }, payments, ids });
  const seatsTaken = async (showId = "opera") => {
    let taken = 0;
    await sales.change({ showId, buyerId: "nobody" }, (found) => ((taken = found.seatsTaken), reject("only-looking")));
    return taken;
  };
  return { sales, door, told, listener, seatsTaken, cards, charged: cards.charged };
}

const answersOf = (results: readonly Result<unknown, string>[]) => results.map((result) => (result.accepted ? "accepted" : result.reason));
const buy = (tickets: Tickets, buyerId = "ann", showId = "opera") => tickets.buySeat({ buyerId, showId });

/** The same store, but every call waits a random number of turns before and after it. */
function slowed(sales: SaleStore, seed: number): SaleStore {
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
  const [change, changeSale] = [slow(sales.change) as SaleStore["change"], slow(sales.changeSale) as SaleStore["changeSale"]];
  return { ...sales, change, changeSale, unfinishedSales: slow(sales.unfinishedSales) };
}

it("sells the last seat to one of twenty buyers, and charges nobody else", async () => {
  const { door, seatsTaken, charged } = boxOffice({ seats: 1 });
  const answers = answersOf(await Promise.all(Array.from({ length: 20 }, (_, number) => buy(door(), `buyer-${number}`))));
  expect(answers.toSorted()).toEqual(["accepted", ...Array(19).fill("show-is-sold-out")]);
  expect([await seatsTaken(), charged()]).toEqual([1, 1]);
});

it("sells one seat to a buyer who asks twenty times at once, and once more", async () => {
  const { door, seatsTaken, charged } = boxOffice();
  expect(answersOf(await Promise.all(Array.from({ length: 20 }, () => buy(door()))))).toEqual(Array(20).fill("accepted"));
  expect(await buy(door())).toMatchObject({ accepted: true, value: { receipt: "receipt-sale-1" } });
  expect([await seatsTaken(), charged()]).toEqual([1, 1]);
});

it("refuses a show that does not exist", async () => {
  expect(answersOf([await buy(boxOffice().door(), "ann", "nothing")])).toEqual(["show-is-unknown"]);
});

it("gives the seat back after a decline, and the buyer can try again", async () => {
  const { door, seatsTaken, charged, cards } = boxOffice();
  cards.now = "declines";
  expect(answersOf([await buy(door())])).toEqual(["payment-declined"]);
  expect(await seatsTaken()).toBe(0);
  cards.now = "accepts";
  expect(answersOf([await buy(door())])).toEqual(["accepted"]);
  expect([await seatsTaken(), charged()]).toEqual([1, 1]);
});

it("keeps the seat while the payment has no answer, and finishes the sale later, asked twice at once", async () => {
  const { sales, door, seatsTaken, charged, told, cards } = boxOffice();
  cards.now = "breaks after the charge";
  expect(answersOf([await buy(door())])).toEqual(["no-answer"]);
  expect(await seatsTaken()).toBe(1);
  cards.now = "accepts";
  await Promise.all([door().finishOpenSales(), door().finishOpenSales()]);
  expect([await seatsTaken(), charged(), await sales.unfinishedSales(), told.length]).toEqual([1, 1, [], 1]);
});

it("never starts a new sale when the job comes during a declined one, in whatever order the store answers", async () => {
  for (let seed = 0; seed < 500; seed += 1) {
    const { door, seatsTaken, charged, sales, cards } = boxOffice();
    const declinesOnce = cardPayments({ charge: (payment) => [cards.charge(payment), (cards.now = "accepts")][0] as ReturnType<typeof cards.charge> });
    cards.now = "declines";
    const tickets = door(slowed(sales, seed), declinesOnce);
    const job = async () => {
      for (let rounds = 0; rounds < 10; rounds += 1) await tickets.finishOpenSales();
    };
    const [bought] = await Promise.all([buy(tickets), job()]);
    await job();
    expect([seed, answersOf([bought]), await seatsTaken(), charged(), await sales.unfinishedSales()]).toEqual([seed, ["payment-declined"], 0, 0, []]);
  }
});

it("does not charge again when saving broke after the charge", async () => {
  const { door, seatsTaken, charged, sales } = boxOffice();
  const changeSale = async () => {
    throw new Error("the disk is full");
  };
  await expect(buy(door({ changeSale }))).rejects.toThrow("the disk is full");
  expect(answersOf([await buy(door())])).toEqual(["accepted"]);
  expect([await seatsTaken(), charged()]).toEqual([1, 1]);
});

it("sells nothing while a listener breaks, and the next try brings both", async () => {
  const { door, sales, told, listener, charged } = boxOffice();
  const works = listener.hears;
  listener.hears = () => Promise.reject(new Error("the line is down"));
  await expect(buy(door())).rejects.toThrow("the line is down");
  expect(await sales.unfinishedSales()).toMatchObject([{ id: "sale-1", status: "paying" }]);
  listener.hears = works;
  await door().finishOpenSales();
  await buy(door());
  expect([told, charged()]).toEqual([[{ name: "seat-sold", saleId: "sale-1", showId: "opera", buyerId: "ann" }], 1]);
});

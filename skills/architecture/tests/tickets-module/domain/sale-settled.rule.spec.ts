import { expect, it } from "vitest";
import { accept, reject } from "#shared/result";
import { declined, paid, paying } from "./sale.examples";
import { saleSettled } from "./sale-settled.rule";

const seatSold = { name: "seat-sold", saleId: paying.id, showId: paying.showId, buyerId: paying.buyerId };

it.each([
  { when: "is paid with the receipt, and tells it", sale: paying, answer: accept("r-1"), after: paid, events: [seatSold] },
  { when: "is declined", sale: paying, answer: reject("payment-declined"), after: declined, events: [] },
  { when: "stays as it is without an answer", sale: paying, answer: reject("no-answer"), after: paying, events: [] },
  { when: "stays as it is once it is paid", sale: paid, answer: accept("r-2"), after: paid, events: [] },
])("$when", ({ sale, answer, after, events }) => {
  expect(saleSettled(sale.id, answer, { show: null, seatsTaken: 1, salesOfBuyer: [sale] })).toEqual(accept({ sale: after, events }));
});

it("refuses a sale that nobody knows", () => {
  expect(saleSettled("sale-9", accept("r-1"), { show: null, seatsTaken: 1, salesOfBuyer: [paying] })).toMatchObject({ reason: "sale-is-unknown" });
});

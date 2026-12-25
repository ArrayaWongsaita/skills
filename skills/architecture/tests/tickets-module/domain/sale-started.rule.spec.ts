import { expect, it } from "vitest";
import type { BuyerAtShow, PayingSale } from "./sale.entity";
import { saleStarted } from "./sale-started.rule";

const key = { id: "sale-2", showId: "opera", buyerId: "ann" };
const earlier: PayingSale = { id: "sale-1", showId: "opera", buyerId: "ann", priceSatang: 5000, status: "paying" };
const found = (changes: Partial<BuyerAtShow> = {}): BuyerAtShow => ({ show: { id: "opera", seats: 2, priceSatang: 5000 }, seatsTaken: 1, salesOfBuyer: [], ...changes });

it("starts a sale at the price of the show while a seat is free", () => {
  expect(saleStarted(key, found())).toMatchObject({ value: { sale: { ...key, status: "paying", priceSatang: 5000 }, events: [] } });
  expect(saleStarted(key, found({ seatsTaken: 2 }))).toMatchObject({ reason: "show-is-sold-out" });
  expect(saleStarted(key, found({ show: null }))).toMatchObject({ reason: "show-is-unknown" });
});

it("gives back the sale that the buyer has, also when the show is full, unless it was declined", () => {
  expect(saleStarted(key, found({ seatsTaken: 2, salesOfBuyer: [earlier] }))).toMatchObject({ value: { sale: earlier } });
  expect(saleStarted(key, found({ salesOfBuyer: [{ ...earlier, status: "declined" }] }))).toMatchObject({ value: { sale: { id: "sale-2" } } });
});

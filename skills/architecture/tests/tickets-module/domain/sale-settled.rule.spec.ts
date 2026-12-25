import { expect, it } from "vitest";
import { accept, reject } from "#shared/result";
import type { BuyerAtShow, PayingSale } from "./sale.entity";
import { saleSettled } from "./sale-settled.rule";

const paying: PayingSale = { id: "sale-1", showId: "opera", buyerId: "ann", priceSatang: 5000, status: "paying" };
const found = (...salesOfBuyer: BuyerAtShow["salesOfBuyer"]): BuyerAtShow => ({ show: null, seatsTaken: 1, salesOfBuyer });

it("is paid with a receipt and an event, or declined", () => {
  const seatSold = { name: "seat-sold", saleId: "sale-1", showId: "opera", buyerId: "ann" };
  expect(saleSettled("sale-1", accept("r-1"), found(paying))).toEqual(accept({ sale: { ...paying, status: "paid", receipt: "r-1" }, events: [seatSold] }));
  expect(saleSettled("sale-1", reject("payment-declined"), found(paying))).toEqual(accept({ sale: { ...paying, status: "declined" }, events: [] }));
});

it("stays as it is without an answer, and once it is settled", () => {
  const paid = { ...paying, status: "paid", receipt: "r-1" } as const;
  expect(saleSettled("sale-1", reject("no-answer"), found(paying))).toEqual(accept({ sale: paying, events: [] }));
  expect(saleSettled("sale-1", accept("r-2"), found(paid))).toEqual(accept({ sale: paid, events: [] }));
  expect(saleSettled("sale-9", accept("r-1"), found(paying))).toMatchObject({ reason: "sale-is-unknown" });
});

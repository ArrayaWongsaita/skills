import { expect, it } from "vitest";
import { accept } from "#shared/result";
import type { BuyerAtShow } from "./sale.entity";
import { declined, paid, paying } from "./sale.examples";
import { saleStarted } from "./sale-started.rule";

const next = { id: "sale-2", showId: "opera", buyerId: "ann" };
const oneSeatFree: BuyerAtShow = { show: { id: "opera", seats: 2, priceSatang: 5000 }, seatsTaken: 1, salesOfBuyer: [] };
const full: BuyerAtShow = { ...oneSeatFree, seatsTaken: 2 };
const started = { ...paying, id: next.id };

it.each([
  { when: "starts a sale at the price of the show while a seat is free", found: oneSeatFree, sale: started },
  { when: "starts a new one after one that was declined", found: { ...oneSeatFree, salesOfBuyer: [declined] }, sale: started },
  { when: "gives back the sale that is being paid, also when the show is full", found: { ...full, salesOfBuyer: [paying] }, sale: paying },
  { when: "gives back the sale that is paid, also when the show is full", found: { ...full, salesOfBuyer: [paid] }, sale: paid },
])("$when", ({ found, sale }) => {
  expect(saleStarted(next, found)).toEqual(accept({ sale, events: [] }));
});

it.each([
  { when: "every seat is taken", found: full, reason: "show-is-sold-out" },
  { when: "nobody knows the show", found: { ...oneSeatFree, show: null }, reason: "show-is-unknown" },
])("is refused when $when", ({ found, reason }) => {
  expect(saleStarted(next, found)).toMatchObject({ reason });
});

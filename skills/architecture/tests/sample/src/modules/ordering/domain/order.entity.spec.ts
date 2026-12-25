import { expect, it } from "vitest";
import { moneyFromSatang } from "#shared/money.value";
import { isAccepted } from "#shared/result";
import { placeOrder, type OrderId } from "./order.entity";
import type { Quantity } from "./quantity.value";

const draft = { id: "o1" as OrderId, productId: "book", quantity: 2 as Quantity };

it("refuses an order below the minimum", () => {
  expect(placeOrder({ ...draft, unitPrice: moneyFromSatang(499) })).toMatchObject({ reason: "below-minimum-order" });
  expect(isAccepted(placeOrder({ ...draft, unitPrice: moneyFromSatang(500) }))).toBe(true);
});

import { expect, it } from "vitest";
import { moneyFromSatang } from "#shared/money.value";
import { accept } from "#shared/result";
import { placeOrder } from "./order.entity";
import { order } from "./order.examples";

it("refuses an order below the minimum", () => {
  expect(placeOrder({ ...order, unitPrice: moneyFromSatang(499) })).toMatchObject({ reason: "below-minimum-order" });
  expect(placeOrder({ ...order, unitPrice: moneyFromSatang(500) })).toEqual(accept(order));
});

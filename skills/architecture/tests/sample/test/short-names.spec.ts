import { expect, it } from "vitest";
import { orderPage } from "#modules/ordering/presentation/web/order.page";

it("finds a .tsx file by its short name", () => {
  expect(orderPage({ order: { id: "o1", productId: "book", quantity: 1, totalSatang: 1 } })).toBe("Order o1");
});

import { DatabaseSync } from "node:sqlite";
import { expect, it } from "vitest";
import { moneyFromSatang } from "#shared/money.value";
import type { Order } from "../../domain/order.entity";
import type { Quantity } from "../../domain/quantity.value";
import { filedbOrders } from "./orders.adapter";

const order: Order = { id: "o1", productId: "book", quantity: 2 as Quantity, total: moneyFromSatang(3000) };

it("gives back a saved order, and null for an unknown one", async () => {
  const orders = filedbOrders(new DatabaseSync(":memory:"));
  await orders.save(order);
  expect(await orders.findById("o1")).toEqual(order);
  expect(await orders.findById("ghost")).toBeNull();
});

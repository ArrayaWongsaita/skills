import { expect, it } from "vitest";
import { moneyFromSatang } from "#shared/money.value";
import type { Orders } from "../application/ordering.ports";
import type { Order, OrderId } from "../domain/order.entity";
import type { Quantity } from "../domain/quantity.value";

const order: Order = { id: "o1" as OrderId, productId: "book", quantity: 2 as Quantity, total: moneyFromSatang(3000) };

export function describeOrders(technology: string, openOrders: () => Orders) {
  it(`${technology} gives back a saved order, and null for an unknown one`, async () => {
    const orders = openOrders();
    await orders.save(order);
    expect(await orders.findById("o1")).toEqual(order);
    expect(await orders.findById("ghost")).toBeNull();
  });
}

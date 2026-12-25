import type { DomainEvent } from "#shared/shared.ports";
import type { Order, OrderId } from "./order.entity";

export type OrderPlaced = DomainEvent & { readonly type: "order-placed"; readonly orderId: OrderId };

export function orderPlaced(order: Order): OrderPlaced {
  return { type: "order-placed", orderId: order.id };
}

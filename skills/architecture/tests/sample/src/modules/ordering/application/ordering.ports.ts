import type { Money } from "#shared/money.value";
import type { Result } from "#shared/result";
import type { DomainEvent, Ids } from "#shared/shared.ports";
import type { Order } from "../domain/order.entity";

export type Orders = {
  /** Gives null when no order has this id. */
  findById(orderId: string): Promise<Order | null>;
  save(order: Order): Promise<void>;
};

export type OrderingNeeds = {
  readonly orders: Orders;
  readonly prices: { priceOf(productId: string): Promise<Result<Money, "product-not-found">> };
  readonly events: { publish(events: readonly DomainEvent[]): Promise<void> };
  readonly ids: Ids;
};

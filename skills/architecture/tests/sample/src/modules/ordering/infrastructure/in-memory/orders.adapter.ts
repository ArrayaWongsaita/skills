import type { Orders } from "../../application/ordering.ports";
import type { Order } from "../../domain/order.entity";

export function inMemoryOrders(): Orders {
  const saved = new Map<string, Order>();
  return {
    findById: async (orderId) => saved.get(orderId) ?? null,
    save: async (order) => void saved.set(order.id, order),
  };
}

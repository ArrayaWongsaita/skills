import type { OrderView } from "../../ordering.public-api";

export function orderPage({ order }: { readonly order: OrderView }): string {
  return `Order ${order.id}`;
}

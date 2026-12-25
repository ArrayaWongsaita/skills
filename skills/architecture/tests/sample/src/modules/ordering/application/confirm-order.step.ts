import type { Order } from "../domain/order.entity";
import { orderPlaced } from "../domain/order.events";
import { viewOrder, type OrderView } from "./order.view";
import type { OrderingNeeds } from "./ordering.ports";

export async function confirmOrder(order: Order, { events }: OrderingNeeds): Promise<OrderView> {
  await events.publish([orderPlaced(order)]);
  return viewOrder(order);
}

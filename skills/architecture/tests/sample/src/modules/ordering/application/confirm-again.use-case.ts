import { accept, reject, type Result } from "#shared/result";
import { isMissing } from "#shared/words";
import { confirmOrder } from "./confirm-order.step";
import type { OrderView } from "./order.view";
import type { OrderingNeeds } from "./ordering.ports";

export type ConfirmAgainRequest = { readonly orderId: string };

export async function confirmAgain({ orderId }: ConfirmAgainRequest, needs: OrderingNeeds): Promise<Result<OrderView, "order-is-unknown">> {
  const order = await needs.orders.findById(orderId);
  if (isMissing(order)) return reject("order-is-unknown");
  return accept(await confirmOrder(order, needs));
}

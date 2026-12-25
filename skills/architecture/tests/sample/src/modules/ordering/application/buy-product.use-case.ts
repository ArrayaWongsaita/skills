import { accept, isRejected, reject, type Result } from "#shared/result";
import { isMissing } from "#shared/words";
import { placeOrder } from "../domain/order.entity";
import { orderPlaced } from "../domain/order.events";
import { quantityFrom } from "../domain/quantity.value";
import { viewOrder, type OrderView } from "./order.view";
import type { OrderingNeeds } from "./ordering.ports";

export type BuyProductRequest = { readonly productId: string; readonly quantity: number };
export type BuyProductRejection = "quantity-is-invalid" | "product-not-found" | "below-minimum-order";

export async function buyProduct(
  request: BuyProductRequest,
  { orders, prices, events, ids }: OrderingNeeds,
): Promise<Result<OrderView, BuyProductRejection>> {
  const quantity = quantityFrom(request.quantity);
  if (isMissing(quantity)) return reject("quantity-is-invalid");

  const unitPrice = await prices.priceOf(request.productId);
  if (isRejected(unitPrice)) return unitPrice;

  const placement = placeOrder({ id: ids.next(), productId: request.productId, quantity, unitPrice: unitPrice.value });
  if (isRejected(placement)) return placement;

  const order = placement.value;
  await orders.save(order);
  await events.publish([orderPlaced(order)]);
  return accept(viewOrder(order));
}

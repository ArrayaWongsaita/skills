import { accept, isRejected, reject, type Result } from "#shared/result";
import { isMissing } from "#shared/words";
import { placeOrder } from "../domain/order.entity";
import { quantityFrom } from "../domain/quantity.value";
import { confirmOrder } from "./confirm-order.step";
import type { OrderView } from "./order.view";
import type { OrderingNeeds } from "./ordering.ports";

export type BuyProductRequest = { readonly productId: string; readonly quantity: number };
export type BuyProductRejection = "quantity-is-invalid" | "product-not-found" | "below-minimum-order";

export async function buyProduct(request: BuyProductRequest, needs: OrderingNeeds): Promise<Result<OrderView, BuyProductRejection>> {
  const { orders, prices, ids } = needs;
  const quantity = quantityFrom(request.quantity);
  if (isMissing(quantity)) return reject("quantity-is-invalid");

  const unitPrice = await prices.priceOf(request.productId);
  if (isRejected(unitPrice)) return unitPrice;

  const placement = placeOrder({ id: ids.next(), productId: request.productId, quantity, unitPrice: unitPrice.value });
  if (isRejected(placement)) return placement;

  await orders.save(placement.value);
  return accept(await confirmOrder(placement.value, needs));
}

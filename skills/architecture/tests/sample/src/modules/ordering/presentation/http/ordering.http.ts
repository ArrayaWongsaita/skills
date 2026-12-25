import { fieldsOf, numberFrom, textFrom, type StatusByReason } from "#shared/http";
import type { BuyProductRejection, BuyProductRequest } from "../../ordering.public-api";

export const orderingStatuses: StatusByReason<BuyProductRejection> = {
  "quantity-is-invalid": 422,
  "product-not-found": 404,
  "below-minimum-order": 422,
};

export function buyProductRequestFrom(body: unknown): BuyProductRequest {
  const { productId, quantity } = fieldsOf(body);
  return { productId: textFrom(productId), quantity: numberFrom(quantity) };
}

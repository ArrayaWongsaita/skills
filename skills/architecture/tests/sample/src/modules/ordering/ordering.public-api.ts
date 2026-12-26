import { buyProduct, type BuyProductRequest } from "./application/buy-product.use-case";
import { confirmAgain, type ConfirmAgainRequest } from "./application/confirm-again.use-case";
import type { OrderingNeeds } from "./application/ordering.ports";

export type { BuyProductRejection, BuyProductRequest } from "./application/buy-product.use-case";
export type { OrderView } from "./application/order.view";
export type { OrderingNeeds } from "./application/ordering.ports";

export type Ordering = ReturnType<typeof createOrdering>;

export function createOrdering(needs: OrderingNeeds) {
  return {
    buyProduct: (request: BuyProductRequest) => buyProduct(request, needs),
    confirmAgain: (request: ConfirmAgainRequest) => confirmAgain(request, needs),
  };
}

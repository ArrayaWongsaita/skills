import { requestFrom } from "#shared/http";
import { respondWith } from "#shared/web-responses";
import type { BuyProductRequest, Ordering } from "../../ordering.public-api";
import { orderingRoutes } from "../http/ordering.http";

export function orderingSite(ordering: Ordering) {
  const { buyProduct } = orderingRoutes;
  return {
    [buyProduct.route]: async (body: unknown) => {
      const request = requestFrom(buyProduct, { signedInId: "", path: {}, query: {}, body });
      return respondWith(buyProduct, await ordering.buyProduct(request as BuyProductRequest));
    },
  };
}

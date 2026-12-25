import { fromBody, number, text, type RoutesOf } from "#shared/http";
import type { Ordering } from "../../ordering.public-api";

export const orderingRoutes = {
  buyProduct: {
    route: "POST /orders",
    openTo: "everyone",
    takes: { productId: fromBody(text), quantity: fromBody(number) },
    refuses: { "quantity-is-invalid": 422, "product-not-found": 404, "below-minimum-order": 422 },
  },
} satisfies RoutesOf<Ordering>;

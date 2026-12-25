import { respondWith } from "#shared/web-responses";
import type { Ordering } from "../../ordering.public-api";
import { buyProductRequestFrom, orderingStatuses } from "../http/ordering.http";

export function orderingRoutes(ordering: Ordering) {
  return {
    "POST /orders": async (body: unknown) => respondWith(await ordering.buyProduct(buyProductRequestFrom(body)), orderingStatuses),
  };
}

import type { Catalog } from "#modules/catalog/catalog.public-api";
import type { OrderingNeeds } from "../../application/ordering.ports";

export function catalogPrices(catalog: Catalog): OrderingNeeds["prices"] {
  return { priceOf: (productId) => catalog.findPrice({ productId }) };
}

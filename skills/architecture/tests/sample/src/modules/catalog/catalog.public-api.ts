import type { CatalogNeeds } from "./application/catalog.ports";
import { findPrice, type FindPriceRequest } from "./application/find-price.use-case";

export type Catalog = ReturnType<typeof createCatalog>;

export function createCatalog(needs: CatalogNeeds) {
  return { findPrice: (request: FindPriceRequest) => findPrice(request, needs) };
}

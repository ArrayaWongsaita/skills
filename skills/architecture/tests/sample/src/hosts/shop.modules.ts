import { DatabaseSync } from "node:sqlite";
import { createCatalog } from "#modules/catalog/catalog.public-api";
import { inMemoryProducts } from "#modules/catalog/infrastructure/in-memory/products.adapter";
import { catalogPrices } from "#modules/ordering/infrastructure/catalog/prices.adapter";
import { filedbOrders } from "#modules/ordering/infrastructure/filedb/orders.adapter";
import { createOrdering } from "#modules/ordering/ordering.public-api";
import { randomIds } from "#shared/system.adapters";

export function createShopModules() {
  const catalog = createCatalog({ products: inMemoryProducts({ book: 1500 }) });
  const ordering = createOrdering({
    orders: filedbOrders(new DatabaseSync(":memory:")),
    prices: catalogPrices(catalog),
    events: { publish: async () => {} },
    ids: randomIds,
  });
  return { catalog, ordering };
}

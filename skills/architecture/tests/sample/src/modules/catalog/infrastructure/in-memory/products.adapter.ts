import { moneyFromSatang, type Money } from "#shared/money.value";
import type { CatalogNeeds } from "../../application/catalog.ports";

export function inMemoryProducts(satangByProduct: Readonly<Record<string, number>>): CatalogNeeds["products"] {
  return {
    async priceOf(productId): Promise<Money | null> {
      const satang = satangByProduct[productId];
      return satang === undefined ? null : moneyFromSatang(satang);
    },
  };
}

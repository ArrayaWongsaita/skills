import type { Money } from "#shared/money.value";

export type CatalogNeeds = { readonly products: { priceOf(productId: string): Promise<Money | null> } };

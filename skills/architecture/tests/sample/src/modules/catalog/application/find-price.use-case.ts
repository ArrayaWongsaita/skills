import type { Money } from "#shared/money.value";
import { accept, reject, type Result } from "#shared/result";
import { isMissing } from "#shared/words";
import type { CatalogNeeds } from "./catalog.ports";

export type FindPriceRequest = { readonly productId: string };
export type FindPriceRejection = "product-not-found";

export async function findPrice(request: FindPriceRequest, { products }: CatalogNeeds): Promise<Result<Money, FindPriceRejection>> {
  const price = await products.priceOf(request.productId);
  if (isMissing(price)) return reject("product-not-found");
  return accept(price);
}

import type { Identifier } from "#shared/identifier";
import { moneyFromSatang, type Money } from "#shared/money.value";
import { accept, reject, type Result } from "#shared/result";
import { isBelowMinimumOrder } from "./minimum-order.rule";
import type { Quantity } from "./quantity.value";

export type OrderId = Identifier<"Order">;
export type Order = { readonly id: OrderId; readonly productId: string; readonly quantity: Quantity; readonly total: Money };
export type OrderDraft = { readonly id: OrderId; readonly productId: string; readonly quantity: Quantity; readonly unitPrice: Money };

export function placeOrder({ id, productId, quantity, unitPrice }: OrderDraft): Result<Order, "below-minimum-order"> {
  const total = moneyFromSatang(unitPrice.satang * quantity);
  if (isBelowMinimumOrder(total)) return reject("below-minimum-order");
  return accept({ id, productId, quantity, total });
}

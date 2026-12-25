import type { Order } from "../domain/order.entity";

export type OrderView = { readonly id: string; readonly productId: string; readonly quantity: number; readonly totalSatang: number };

export function viewOrder({ id, productId, quantity, total }: Order): OrderView {
  return { id, productId, quantity, totalSatang: total.satang };
}

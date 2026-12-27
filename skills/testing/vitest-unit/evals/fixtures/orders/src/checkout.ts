import { type Line, subtotal } from "./cart";
import { discounted } from "./discount";

export function totalToPay(lines: Line[], code?: string): number {
  return discounted(subtotal(lines), code);
}

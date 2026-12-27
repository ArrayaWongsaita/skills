import { RATE } from "./rates";

export function priceWith(code: string, total: number): number {
  if (code !== "SAVE10") throw new Error("unknown code");
  if (total >= 100) return total - (total * RATE) / 100;
  return total;
}

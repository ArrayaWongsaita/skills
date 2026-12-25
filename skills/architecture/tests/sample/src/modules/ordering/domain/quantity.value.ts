export type Quantity = number & { readonly counts: "items" };

export function quantityFrom(count: number): Quantity | null {
  const isWholeAndPositive = Number.isSafeInteger(count) && count > 0;
  if (isWholeAndPositive) return count as Quantity;
  return null;
}

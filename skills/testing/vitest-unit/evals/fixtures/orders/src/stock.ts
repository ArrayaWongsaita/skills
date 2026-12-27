export function canOrder(inStock: number, wanted: number): boolean {
  return wanted > 0 && wanted <= inStock;
}

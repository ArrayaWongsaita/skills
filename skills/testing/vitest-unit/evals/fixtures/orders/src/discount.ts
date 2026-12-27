export function discounted(total: number, code?: string): number {
  if (code === undefined) return total;
  if (code !== "SAVE10") throw new Error("Unknown code");
  return total >= 100 ? total - Math.floor(total / 10) : total;
}

export type Line = { name: string; price: number; amount: number; kilos: number };

export function subtotal(lines: Line[]): number {
  return lines.reduce((sum, line) => sum + line.price * line.amount, 0);
}

export function weight(lines: Line[]): number {
  return lines.reduce((sum, line) => sum + line.kilos * line.amount, 0);
}

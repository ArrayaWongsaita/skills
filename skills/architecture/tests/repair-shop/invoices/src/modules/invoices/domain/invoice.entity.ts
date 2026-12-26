import type { Identifier } from "#shared/identifier";

export type InvoiceId = Identifier<"Invoice">;
export type BilledRepairId = Identifier<"Repair">;
export type InvoiceLine = { readonly name: string; readonly count: number; readonly priceSatang: number };
export type Invoice = {
  readonly id: InvoiceId;
  readonly repairId: BilledRepairId;
  readonly device: string;
  readonly customerId: string;
  readonly customerName: string;
  readonly lines: readonly InvoiceLine[];
  readonly writtenOn: string;
  readonly status: "open" | "paid";
};

export function totalSatang({ lines }: Invoice): number {
  return lines.reduce((total, { count, priceSatang }) => total + count * priceSatang, 0);
}

import { totalSatang, type Invoice } from "../domain/invoice.entity";

export type InvoiceView = {
  readonly invoiceId: string;
  readonly repairId: string;
  readonly device: string;
  readonly customerId: string;
  readonly customerName: string;
  readonly lines: readonly { readonly name: string; readonly count: number; readonly priceSatang: number }[];
  readonly totalSatang: number;
  readonly writtenOn: string;
  readonly status: "open" | "paid";
};

export function viewInvoice({ id, ...invoice }: Invoice): InvoiceView {
  return { invoiceId: id, ...invoice, totalSatang: totalSatang({ id, ...invoice }) };
}

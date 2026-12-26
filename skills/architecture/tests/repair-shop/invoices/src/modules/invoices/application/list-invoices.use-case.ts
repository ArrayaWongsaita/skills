import { viewInvoice, type InvoiceView } from "./invoice.view";
import type { InvoicesNeeds } from "./invoices.ports";

export async function listInvoices({ invoices }: InvoicesNeeds): Promise<readonly InvoiceView[]> {
  const all = await invoices.all();
  return all.map(viewInvoice);
}

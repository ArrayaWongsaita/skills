import { accept, reject, type Result } from "#shared/result";
import { isMissing } from "#shared/words";
import type { InvoiceId } from "../domain/invoice.entity";
import { viewInvoice, type InvoiceView } from "./invoice.view";
import type { InvoicesNeeds } from "./invoices.ports";

export type ShowInvoiceRequest = { readonly invoiceId: InvoiceId };

export async function showInvoice({ invoiceId }: ShowInvoiceRequest, { invoices }: InvoicesNeeds): Promise<Result<InvoiceView, "invoice-is-unknown">> {
  const found = await invoices.find(invoiceId);
  if (isMissing(found)) return reject("invoice-is-unknown");
  return accept(viewInvoice(found));
}

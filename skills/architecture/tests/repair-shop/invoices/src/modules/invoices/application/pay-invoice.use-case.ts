import { accept, isRejected, reject, type Result } from "#shared/result";
import { isMissing } from "#shared/words";
import type { InvoiceId } from "../domain/invoice.entity";
import { invoicePaid, type PayingRejection } from "../domain/invoice-paid.rule";
import { viewInvoice, type InvoiceView } from "./invoice.view";
import type { InvoicesNeeds } from "./invoices.ports";

export type PayInvoiceRequest = { readonly invoiceId: InvoiceId };

export async function payInvoice({ invoiceId }: PayInvoiceRequest, { invoices }: InvoicesNeeds): Promise<Result<InvoiceView, PayingRejection>> {
  const found = await invoices.find(invoiceId);
  if (isMissing(found)) return reject("invoice-is-unknown");

  const paid = await invoices.change(found.repairId, invoicePaid);
  if (isRejected(paid)) return paid;
  return accept(viewInvoice(paid.value));
}

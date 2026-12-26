import { accept, isRejected, type Result } from "#shared/result";
import type { BilledRepairId } from "../domain/invoice.entity";
import { invoiceWritten, type WritingRejection } from "../domain/invoice-written.rule";
import { viewInvoice, type InvoiceView } from "./invoice.view";
import type { InvoicesNeeds } from "./invoices.ports";

export type WriteInvoiceRequest = { readonly repairId: BilledRepairId };

export async function writeInvoice({ repairId }: WriteInvoiceRequest, { invoices, repairs, ids, calendar }: InvoicesNeeds): Promise<Result<InvoiceView, WritingRejection>> {
  const repair = await repairs.find(repairId);
  const written = await invoices.change(repairId, (earlier) => invoiceWritten({ id: ids.nextInvoiceId(), writtenOn: calendar.today() }, { repair, earlier }));
  if (isRejected(written)) return written;
  return accept(viewInvoice(written.value));
}

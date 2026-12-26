import type { InvoicesNeeds } from "./application/invoices.ports";
import { listInvoices } from "./application/list-invoices.use-case";
import { payInvoice, type PayInvoiceRequest } from "./application/pay-invoice.use-case";
import { showInvoice, type ShowInvoiceRequest } from "./application/show-invoice.use-case";
import { writeInvoice, type WriteInvoiceRequest } from "./application/write-invoice.use-case";

export type { InvoiceView } from "./application/invoice.view";
export type { InvoicesNeeds } from "./application/invoices.ports";

export type InvoicesModule = ReturnType<typeof createInvoices>;

export function createInvoices(needs: InvoicesNeeds) {
  return {
    listInvoices: () => listInvoices(needs),
    showInvoice: (request: ShowInvoiceRequest) => showInvoice(request, needs),
    writeInvoice: (request: WriteInvoiceRequest) => writeInvoice(request, needs),
    payInvoice: (request: PayInvoiceRequest) => payInvoice(request, needs),
  };
}

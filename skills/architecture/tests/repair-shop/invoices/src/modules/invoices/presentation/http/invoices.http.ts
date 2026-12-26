import { fromBody, fromPath, text, type RoutesOf } from "#shared/http";
import type { InvoicesModule } from "../../invoices.public-api";

export const invoicesRoutes = {
  listInvoices: { route: "GET /invoices", openTo: "everyone who is signed in", takes: "nothing", refuses: "nothing" },
  showInvoice: { route: "GET /invoices/:invoiceId", openTo: "everyone who is signed in", takes: { invoiceId: fromPath }, refuses: { "invoice-is-unknown": 404 } },
  writeInvoice: {
    route: "POST /invoices",
    openTo: "everyone who is signed in",
    takes: { repairId: fromBody(text) },
    refuses: { "repair-is-unknown": 404, "repair-is-not-finished": 409, "nothing-to-pay": 409, "invoice-is-written": 409 },
  },
  payInvoice: { route: "POST /invoices/:invoiceId/payment", openTo: "everyone who is signed in", takes: { invoiceId: fromPath }, refuses: { "invoice-is-unknown": 404, "invoice-is-paid": 409 } },
} satisfies RoutesOf<InvoicesModule>;

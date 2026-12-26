import { accept, reject, type Result } from "#shared/result";
import { isMissing } from "#shared/words";
import type { Invoice } from "./invoice.entity";

export type PayingRejection = "invoice-is-unknown" | "invoice-is-paid";

export function invoicePaid(invoice: Invoice | null): Result<Invoice, PayingRejection> {
  if (isMissing(invoice)) return reject("invoice-is-unknown");
  if (invoice.status === "paid") return reject("invoice-is-paid");
  return accept({ ...invoice, status: "paid" });
}

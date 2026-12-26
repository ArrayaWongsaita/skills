import type { Result } from "#shared/result";
import type { BilledRepairId, Invoice, InvoiceId } from "../domain/invoice.entity";
import type { RepairToBill } from "../domain/invoice-written.rule";

export type InvoiceStore = {
  /** Lists the newest first. */
  all(): Promise<readonly Invoice[]>;
  find(invoiceId: InvoiceId): Promise<Invoice | null>;
  /** Hands out the invoice of the repair, or null, and saves what `decide` accepts, before another change begins. */
  change<Decision extends Result<Invoice, string>>(repairId: BilledRepairId, decide: (earlier: Invoice | null) => Decision): Promise<Decision>;
};

export type InvoicesNeeds = {
  readonly invoices: InvoiceStore;
  readonly repairs: { find(repairId: BilledRepairId): Promise<RepairToBill | null> };
  readonly ids: { nextInvoiceId(): InvoiceId };
  readonly calendar: { today(): string };
};

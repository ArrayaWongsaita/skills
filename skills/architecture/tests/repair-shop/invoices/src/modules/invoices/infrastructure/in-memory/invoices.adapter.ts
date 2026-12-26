import { isAccepted, type Result } from "#shared/result";
import type { InvoiceStore } from "../../application/invoices.ports";
import type { BilledRepairId, Invoice } from "../../domain/invoice.entity";

export function inMemoryInvoices(start: readonly Invoice[], pause: () => Promise<void>): InvoiceStore {
  const kept = new Map<string, Invoice>(start.map((one) => [one.id, one]));
  return {
    async all() {
      await pause();
      return [...kept.values()].reverse();
    },
    async find(invoiceId) {
      await pause();
      return kept.get(invoiceId) ?? null;
    },
    async change<Decision extends Result<Invoice, string>>(repairId: BilledRepairId, decide: (earlier: Invoice | null) => Decision) {
      await pause();
      const decision = decide([...kept.values()].find((invoice) => invoice.repairId === repairId) ?? null);
      if (isAccepted(decision)) kept.set(decision.value.id, decision.value);
      return decision;
    },
  };
}

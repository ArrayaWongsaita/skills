import { accept, reject, type Result } from "#shared/result";
import { isEmpty, isMissing, isPresent, not } from "#shared/words";
import type { BilledRepairId, Invoice, InvoiceId, InvoiceLine } from "./invoice.entity";

export type WritingRejection = "repair-is-unknown" | "repair-is-not-finished" | "nothing-to-pay" | "invoice-is-written";
export type RepairToBill = {
  readonly id: BilledRepairId;
  readonly device: string;
  readonly customerId: string;
  readonly customerName: string;
  readonly isFinished: boolean;
  readonly lines: readonly InvoiceLine[];
};
type Asked = { readonly id: InvoiceId; readonly writtenOn: string };
type Found = { readonly repair: RepairToBill | null; readonly earlier: Invoice | null };

export function invoiceWritten({ id, writtenOn }: Asked, { repair, earlier }: Found): Result<Invoice, WritingRejection> {
  if (isMissing(repair)) return reject("repair-is-unknown");
  if (not(repair.isFinished)) return reject("repair-is-not-finished");
  if (isEmpty(repair.lines)) return reject("nothing-to-pay");
  if (isPresent(earlier)) return reject("invoice-is-written");
  const { id: repairId, device, customerId, customerName, lines } = repair;
  return accept({ id, writtenOn, repairId, device, customerId, customerName, lines, status: "open" });
}

import { accept, reject, type Result } from "#shared/result";
import { isBlank, isMissing } from "#shared/words";
import { isWithUs, type Repair, type RepairId } from "./repair.entity";

// Why: the shelf of a customer has three places.
const MOST_REPAIRS_OF_A_CUSTOMER = 3;

export type OpeningRejection = "customer-is-unknown" | "device-is-blank" | "problem-is-blank" | "too-many-repairs";
export type RepairAsked = { readonly id: RepairId; readonly device: string; readonly problem: string; readonly isUrgent: boolean; readonly openedOn: string };
type Found = { readonly customer: { readonly id: string; readonly name: string } | null; readonly repairsOfCustomer: readonly Repair[] };

export function repairOpened(asked: RepairAsked, { customer, repairsOfCustomer }: Found): Result<Repair, OpeningRejection> {
  if (isMissing(customer)) return reject("customer-is-unknown");
  if (isBlank(asked.device)) return reject("device-is-blank");
  if (isBlank(asked.problem)) return reject("problem-is-blank");
  if (repairsOfCustomer.filter(isWithUs).length >= MOST_REPAIRS_OF_A_CUSTOMER) return reject("too-many-repairs", { most: MOST_REPAIRS_OF_A_CUSTOMER });
  return accept({ ...asked, device: asked.device.trim(), problem: asked.problem.trim(), customerId: customer.id, customerName: customer.name, stage: "waiting", parts: [] });
}

import type { RepairedCustomerId } from "../domain/repair.entity";
import { viewRepair, type RepairView } from "./repair.view";
import type { RepairsNeeds } from "./repairs.ports";

export type ListRepairsOfRequest = { readonly customerId: RepairedCustomerId };

export async function listRepairsOf({ customerId }: ListRepairsOfRequest, { repairs }: RepairsNeeds): Promise<readonly RepairView[]> {
  const found = await repairs.repairsOf(customerId);
  return found.map(viewRepair);
}

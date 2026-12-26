import { viewRepair, type RepairView } from "./repair.view";
import type { RepairsNeeds } from "./repairs.ports";

export type ListRepairsRequest = { readonly stage: string };

export async function listRepairs({ stage }: ListRepairsRequest, { repairs }: RepairsNeeds): Promise<readonly RepairView[]> {
  const all = await repairs.all();
  return all.filter((repair) => ["every", repair.stage].includes(stage)).map(viewRepair);
}

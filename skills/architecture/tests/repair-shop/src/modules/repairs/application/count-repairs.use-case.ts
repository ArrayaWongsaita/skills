import type { RepairView } from "./repair.view";
import type { RepairsNeeds } from "./repairs.ports";

export type RepairCounts = { readonly waiting: number; readonly inRepair: number; readonly ready: number };

export async function countRepairs({ repairs }: RepairsNeeds): Promise<RepairCounts> {
  const all = await repairs.all();
  const countOf = (stage: RepairView["stage"]) => all.filter((repair) => [stage].includes(repair.stage)).length;
  return { waiting: countOf("waiting"), inRepair: countOf("in-repair"), ready: countOf("ready") };
}

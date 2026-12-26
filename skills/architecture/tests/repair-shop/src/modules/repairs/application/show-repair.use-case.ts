import { accept, reject, type Result } from "#shared/result";
import { isMissing } from "#shared/words";
import type { RepairId } from "../domain/repair.entity";
import { viewRepair, type RepairView } from "./repair.view";
import type { RepairsNeeds } from "./repairs.ports";

export type ShowRepairRequest = { readonly repairId: RepairId };

export async function showRepair({ repairId }: ShowRepairRequest, { repairs }: RepairsNeeds): Promise<Result<RepairView, "repair-is-unknown">> {
  const found = await repairs.find(repairId);
  if (isMissing(found)) return reject("repair-is-unknown");
  return accept(viewRepair(found));
}

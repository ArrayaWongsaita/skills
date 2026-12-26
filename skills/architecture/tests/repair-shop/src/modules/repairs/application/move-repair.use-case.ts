import { accept, isRejected, reject, type Result } from "#shared/result";
import { isMissing } from "#shared/words";
import { repairMoved, type MoveRejection } from "../domain/repair-moved.rule";
import type { RepairId } from "../domain/repair.entity";
import { viewRepair, type RepairView } from "./repair.view";
import type { RepairsNeeds } from "./repairs.ports";

export type MoveRepairRequest = { readonly repairId: RepairId; readonly stage: string };

export async function moveRepair({ repairId, stage }: MoveRepairRequest, { repairs }: RepairsNeeds): Promise<Result<RepairView, MoveRejection | "repair-is-unknown">> {
  const found = await repairs.find(repairId);
  if (isMissing(found)) return reject("repair-is-unknown");

  const moved = await repairs.change(found.customerId, () => repairMoved(found, stage));
  if (isRejected(moved)) return moved;
  return accept(viewRepair(moved.value));
}

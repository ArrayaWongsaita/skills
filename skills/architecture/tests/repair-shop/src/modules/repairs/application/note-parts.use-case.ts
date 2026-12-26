import { accept, isRejected, reject, type Result } from "#shared/result";
import { isMissing } from "#shared/words";
import { partsNoted, type PartsRejection } from "../domain/repair-moved.rule";
import type { RepairId } from "../domain/repair.entity";
import { viewRepair, type RepairView } from "./repair.view";
import type { RepairsNeeds } from "./repairs.ports";

export type NotePartsRequest = { readonly repairId: RepairId; readonly parts: readonly { readonly name: string; readonly count: number; readonly priceSatang: number }[] };

export async function noteParts({ repairId, parts }: NotePartsRequest, { repairs }: RepairsNeeds): Promise<Result<RepairView, PartsRejection | "repair-is-unknown">> {
  const found = await repairs.find(repairId);
  if (isMissing(found)) return reject("repair-is-unknown");

  const noted = await repairs.change(found.customerId, () => partsNoted(found, parts));
  if (isRejected(noted)) return noted;
  return accept(viewRepair(noted.value));
}

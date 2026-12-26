import { accept, isRejected, reject, type Result } from "#shared/result";
import { isMissing } from "#shared/words";
import { equipmentDescribed, type DescriptionRejection } from "../domain/equipment-described.rule";
import type { EquipmentId } from "../domain/equipment.entity";
import { viewEquipment, type EquipmentView } from "./equipment.view";
import type { EquipmentNeeds } from "./equipment.ports";

export type ChangeEquipmentRequest = {
  readonly equipmentId: EquipmentId;
  readonly name: string;
  readonly kind: string;
  readonly dailyFeeSatang: number;
  readonly note: string;
};

export async function changeEquipment({ equipmentId, ...asked }: ChangeEquipmentRequest, { equipment }: EquipmentNeeds): Promise<Result<EquipmentView, DescriptionRejection | "equipment-is-unknown">> {
  const found = await equipment.find(equipmentId);
  if (isMissing(found)) return reject("equipment-is-unknown");

  const changed = await equipment.change((stored) => equipmentDescribed(equipmentId, asked, stored));
  if (isRejected(changed)) return changed;
  return accept(viewEquipment(changed.value));
}

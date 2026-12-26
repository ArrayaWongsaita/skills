import { accept, isRejected, reject, type Result } from "#shared/result";
import { isMissing } from "#shared/words";
import type { EquipmentId } from "../domain/equipment.entity";
import { equipmentRetired } from "../domain/equipment-retired.rule";
import { viewEquipment, type EquipmentView } from "./equipment.view";
import type { EquipmentNeeds } from "./equipment.ports";

export type RetireEquipmentRequest = { readonly equipmentId: EquipmentId };

export async function retireEquipment({ equipmentId }: RetireEquipmentRequest, { equipment }: EquipmentNeeds): Promise<Result<EquipmentView, "equipment-is-unknown" | "equipment-is-retired">> {
  const found = await equipment.find(equipmentId);
  if (isMissing(found)) return reject("equipment-is-unknown");

  const retired = await equipment.change(() => equipmentRetired(found));
  if (isRejected(retired)) return retired;
  return accept(viewEquipment(retired.value));
}

import { accept, reject, type Result } from "#shared/result";
import { isMissing } from "#shared/words";
import type { EquipmentId } from "../domain/equipment.entity";
import { viewEquipment, type EquipmentView } from "./equipment.view";
import type { EquipmentNeeds } from "./equipment.ports";

export type ShowEquipmentRequest = { readonly equipmentId: EquipmentId };

export async function showEquipment({ equipmentId }: ShowEquipmentRequest, { equipment }: EquipmentNeeds): Promise<Result<EquipmentView, "equipment-is-unknown">> {
  const found = await equipment.find(equipmentId);
  if (isMissing(found)) return reject("equipment-is-unknown");
  return accept(viewEquipment(found));
}

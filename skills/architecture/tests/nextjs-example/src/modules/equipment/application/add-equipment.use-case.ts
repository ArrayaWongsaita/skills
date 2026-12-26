import { accept, isRejected, type Result } from "#shared/result";
import { equipmentDescribed, type DescriptionRejection } from "../domain/equipment-described.rule";
import { viewEquipment, type EquipmentView } from "./equipment.view";
import type { EquipmentNeeds } from "./equipment.ports";

export type AddEquipmentRequest = { readonly name: string; readonly kind: string; readonly dailyFeeSatang: number; readonly note: string };

export async function addEquipment(request: AddEquipmentRequest, { equipment, ids }: EquipmentNeeds): Promise<Result<EquipmentView, DescriptionRejection>> {
  const added = await equipment.change((stored) => equipmentDescribed(ids.nextEquipmentId(), request, stored));
  if (isRejected(added)) return added;
  return accept(viewEquipment(added.value));
}

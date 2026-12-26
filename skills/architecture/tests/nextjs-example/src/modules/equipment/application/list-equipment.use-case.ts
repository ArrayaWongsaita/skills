import { viewEquipment, type EquipmentView } from "./equipment.view";
import type { EquipmentNeeds } from "./equipment.ports";

export type ListEquipmentRequest = { readonly words: string; readonly kind: string };

export async function listEquipment(request: ListEquipmentRequest, { equipment }: EquipmentNeeds): Promise<readonly EquipmentView[]> {
  const found = await equipment.search(request);
  return found.map(viewEquipment);
}

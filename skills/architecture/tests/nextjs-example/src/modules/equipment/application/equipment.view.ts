import type { Equipment } from "../domain/equipment.entity";

export type EquipmentView = {
  readonly equipmentId: string;
  readonly name: string;
  readonly kind: "camera" | "light" | "sound" | "tool";
  readonly dailyFeeSatang: number;
  readonly note: string;
  readonly status: "offered" | "retired";
};

export function viewEquipment({ id, name, kind, dailyFeeSatang, note, status }: Equipment): EquipmentView {
  return { equipmentId: id, name, kind, dailyFeeSatang, note, status };
}

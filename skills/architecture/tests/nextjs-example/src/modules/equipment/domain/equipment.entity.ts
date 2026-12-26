import type { Identifier } from "#shared/identifier";

export type EquipmentId = Identifier<"Equipment">;
export type EquipmentKind = "camera" | "light" | "sound" | "tool";
export type EquipmentDescription = { readonly name: string; readonly kind: string; readonly dailyFeeSatang: number; readonly note: string };
export type Equipment = {
  readonly id: EquipmentId;
  readonly name: string;
  readonly kind: EquipmentKind;
  readonly dailyFeeSatang: number;
  readonly note: string;
  readonly status: "offered" | "retired";
};

const KINDS: readonly EquipmentKind[] = ["camera", "light", "sound", "tool"];

export function kindNamed(name: string): EquipmentKind | undefined {
  return KINDS.find((kind) => kind === name);
}

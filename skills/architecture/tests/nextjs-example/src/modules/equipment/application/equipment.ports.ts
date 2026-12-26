import type { Result } from "#shared/result";
import type { Equipment, EquipmentId } from "../domain/equipment.entity";

export type EquipmentSearch = { readonly words: string; readonly kind: string };

export type EquipmentStore = {
  /** Lists by name. Blank words and a blank kind leave nothing out. */
  search(asked: EquipmentSearch): Promise<readonly Equipment[]>;
  find(equipmentId: EquipmentId): Promise<Equipment | null>;
  /** Hands out all that is stored, and saves what `decide` accepts, before another change begins. */
  change<Decision extends Result<Equipment, string>>(decide: (stored: readonly Equipment[]) => Decision): Promise<Decision>;
};

export type EquipmentIds = { nextEquipmentId(): EquipmentId };
export type EquipmentNeeds = { readonly equipment: EquipmentStore; readonly ids: EquipmentIds };

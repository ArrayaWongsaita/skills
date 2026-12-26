import { accept, reject, type Result } from "#shared/result";
import type { Equipment } from "./equipment.entity";

export function equipmentRetired(equipment: Equipment): Result<Equipment, "equipment-is-retired"> {
  if (equipment.status === "retired") return reject("equipment-is-retired");
  return accept({ ...equipment, status: "retired" });
}

import { accept, reject, type Result } from "#shared/result";
import { isBlank, isMissing, not } from "#shared/words";
import { kindNamed, type Equipment, type EquipmentDescription, type EquipmentId } from "./equipment.entity";

const LONGEST_NAME = 60;
const LOWEST_FEE_SATANG = 100;
const HIGHEST_FEE_SATANG = 1_000_000;

export type DescriptionRejection = "name-is-blank" | "name-is-too-long" | "name-is-taken" | "kind-is-unknown" | "fee-is-invalid";

export function equipmentDescribed(id: EquipmentId, asked: EquipmentDescription, stored: readonly Equipment[]): Result<Equipment, DescriptionRejection> {
  const name = asked.name.trim();
  const kind = kindNamed(asked.kind);
  if (isBlank(name)) return reject("name-is-blank");
  if (name.length > LONGEST_NAME) return reject("name-is-too-long");
  if (isMissing(kind)) return reject("kind-is-unknown");
  if (isOutsideTheFees(asked.dailyFeeSatang)) return reject("fee-is-invalid");
  if (stored.some((one) => isAnotherWithName(one, id, name))) return reject("name-is-taken");
  return accept({ id, name, kind, dailyFeeSatang: asked.dailyFeeSatang, note: asked.note.trim(), status: "offered" });
}

function isOutsideTheFees(satang: number): boolean {
  const isAFee = Number.isSafeInteger(satang) && satang >= LOWEST_FEE_SATANG && satang <= HIGHEST_FEE_SATANG;
  return not(isAFee);
}

function isAnotherWithName(one: Equipment, id: EquipmentId, name: string): boolean {
  const isTheSameThing = one.id === id;
  if (isTheSameThing) return false;
  return one.name.toLowerCase() === name.toLowerCase();
}

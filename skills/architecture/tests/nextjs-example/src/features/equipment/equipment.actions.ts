"use server";

import { updateTag } from "next/cache";
import { redirect } from "next/navigation";
import { equipmentModule, signedInAction, type EquipmentModule } from "#hosts/nextjs-lending.host";
import { refusedWith, type RefusalWords } from "#shared/form/form-answer";
import { isRejected } from "#shared/result";
import { changedEquipmentSchema, equipmentSchema, oneEquipmentSchema, type EquipmentFields } from "./equipment.schema";

const ADD_REFUSALS: RefusalWords<EquipmentModule["addEquipment"], EquipmentFields> = {
  "name-is-blank": { field: "name", says: "Give it a name" },
  "name-is-too-long": { field: "name", says: "At most 60 letters" },
  "name-is-taken": { field: "name", says: "Another piece of equipment has this name" },
  "kind-is-unknown": { field: "kind", says: "Choose a kind" },
  "fee-is-invalid": { field: "dailyFee", says: "Between 1 and 10,000 baht" },
};
const CHANGE_REFUSALS: RefusalWords<EquipmentModule["changeEquipment"], EquipmentFields> = {
  ...ADD_REFUSALS,
  "equipment-is-unknown": { says: "This equipment is not in the catalog any more." },
};
const RETIRE_REFUSALS: RefusalWords<EquipmentModule["retireEquipment"]> = {
  "equipment-is-unknown": { says: "This equipment is not in the catalog any more." },
  "equipment-is-retired": { says: "Somebody has retired it already." },
};

export const addEquipment = signedInAction(equipmentSchema, async ({ dailyFee, ...asked }) => {
  const added = await equipmentModule().addEquipment({ ...asked, dailyFeeSatang: dailyFee });
  if (isRejected(added)) return refusedWith(ADD_REFUSALS[added.reason]);
  updateTag("equipment");
  redirect(`/equipment/${added.value.equipmentId}`);
});

export const changeEquipment = signedInAction(changedEquipmentSchema, async ({ dailyFee, ...asked }) => {
  const changed = await equipmentModule().changeEquipment({ ...asked, dailyFeeSatang: dailyFee });
  if (isRejected(changed)) return refusedWith(CHANGE_REFUSALS[changed.reason]);
  updateTag("equipment");
});

export const retireEquipment = signedInAction(oneEquipmentSchema, async (asked) => {
  const retired = await equipmentModule().retireEquipment(asked);
  if (isRejected(retired)) return refusedWith(RETIRE_REFUSALS[retired.reason]);
  updateTag("equipment");
});

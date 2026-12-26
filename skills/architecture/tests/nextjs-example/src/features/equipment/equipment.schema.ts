import { z } from "zod";
import { satangFromBaht } from "#shared/form/typed";

export const equipmentSchema = z.object({
  name: z.string().trim().min(1, "Give it a name").max(60, "At most 60 letters"),
  kind: z.string().min(1, "Choose a kind"),
  dailyFeeSatang: satangFromBaht,
  note: z.string(),
});
export const oneEquipmentSchema = z.object({ equipmentId: z.string() });
export const changedEquipmentSchema = equipmentSchema.extend(oneEquipmentSchema.shape);

export type EquipmentFields = z.input<typeof equipmentSchema>;

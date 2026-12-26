import { z } from "zod";

const satangFromBaht = z
  .string()
  .regex(/^\d+(\.\d{1,2})?$/, "Write an amount in baht, such as 120 or 99.50")
  .transform((baht) => Math.round(Number(baht) * 100));

export const equipmentSchema = z.object({
  name: z.string().trim().min(1, "Give it a name").max(60, "At most 60 letters"),
  kind: z.string().min(1, "Choose a kind"),
  dailyFee: satangFromBaht,
  note: z.string(),
});
export const oneEquipmentSchema = z.object({ equipmentId: z.string() });
export const changedEquipmentSchema = equipmentSchema.extend(oneEquipmentSchema.shape);

export type EquipmentFields = z.input<typeof equipmentSchema>;

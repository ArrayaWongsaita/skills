import { z } from "zod";

const part = z.object({ name: z.string().min(1, "Name it"), count: z.string().regex(/^\d+$/, "A whole number").transform(Number) });

/** What no field can show stands above the button: what is wrong with the ticket, and the rule about all parts together. */
export const partsSchema = z
  .object({ ticket: z.string(), parts: z.array(part).min(1, "Add a part") })
  .refine(({ parts }) => new Set(parts.map(({ name }) => name)).size === parts.length, "Name each part once");
export const wishSchema = z.object({ title: z.string().min(1, "Name it"), isUrgent: z.boolean(), reason: z.string() });
export const shopSchema = z.object({ shop: z.string().min(1, "Which one?") });
export const takeSchema = z.object({ count: z.number().max(3, "At most 3 of them") });
export const nothingSchema = z.void();

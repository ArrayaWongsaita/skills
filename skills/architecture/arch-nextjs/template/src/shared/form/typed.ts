import { z } from "zod";
import { SENTENCES } from "./language";

/** What is typed into a field, as the module wants it: `z.object({ count: wholeNumber, priceSatang: satangFromBaht })`. */
export const wholeNumber = z.string().trim().regex(/^[1-9]\d*$/, SENTENCES.wholeNumber).transform(Number);

export const satangFromBaht = z
  .string()
  .trim()
  .regex(/^\d+(\.\d{1,2})?$/, SENTENCES.amountInBaht)
  .transform((baht) => Math.round(Number(baht) * 100));

/** The other way round, for the `startValues` of a form. */
export const bahtFromSatang = (satang: number) => (satang / 100).toFixed(2);

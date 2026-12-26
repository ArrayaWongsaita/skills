"use server";

import { openAction } from "#shared/form/action";
import { refusedWith } from "#shared/form/form-answer";
import { nothingSchema, partsSchema, shopSchema, takeSchema, wishSchema } from "./lab.schema";

export const saveParts = openAction(partsSchema, async ({ parts }) => {
  const place = parts.findIndex(({ count }) => count > 9);
  if (place >= 0) return refusedWith({ field: "parts.*.count", says: "At most 9" }, place);
  if (parts.some(({ name }) => name === "used ticket")) return refusedWith({ field: "ticket", says: "This ticket was used already" });
});

export const saveWish = openAction(wishSchema, async () => undefined);

export const saveShop = openAction(shopSchema, async () => undefined);

export const askForMore = openAction(nothingSchema, async () => refusedWith({ says: "Not today: the desk is closed, and opens again tomorrow at nine." }));

export const takeSome = openAction(takeSchema, async ({ count }) => (count === 2 ? refusedWith({ field: "count", says: "Only one is left" }) : undefined));

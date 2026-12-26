import "server-only";
import { cacheTag } from "next/cache";
import { notFound } from "next/navigation";
import { equipmentModule } from "#hosts/nextjs-lending.host";
import { isRejected } from "#shared/result";

/** Everybody sees the same equipment, and only our actions change it. So it is kept until one of them calls `updateTag("equipment")`. */
export async function findEquipment(asked: { words: string; kind: string }) {
  "use cache";
  cacheTag("equipment");
  return equipmentModule().listEquipment(asked);
}

/** Everybody may see it, as above. */
export async function getEquipment(equipmentId: string) {
  const shown = await showEquipment(equipmentId);
  if (isRejected(shown)) notFound();
  return shown.value;
}

async function showEquipment(equipmentId: string) {
  "use cache";
  cacheTag("equipment");
  return equipmentModule().showEquipment({ equipmentId });
}

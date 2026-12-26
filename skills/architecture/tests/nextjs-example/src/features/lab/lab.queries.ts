import "server-only";
import { equipmentModule } from "#hosts/nextjs-lending.host";

/** Everybody may know it. It is asked for every page, so that a test can count how often. */
export async function countEquipment() {
  const all = await equipmentModule().listEquipment({ words: "", kind: "" });
  return all.length;
}

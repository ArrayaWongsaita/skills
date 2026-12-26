import { isAccepted, type Result } from "#shared/result";
import type { EquipmentSearch, EquipmentStore } from "../../application/equipment.ports";
import type { Equipment } from "../../domain/equipment.entity";

export function inMemoryEquipment(start: readonly Equipment[], pause: () => Promise<void>): EquipmentStore {
  const kept = new Map(start.map((one) => [one.id as string, one]));
  const fits = ({ name, kind }: Equipment, asked: EquipmentSearch) =>
    name.toLowerCase().includes(asked.words.trim().toLowerCase()) && (asked.kind === "" || kind === asked.kind);
  return {
    async search(asked) {
      await pause();
      return [...kept.values()].filter((one) => fits(one, asked)).sort((one, other) => one.name.localeCompare(other.name));
    },
    async find(equipmentId) {
      await pause();
      return kept.get(equipmentId) ?? null;
    },
    async change<Decision extends Result<Equipment, string>>(decide: (stored: readonly Equipment[]) => Decision) {
      await pause();
      const decision = decide([...kept.values()]);
      if (isAccepted(decision)) kept.set(decision.value.id, decision.value);
      return decision;
    },
  };
}

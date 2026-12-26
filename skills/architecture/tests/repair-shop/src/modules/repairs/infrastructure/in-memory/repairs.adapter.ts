import { isAccepted, type Result } from "#shared/result";
import type { RepairStore } from "../../application/repairs.ports";
import type { Repair, RepairedCustomerId } from "../../domain/repair.entity";

export function inMemoryRepairs(start: readonly Repair[], pause: () => Promise<void>): RepairStore {
  const kept = new Map<string, Repair>(start.map((one) => [one.id, one]));
  const newestFirst = () => [...kept.values()].reverse();
  return {
    async all() {
      await pause();
      return newestFirst();
    },
    async repairsOf(customerId) {
      await pause();
      return newestFirst().filter((repair) => repair.customerId === customerId);
    },
    async find(repairId) {
      await pause();
      return kept.get(repairId) ?? null;
    },
    async change<Decision extends Result<Repair, string>>(customerId: RepairedCustomerId, decide: (repairsOfCustomer: readonly Repair[]) => Decision) {
      await pause();
      const decision = decide([...kept.values()].filter((repair) => repair.customerId === customerId));
      if (isAccepted(decision)) kept.set(decision.value.id, decision.value);
      return decision;
    },
  };
}

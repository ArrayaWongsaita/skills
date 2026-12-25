import type { CustomerId, PointStore, Reference } from "../../application/rewards.ports";

export function inMemoryPoints(): PointStore {
  const totals = new Map<CustomerId, number>();
  const used = new Set<Reference>();
  return {
    pointsOf: async (customerId) => totals.get(customerId) ?? 0,
    async addOnce(reference, customerId, points) {
      if (used.has(reference)) return;
      used.add(reference);
      totals.set(customerId, (totals.get(customerId) ?? 0) + points);
    },
  };
}

import type { CustomerId, Points, Reference } from "../../application/rewards.ports";

export function inMemoryPoints(): Points {
  const totals = new Map<CustomerId, number>();
  const used = new Set<Reference>();
  return {
    pointsOf: async (customerId) => totals.get(customerId) ?? 0,
    async addOnce(reference, customerId, points) {
      if (used.has(reference)) return false;
      used.add(reference);
      totals.set(customerId, (totals.get(customerId) ?? 0) + points);
      return true;
    },
  };
}

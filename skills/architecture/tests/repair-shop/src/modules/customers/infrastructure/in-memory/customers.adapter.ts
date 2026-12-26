import { isAccepted, type Result } from "#shared/result";
import type { CustomerStore } from "../../application/customers.ports";
import type { Customer } from "../../domain/customer.entity";

export function inMemoryCustomers(start: readonly Customer[], pause: () => Promise<void>): CustomerStore {
  const kept = new Map<string, Customer>(start.map((one) => [one.id, one]));
  return {
    async search(words) {
      await pause();
      const wanted = words.trim().toLowerCase();
      return [...kept.values()].filter(({ name, phone }) => `${name} ${phone}`.toLowerCase().includes(wanted)).sort((one, other) => one.name.localeCompare(other.name));
    },
    async find(customerId) {
      await pause();
      return kept.get(customerId) ?? null;
    },
    async change<Decision extends Result<Customer, string>>(decide: (stored: readonly Customer[]) => Decision) {
      await pause();
      const decision = decide([...kept.values()]);
      if (isAccepted(decision)) kept.set(decision.value.id, decision.value);
      return decision;
    },
  };
}

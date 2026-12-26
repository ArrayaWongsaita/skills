import type { Result } from "#shared/result";
import type { Repair, RepairedCustomerId, RepairId } from "../domain/repair.entity";

export type RepairStore = {
  /** Lists the newest first. */
  all(): Promise<readonly Repair[]>;
  repairsOf(customerId: RepairedCustomerId): Promise<readonly Repair[]>;
  find(repairId: RepairId): Promise<Repair | null>;
  /** Hands out all repairs of the customer, and saves what `decide` accepts, before another change begins. */
  change<Decision extends Result<Repair, string>>(customerId: RepairedCustomerId, decide: (repairsOfCustomer: readonly Repair[]) => Decision): Promise<Decision>;
};

export type RepairsNeeds = {
  readonly repairs: RepairStore;
  readonly customers: { find(customerId: RepairedCustomerId): Promise<{ readonly id: string; readonly name: string } | null> };
  readonly ids: { nextRepairId(): RepairId };
  readonly calendar: { today(): string };
};

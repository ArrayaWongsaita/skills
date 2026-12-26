import type { Identifier } from "#shared/identifier";

export type RepairId = Identifier<"Repair">;
export type RepairedCustomerId = Identifier<"Customer">;
export type Stage = "waiting" | "in-repair" | "ready" | "collected";
export type Part = { readonly name: string; readonly count: number; readonly priceSatang: number };
export type Repair = {
  readonly id: RepairId;
  readonly customerId: RepairedCustomerId;
  readonly customerName: string;
  readonly device: string;
  readonly problem: string;
  readonly isUrgent: boolean;
  readonly stage: Stage;
  readonly parts: readonly Part[];
  readonly openedOn: string;
};

export function isWithUs({ stage }: Repair): boolean {
  return ["waiting", "in-repair", "ready"].includes(stage);
}

export function costSatang({ parts }: Repair): number {
  return parts.reduce((total, { count, priceSatang }) => total + count * priceSatang, 0);
}

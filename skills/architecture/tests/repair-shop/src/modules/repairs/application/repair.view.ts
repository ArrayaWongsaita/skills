import { costSatang, type Repair } from "../domain/repair.entity";

export type RepairView = {
  readonly repairId: string;
  readonly customerId: string;
  readonly customerName: string;
  readonly device: string;
  readonly problem: string;
  readonly isUrgent: boolean;
  readonly stage: "waiting" | "in-repair" | "ready" | "collected";
  readonly parts: readonly { readonly name: string; readonly count: number; readonly priceSatang: number }[];
  readonly costSatang: number;
  readonly openedOn: string;
};

export function viewRepair({ id, ...repair }: Repair): RepairView {
  return { repairId: id, ...repair, costSatang: costSatang({ id, ...repair }) };
}

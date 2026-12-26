import { randomUUID } from "node:crypto";
import { existsSync } from "node:fs";
import { createEquipment, type EquipmentNeeds } from "#modules/equipment/equipment.public-api";
import { inMemoryEquipment } from "#modules/equipment/infrastructure/in-memory/equipment.adapter";
import { equipmentOfTheCatalog } from "#modules/loans/infrastructure/equipment/lent-equipment.adapter";
import { inMemoryLoans } from "#modules/loans/infrastructure/in-memory/loans.adapter";
import { createLoans, type LoansNeeds } from "#modules/loans/loans.public-api";

const EQUIPMENT_AT_THE_START = [
  { id: "drill", name: "Drill", kind: "tool", dailyFeeSatang: 5_000, note: "Two batteries", status: "offered" },
  { id: "field-recorder", name: "Field recorder", kind: "sound", dailyFeeSatang: 12_000, note: "", status: "offered" },
  { id: "old-lamp", name: "Old lamp", kind: "light", dailyFeeSatang: 2_000, note: "Broken switch", status: "retired" },
  { id: "studio-camera", name: "Studio camera", kind: "camera", dailyFeeSatang: 45_000, note: "", status: "offered" },
] as const;

const pause = () => new Promise<void>((resolve) => setTimeout(resolve, Number(process.env.STORE_DELAY_MS ?? 0)));

export type LendingStores = ReturnType<typeof openLendingStores>;
export type LendingModules = ReturnType<typeof createLendingModules>;
type Ids = EquipmentNeeds["ids"] & LoansNeeds["ids"];

const randomIds: Ids = { nextEquipmentId: () => randomUUID(), nextLoanId: () => randomUUID() };

export function openLendingStores() {
  return { equipment: inMemoryEquipment(EQUIPMENT_AT_THE_START, pause), loans: breakingForTheUnlucky(inMemoryLoans(pause)) };
}

export function createLendingModules(stores: LendingStores, ids: Ids = randomIds) {
  const equipment = createEquipment({ equipment: stores.equipment, ids });
  const calendar = { today: () => new Date().toISOString().slice(0, 10) };
  return { equipment, loans: createLoans({ loans: stores.loans, equipment: equipmentOfTheCatalog(equipment), ids, calendar }) };
}

/** A browser test looks at a store that breaks: while the file LENDING_BREAKS is there, the loans of `unlucky` cannot be read. */
function breakingForTheUnlucky(loans: LoansNeeds["loans"]): LoansNeeds["loans"] {
  return {
    ...loans,
    async loansOf(borrowerId) {
      if (borrowerId === "unlucky" && existsSync(/* turbopackIgnore: true */ process.env.LENDING_BREAKS ?? "")) throw new Error("the store does not answer: password=hunter2");
      return loans.loansOf(borrowerId);
    },
  };
}

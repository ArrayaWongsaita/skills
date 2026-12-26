import { expect, it } from "vitest";
import { createEquipment } from "#modules/equipment/equipment.public-api";
import { inMemoryEquipment } from "#modules/equipment/infrastructure/in-memory/equipment.adapter";
import { equipmentOfTheCatalog } from "./infrastructure/equipment/lent-equipment.adapter";
import { inMemoryLoans } from "./infrastructure/in-memory/loans.adapter";
import { createLoans } from "./loans.public-api";

it("lends, lengthens and takes back, and lists the newest first", async () => {
  const now = async () => {};
  const equipment = createEquipment({ equipment: inMemoryEquipment([], now), ids: { nextEquipmentId: () => "e-1" } });
  await equipment.addEquipment({ name: "Drill", kind: "tool", dailyFeeSatang: 5000, note: "" });
  let count = 0;
  const loans = createLoans({ loans: inMemoryLoans(now), equipment: equipmentOfTheCatalog(equipment), ids: { nextLoanId: () => `l-${++count}` }, calendar: { today: () => "2026-03-10" } });

  await loans.borrowEquipment({ borrowerId: "ann", equipmentId: "e-1", from: "2026-03-10", until: "2026-03-11", purpose: "shelf" });
  expect(await loans.extendLoan({ borrowerId: "ann", loanId: "l-1", until: "2026-03-12" })).toMatchObject({ value: { until: "2026-03-12" } });
  await loans.borrowEquipment({ borrowerId: "ann", equipmentId: "e-1", from: "2026-03-13", until: "2026-03-13", purpose: "door" });
  await loans.giveBackLoan({ borrowerId: "ann", loanId: "l-1" });
  expect(await loans.listLoans({ borrowerId: "ann" })).toMatchObject([{ loanId: "l-2", equipmentName: "Drill", status: "open" }, { loanId: "l-1", status: "returned" }]);
});

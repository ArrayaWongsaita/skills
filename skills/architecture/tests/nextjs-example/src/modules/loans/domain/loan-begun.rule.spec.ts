import { expect, it } from "vitest";
import type { LentEquipment, Loan } from "./loan.entity";
import { loanBegun, type LoanAsked } from "./loan-begun.rule";

const equipment: LentEquipment = { id: "e-1", name: "Drill", dailyFeeSatang: 5000, isOffered: true };
const asked: LoanAsked = { id: "l-2", borrowerId: "ann", purpose: "shelf", from: "2026-03-10", until: "2026-03-12" };
const taken: Loan = { ...asked, id: "l-1", equipmentId: "e-1", equipmentName: "Drill", dailyFeeSatang: 5000, status: "open" };
const found = { equipment, loansOfEquipment: [], today: "2026-03-10" };

it.each([
  ["equipment that is not there", {}, { equipment: null }, "equipment-is-unknown"],
  ["equipment that is retired", {}, { equipment: { ...equipment, isOffered: false } }, "equipment-is-unknown"],
  ["no purpose", { purpose: " " }, {}, "purpose-is-blank"],
  ["an end before the start", { until: "2026-03-09" }, {}, "period-is-invalid"],
  ["what is no day", { from: "soon" }, {}, "period-is-invalid"],
  ["a start before today", {}, { today: "2026-03-11" }, "period-is-in-the-past"],
  ["15 days", { until: "2026-03-24" }, {}, "period-is-too-long"],
  ["a day that is taken", {}, { loansOfEquipment: [{ ...taken, from: "2026-03-12", until: "2026-03-13" }] }, "equipment-is-taken"],
])("refuses %s", (_, change, there, reason) => {
  expect(loanBegun({ ...asked, ...change }, { ...found, ...there })).toMatchObject({ reason });
});

it("lends for 14 days, on the day after another loan, and on days that were given back", () => {
  const before = { ...taken, from: "2026-03-08", until: "2026-03-09" };
  const givenBack: Loan = { ...taken, status: "returned" };
  expect(loanBegun({ ...asked, until: "2026-03-23" }, { ...found, loansOfEquipment: [before, givenBack] })).toMatchObject({ value: { status: "open" } });
});

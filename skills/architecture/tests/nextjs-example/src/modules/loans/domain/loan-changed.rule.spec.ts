import { expect, it } from "vitest";
import type { Loan } from "./loan.entity";
import { loanExtended, loanGivenBack } from "./loan-changed.rule";

const loan: Loan = { id: "l-1", borrowerId: "ann", equipmentId: "e-1", equipmentName: "Drill", dailyFeeSatang: 5000, purpose: "shelf", from: "2026-03-10", until: "2026-03-12", status: "open" };
const other: Loan = { ...loan, id: "l-2", borrowerId: "ben", from: "2026-03-14", until: "2026-03-15" };

it("is given back once, by the borrower only", () => {
  expect(loanGivenBack(loan, "ann")).toMatchObject({ value: { status: "returned" } });
  expect(loanGivenBack(loan, "ben")).toMatchObject({ reason: "loan-is-unknown" });
  expect(loanGivenBack({ ...loan, status: "returned" }, "ann")).toMatchObject({ reason: "loan-is-over" });
});

it.each([
  ["ben", "2026-03-13", "loan-is-unknown"],
  ["ann", "2026-03-12", "period-is-invalid"],
  ["ann", "2026-03-24", "period-is-too-long"],
  ["ann", "2026-03-14", "equipment-is-taken"],
])("refuses %s until %s", (borrowerId, until, reason) => {
  expect(loanExtended(loan, { borrowerId, until }, [loan, other])).toMatchObject({ reason });
});

it("lasts longer while the days are free, and not after it was given back", () => {
  expect(loanExtended(loan, { borrowerId: "ann", until: "2026-03-13" }, [loan, other])).toMatchObject({ value: { until: "2026-03-13" } });
  expect(loanExtended({ ...loan, status: "returned" }, { borrowerId: "ann", until: "2026-03-13" }, [])).toMatchObject({ reason: "loan-is-over" });
});

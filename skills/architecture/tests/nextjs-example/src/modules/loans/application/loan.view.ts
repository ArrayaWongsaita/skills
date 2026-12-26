import type { Loan } from "../domain/loan.entity";

export type LoanView = {
  readonly loanId: string;
  readonly equipmentId: string;
  readonly equipmentName: string;
  readonly from: string;
  readonly until: string;
  readonly purpose: string;
  readonly status: "open" | "returned";
};

export function viewLoan({ id, equipmentId, equipmentName, from, until, purpose, status }: Loan): LoanView {
  return { loanId: id, equipmentId, equipmentName, from, until, purpose, status };
}

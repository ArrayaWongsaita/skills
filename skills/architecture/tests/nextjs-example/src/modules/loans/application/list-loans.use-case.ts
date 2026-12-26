import type { BorrowerId } from "../domain/loan.entity";
import { viewLoan, type LoanView } from "./loan.view";
import type { LoansNeeds } from "./loans.ports";

export type ListLoansRequest = { readonly borrowerId: BorrowerId };

export async function listLoans({ borrowerId }: ListLoansRequest, { loans }: LoansNeeds): Promise<readonly LoanView[]> {
  const found = await loans.loansOf(borrowerId);
  return found.map(viewLoan);
}

import { accept, isRejected, reject, type Result } from "#shared/result";
import { isMissing } from "#shared/words";
import { loanExtended, type ExtensionRejection } from "../domain/loan-changed.rule";
import type { BorrowerId, LoanId } from "../domain/loan.entity";
import { viewLoan, type LoanView } from "./loan.view";
import type { LoansNeeds } from "./loans.ports";

export type ExtendLoanRequest = { readonly borrowerId: BorrowerId; readonly loanId: LoanId; readonly until: string };

export async function extendLoan({ borrowerId, loanId, until }: ExtendLoanRequest, { loans }: LoansNeeds): Promise<Result<LoanView, ExtensionRejection>> {
  const found = await loans.find(loanId);
  if (isMissing(found)) return reject("loan-is-unknown");

  const extended = await loans.change(found.equipmentId, (loansOfEquipment) => loanExtended(found, { borrowerId, until }, loansOfEquipment));
  if (isRejected(extended)) return extended;
  return accept(viewLoan(extended.value));
}

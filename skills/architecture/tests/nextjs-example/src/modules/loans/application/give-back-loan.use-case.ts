import { accept, isRejected, reject, type Result } from "#shared/result";
import { isMissing } from "#shared/words";
import { loanGivenBack, type ReturnRejection } from "../domain/loan-changed.rule";
import type { BorrowerId, LoanId } from "../domain/loan.entity";
import { viewLoan, type LoanView } from "./loan.view";
import type { LoansNeeds } from "./loans.ports";

export type GiveBackLoanRequest = { readonly borrowerId: BorrowerId; readonly loanId: LoanId };

export async function giveBackLoan({ borrowerId, loanId }: GiveBackLoanRequest, { loans }: LoansNeeds): Promise<Result<LoanView, ReturnRejection>> {
  const found = await loans.find(loanId);
  if (isMissing(found)) return reject("loan-is-unknown");

  const givenBack = await loans.change(found.equipmentId, () => loanGivenBack(found, borrowerId));
  if (isRejected(givenBack)) return givenBack;
  return accept(viewLoan(givenBack.value));
}

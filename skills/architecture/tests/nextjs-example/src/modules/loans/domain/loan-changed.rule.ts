import { accept, reject, type Result } from "#shared/result";
import { isMissing, not } from "#shared/words";
import { isOpen, overlaps, type BorrowerId, type Loan } from "./loan.entity";
import { daysOf, isTooLong } from "./loan-period.value";

export type ReturnRejection = "loan-is-unknown" | "loan-is-over";
export type ExtensionRejection = ReturnRejection | "period-is-invalid" | "period-is-too-long" | "equipment-is-taken";

export function loanGivenBack(loan: Loan, borrowerId: BorrowerId): Result<Loan, ReturnRejection> {
  const isTheirs = loan.borrowerId === borrowerId;
  if (not(isTheirs)) return reject("loan-is-unknown");
  if (not(isOpen(loan))) return reject("loan-is-over");
  return accept({ ...loan, status: "returned" });
}

export function loanExtended(loan: Loan, asked: { readonly borrowerId: BorrowerId; readonly until: string }, loansOfEquipment: readonly Loan[]): Result<Loan, ExtensionRejection> {
  const isTheirs = loan.borrowerId === asked.borrowerId;
  if (not(isTheirs)) return reject("loan-is-unknown");
  if (not(isOpen(loan))) return reject("loan-is-over");
  const longer = { ...loan, until: asked.until };
  const days = daysOf(longer);
  const isNotLonger = isMissing(days) || asked.until <= loan.until;
  if (isNotLonger) return reject("period-is-invalid");
  if (isTooLong(days)) return reject("period-is-too-long");
  if (loansOfEquipment.filter(isOpen).some((other) => isInTheWay(other, longer))) return reject("equipment-is-taken");
  return accept(longer);
}

function isInTheWay(other: Loan, longer: Loan): boolean {
  const isTheSameLoan = other.id === longer.id;
  return not(isTheSameLoan) && overlaps(other, longer);
}

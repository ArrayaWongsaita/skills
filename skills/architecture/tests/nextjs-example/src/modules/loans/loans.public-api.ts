import { borrowEquipment, type BorrowEquipmentRequest } from "./application/borrow-equipment.use-case";
import { extendLoan, type ExtendLoanRequest } from "./application/extend-loan.use-case";
import { giveBackLoan, type GiveBackLoanRequest } from "./application/give-back-loan.use-case";
import { listLoans, type ListLoansRequest } from "./application/list-loans.use-case";
import type { LoansNeeds } from "./application/loans.ports";

export type { LoanView } from "./application/loan.view";
export type { LoansNeeds } from "./application/loans.ports";

export type LoansModule = ReturnType<typeof createLoans>;

export function createLoans(needs: LoansNeeds) {
  return {
    listLoans: (request: ListLoansRequest) => listLoans(request, needs),
    borrowEquipment: (request: BorrowEquipmentRequest) => borrowEquipment(request, needs),
    giveBackLoan: (request: GiveBackLoanRequest) => giveBackLoan(request, needs),
    extendLoan: (request: ExtendLoanRequest) => extendLoan(request, needs),
  };
}

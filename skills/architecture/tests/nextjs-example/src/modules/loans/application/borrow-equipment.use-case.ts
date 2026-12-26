import { accept, isRejected, type Result } from "#shared/result";
import type { BorrowerId, LentEquipmentId } from "../domain/loan.entity";
import { loanBegun, type LoanRejection } from "../domain/loan-begun.rule";
import { viewLoan, type LoanView } from "./loan.view";
import type { LoansNeeds } from "./loans.ports";

export type BorrowEquipmentRequest = {
  readonly borrowerId: BorrowerId;
  readonly equipmentId: LentEquipmentId;
  readonly from: string;
  readonly until: string;
  readonly purpose: string;
};

export async function borrowEquipment({ equipmentId, ...asked }: BorrowEquipmentRequest, needs: LoansNeeds): Promise<Result<LoanView, LoanRejection>> {
  const { loans, equipment: catalog, ids, calendar } = needs;
  const equipment = await catalog.find(equipmentId);
  const begun = await loans.change(equipmentId, (loansOfEquipment) =>
    loanBegun({ id: ids.nextLoanId(), ...asked }, { equipment, loansOfEquipment, today: calendar.today() }),
  );
  if (isRejected(begun)) return begun;
  return accept(viewLoan(begun.value));
}

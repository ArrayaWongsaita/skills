import type { Result } from "#shared/result";
import type { BorrowerId, LentEquipment, LentEquipmentId, Loan, LoanId } from "../domain/loan.entity";

export type LoanStore = {
  /** Lists the newest first. */
  loansOf(borrowerId: BorrowerId): Promise<readonly Loan[]>;
  find(loanId: LoanId): Promise<Loan | null>;
  /** Hands out all loans of the equipment, and saves what `decide` accepts, before another change begins. */
  change<Decision extends Result<Loan, string>>(equipmentId: LentEquipmentId, decide: (loansOfEquipment: readonly Loan[]) => Decision): Promise<Decision>;
};

export type LoansNeeds = {
  readonly loans: LoanStore;
  readonly equipment: { find(equipmentId: LentEquipmentId): Promise<LentEquipment | null> };
  readonly ids: { nextLoanId(): LoanId };
  readonly calendar: { today(): string };
};

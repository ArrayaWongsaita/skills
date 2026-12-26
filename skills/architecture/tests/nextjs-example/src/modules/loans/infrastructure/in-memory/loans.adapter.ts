import { isAccepted, type Result } from "#shared/result";
import type { LoanStore } from "../../application/loans.ports";
import type { LentEquipmentId, Loan } from "../../domain/loan.entity";

export function inMemoryLoans(pause: () => Promise<void>): LoanStore {
  const kept = new Map<string, Loan>();
  return {
    async loansOf(borrowerId) {
      await pause();
      return [...kept.values()].filter((loan) => loan.borrowerId === borrowerId).reverse();
    },
    async find(loanId) {
      await pause();
      return kept.get(loanId) ?? null;
    },
    async change<Decision extends Result<Loan, string>>(equipmentId: LentEquipmentId, decide: (loansOfEquipment: readonly Loan[]) => Decision) {
      await pause();
      const decision = decide([...kept.values()].filter((loan) => loan.equipmentId === equipmentId));
      if (isAccepted(decision)) kept.set(decision.value.id, decision.value);
      return decision;
    },
  };
}

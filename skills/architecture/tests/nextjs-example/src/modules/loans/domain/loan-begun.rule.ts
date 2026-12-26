import { accept, reject, type Result } from "#shared/result";
import { isBlank, isMissing, not } from "#shared/words";
import { isOpen, overlaps, type BorrowerId, type LentEquipment, type Loan, type LoanId, type Period } from "./loan.entity";
import { daysOf, isTooLong } from "./loan-period.value";

export type LoanAsked = Period & { readonly id: LoanId; readonly borrowerId: BorrowerId; readonly purpose: string };
export type LoanRejection = "equipment-is-unknown" | "purpose-is-blank" | "period-is-invalid" | "period-is-in-the-past" | "period-is-too-long" | "equipment-is-taken";
type Found = { readonly equipment: LentEquipment | null; readonly loansOfEquipment: readonly Loan[]; readonly today: string };

export function loanBegun({ id, borrowerId, purpose, from, until }: LoanAsked, { equipment, loansOfEquipment, today }: Found): Result<Loan, LoanRejection> {
  if (isMissing(equipment)) return reject("equipment-is-unknown");
  if (not(equipment.isOffered)) return reject("equipment-is-unknown");
  if (isBlank(purpose)) return reject("purpose-is-blank");
  const days = daysOf({ from, until });
  if (isMissing(days)) return reject("period-is-invalid");
  if (from < today) return reject("period-is-in-the-past");
  if (isTooLong(days)) return reject("period-is-too-long");
  if (loansOfEquipment.filter(isOpen).some((loan) => overlaps(loan, { from, until }))) return reject("equipment-is-taken");
  return accept({
    id, borrowerId, from, until,
    purpose: purpose.trim(),
    equipmentId: equipment.id,
    equipmentName: equipment.name,
    dailyFeeSatang: equipment.dailyFeeSatang,
    status: "open",
  });
}

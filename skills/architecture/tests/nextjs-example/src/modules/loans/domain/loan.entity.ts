import type { Identifier } from "#shared/identifier";

export type LoanId = Identifier<"Loan">;
export type BorrowerId = Identifier<"Borrower">;
export type LentEquipmentId = Identifier<"Equipment">;
export type Period = { readonly from: string; readonly until: string };
export type LentEquipment = { readonly id: LentEquipmentId; readonly name: string; readonly dailyFeeSatang: number; readonly isOffered: boolean };
export type Loan = Period & {
  readonly id: LoanId;
  readonly borrowerId: BorrowerId;
  readonly equipmentId: LentEquipmentId;
  readonly equipmentName: string;
  readonly dailyFeeSatang: number;
  readonly purpose: string;
  readonly status: "open" | "returned";
};

export function isOpen({ status }: Loan): boolean {
  return status === "open";
}

export function overlaps(one: Period, other: Period): boolean {
  return one.from <= other.until && other.from <= one.until;
}

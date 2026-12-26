"use server";

import { refresh } from "next/cache";
import { redirect } from "next/navigation";
import { loansModule, signedInAction, type LoansModule } from "#hosts/nextjs-lending.host";
import { refusedWith, type RefusalWords } from "#shared/form/form-answer";
import { isRejected } from "#shared/result";
import { borrowSchema, extendSchema, giveBackSchema, type BorrowFields, type ExtendFields } from "./loans.schema";

const TAKEN = "Somebody else has it on these days";
const TOO_LONG = "At most 14 days";
const BORROW_REFUSALS: RefusalWords<LoansModule["borrowEquipment"], BorrowFields> = {
  "equipment-is-unknown": { says: "This equipment is not offered any more." },
  "purpose-is-blank": { field: "purpose", says: "Say what you need it for" },
  "period-is-invalid": { field: "until", says: "The last day is before the first one" },
  "period-is-in-the-past": { field: "from", says: "This day is over" },
  "period-is-too-long": { field: "until", says: TOO_LONG },
  "equipment-is-taken": { field: "from", says: TAKEN },
};
const GIVE_BACK_REFUSALS: RefusalWords<LoansModule["giveBackLoan"]> = {
  "loan-is-unknown": { says: "This is not a loan of yours." },
  "loan-is-over": { says: "It was given back already." },
};
const EXTEND_REFUSALS: RefusalWords<LoansModule["extendLoan"], ExtendFields> = {
  ...GIVE_BACK_REFUSALS,
  "period-is-invalid": { field: "until", says: "Choose a later day than now" },
  "period-is-too-long": { field: "until", says: TOO_LONG },
  "equipment-is-taken": { field: "until", says: TAKEN },
};

export const borrowEquipment = signedInAction(borrowSchema, async (asked, borrowerId) => {
  const borrowed = await loansModule().borrowEquipment({ ...asked, borrowerId });
  if (isRejected(borrowed)) return refusedWith(BORROW_REFUSALS[borrowed.reason]);
  redirect("/loans");
});

export const giveBackLoan = signedInAction(giveBackSchema, async (asked, borrowerId) => {
  const givenBack = await loansModule().giveBackLoan({ ...asked, borrowerId });
  if (isRejected(givenBack)) return refusedWith(GIVE_BACK_REFUSALS[givenBack.reason]);
  refresh();
});

export const extendLoan = signedInAction(extendSchema, async (asked, borrowerId) => {
  const extended = await loansModule().extendLoan({ ...asked, borrowerId });
  if (isRejected(extended)) return refusedWith(EXTEND_REFUSALS[extended.reason]);
  refresh();
});

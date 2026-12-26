import { signedInAction, type LoansModule } from "#hosts/nextjs-lending.host";
import type { RefusalWords } from "#shared/form/form-answer";
import { TextField } from "#shared/form/text-field";
import { useActionForm } from "#shared/form/use-action-form";
import { borrowEquipment } from "./loans.actions";
import { borrowSchema, giveBackSchema, type BorrowFields } from "./loans.schema";

type GiveBack = LoansModule["giveBackLoan"];
type Rows = { readonly parts: readonly { readonly name: string; readonly count: string }[] };

export function FieldThatTheFormDoesNotHave() {
  const form = useActionForm(borrowSchema, { startValues: { equipmentId: "drill", from: "", until: "", purpose: "" }, action: borrowEquipment });
  // @ts-expect-error the form has "purpose"
  return <TextField form={form} name="porpoise" label="Purpose" />;
}

export function useFormWithoutAStartValue() {
  // @ts-expect-error "purpose" is missing
  return useActionForm(borrowSchema, { startValues: { equipmentId: "drill", from: "", until: "" }, action: borrowEquipment });
}

// @ts-expect-error "loan-is-over" has no words
export const withoutAReason: RefusalWords<GiveBack> = { "loan-is-unknown": { says: "This is not a loan of yours." } };

export const atAFieldThatTheFormDoesNotHave: RefusalWords<GiveBack, BorrowFields> = {
  "loan-is-unknown": { field: "purpose", says: "This is not a loan of yours." },
  // @ts-expect-error the form has "purpose"
  "loan-is-over": { field: "porpoise", says: "It was given back already." },
};

export const atAFieldThatTheRowsDoNotHave: RefusalWords<GiveBack, Rows> = {
  "loan-is-unknown": { field: "parts.*.count", says: "This is not a loan of yours." },
  // @ts-expect-error the rows have "count"
  "loan-is-over": { field: "parts.*.cuont", says: "It was given back already." },
};

// @ts-expect-error the schema has no "until"
export const wantsWhatTheSchemaLacks = signedInAction(giveBackSchema, async ({ until }) => void until);

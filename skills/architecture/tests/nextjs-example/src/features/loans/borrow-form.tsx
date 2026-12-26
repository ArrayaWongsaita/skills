"use client";

import { Form } from "#shared/form/form";
import { SubmitButton } from "#shared/form/submit-button";
import { TextField } from "#shared/form/text-field";
import { useActionForm } from "#shared/form/use-action-form";
import { borrowEquipment } from "./loans.actions";
import { borrowSchema } from "./loans.schema";

export function BorrowForm({ equipmentId }: { equipmentId: string }) {
  const form = useActionForm(borrowSchema, { startValues: { equipmentId, from: "", until: "", purpose: "" }, action: borrowEquipment });
  return (
    <Form form={form}>
      <TextField form={form} name="from" label="From" type="date" />
      <TextField form={form} name="until" label="Until" type="date" />
      <TextField form={form} name="purpose" label="Purpose" />
      <SubmitButton form={form}>Borrow</SubmitButton>
    </Form>
  );
}

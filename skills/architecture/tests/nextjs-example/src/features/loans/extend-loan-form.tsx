"use client";

import { Form } from "#shared/form/form";
import { SubmitButton } from "#shared/form/submit-button";
import { TextField } from "#shared/form/text-field";
import { useActionForm } from "#shared/form/use-action-form";
import { extendLoan } from "./loans.actions";
import { extendSchema, type ExtendFields } from "./loans.schema";

export function ExtendLoanForm({ loanId, until }: ExtendFields) {
  const form = useActionForm(extendSchema, { startValues: { loanId, until }, action: extendLoan });
  return (
    <Form form={form}>
      <TextField form={form} name="until" label="Until" type="date" />
      <SubmitButton form={form}>Save</SubmitButton>
    </Form>
  );
}

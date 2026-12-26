"use client";

import type { ReactNode } from "react";
import type { FieldValues } from "react-hook-form";
import { FieldGroup } from "#shared/ui/field";
import type { ActionForm } from "./use-action-form";

/** The frame of every form with fields. Give it what `useActionForm` returns, and put the fields and a SubmitButton inside. */
export function Form<Values extends FieldValues>({ form, children }: { form: ActionForm<Values>; children: ReactNode }) {
  return (
    <form
      method="post"
      noValidate
      onSubmit={(event) => {
        event.preventDefault();
        // Why: for React, a form in a dialog stands in the form around it, which would be sent too.
        event.stopPropagation();
        form.send();
      }}
    >
      <FieldGroup>{children}</FieldGroup>
    </form>
  );
}

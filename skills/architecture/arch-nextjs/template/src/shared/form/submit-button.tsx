"use client";

import type { ReactNode } from "react";
import { useFormState, type FieldValues } from "react-hook-form";
import { Button } from "#shared/ui/button";
import { FieldError } from "#shared/ui/field";
import type { ActionForm } from "./use-action-form";

/** Sends the form. It cannot be pressed twice, and shows above itself what is wrong with the form as a whole. */
export function SubmitButton<Values extends FieldValues>({ form, children }: { form: ActionForm<Values>; children: ReactNode }) {
  const { errors } = useFormState({ control: form.control });
  return (
    <div className="flex flex-col items-start gap-2">
      <FieldError errors={[errors.root]} />
      <Button type="submit" disabled={form.isSending}>
        {children}
      </Button>
    </div>
  );
}

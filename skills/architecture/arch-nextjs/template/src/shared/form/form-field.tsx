"use client";

import type { ReactNode } from "react";
import type { FieldValues } from "react-hook-form";
import { Field, FieldDescription, FieldError, FieldLabel } from "#shared/ui/field";
import { useField, type FieldProps } from "./use-field";

type InputProps = ReturnType<typeof useField>["input"];

/** The label above an input, its hint and its message. Use it to make a new kind of field, not in a form. */
export function FormField<Values extends FieldValues>({ form, name, label, hint, children }: FieldProps<Values> & { children: (input: InputProps) => ReactNode }) {
  const { input, id, hintId, errorId, errors, isWrong } = useField({ form, name });
  return (
    <Field data-invalid={isWrong}>
      <FieldLabel htmlFor={id}>{label}</FieldLabel>
      {children(input)}
      {hint && <FieldDescription id={hintId}>{hint}</FieldDescription>}
      <FieldError id={errorId} errors={errors} />
    </Field>
  );
}

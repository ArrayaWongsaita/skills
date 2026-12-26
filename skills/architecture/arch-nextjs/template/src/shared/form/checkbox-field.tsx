"use client";

import type { FieldValues } from "react-hook-form";
import { Checkbox } from "#shared/ui/checkbox";
import { Field, FieldContent, FieldDescription, FieldError, FieldLabel } from "#shared/ui/field";
import { useField, type FieldProps } from "./use-field";

/** One thing that is so or not, with its label beside it. The value is true or false. */
export function CheckboxField<Values extends FieldValues>({ form, name, label, hint }: FieldProps<Values>) {
  const { input, id, hintId, errorId, errors, isWrong } = useField({ form, name });
  const { value, onChange, ...checkbox } = input;
  return (
    <Field orientation="horizontal" data-invalid={isWrong}>
      <Checkbox {...checkbox} checked={Boolean(value)} onCheckedChange={(checked) => onChange(checked === true)} />
      <FieldContent>
        <FieldLabel htmlFor={id}>{label}</FieldLabel>
        {hint && <FieldDescription id={hintId}>{hint}</FieldDescription>}
        <FieldError id={errorId} errors={errors} />
      </FieldContent>
    </Field>
  );
}

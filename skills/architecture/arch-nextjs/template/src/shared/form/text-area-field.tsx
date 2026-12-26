"use client";

import type { FieldValues } from "react-hook-form";
import { Textarea } from "#shared/ui/textarea";
import { FormField } from "./form-field";
import type { FieldProps } from "./use-field";

/** Several lines of text. */
export function TextAreaField<Values extends FieldValues>(field: FieldProps<Values>) {
  return <FormField {...field}>{(input) => <Textarea {...input} />}</FormField>;
}

"use client";

import type { FieldValues } from "react-hook-form";
import { Input } from "#shared/ui/input";
import { FormField } from "./form-field";
import type { FieldProps } from "./use-field";

/** One line of text. For a number, a day or a mail address say so with `type`. The value is always the text that was typed. */
export function TextField<Values extends FieldValues>({ type = "text", ...field }: FieldProps<Values> & { type?: "text" | "number" | "date" | "email" | "password" }) {
  return <FormField {...field}>{(input) => <Input type={type} {...input} />}</FormField>;
}

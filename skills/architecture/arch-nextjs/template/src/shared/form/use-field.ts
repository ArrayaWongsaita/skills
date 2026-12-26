"use client";

import { useId } from "react";
import { useController, type FieldPath, type FieldValues } from "react-hook-form";
import type { ActionForm } from "./use-action-form";

/** What every field of a form takes. */
export type FieldProps<Values extends FieldValues> = {
  readonly form: ActionForm<Values>;
  readonly name: FieldPath<Values>;
  readonly label: string;
  readonly hint?: string;
};

/** The value of one field, and the names that tie its label, hint and message together. Use it to make a new kind of field, not in a form. */
export function useField<Values extends FieldValues>({ form, name }: Pick<FieldProps<Values>, "form" | "name">) {
  const id = useId();
  const { field, fieldState } = useController({ control: form.control, name });
  const hintId = `${id}-hint`;
  const errorId = `${id}-error`;
  const input = { ...(field as ReturnType<typeof useController>["field"]), id, "aria-invalid": fieldState.invalid, "aria-describedby": `${hintId} ${errorId}` };
  return { input, id, hintId, errorId, errors: [fieldState.error], isWrong: fieldState.invalid };
}

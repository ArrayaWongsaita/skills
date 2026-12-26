"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useContext, useEffect, useRef, useTransition } from "react";
import { useForm, type FieldValues, type Path, type UseFormReturn } from "react-hook-form";
import type { $ZodType } from "zod/v4/core";
import { AfterSaving } from "./after-saving";
import { answerOf } from "./answer-of";
import type { FormAnswer } from "./form-answer";

type FormSettings<Values> = {
  /** What the fields show at first. When the server sends other values, the fields that nobody has touched follow. */
  readonly startValues: Values;
  /** The Server Action. It gets the values as they were typed, and checks them with the same schema. */
  readonly action: (values: Values) => Promise<FormAnswer>;
  readonly onSaved?: () => void;
};

/** Without `watch` and `formState`: the React Compiler keeps their first answer. `useWatch` and `useFormState` of react-hook-form take `control`, and stay up to date. */
export type ActionForm<Values extends FieldValues> = Omit<UseFormReturn<Values>, "watch" | "formState"> & { readonly isSending: boolean; readonly send: () => void };

/** Checks with the schema in the browser, sends to a Server Action, and shows at the fields what the action refused. */
export function useActionForm<Values extends FieldValues>(schema: $ZodType<unknown, Values>, { startValues, action, onSaved }: FormSettings<Values>): ActionForm<Values> {
  const [isSending, startSending] = useTransition();
  const afterSaving = useContext(AfterSaving);
  // Why a ref: a second click can come before React has drawn the disabled button.
  const turn = useRef<"open" | "sent" | "refused">("open");
  // Why no `mode`: a message that comes when a field is left moves the button that is being pressed, and the click is lost.
  const form = useForm<Values>({
    resolver: zodResolver(schema, undefined, { raw: true }),
    values: startValues,
    resetOptions: { keepDirtyValues: true },
  });

  // Why: a form that stays on its page is ready for the next one. Without `keepDirtyValues: false`, resetOptions would keep what was typed.
  useEffect(() => {
    if (isSending) return;
    if (turn.current === "sent") form.reset(undefined, { keepDirtyValues: false });
    turn.current = "open";
  }, [form, isSending]);

  const sendValues = (values: Values) => {
    if (turn.current !== "open") return;
    turn.current = "sent";
    startSending(async () => {
      const answer = await answerOf(() => action(values));
      if (answer) {
        turn.current = "refused";
        return showRefusal(form, answer);
      }
      onSaved?.();
      afterSaving();
    });
  };

  const send = () => void form.handleSubmit(sendValues, (errors) => showErrorsWithoutField(form, allErrorsIn(errors)))();

  return { ...form, isSending, send };
}

function showRefusal<Values extends FieldValues>(form: UseFormReturn<Values>, { fieldErrors, formError }: NonNullable<FormAnswer>) {
  Object.entries(fieldErrors).forEach(([field, message], place) => form.setError(field as Path<Values>, { message }, { shouldFocus: place === 0 }));
  if (formError) form.setError("root", { message: formError });
  else showErrorsWithoutField(form, Object.entries(fieldErrors));
}

/** A value that no field shows can be wrong too. Without this, nothing would happen on the click. */
function showErrorsWithoutField<Values extends FieldValues>(form: UseFormReturn<Values>, errors: [name: string, message: string][]) {
  const hidden = errors.filter(([name]) => !form.getFieldState(name as Path<Values>).error?.ref);
  if (hidden.length > 0) form.setError("root", { message: hidden.map(([, message]) => message).join(". ") });
}

/** `{ parts: [{ count: … }] }` becomes `[["parts.0.count", "…"]]`. */
function allErrorsIn(errors: object, path = ""): [name: string, message: string][] {
  return Object.entries(errors as Record<string, { type?: unknown; message?: string } | undefined>).flatMap(([name, error]) => {
    if (!error) return [];
    if (typeof error.type === "string") return [[`${path}${name}`, error.message ?? ""]];
    return allErrorsIn(error, `${path}${name}.`);
  });
}

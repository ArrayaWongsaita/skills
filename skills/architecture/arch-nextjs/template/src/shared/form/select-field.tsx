"use client";

import type { FieldValues } from "react-hook-form";
import { NativeSelect, NativeSelectOption } from "#shared/ui/native-select";
import { FormField } from "./form-field";
import { SENTENCES } from "./sentences";
import type { FieldProps } from "./use-field";

type SelectFieldProps<Values extends FieldValues> = FieldProps<Values> & {
  /** What is stored, and what people read. */
  readonly options: Readonly<Record<string, string>>;
};

/** One of a few choices. It begins empty, so that nobody saves the first choice by accident. */
export function SelectField<Values extends FieldValues>({ options, ...field }: SelectFieldProps<Values>) {
  return (
    <FormField {...field}>
      {(input) => (
        <NativeSelect {...input}>
          <NativeSelectOption value="">{SENTENCES.choose}</NativeSelectOption>
          {Object.entries(options).map(([value, words]) => (
            <NativeSelectOption key={value} value={value}>
              {words}
            </NativeSelectOption>
          ))}
        </NativeSelect>
      )}
    </FormField>
  );
}

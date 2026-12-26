"use client";

import { useState } from "react";
import { useFieldArray } from "react-hook-form";
import { Form } from "#shared/form/form";
import { SubmitButton } from "#shared/form/submit-button";
import { TextField } from "#shared/form/text-field";
import { useActionForm } from "#shared/form/use-action-form";
import { Button } from "#shared/ui/button";
import { saveParts } from "./lab.actions";
import { partsSchema } from "./lab.schema";

const NO_PART = { name: "", count: "" };

export function PartsForm() {
  const [saved, setSaved] = useState(0);
  const form = useActionForm(partsSchema, { startValues: { ticket: "t-1", parts: [NO_PART] }, action: saveParts, onSaved: () => setSaved((times) => times + 1) });
  const { fields, append, remove } = useFieldArray({ control: form.control, name: "parts" });
  return (
    <Form form={form}>
      <p>{`${saved} times saved`}</p>
      {fields.map(({ id }, place) => (
        <div key={id} className="flex gap-2">
          <TextField form={form} name={`parts.${place}.name`} label="Part" />
          <TextField form={form} name={`parts.${place}.count`} label="Count" />
          <Button type="button" variant="outline" onClick={() => remove(place)}>
            Remove
          </Button>
        </div>
      ))}
      <Button type="button" variant="outline" onClick={() => append(NO_PART)}>
        Add part
      </Button>
      <SubmitButton form={form}>Save parts</SubmitButton>
    </Form>
  );
}

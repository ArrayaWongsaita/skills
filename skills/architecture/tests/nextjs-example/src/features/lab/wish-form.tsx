"use client";

import { useState } from "react";
import { CheckboxField } from "#shared/form/checkbox-field";
import { Form } from "#shared/form/form";
import { SubmitButton } from "#shared/form/submit-button";
import { TextField } from "#shared/form/text-field";
import { useActionForm } from "#shared/form/use-action-form";
import { saveWish } from "./lab.actions";
import { wishSchema } from "./lab.schema";

export function WishForm() {
  const [wishes, setWishes] = useState(0);
  const form = useActionForm(wishSchema, { startValues: { title: "", isUrgent: false }, action: saveWish, onSaved: () => setWishes((times) => times + 1) });
  return (
    <Form form={form}>
      <p>{`${wishes} wishes`}</p>
      <TextField form={form} name="title" label="Title" />
      <CheckboxField form={form} name="isUrgent" label="Urgent" hint="It goes first." />
      <SubmitButton form={form}>Wish</SubmitButton>
    </Form>
  );
}

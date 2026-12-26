"use client";

import { useState } from "react";
import { useWatch } from "react-hook-form";
import { FormDialog } from "#shared/blocks/form-dialog";
import { CheckboxField } from "#shared/form/checkbox-field";
import { Form } from "#shared/form/form";
import { SubmitButton } from "#shared/form/submit-button";
import { TextField } from "#shared/form/text-field";
import { useActionForm } from "#shared/form/use-action-form";
import { Button } from "#shared/ui/button";
import { saveWish } from "./lab.actions";
import { wishSchema } from "./lab.schema";
import { ShopForm } from "./shop-form";

export function WishForm() {
  const [wishes, setWishes] = useState(0);
  const form = useActionForm(wishSchema, { startValues: { title: "", isUrgent: false, reason: "" }, action: saveWish, onSaved: () => setWishes((times) => times + 1) });
  const isUrgent = useWatch({ control: form.control, name: "isUrgent" });
  return (
    <Form form={form}>
      <p>{`${wishes} wishes`}</p>
      <TextField form={form} name="title" label="Title" />
      <CheckboxField form={form} name="isUrgent" label="Urgent" hint="It goes first." />
      {isUrgent && <TextField form={form} name="reason" label="Reason" />}
      <FormDialog trigger={<Button variant="outline">New shop</Button>} title="New shop">
        <ShopForm />
      </FormDialog>
      <SubmitButton form={form}>Wish</SubmitButton>
    </Form>
  );
}

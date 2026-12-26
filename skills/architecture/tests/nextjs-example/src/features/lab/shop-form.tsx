"use client";

import { Form } from "#shared/form/form";
import { SubmitButton } from "#shared/form/submit-button";
import { TextField } from "#shared/form/text-field";
import { useActionForm } from "#shared/form/use-action-form";
import { saveShop } from "./lab.actions";
import { shopSchema } from "./lab.schema";

export function ShopForm() {
  const form = useActionForm(shopSchema, { startValues: { shop: "" }, action: saveShop });
  return (
    <Form form={form}>
      <TextField form={form} name="shop" label="Shop" />
      <SubmitButton form={form}>Add shop</SubmitButton>
    </Form>
  );
}

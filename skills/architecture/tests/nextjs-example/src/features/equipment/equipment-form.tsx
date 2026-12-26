"use client";

import { Form } from "#shared/form/form";
import type { FormAnswer } from "#shared/form/form-answer";
import { SelectField } from "#shared/form/select-field";
import { SubmitButton } from "#shared/form/submit-button";
import { TextAreaField } from "#shared/form/text-area-field";
import { TextField } from "#shared/form/text-field";
import { useActionForm } from "#shared/form/use-action-form";
import { changeEquipment } from "./equipment.actions";
import { KINDS } from "./equipment.labels";
import { equipmentSchema, type EquipmentFields } from "./equipment.schema";

type EquipmentFormProps = {
  readonly startValues?: EquipmentFields;
  readonly saveAction: (values: EquipmentFields) => Promise<FormAnswer>;
  readonly saveLabel: string;
};

const NOTHING_YET: EquipmentFields = { name: "", kind: "", dailyFeeSatang: "", note: "" };

export function EquipmentForm({ startValues = NOTHING_YET, saveAction, saveLabel }: EquipmentFormProps) {
  const form = useActionForm(equipmentSchema, { startValues, action: saveAction });
  return (
    <Form form={form}>
      <TextField form={form} name="name" label="Name" />
      <SelectField form={form} name="kind" label="Kind" options={KINDS} />
      <TextField form={form} name="dailyFeeSatang" label="Fee for a day (baht)" />
      <TextAreaField form={form} name="note" label="Note" hint="What a borrower has to know." />
      <SubmitButton form={form}>{saveLabel}</SubmitButton>
    </Form>
  );
}

export function ChangeEquipmentForm({ equipmentId, ...startValues }: EquipmentFields & { readonly equipmentId: string }) {
  return <EquipmentForm startValues={startValues} saveAction={(values) => changeEquipment({ equipmentId, ...values })} saveLabel="Save" />;
}

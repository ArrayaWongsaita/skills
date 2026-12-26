import type { Metadata } from "next";
import { EquipmentForm } from "#features/equipment/equipment-form";
import { addEquipment } from "#features/equipment/equipment.actions";
import { PageHeader } from "#shared/blocks/page-header";

export const metadata: Metadata = { title: "Add equipment" };

export default function NewEquipmentPage() {
  return (
    <>
      <PageHeader title="Add equipment" />
      <EquipmentForm saveAction={addEquipment} saveLabel="Add equipment" />
    </>
  );
}

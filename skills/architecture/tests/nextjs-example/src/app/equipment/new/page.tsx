import { EquipmentForm } from "#features/equipment/equipment-form";
import { addEquipment } from "#features/equipment/equipment.actions";
import { PageHeader } from "#shared/blocks/page-header";

export default function NewEquipmentPage() {
  return (
    <>
      <PageHeader title="Add equipment" />
      <EquipmentForm saveAction={addEquipment} saveLabel="Add equipment" />
    </>
  );
}

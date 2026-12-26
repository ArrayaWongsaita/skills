import { Suspense } from "react";
import { EquipmentCount } from "#features/lab/equipment-count";
import { askForMore, takeSome } from "#features/lab/lab.actions";
import { PartsForm } from "#features/lab/parts-form";
import { WishForm } from "#features/lab/wish-form";
import { ActionButton } from "#shared/blocks/action-button";
import { ConfirmDialog } from "#shared/blocks/confirm-dialog";
import { PageHeader } from "#shared/blocks/page-header";
import { Section } from "#shared/blocks/section";
import { Button } from "#shared/ui/button";

/** What the lending desk does not need, tried on one page: rows that come and go, a form that stays, a dialog in a form, buttons that are refused, and two parts that ask the same. */
export default function LabPage() {
  return (
    <>
      <PageHeader title="Lab" />
      <Suspense>
        <Section title="Parts">
          <PartsForm />
        </Section>
      </Suspense>
      <Section title="Wishes">
        <WishForm />
      </Section>
      <Section title="Buttons">
        <ActionButton action={askForMore}>Ask for more</ActionButton>
        <ActionButton action={takeSome.bind(null, { count: 9 })}>Take nine</ActionButton>
        <ConfirmDialog trigger={<Button variant="outline">Take two</Button>} title="Take two?" confirmLabel="Take them" confirmAction={takeSome.bind(null, { count: 2 })}>
          They cannot be given back.
        </ConfirmDialog>
      </Section>
      <Suspense>
        <EquipmentCount />
      </Suspense>
      <Suspense>
        <EquipmentCount />
      </Suspense>
    </>
  );
}

import { Suspense } from "react";
import { EquipmentCount } from "#features/lab/equipment-count";
import { askForMore } from "#features/lab/lab.actions";
import { PartsForm } from "#features/lab/parts-form";
import { WishForm } from "#features/lab/wish-form";
import { ActionButton } from "#shared/blocks/action-button";
import { PageHeader } from "#shared/blocks/page-header";
import { Section } from "#shared/blocks/section";

/** What the lending desk does not need, tried on one page: rows that come and go, a form that stays, a button that is refused, and two parts that ask the same. */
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
        <ActionButton action={askForMore}>Ask for more</ActionButton>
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

import { Suspense } from "react";
import { askForMore } from "#features/lab/lab.actions";
import { PartsForm } from "#features/lab/parts-form";
import { WishForm } from "#features/lab/wish-form";
import { ActionButton } from "#shared/blocks/action-button";
import { PageHeader } from "#shared/blocks/page-header";
import { Section } from "#shared/blocks/section";

/** What the lending desk does not need, tried on one page: rows that come and go, a form that stays, and a button that is refused. */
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
    </>
  );
}

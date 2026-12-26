import { signedInPersonId } from "#hosts/nextjs-lending.host";
import { Section } from "#shared/blocks/section";
import { isMissing } from "#shared/words";
import { BorrowForm } from "./borrow-form";

export async function BorrowSection({ equipmentId }: { equipmentId: string }) {
  if (isMissing(await signedInPersonId())) return null;
  return (
    <Section title="Borrow it">
      <BorrowForm equipmentId={equipmentId} />
    </Section>
  );
}

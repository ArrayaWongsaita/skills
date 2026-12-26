import type { ReactNode } from "react";
import { ConfirmDialog } from "#shared/blocks/confirm-dialog";
import { Fact, Facts } from "#shared/blocks/facts";
import { FormDialog } from "#shared/blocks/form-dialog";
import { Money } from "#shared/blocks/money";
import { PageHeader } from "#shared/blocks/page-header";
import { bahtFromSatang } from "#shared/form/typed";
import { Button } from "#shared/ui/button";
import { Skeleton } from "#shared/ui/skeleton";
import { ChangeEquipmentForm } from "./equipment-form";
import { EquipmentStatus } from "./equipment-status";
import { retireEquipment } from "./equipment.actions";
import { KINDS } from "./equipment.labels";
import { getEquipment } from "./equipment.queries";

/** What there is to know about one piece of equipment. `children` stand below it while it is offered. */
export async function EquipmentDetails({ equipmentId, children }: { equipmentId: string; children?: ReactNode }) {
  const { name, kind, dailyFeeSatang, note, status } = await getEquipment(equipmentId);
  return (
    <>
      <PageHeader title={name}>
        <FormDialog trigger={<Button variant="outline">Change</Button>} title="Change equipment">
          <ChangeEquipmentForm equipmentId={equipmentId} name={name} kind={kind} note={note} dailyFeeSatang={bahtFromSatang(dailyFeeSatang)} />
        </FormDialog>
        {status === "offered" && (
          <ConfirmDialog trigger={<Button variant="destructive">Retire</Button>} title={`Retire ${name}?`} confirmLabel="Retire" confirmAction={retireEquipment.bind(null, { equipmentId })}>
            Nobody can borrow it any more.
          </ConfirmDialog>
        )}
      </PageHeader>
      <Facts>
        <Fact label="Kind">{KINDS[kind]}</Fact>
        <Fact label="Fee for a day">
          <Money satang={dailyFeeSatang} />
        </Fact>
        <Fact label="Status">
          <EquipmentStatus status={status} />
        </Fact>
        {note && <Fact label="Note">{note}</Fact>}
      </Facts>
      {status === "offered" && children}
    </>
  );
}

export function EquipmentDetailsSkeleton() {
  return <Skeleton className="h-48 w-full" />;
}

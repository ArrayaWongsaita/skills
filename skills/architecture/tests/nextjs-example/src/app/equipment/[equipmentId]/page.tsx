import { Suspense } from "react";
import { EquipmentDetails, EquipmentDetailsSkeleton } from "#features/equipment/equipment-details";
import { getEquipment } from "#features/equipment/equipment.queries";
import { BorrowSection } from "#features/loans/borrow-section";

export async function generateMetadata({ params }: PageProps<"/equipment/[equipmentId]">) {
  const { equipmentId } = await params;
  const { name } = await getEquipment(equipmentId);
  return { title: name };
}

export default function EquipmentDetailsPage({ params }: PageProps<"/equipment/[equipmentId]">) {
  return (
    <Suspense fallback={<EquipmentDetailsSkeleton />}>
      {params.then(({ equipmentId }) => (
        <EquipmentDetails equipmentId={equipmentId}>
          <Suspense>
            <BorrowSection equipmentId={equipmentId} />
          </Suspense>
        </EquipmentDetails>
      ))}
    </Suspense>
  );
}

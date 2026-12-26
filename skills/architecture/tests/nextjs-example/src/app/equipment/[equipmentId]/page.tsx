import { Suspense } from "react";
import { EquipmentDetails, EquipmentDetailsSkeleton } from "#features/equipment/equipment-details";
import { BorrowSection } from "#features/loans/borrow-section";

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

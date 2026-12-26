import { Suspense } from "react";
import { MyLoans } from "#features/loans/my-loans";
import { PageHeader } from "#shared/blocks/page-header";
import { TableSkeleton } from "#shared/blocks/table-skeleton";

export default function MyLoansPage() {
  return (
    <>
      <PageHeader title="My loans" />
      <Suspense fallback={<TableSkeleton />}>
        <MyLoans />
      </Suspense>
    </>
  );
}

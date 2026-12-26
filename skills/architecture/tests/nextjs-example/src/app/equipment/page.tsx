import type { Metadata } from "next";
import Link from "next/link";
import { Suspense } from "react";
import { EquipmentSearch } from "#features/equipment/equipment-search";
import { EquipmentTable } from "#features/equipment/equipment-table";
import { PageHeader } from "#shared/blocks/page-header";
import { TableSkeleton } from "#shared/blocks/table-skeleton";
import { textFrom } from "#shared/http";
import { Button } from "#shared/ui/button";

export const metadata: Metadata = { title: "Equipment" };

export default function EquipmentPage({ searchParams }: PageProps<"/equipment">) {
  return (
    <>
      <PageHeader title="Equipment">
        <Button asChild>
          <Link href="/equipment/new">Add equipment</Link>
        </Button>
      </PageHeader>
      <Suspense fallback={<TableSkeleton />}>
        {searchParams.then(({ words, kind }) => {
          const asked = { words: textFrom(words), kind: textFrom(kind) };
          return (
            <>
              <EquipmentSearch {...asked} />
              <EquipmentTable {...asked} />
            </>
          );
        })}
      </Suspense>
    </>
  );
}

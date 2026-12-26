import Link from "next/link";
import { EmptyState } from "#shared/blocks/empty-state";
import { Money } from "#shared/blocks/money";
import { isEmpty } from "#shared/words";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "#shared/ui/table";
import { EquipmentStatus } from "./equipment-status";
import { KINDS } from "./equipment.labels";
import { findEquipment } from "./equipment.queries";

export async function EquipmentTable({ words, kind }: { words: string; kind: string }) {
  const found = await findEquipment({ words, kind });
  if (isEmpty(found)) return <EmptyState title="Nothing fits this search">Try fewer letters, or another kind.</EmptyState>;
  return (
    <Table>
      <TableHeader>
        <TableRow>
          <TableHead>Name</TableHead>
          <TableHead>Kind</TableHead>
          <TableHead>Fee for a day</TableHead>
          <TableHead>Status</TableHead>
        </TableRow>
      </TableHeader>
      <TableBody>
        {found.map(({ equipmentId, name, kind: kindOfIt, dailyFeeSatang, status }) => (
          <TableRow key={equipmentId}>
            <TableCell>
              <Link className="underline underline-offset-4" href={`/equipment/${equipmentId}`}>
                {name}
              </Link>
            </TableCell>
            <TableCell>{KINDS[kindOfIt]}</TableCell>
            <TableCell>
              <Money satang={dailyFeeSatang} />
            </TableCell>
            <TableCell>
              <EquipmentStatus status={status} />
            </TableCell>
          </TableRow>
        ))}
      </TableBody>
    </Table>
  );
}

import { Badge } from "#shared/ui/badge";

export function EquipmentStatus({ status }: { status: "offered" | "retired" }) {
  if (status === "retired") return <Badge variant="secondary">Retired</Badge>;
  return <Badge>Offered</Badge>;
}

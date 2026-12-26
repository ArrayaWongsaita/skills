import { Badge } from "#shared/ui/badge";

export function LoanStatus({ status }: { status: "open" | "returned" }) {
  if (status === "returned") return <Badge variant="secondary">Returned</Badge>;
  return <Badge>Open</Badge>;
}

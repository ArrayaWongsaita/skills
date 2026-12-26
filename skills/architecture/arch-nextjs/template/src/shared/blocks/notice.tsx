import type { ReactNode } from "react";

/** A message about the whole page, such as "sign in first". */
export function Notice({ title, children }: { title: string; children?: ReactNode }) {
  return (
    <div role="status" className="rounded-lg border bg-muted p-4 text-sm">
      <p className="font-medium">{title}</p>
      {children && <div className="pt-1 text-muted-foreground">{children}</div>}
    </div>
  );
}

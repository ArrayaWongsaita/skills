import type { ReactNode } from "react";

/** The title of a page, with its main buttons or links at the right. Every page begins with one. */
export function PageHeader({ title, children }: { title: ReactNode; children?: ReactNode }) {
  return (
    <header className="flex flex-wrap items-center gap-4">
      <h1 className="text-2xl font-semibold tracking-tight">{title}</h1>
      {children && <div className="flex flex-1 justify-end gap-2">{children}</div>}
    </header>
  );
}

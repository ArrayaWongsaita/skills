import type { ReactNode } from "react";

/** The title of a page and of its tab in the browser, with the main buttons or links at the right. Every page begins with one. */
export function PageHeader({ title, children }: { title: ReactNode; children?: ReactNode }) {
  return (
    <header className="flex flex-wrap items-center justify-between gap-4">
      {typeof title === "string" && <title>{title}</title>}
      <h1 className="text-2xl font-semibold tracking-tight">{title}</h1>
      {children && <div className="flex gap-2">{children}</div>}
    </header>
  );
}

import type { ReactNode } from "react";

/** The width of a page, and the distance between its parts. The root layout uses it once. */
export function PageFrame({ children }: { children: ReactNode }) {
  return <main className="mx-auto flex w-full max-w-4xl flex-col gap-8 px-6 py-10">{children}</main>;
}

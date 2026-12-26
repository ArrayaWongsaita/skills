import type { Route } from "next";
import Link from "next/link";
import type { ReactNode } from "react";

/** Leads back to the list that a page belongs to. It stands above the PageHeader. */
export function BackLink({ href, children }: { href: Route; children: ReactNode }) {
  return (
    <Link href={href} className="self-start text-sm text-muted-foreground no-underline hover:text-foreground">
      ← {children}
    </Link>
  );
}

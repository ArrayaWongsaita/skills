import type { Route } from "next";
import Link from "next/link";
import type { ReactNode } from "react";
import type { UrlObject } from "node:url";

type MarkedLinkProps = {
  readonly href: Route | UrlObject;
  readonly isHere: boolean;
  /** `false` where the page stays and only a part of it changes: it does not jump to its top then. */
  readonly scroll?: boolean;
  readonly children: ReactNode;
};

/** One of several links, marked when it leads to what is shown now. `MainNav` and `ChoiceLinks` are made of it. */
export function MarkedLink({ href, isHere, scroll, children }: MarkedLinkProps) {
  return (
    <Link href={href} scroll={scroll} aria-current={isHere ? "true" : undefined} className="text-muted-foreground no-underline hover:text-foreground aria-[current]:font-medium aria-[current]:text-foreground">
      {children}
    </Link>
  );
}

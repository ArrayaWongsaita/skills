"use client";

import type { Route } from "next";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { Suspense } from "react";

type NavLinks = readonly { readonly href: Route; readonly label: string }[];

function Links({ links, path }: { links: NavLinks; path?: string }) {
  const isHere = (href: string) => path === href || (href !== "/" && path?.startsWith(`${href}/`));
  return links.map(({ href, label }) => (
    <Link key={href} href={href} aria-current={isHere(href) ? "true" : undefined} className="text-muted-foreground no-underline hover:text-foreground aria-[current]:font-medium aria-[current]:text-foreground">
      {label}
    </Link>
  ));
}

function LinksFromHere({ links }: { links: NavLinks }) {
  return <Links links={links} path={usePathname()} />;
}

/** The links of the whole app, and which of them leads to where one is. The root layout puts it above every page. */
export function MainNav({ links }: { links: NavLinks }) {
  return (
    <nav className="flex flex-wrap gap-6 border-b px-6 py-3 text-sm">
      <Suspense fallback={<Links links={links} />}>
        <LinksFromHere links={links} />
      </Suspense>
    </nav>
  );
}

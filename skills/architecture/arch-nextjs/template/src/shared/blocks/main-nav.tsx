"use client";

import type { Route } from "next";
import { usePathname } from "next/navigation";
import { Suspense, type ReactNode } from "react";
import { MarkedLink } from "./marked-link";

type NavLinks = readonly { readonly href: Route; readonly label: string }[];

function Links({ links, path }: { links: NavLinks; path?: string }) {
  const isHere = (href: string) => path === href || (href !== "/" && Boolean(path?.startsWith(`${href}/`)));
  return links.map(({ href, label }) => (
    <MarkedLink key={href} href={href} isHere={isHere(href)}>
      {label}
    </MarkedLink>
  ));
}

function LinksFromHere({ links }: { links: NavLinks }) {
  return <Links links={links} path={usePathname()} />;
}

/** The links of the whole app, and which of them leads to where one is. The root layout puts it above every page. `children` stand at the right, such as who is signed in. */
export function MainNav({ links, children }: { links: NavLinks; children?: ReactNode }) {
  return (
    <nav className="flex flex-wrap items-center gap-6 border-b px-6 py-3 text-sm">
      <Suspense fallback={<Links links={links} />}>
        <LinksFromHere links={links} />
      </Suspense>
      {children && <div className="ml-auto flex items-center gap-4">{children}</div>}
    </nav>
  );
}

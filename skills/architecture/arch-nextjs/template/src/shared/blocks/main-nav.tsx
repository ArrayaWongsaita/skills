import type { Route } from "next";
import Link from "next/link";

/** The links of the whole app. The root layout puts it above every page. */
export function MainNav({ links }: { links: readonly { readonly href: Route; readonly label: string }[] }) {
  return (
    <nav className="flex flex-wrap gap-6 border-b px-6 py-3 text-sm">
      {links.map(({ href, label }) => (
        <Link key={href} href={href} className="text-muted-foreground no-underline hover:text-foreground">
          {label}
        </Link>
      ))}
    </nav>
  );
}

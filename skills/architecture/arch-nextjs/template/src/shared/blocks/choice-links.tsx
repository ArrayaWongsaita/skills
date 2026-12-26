"use client";

import { usePathname, useSearchParams } from "next/navigation";
import { Suspense } from "react";
import { MarkedLink } from "./marked-link";

type ChoiceLinksProps = {
  /** Where the choice stands in the address: `stage` for `/repairs?stage=ready`. */
  readonly name: string;
  /** What can stand there, and what people read. "" is the address without it. */
  readonly choices: Readonly<Record<string, string>>;
};

function LinksFromHere({ name, choices }: ChoiceLinksProps) {
  const pathname = usePathname();
  const address = useSearchParams();
  const chosen = address.get(name) ?? "";
  return Object.entries(choices).map(([choice, words]) => {
    const search = new URLSearchParams(address);
    search.delete(name);
    if (choice) search.set(name, choice);
    return (
      <MarkedLink key={choice} href={{ pathname, search: search.toString() }} isHere={choice === chosen} scroll={false}>
        {words}
      </MarkedLink>
    );
  });
}

/** Links of which one is chosen, such as a filter, an order or tabs. The address keeps the choice, and the page reads it there. */
export function ChoiceLinks({ name, choices }: ChoiceLinksProps) {
  return (
    <div className="flex min-h-5 flex-wrap gap-4 text-sm">
      <Suspense>
        <LinksFromHere name={name} choices={choices} />
      </Suspense>
    </div>
  );
}

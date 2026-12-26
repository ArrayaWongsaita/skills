import type { Page } from "@playwright/test";

/** Next.js keeps pages that were left, hidden, in the document. A person sees one of them. */
export function whatIsSeen(page: Page) {
  const seen = { visible: true } as const;
  return {
    field: (label: string) => page.getByLabel(label, { exact: true }).filter(seen),
    button: (name: string) => page.getByRole("button", { name, exact: true }).filter(seen),
    link: (name: string) => page.getByRole("link", { name, exact: true }).filter(seen),
    heading: (name: string) => page.getByRole("heading", { name, exact: true }).filter(seen),
    text: (words: string) => page.getByText(words, { exact: true }).filter(seen),
  };
}

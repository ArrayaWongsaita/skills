import type { Metadata } from "next";
import type { ReactNode } from "react";
import { MainNav } from "#shared/blocks/main-nav";
import { PageFrame } from "#shared/blocks/page-frame";
import "./globals.css";

export const metadata: Metadata = { title: "Lending desk" };

const LINKS = [
  { href: "/equipment", label: "Equipment" },
  { href: "/loans", label: "My loans" },
] as const;

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <body>
        <MainNav links={LINKS} />
        <PageFrame>{children}</PageFrame>
      </body>
    </html>
  );
}

import type { Metadata } from "next";
import { Suspense, type ReactNode } from "react";
import { MainNav } from "#shared/blocks/main-nav";
import { PageFrame } from "#shared/blocks/page-frame";
import { LOCALE } from "#shared/form/language";
import { WhoIsHere } from "./who-is-here";
import "./globals.css";

export const metadata: Metadata = { title: "Lending desk" };

const LINKS = [
  { href: "/equipment", label: "Equipment" },
  { href: "/loans", label: "My loans" },
] as const;

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang={LOCALE}>
      <body>
        <MainNav links={LINKS}>
          <Suspense>
            <WhoIsHere />
          </Suspense>
        </MainNav>
        <PageFrame>{children}</PageFrame>
      </body>
    </html>
  );
}

import type { Metadata } from "next";
import type { ReactNode } from "react";
import { PageFrame } from "#shared/blocks/page-frame";
import { LOCALE } from "#shared/form/language";
import "./globals.css";

export const metadata: Metadata = { title: "Untitled" };

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang={LOCALE}>
      <body>
        <PageFrame>{children}</PageFrame>
      </body>
    </html>
  );
}

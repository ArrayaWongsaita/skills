import type { Metadata } from "next";
import { Notice } from "#shared/blocks/notice";
import { SENTENCES } from "#shared/form/language";

export const metadata: Metadata = { title: SENTENCES.notFound };

export default function NotFoundPage() {
  return <Notice title={SENTENCES.notFound} />;
}

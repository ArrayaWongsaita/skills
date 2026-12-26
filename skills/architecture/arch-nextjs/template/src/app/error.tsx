"use client";

import { Notice } from "#shared/blocks/notice";
import { SENTENCES } from "#shared/form/sentences";
import { Button } from "#shared/ui/button";

export default function ErrorPage({ retry }: { retry: () => void }) {
  return (
    <Notice title={SENTENCES.pageFailed}>
      <Button type="button" variant="outline" onClick={() => retry()}>
        {SENTENCES.tryAgain}
      </Button>
    </Notice>
  );
}

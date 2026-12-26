"use client";

import { Notice } from "#shared/blocks/notice";
import { Button } from "#shared/ui/button";

export default function ErrorPage({ retry }: { retry: () => void }) {
  return (
    <Notice title="This did not work">
      <Button variant="outline" onClick={() => retry()}>
        Try again
      </Button>
    </Notice>
  );
}

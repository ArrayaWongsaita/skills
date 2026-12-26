"use client";

import { useState, useTransition, type ReactNode } from "react";
import { answerOf } from "#shared/form/answer-of";
import { messageOf, type FormAnswer } from "#shared/form/form-answer";
import { Button } from "#shared/ui/button";
import { FieldError } from "#shared/ui/field";

type ActionButtonProps = {
  /** The Server Action. What it refuses is shown below the button. */
  readonly action: () => Promise<FormAnswer>;
  readonly variant?: "default" | "outline";
  readonly children: ReactNode;
};

/** A button that does something at once. For what cannot be taken back use a ConfirmDialog. */
export function ActionButton({ action, variant, children }: ActionButtonProps) {
  const [refusal, setRefusal] = useState<string>();
  const [isSending, startSending] = useTransition();

  const send = () => {
    startSending(async () => {
      setRefusal(messageOf(await answerOf(action)));
    });
  };

  // Why: in the header of a page the button stands at the right end, and a long message would push it away.
  return (
    <div className="flex flex-col items-start gap-2 in-[header]:items-end in-[header]:text-right">
      <Button type="button" variant={variant} disabled={isSending} onClick={send}>
        {children}
      </Button>
      <FieldError>{refusal}</FieldError>
    </div>
  );
}

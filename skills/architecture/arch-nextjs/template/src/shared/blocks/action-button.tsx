"use client";

import { useState, useTransition, type ReactNode } from "react";
import { answerOf } from "#shared/form/answer-of";
import type { FormAnswer } from "#shared/form/form-answer";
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
      const answer = await answerOf(action);
      setRefusal(answer?.formError);
    });
  };

  return (
    <div className="flex flex-col items-start gap-2">
      <Button variant={variant} disabled={isSending} onClick={send}>
        {children}
      </Button>
      <FieldError>{refusal}</FieldError>
    </div>
  );
}

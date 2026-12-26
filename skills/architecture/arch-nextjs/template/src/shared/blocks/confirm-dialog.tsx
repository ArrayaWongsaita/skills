"use client";

import { useState, useTransition, type ReactNode } from "react";
import { answerOf } from "#shared/form/answer-of";
import { messageOf, type FormAnswer } from "#shared/form/form-answer";
import { SENTENCES } from "#shared/form/sentences";
import { AlertDialog, AlertDialogCancel, AlertDialogContent, AlertDialogDescription, AlertDialogFooter, AlertDialogHeader, AlertDialogTitle, AlertDialogTrigger } from "#shared/ui/alert-dialog";
import { Button } from "#shared/ui/button";
import { FieldError } from "#shared/ui/field";
import { useOpen } from "./use-open";

type ConfirmDialogProps = {
  /** The button that opens it. */
  readonly trigger: ReactNode;
  readonly title: string;
  /** What will happen. */
  readonly children: ReactNode;
  readonly confirmLabel: string;
  /** The Server Action. What it refuses is shown in the dialog. */
  readonly confirmAction: () => Promise<FormAnswer>;
};

/** Asks once more before something that cannot be taken back. */
export function ConfirmDialog({ trigger, title, children, confirmLabel, confirmAction }: ConfirmDialogProps) {
  const [isOpen, setIsOpen] = useOpen();
  const [refusal, setRefusal] = useState<string>();
  const [isSending, startSending] = useTransition();

  const openOrClose = (isWanted: boolean) => {
    // Why: who closes it now would believe that nothing happens.
    if (isSending) return;
    if (isWanted) setRefusal(undefined);
    setIsOpen(isWanted);
  };

  const confirm = () => {
    startSending(async () => {
      const answer = await answerOf(confirmAction);
      setRefusal(messageOf(answer));
      setIsOpen(Boolean(answer));
    });
  };

  return (
    <AlertDialog open={isOpen} onOpenChange={openOrClose}>
      <AlertDialogTrigger asChild>{trigger}</AlertDialogTrigger>
      <AlertDialogContent>
        <AlertDialogHeader>
          <AlertDialogTitle>{title}</AlertDialogTitle>
          <AlertDialogDescription>{children}</AlertDialogDescription>
        </AlertDialogHeader>
        <FieldError>{refusal}</FieldError>
        <AlertDialogFooter>
          <AlertDialogCancel disabled={isSending}>{SENTENCES.cancel}</AlertDialogCancel>
          <Button type="button" variant="destructive" disabled={isSending} onClick={confirm}>
            {confirmLabel}
          </Button>
        </AlertDialogFooter>
      </AlertDialogContent>
    </AlertDialog>
  );
}

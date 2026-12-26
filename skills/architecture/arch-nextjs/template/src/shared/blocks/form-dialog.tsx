"use client";

import type { ReactNode } from "react";
import { AfterSaving } from "#shared/form/after-saving";
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogTrigger } from "#shared/ui/dialog";
import { useOpen } from "./use-open";

type FormDialogProps = {
  /** The button that opens it. */
  readonly trigger: ReactNode;
  readonly title: string;
  /** The form. */
  readonly children: ReactNode;
};

/** A form that opens over the page. It closes by itself when the form has saved, and begins anew when it is opened again. */
export function FormDialog({ trigger, title, children }: FormDialogProps) {
  const [isOpen, setIsOpen] = useOpen();
  return (
    <Dialog open={isOpen} onOpenChange={setIsOpen}>
      <DialogTrigger asChild>{trigger}</DialogTrigger>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>{title}</DialogTitle>
        </DialogHeader>
        <AfterSaving value={() => setIsOpen(false)}>{children}</AfterSaving>
      </DialogContent>
    </Dialog>
  );
}

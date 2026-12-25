import { accept } from "#shared/result";
import type { Payments } from "../../application/tickets.ports";
import type { ReceiptNumber } from "../../domain/sale.entity";

/** Pretended, and slow enough to be stopped halfway. */
export function cardPayments(): Payments {
  return {
    async charge({ reference }) {
      await new Promise((resolve) => setTimeout(resolve, 400));
      return accept(`receipt-${reference}` as ReceiptNumber);
    },
  };
}

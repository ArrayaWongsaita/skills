import type { RepairsModule } from "#modules/repairs/repairs.public-api";
import { isRejected } from "#shared/result";
import type { InvoicesNeeds } from "../../application/invoices.ports";

export function repairsOfTheShop({ showRepair }: Pick<RepairsModule, "showRepair">): InvoicesNeeds["repairs"] {
  return {
    async find(repairId) {
      const shown = await showRepair({ repairId });
      if (isRejected(shown)) return null;
      const { device, customerId, customerName, stage, parts } = shown.value;
      return { id: repairId, device, customerId, customerName, isFinished: ["ready", "collected"].includes(stage), lines: parts };
    },
  };
}

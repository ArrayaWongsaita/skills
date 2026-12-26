import { accept, isRejected, type Result } from "#shared/result";
import { repairOpened, type OpeningRejection } from "../domain/repair-opened.rule";
import type { RepairedCustomerId } from "../domain/repair.entity";
import { viewRepair, type RepairView } from "./repair.view";
import type { RepairsNeeds } from "./repairs.ports";

export type OpenRepairRequest = { readonly customerId: RepairedCustomerId; readonly device: string; readonly problem: string; readonly isUrgent: boolean };

export async function openRepair({ customerId, ...asked }: OpenRepairRequest, needs: RepairsNeeds): Promise<Result<RepairView, OpeningRejection>> {
  const { repairs, customers, ids, calendar } = needs;
  const customer = await customers.find(customerId);
  const opened = await repairs.change(customerId, (repairsOfCustomer) => repairOpened({ id: ids.nextRepairId(), openedOn: calendar.today(), ...asked }, { customer, repairsOfCustomer }));
  if (isRejected(opened)) return opened;
  return accept(viewRepair(opened.value));
}

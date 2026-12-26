import { accept, isRejected, reject, type Result } from "#shared/result";
import { isMissing } from "#shared/words";
import { customerDescribed, type CustomerRejection } from "../domain/customer-described.rule";
import type { CustomerId } from "../domain/customer.entity";
import { viewCustomer, type CustomerView } from "./customer.view";
import type { CustomersNeeds } from "./customers.ports";

export type ChangeCustomerRequest = { readonly customerId: CustomerId; readonly name: string; readonly phone: string; readonly email: string };

export async function changeCustomer({ customerId, ...asked }: ChangeCustomerRequest, { customers }: CustomersNeeds): Promise<Result<CustomerView, CustomerRejection | "customer-is-unknown">> {
  const found = await customers.find(customerId);
  if (isMissing(found)) return reject("customer-is-unknown");

  const changed = await customers.change((stored) => customerDescribed({ id: customerId, ...asked }, stored));
  if (isRejected(changed)) return changed;
  return accept(viewCustomer(changed.value));
}

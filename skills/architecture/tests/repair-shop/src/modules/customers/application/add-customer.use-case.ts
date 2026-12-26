import { accept, isRejected, type Result } from "#shared/result";
import { customerDescribed, type CustomerRejection } from "../domain/customer-described.rule";
import { viewCustomer, type CustomerView } from "./customer.view";
import type { CustomersNeeds } from "./customers.ports";

export type AddCustomerRequest = { readonly name: string; readonly phone: string; readonly email: string };

export async function addCustomer(request: AddCustomerRequest, { customers, ids }: CustomersNeeds): Promise<Result<CustomerView, CustomerRejection>> {
  const added = await customers.change((stored) => customerDescribed({ id: ids.nextCustomerId(), ...request }, stored));
  if (isRejected(added)) return added;
  return accept(viewCustomer(added.value));
}

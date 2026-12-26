import { accept, reject, type Result } from "#shared/result";
import { isMissing } from "#shared/words";
import type { CustomerId } from "../domain/customer.entity";
import { viewCustomer, type CustomerView } from "./customer.view";
import type { CustomersNeeds } from "./customers.ports";

export type ShowCustomerRequest = { readonly customerId: CustomerId };

export async function showCustomer({ customerId }: ShowCustomerRequest, { customers }: CustomersNeeds): Promise<Result<CustomerView, "customer-is-unknown">> {
  const found = await customers.find(customerId);
  if (isMissing(found)) return reject("customer-is-unknown");
  return accept(viewCustomer(found));
}

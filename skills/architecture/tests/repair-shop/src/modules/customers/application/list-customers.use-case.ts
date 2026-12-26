import { viewCustomer, type CustomerView } from "./customer.view";
import type { CustomersNeeds } from "./customers.ports";

export type ListCustomersRequest = { readonly words: string };

export async function listCustomers({ words }: ListCustomersRequest, { customers }: CustomersNeeds): Promise<readonly CustomerView[]> {
  const found = await customers.search(words);
  return found.map(viewCustomer);
}

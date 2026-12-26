import { addCustomer, type AddCustomerRequest } from "./application/add-customer.use-case";
import { changeCustomer, type ChangeCustomerRequest } from "./application/change-customer.use-case";
import type { CustomersNeeds } from "./application/customers.ports";
import { listCustomers, type ListCustomersRequest } from "./application/list-customers.use-case";
import { showCustomer, type ShowCustomerRequest } from "./application/show-customer.use-case";

export type { CustomerView } from "./application/customer.view";
export type { CustomersNeeds } from "./application/customers.ports";

export type CustomersModule = ReturnType<typeof createCustomers>;

export function createCustomers(needs: CustomersNeeds) {
  return {
    listCustomers: (request: ListCustomersRequest) => listCustomers(request, needs),
    showCustomer: (request: ShowCustomerRequest) => showCustomer(request, needs),
    addCustomer: (request: AddCustomerRequest) => addCustomer(request, needs),
    changeCustomer: (request: ChangeCustomerRequest) => changeCustomer(request, needs),
  };
}

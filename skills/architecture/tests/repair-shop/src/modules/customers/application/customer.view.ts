import type { Customer } from "../domain/customer.entity";

export type CustomerView = { readonly customerId: string; readonly name: string; readonly phone: string; readonly email: string };

export function viewCustomer({ id, name, phone, email }: Customer): CustomerView {
  return { customerId: id, name, phone, email };
}

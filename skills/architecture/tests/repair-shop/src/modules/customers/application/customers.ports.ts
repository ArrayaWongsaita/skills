import type { Result } from "#shared/result";
import type { Customer, CustomerId } from "../domain/customer.entity";

export type CustomerStore = {
  /** Lists by name. The words are looked for in the name and in the phone number. */
  search(words: string): Promise<readonly Customer[]>;
  find(customerId: CustomerId): Promise<Customer | null>;
  /** Hands out all that is stored, and saves what `decide` accepts, before another change begins. */
  change<Decision extends Result<Customer, string>>(decide: (stored: readonly Customer[]) => Decision): Promise<Decision>;
};

export type CustomersNeeds = { readonly customers: CustomerStore; readonly ids: { nextCustomerId(): CustomerId } };

import type { CustomersModule } from "#modules/customers/customers.public-api";
import { isRejected } from "#shared/result";
import type { RepairsNeeds } from "../../application/repairs.ports";

export function customersOfTheShop({ showCustomer }: Pick<CustomersModule, "showCustomer">): RepairsNeeds["customers"] {
  return {
    async find(customerId) {
      const shown = await showCustomer({ customerId });
      if (isRejected(shown)) return null;
      return { id: customerId, name: shown.value.name };
    },
  };
}

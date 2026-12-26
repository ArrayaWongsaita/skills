import { fromBody, fromPath, fromQuery, text, type RoutesOf } from "#shared/http";
import type { CustomersModule } from "../../customers.public-api";

const described = { name: fromBody(text), phone: fromBody(text), email: fromBody(text) };
const wrongDescription = { "name-is-blank": 422, "phone-is-invalid": 422, "phone-is-taken": 409, "email-is-invalid": 422 };

export const customersRoutes = {
  listCustomers: { route: "GET /customers", openTo: "everyone who is signed in", takes: { words: fromQuery(text) }, refuses: "nothing" },
  showCustomer: { route: "GET /customers/:customerId", openTo: "everyone who is signed in", takes: { customerId: fromPath }, refuses: { "customer-is-unknown": 404 } },
  addCustomer: { route: "POST /customers", openTo: "everyone who is signed in", takes: described, refuses: wrongDescription },
  changeCustomer: { route: "PUT /customers/:customerId", openTo: "everyone who is signed in", takes: { customerId: fromPath, ...described }, refuses: { ...wrongDescription, "customer-is-unknown": 404 } },
} satisfies RoutesOf<CustomersModule>;

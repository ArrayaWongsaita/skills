import { randomUUID } from "node:crypto";
import { createCustomers } from "#modules/customers/customers.public-api";
import { inMemoryCustomers } from "#modules/customers/infrastructure/in-memory/customers.adapter";
import { inMemoryInvoices } from "#modules/invoices/infrastructure/in-memory/invoices.adapter";
import { repairsOfTheShop } from "#modules/invoices/infrastructure/repairs/billed-repairs.adapter";
import { createInvoices } from "#modules/invoices/invoices.public-api";
import { customersOfTheShop } from "#modules/repairs/infrastructure/customers/repaired-customers.adapter";
import { inMemoryRepairs } from "#modules/repairs/infrastructure/in-memory/repairs.adapter";
import { createRepairs } from "#modules/repairs/repairs.public-api";

const CUSTOMERS = [
  { id: "ann", name: "Ann Lee", phone: "0812345678", email: "ann@example.com" },
  { id: "ben", name: "Ben Cho", phone: "0898765432", email: "" },
];
const REPAIRS = [
  { id: "kettle", customerId: "ann", customerName: "Ann Lee", device: "Kettle", problem: "It does not get hot", isUrgent: false, stage: "collected", parts: [{ name: "Heater", count: 1, priceSatang: 25_000 }], openedOn: "2026-03-02" },
  { id: "laptop", customerId: "ann", customerName: "Ann Lee", device: "Laptop", problem: "The fan is loud", isUrgent: true, stage: "waiting", parts: [], openedOn: "2026-03-09" },
] as const;
const INVOICES = [
  { id: "kettle-1", repairId: "kettle", device: "Kettle", customerId: "ann", customerName: "Ann Lee", lines: [{ name: "Heater", count: 1, priceSatang: 25_000 }], writtenOn: "2026-03-05", status: "paid" },
] as const;

const pause = () => new Promise<void>((resolve) => setTimeout(resolve, Number(process.env.STORE_DELAY_MS ?? 0)));

export type ShopStores = ReturnType<typeof openShopStores>;

export function openShopStores() {
  return { customers: inMemoryCustomers(CUSTOMERS, pause), repairs: inMemoryRepairs(REPAIRS, pause), invoices: inMemoryInvoices(INVOICES, pause) };
}

export function createShopModules(stores: ShopStores) {
  const customers = createCustomers({ customers: stores.customers, ids: { nextCustomerId: randomUUID } });
  const calendar = { today: () => new Date().toISOString().slice(0, 10) };
  const repairs = createRepairs({ repairs: stores.repairs, customers: customersOfTheShop(customers), ids: { nextRepairId: randomUUID }, calendar });
  const invoices = createInvoices({ invoices: stores.invoices, repairs: repairsOfTheShop(repairs), ids: { nextInvoiceId: randomUUID }, calendar });
  return { customers, repairs, invoices };
}

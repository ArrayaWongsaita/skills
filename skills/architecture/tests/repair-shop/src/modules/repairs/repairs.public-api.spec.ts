import { expect, it } from "vitest";
import { createCustomers } from "#modules/customers/customers.public-api";
import { inMemoryCustomers } from "#modules/customers/infrastructure/in-memory/customers.adapter";
import { customersOfTheShop } from "./infrastructure/customers/repaired-customers.adapter";
import { inMemoryRepairs } from "./infrastructure/in-memory/repairs.adapter";
import { createRepairs } from "./repairs.public-api";

it("opens a repair, notes its parts, and moves it on until it is collected", async () => {
  const now = async () => {};
  const customers = createCustomers({ customers: inMemoryCustomers([{ id: "c-1", name: "Ann", phone: "0812345678", email: "" }], now), ids: { nextCustomerId: () => "c-2" } });
  const repairs = createRepairs({ repairs: inMemoryRepairs([], now), customers: customersOfTheShop(customers), ids: { nextRepairId: () => "r-1" }, calendar: { today: () => "2026-03-10" } });

  expect(await repairs.openRepair({ customerId: "c-1", device: "Laptop", problem: "hot", isUrgent: true })).toMatchObject({ value: { customerName: "Ann", stage: "waiting" } });
  await repairs.moveRepair({ repairId: "r-1", stage: "in-repair" });
  expect(await repairs.noteParts({ repairId: "r-1", parts: [{ name: "Fan", count: 2, priceSatang: 5_000 }] })).toMatchObject({ value: { costSatang: 10_000 } });
  expect(await repairs.countRepairs()).toEqual({ waiting: 0, inRepair: 1, ready: 0 });
  await repairs.moveRepair({ repairId: "r-1", stage: "ready" });
  expect(await repairs.moveRepair({ repairId: "r-1", stage: "in-repair" })).toMatchObject({ reason: "stage-does-not-fit" });
  expect(await repairs.listRepairs({ stage: "ready" })).toHaveLength(1);
  expect(await repairs.listRepairsOf({ customerId: "c-2" })).toEqual([]);
});

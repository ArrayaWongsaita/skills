import { expect, it } from "vitest";
import type { Repair } from "./repair.entity";
import { repairOpened, type RepairAsked } from "./repair-opened.rule";

const asked: RepairAsked = { id: "r-9", device: " Laptop ", problem: "It is hot", isUrgent: false, openedOn: "2026-03-10" };
const customer = { id: "c-1", name: "Ann" };
const repair = (stage: Repair["stage"]): Repair => ({ ...asked, customerId: "c-1", customerName: "Ann", stage, parts: [] });

it.each([
  ["nobody knows the customer", {}, { customer: null }, "customer-is-unknown"],
  ["there is no device", { device: " " }, {}, "device-is-blank"],
  ["there is no problem", { problem: "" }, {}, "problem-is-blank"],
  ["three are with us", {}, { repairsOfCustomer: [repair("waiting"), repair("in-repair"), repair("ready")] }, "too-many-repairs"],
])("refuses when %s", (_, change, there, reason) => {
  expect(repairOpened({ ...asked, ...change }, { customer, repairsOfCustomer: [], ...there })).toMatchObject({ reason });
});

it("opens a third one when an earlier one was collected", () => {
  const earlier = [repair("collected"), repair("waiting"), repair("ready")];
  expect(repairOpened(asked, { customer, repairsOfCustomer: earlier })).toMatchObject({ value: { device: "Laptop", customerName: "Ann", stage: "waiting" } });
});

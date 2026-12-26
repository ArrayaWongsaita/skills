import { expect, it } from "vitest";
import { accept, reject } from "#shared/result";
import { inMemoryInvoices } from "./infrastructure/in-memory/invoices.adapter";
import { repairsOfTheShop } from "./infrastructure/repairs/billed-repairs.adapter";
import { createInvoices } from "./invoices.public-api";

const repair = { repairId: "r-1", customerId: "c-1", customerName: "Ann", device: "Laptop", problem: "hot", isUrgent: false, stage: "ready", parts: [{ name: "Fan", count: 2, priceSatang: 5_000 }], costSatang: 10_000, openedOn: "2026-03-01" } as const;

it("writes one invoice for a repair, and is paid once", async () => {
  const repairs = repairsOfTheShop({ showRepair: async ({ repairId }) => (repairId === "r-1" ? accept(repair) : reject("repair-is-unknown")) });
  const invoices = createInvoices({ invoices: inMemoryInvoices([], async () => {}), repairs, ids: { nextInvoiceId: () => "i-1" }, calendar: { today: () => "2026-03-10" } });

  expect(await invoices.writeInvoice({ repairId: "r-2" })).toMatchObject({ reason: "repair-is-unknown" });
  expect(await invoices.writeInvoice({ repairId: "r-1" })).toMatchObject({ value: { invoiceId: "i-1", customerName: "Ann", totalSatang: 10_000, writtenOn: "2026-03-10", status: "open" } });
  expect(await invoices.writeInvoice({ repairId: "r-1" })).toMatchObject({ reason: "invoice-is-written" });
  expect(await invoices.payInvoice({ invoiceId: "i-1" })).toMatchObject({ value: { status: "paid" } });
  expect(await invoices.payInvoice({ invoiceId: "i-1" })).toMatchObject({ reason: "invoice-is-paid" });
  expect(await invoices.payInvoice({ invoiceId: "i-2" })).toMatchObject({ reason: "invoice-is-unknown" });
  expect(await invoices.showInvoice({ invoiceId: "i-1" })).toMatchObject({ value: { device: "Laptop", status: "paid" } });
  expect(await invoices.showInvoice({ invoiceId: "i-2" })).toMatchObject({ reason: "invoice-is-unknown" });
  expect(await invoices.listInvoices()).toHaveLength(1);
});

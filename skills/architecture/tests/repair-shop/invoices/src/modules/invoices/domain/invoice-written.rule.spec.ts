import { expect, it } from "vitest";
import type { Invoice } from "./invoice.entity";
import { invoiceWritten, type RepairToBill } from "./invoice-written.rule";

const asked = { id: "i-1", writtenOn: "2026-03-10" };
const repair: RepairToBill = { id: "r-1", device: "Laptop", customerId: "c-1", customerName: "Ann", isFinished: true, lines: [{ name: "Fan", count: 2, priceSatang: 5_000 }] };
const earlier: Invoice = { ...asked, repairId: "r-1", device: "Laptop", customerId: "c-1", customerName: "Ann", lines: repair.lines, status: "paid" };

it.each([
  ["nobody knows the repair", { repair: null }, "repair-is-unknown"],
  ["the repair goes on", { repair: { ...repair, isFinished: false } }, "repair-is-not-finished"],
  ["no part was needed", { repair: { ...repair, lines: [] } }, "nothing-to-pay"],
  ["there is one already, also when it is paid", { earlier }, "invoice-is-written"],
])("refuses when %s", (_, change, reason) => {
  expect(invoiceWritten(asked, { repair, earlier: null, ...change })).toMatchObject({ reason });
});

it("takes over what the repair says", () => {
  expect(invoiceWritten(asked, { repair, earlier: null })).toEqual({ accepted: true, value: { ...earlier, status: "open" } });
});

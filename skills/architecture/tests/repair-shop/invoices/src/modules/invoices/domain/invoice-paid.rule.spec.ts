import { expect, it } from "vitest";
import type { Invoice } from "./invoice.entity";
import { invoicePaid } from "./invoice-paid.rule";

const invoice: Invoice = { id: "i-1", repairId: "r-1", device: "Laptop", customerId: "c-1", customerName: "Ann", lines: [], writtenOn: "2026-03-10", status: "open" };

it("is paid once", () => {
  expect(invoicePaid(invoice)).toMatchObject({ value: { id: "i-1", status: "paid" } });
  expect(invoicePaid({ ...invoice, status: "paid" })).toMatchObject({ reason: "invoice-is-paid" });
  expect(invoicePaid(null)).toMatchObject({ reason: "invoice-is-unknown" });
});

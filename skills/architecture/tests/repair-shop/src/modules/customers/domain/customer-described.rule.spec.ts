import { expect, it } from "vitest";
import type { Customer } from "./customer.entity";
import { customerDescribed } from "./customer-described.rule";

const ann: Customer = { id: "c-1", name: "Ann", phone: "0812345678", email: "" };
const asked: Customer = { id: "c-2", name: " Ben ", phone: "081-999 8888", email: "ben@example.com" };

it.each([
  ["no name", { name: " " }, "name-is-blank"],
  ["a phone number with letters", { phone: "08x2345678" }, "phone-is-invalid"],
  ["a phone number that is too short", { phone: "01234567" }, "phone-is-invalid"],
  ["a mail address without a place", { email: "ben@" }, "email-is-invalid"],
  ["the phone number of somebody else", { phone: "081 234 5678" }, "phone-is-taken"],
])("refuses %s", (_, change, reason) => {
  expect(customerDescribed({ ...asked, ...change }, [ann])).toMatchObject({ reason });
});

it("keeps the digits of the phone number, and lets a customer keep their own", () => {
  expect(customerDescribed(asked, [ann])).toMatchObject({ value: { name: "Ben", phone: "0819998888" } });
  expect(customerDescribed({ ...ann, name: "Anna" }, [ann])).toMatchObject({ value: { name: "Anna" } });
});

import { accept, reject, type Result } from "#shared/result";
import { isBlank, not } from "#shared/words";
import type { Customer } from "./customer.entity";

const PHONE = /^0\d{8,9}$/;
const EMAIL = /^[^@\s]+@[^@\s]+\.[^@\s]+$/;

export type CustomerRejection = "name-is-blank" | "phone-is-invalid" | "phone-is-taken" | "email-is-invalid";

export function customerDescribed(asked: Customer, stored: readonly Customer[]): Result<Customer, CustomerRejection> {
  const customer = { ...asked, name: asked.name.trim(), phone: asked.phone.replaceAll(/[ -]/g, ""), email: asked.email.trim() };
  if (isBlank(customer.name)) return reject("name-is-blank");
  if (not(PHONE.test(customer.phone))) return reject("phone-is-invalid");
  if (hasAWrongEmail(customer)) return reject("email-is-invalid");
  if (stored.some((other) => isAnotherWithPhone(other, customer))) return reject("phone-is-taken");
  return accept(customer);
}

function hasAWrongEmail({ email }: Customer): boolean {
  return not(isBlank(email)) && not(EMAIL.test(email));
}

function isAnotherWithPhone(other: Customer, customer: Customer): boolean {
  const isTheSamePerson = other.id === customer.id;
  return not(isTheSamePerson) && other.phone === customer.phone;
}

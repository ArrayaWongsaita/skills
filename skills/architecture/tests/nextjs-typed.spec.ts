// What is typed into a field, as a module of the owner's projects wants it. Run by test_nextjs.py.
import { expect, it } from "vitest";
import { bahtFromSatang, satangFromBaht, wholeNumber } from "#shared/form/typed";

const madeOf = (schema: typeof wholeNumber, typed: string) => schema.safeParse(typed).data ?? "refused";

it.each([["2", 2], [" 30 ", 30], ["", "refused"], ["0", "refused"], ["1.5", "refused"], ["-1", "refused"], ["2e3", "refused"]])("a whole number: %j is %j", (typed, made) => {
  expect(madeOf(wholeNumber, typed)).toBe(made);
});

it.each([["120", 12_000], ["99.50", 9_950], [" 0.1", 10], ["19.99", 1_999], ["1,000", "refused"], ["1.999", "refused"], ["", "refused"]])("an amount in baht: %j is %j", (typed, made) => {
  expect(madeOf(satangFromBaht, typed)).toBe(made);
});

it("an amount can be typed again as it is shown in a form", () => {
  expect([9_950, 12_000, 5].map(bahtFromSatang)).toEqual(["99.50", "120.00", "0.05"]);
  expect([9_950, 12_000, 5].map((satang) => madeOf(satangFromBaht, bahtFromSatang(satang)))).toEqual([9_950, 12_000, 5]);
});

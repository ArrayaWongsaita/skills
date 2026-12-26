import { expect, test } from "vitest";
import { priceWith } from "./discount";

test.each([
  { total: 99, pays: 99 },
  { total: 100, pays: 90 },
])("SAVE10 on $total pays $pays", ({ total, pays }) => {
  expect(priceWith("SAVE10", total)).toBe(pays);
});

test("another code is refused", () => {
  expect(() => priceWith("SAVE20", 100)).toThrow("unknown code");
});

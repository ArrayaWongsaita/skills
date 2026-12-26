import { expect, test } from "vitest";
import { canOrder } from "./stock";

test("canOrder", () => {
  expect(canOrder(5, 5)).toBe(true);
  expect(canOrder(5, 6)).toBe(false);
  expect(canOrder(5, 0)).toBe(false);
});

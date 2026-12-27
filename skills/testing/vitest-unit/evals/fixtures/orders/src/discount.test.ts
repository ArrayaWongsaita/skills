import { expect, test } from "vitest";
import { discounted } from "./discount";

test("discount works", () => {
  expect(discounted(200, "SAVE10")).toBe(180);
  expect(discounted(50, "SAVE10")).toBe(50);
  expect(discounted(200)).toBe(200);
});

test("unknown code", () => {
  expect(() => discounted(200, "X")).toThrow();
});

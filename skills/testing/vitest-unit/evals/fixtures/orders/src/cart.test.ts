import { expect, test } from "vitest";
import { subtotal, weight } from "./cart";

const lines = [
  { name: "Tea", price: 50, amount: 2, kilos: 1 },
  { name: "Rice", price: 30, amount: 1, kilos: 5 },
];

test("subtotal", () => {
  expect(subtotal(lines)).toBe(130);
  expect(subtotal([])).toBe(0);
});

test("weight", () => {
  expect(weight(lines)).toBe(7);
});

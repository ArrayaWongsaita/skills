import { expect, test } from "vitest";
import { totalToPay } from "./checkout";

test("total with code", () => {
  expect(totalToPay([{ name: "Tea", price: 50, amount: 4, kilos: 1 }], "SAVE10")).toBe(180);
});

import { expect, it } from "vitest";
import { moneyFromSatang } from "#shared/money.value";
import { isBelowMinimumOrder } from "./minimum-order.rule";

it("begins at ten baht", () => {
  expect([999, 1000].map((satang) => isBelowMinimumOrder(moneyFromSatang(satang)))).toEqual([true, false]);
});

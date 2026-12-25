import { expect, it } from "vitest";
import { createShopSite } from "#hosts/web-shop.host";

const buy = createShopSite()["POST /orders"];

it("sells a product", async () => {
  const response = await buy({ productId: "book", quantity: 2 });
  expect([response.status, await response.json()]).toMatchObject([200, { totalSatang: 3000 }]);
});

it("refuses a body with the wrong types instead of guessing", async () => {
  expect((await buy({ productId: "book", quantity: null })).status).toBe(422);
  expect((await buy({ productId: {}, quantity: 1 })).status).toBe(404);
  expect((await buy(undefined)).status).toBe(422);
});

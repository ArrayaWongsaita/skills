import { expect, test } from "./pages/shop";

test("every product has a price", async ({ page, products }) => {
  await products.open();
  await expect(page.getByRole("listitem")).toHaveText([/Tea 50/, /Coffee 80/, /Milk 40/]);
});

test("adding a product says so", async ({ page, products }) => {
  await products.open();
  await products.add("Tea");
  await expect(page.getByRole("status")).toHaveText("Added");
});

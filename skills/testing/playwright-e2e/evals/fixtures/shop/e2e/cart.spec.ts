import { expect, test } from "./pages/shop";

test("the total is the sum of what was added", async ({ products, cart }) => {
  await products.open();
  await products.add("Tea");
  await products.add("Coffee");
  await cart.open();
  await expect(cart.total).toHaveText("Total 130");
});

test("a cart without products says that it is empty", async ({ page, cart }) => {
  await cart.open();
  await expect(page.getByText("Your cart is empty")).toBeVisible();
});

test("a removed product is gone", async ({ page, products, cart }) => {
  await products.open();
  await products.add("Tea");
  await products.add("Coffee");
  await cart.open();
  await page.getByRole("button", { name: "Remove Tea" }).click();
  await expect(page.getByRole("listitem")).toHaveCount(1);
});

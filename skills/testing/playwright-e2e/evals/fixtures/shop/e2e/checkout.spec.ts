import { expect, test } from "./pages/shop";

test("a guest is sent to sign in and comes back to the checkout", async ({ page, products, cart, login }) => {
  await products.open();
  await products.add("Tea");
  await cart.open();
  await cart.goToCheckout();
  await expect(page).toHaveURL("/login?next=/checkout");
  await login.signIn("demo", "1234");
  await expect(page).toHaveURL("/checkout");
});

test("an order goes through", async ({ page, products, cart, login, checkout }) => {
  await login.open();
  await login.signIn("demo", "1234");
  await expect(page).toHaveURL("/");
  await products.add("Tea");
  await cart.open();
  await cart.goToCheckout();
  await checkout.confirm();
  await expect(page.getByRole("status")).toHaveText("Order placed");
});

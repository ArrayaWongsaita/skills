import { expect, test } from "./pages/shop";

test("a wrong password is refused", async ({ page, login }) => {
  await login.open();
  await login.signIn("demo", "wrong");
  await expect(page.getByRole("alert")).toHaveText("Wrong name or password");
});

test("signing in leads to the products", async ({ page, login }) => {
  await login.open();
  await login.signIn("demo", "1234");
  await expect(page).toHaveURL("/");
});

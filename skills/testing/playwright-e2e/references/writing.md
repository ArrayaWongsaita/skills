# Writing a test that reads easily

A reviewer should understand a test from top to bottom without opening another file.

## A short test: one behaviour

Most tests look like this. No `test.step`.

```ts
test("a wrong password is refused", { tag: "@login" }, async ({ page, login }) => {
  await login.open();
  await login.signIn("demo", "wrong");

  await expect(page.getByRole("alert")).toHaveText("Wrong name or password");
});
```

## A flow: a few in a project

One `test.step` for each phase, and in each an `expect` that would fail if the phase had failed.

```ts
test("a guest who signs in on the way can still order what is in the cart", { tag: ["@cart", "@login", "@checkout", "@main"] },
  async ({ page, products, cart, login, checkout }) => {
    await test.step("tea for 50 and coffee for 80 make 130", async () => {
      await products.open();
      await products.add("Tea");
      await products.add("Coffee");
      await cart.open();
      await expect(cart.total).toHaveText("Total 130");
    });

    await test.step("a guest has to sign in first", async () => {
      await cart.goToCheckout();
      await expect(page).toHaveURL("/login?next=/checkout");
    });

    await test.step("the cart is still there after signing in", async () => {
      await login.signIn("demo", "1234");
      await expect(checkout.amount).toHaveText("To pay 130");
    });

    await test.step("the order goes through and empties the cart", async () => {
      await checkout.confirm();
      await expect(page.getByRole("status")).toHaveText("Order placed");
      await cart.open();
      await expect(page.getByText("Your cart is empty")).toBeVisible();
    });
  });
```

## Rules

**What it says**

- **The title says the condition and the result,** not the steps. An "and" between two results often means two tests.
- **One behaviour, as many `expect`s as it needs.** Do not split a behaviour into one test per `expect`: each would walk the same way again.
- **The values that decide the result can be seen in the test,** also where a sum comes from. Helpers fill in the rest.
- **A comment only for a reason** that the code cannot show.

**Where things stand**

- **`expect` stands in the test.** Helpers and page objects act and offer locators. A failure then points at a line of the test.
- **A page object, handed in by a fixture, when several test files use the page.** Used in one file: locators in the test, or a function beside it.
- **Assign locators in the constructor:** a class field such as `readonly total = this.page.getByText(…)` fails since Playwright 1.65.
- **A method is named after what it does:** `goToCheckout()`, not `checkout()` when nothing is ordered yet.

**What makes it hold**

- **Every test makes its own data and passes alone.** Data on a server gets a name of its own in each test, since tests run side by side.
- **No `if`, no loop.** Several inputs become several tests: `for (const row of rows) test(…)`, outside the test.
- **Find things as a person does:** role, label, text; a test id when these do not work.
- **`await expect(locator)…` waits by itself.** Never a fixed time, `networkidle`, or `expect(await locator.isVisible())`.
- **Addresses as text:** `toHaveURL("/checkout")` is easier to read than a regular expression, and exact.
- **What belongs to somebody else is mocked** with `page.route`, before the page opens. Your own server is not.

```ts
export class CartPage {
  readonly total: Locator;

  constructor(private readonly page: Page) {
    this.total = page.getByText(/^Total /);
  }

  async open() {
    await this.page.goto("/cart");
  }

  async goToCheckout() {
    await this.page.getByRole("button", { name: "Go to checkout" }).click();
  }
}
```

`eslint-plugin-playwright` (recommended rules, with `no-raw-locators` and `no-nth-methods`) and `@typescript-eslint/no-floating-promises` check much of this. When the project has ESLint without them, offer them. They do not see a missing check, tests that lean on each other, or two behaviours in one test: that is your part.

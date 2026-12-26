import { test as base, type Locator, type Page } from "@playwright/test";

export class ProductsPage {
  constructor(private readonly page: Page) {}

  async open() {
    await this.page.goto("/");
  }

  async add(name: string) {
    await this.page.getByRole("button", { name: `Add ${name}` }).click();
  }
}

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

export class LoginPage {
  constructor(private readonly page: Page) {}

  async open() {
    await this.page.goto("/login");
  }

  async signIn(name: string, password: string) {
    await this.page.getByLabel("Name").fill(name);
    await this.page.getByLabel("Password").fill(password);
    await this.page.getByRole("button", { name: "Sign in" }).click();
  }
}

export class CheckoutPage {
  readonly amount: Locator;

  constructor(private readonly page: Page) {
    this.amount = page.getByText(/^To pay /);
  }

  async confirm() {
    await this.page.getByRole("button", { name: "Place order" }).click();
  }
}

type Pages = { products: ProductsPage; cart: CartPage; login: LoginPage; checkout: CheckoutPage };

export const test = base.extend<Pages>({
  products: async ({ page }, use) => use(new ProductsPage(page)),
  cart: async ({ page }, use) => use(new CartPage(page)),
  login: async ({ page }, use) => use(new LoginPage(page)),
  checkout: async ({ page }, use) => use(new CheckoutPage(page)),
});
export { expect } from "@playwright/test";

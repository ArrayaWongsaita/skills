// The hidden tests of the eval of arch-nextjs: ../../arch-nextjs/evals/acceptance.md says how to run them. No worker may see them.
import { expect, test, type BrowserContext, type Page, type Request } from "@playwright/test";

const seen = { visible: true } as const;
const field = (page: Page, label: string) => page.getByLabel(label, { exact: true }).filter(seen);
const button = (page: Page, name: string) => page.getByRole("button", { name, exact: true }).filter(seen);
const link = (page: Page, name: string) => page.getByRole("link", { name, exact: true }).filter(seen);
const heading = (page: Page, name: string | RegExp) => page.getByRole("heading", { name }).filter(seen);
const word = () => Math.random().toString(36).slice(2, 8);
const phone = () => `08${String(Math.floor(Math.random() * 1e8)).padStart(8, "0")}`;
const isAction = (request: Request) => Boolean(request.headers()["next-action"]);
const row = (page: Page, text: string) => page.locator("tr, li, article, [data-slot=card]").filter({ hasText: text, visible: true }).last();
const signIn = (context: BrowserContext, baseURL: string) => context.addCookies([{ name: "session", value: "token-of-staff", url: baseURL }]);
const openDialog = (page: Page) => page.locator("[role=alertdialog]:visible, [role=dialog]:visible, dialog:visible");

test.beforeEach(async ({ context, baseURL }) => signIn(context, baseURL!));

async function newCustomer(page: Page) {
  const name = `Cus ${word()}`;
  await page.goto("/customers/new");
  await field(page, "Name").fill(name);
  await field(page, "Phone").fill(phone());
  await button(page, "Add customer").click();
  await page.waitForURL(/customers\/(?!new)[^/]+$/);
  await expect(heading(page, name)).toBeVisible();
  return { name, url: page.url() };
}
async function newRepair(page: Page, device: string, urgent = false) {
  await field(page, "Device").fill(device);
  await field(page, "Problem").fill("It hums");
  if (urgent) await page.getByRole("checkbox", { name: "Urgent" }).filter(seen).click();
  await button(page, "Open repair").click();
  await expect(link(page, device)).toBeVisible();
}
async function toRepair(page: Page) {
  const customer = await newCustomer(page);
  const device = `Dev ${word()}`;
  await newRepair(page, device);
  await link(page, device).click();
  await expect(heading(page, device)).toBeVisible();
  return { ...customer, device };
}

test("the first page counts, and lists what waits", async ({ page }) => {
  await page.goto("/");
  await expect(heading(page, "Repair shop")).toBeVisible();
  for (const label of ["Waiting", "In repair", "Ready"]) await expect(page.getByText(label, { exact: true }).filter(seen).first()).toBeVisible();
  await expect(heading(page, "Waiting repairs")).toBeVisible();
  await expect(row(page, "Laptop")).toContainText("Urgent");
  await expect(row(page, "Laptop")).toContainText("9 Mar 2026");
  await expect(row(page, "Laptop")).toContainText("Ann Lee");
});

test("adds a customer, and whoever goes back finds an empty form", async ({ page }) => {
  await page.goto("/customers");
  await link(page, "Add customer").click();
  await expect(field(page, "Name")).toBeVisible();
  const name = `Cus ${word()}`;
  await field(page, "Name").fill(name);
  await field(page, "Phone").fill(phone());
  await field(page, "Email").fill("x@example.com");
  await button(page, "Add customer").click();
  await expect(heading(page, name)).toBeVisible();
  await expect(page.getByText("x@example.com").filter(seen)).toBeVisible();
  await page.goBack();
  await expect(field(page, "Name")).toHaveValue("");
  await link(page, "Customers").click();
  await expect(link(page, name)).toBeVisible();
});

test("refuses a phone number that is taken, at its field, and keeps the rest", async ({ page }) => {
  await page.goto("/customers/new");
  await field(page, "Name").fill("Somebody");
  await field(page, "Phone").fill("081 234 5678");
  await field(page, "Email").fill("keep@example.com");
  await button(page, "Add customer").click();
  await expect(field(page, "Phone")).toHaveAttribute("aria-invalid", "true");
  await expect(field(page, "Email")).toHaveValue("keep@example.com");
  await expect(page.locator("body")).not.toContainText("phone-is-taken");
});

test("an empty form sends nothing, and goes to the first field", async ({ page }) => {
  const sent: Request[] = [];
  page.on("request", (request) => isAction(request) && sent.push(request));
  await page.goto("/customers/new");
  await button(page, "Add customer").click();
  await expect(field(page, "Name")).toBeFocused();
  await expect(field(page, "Name")).toHaveAttribute("aria-invalid", "true");
  expect(sent).toHaveLength(0);
});

test("the search keeps its words in the address", async ({ page }) => {
  await page.goto("/customers");
  await field(page, "Search").fill("0898");
  await button(page, "Search").click();
  await expect(link(page, "Ben Cho")).toBeVisible();
  await expect(link(page, "Ann Lee")).toHaveCount(0);
  await expect(page).toHaveURL(/0898/);
  await page.reload();
  await expect(field(page, "Search")).toHaveValue("0898");
  await expect(link(page, "Ann Lee")).toHaveCount(0);
});

test("changes a customer in a dialog", async ({ page }) => {
  await newCustomer(page);
  await button(page, "Change").click();
  const dialog = openDialog(page);
  await dialog.getByLabel("Phone", { exact: true }).fill("12");
  await dialog.getByRole("button", { name: "Save" }).click();
  await expect(dialog.getByLabel("Phone", { exact: true })).toHaveAttribute("aria-invalid", "true");
  const name = `New ${word()}`;
  await dialog.getByLabel("Name", { exact: true }).fill(name);
  await dialog.getByLabel("Phone", { exact: true }).fill(phone());
  await dialog.getByRole("button", { name: "Save" }).click();
  await expect(dialog).toBeHidden();
  await expect(heading(page, name)).toBeVisible();
});

test("opens a repair: it stands in the list at once, and the form is empty", async ({ page }) => {
  await newCustomer(page);
  const device = `Dev ${word()}`;
  await newRepair(page, device, true);
  await expect(row(page, device)).toContainText("Waiting");
  await expect(row(page, device)).toContainText("Urgent");
  await expect(field(page, "Device")).toHaveValue("");
  await expect(field(page, "Problem")).toHaveValue("");
  await expect(page.getByRole("checkbox", { name: "Urgent" }).filter(seen)).not.toBeChecked();
});

test("says in words that a customer has three repairs already", async ({ page }) => {
  await newCustomer(page);
  for (const place of [1, 2, 3]) await newRepair(page, `Dev ${place} ${word()}`);
  await field(page, "Device").fill("A fourth one");
  await field(page, "Problem").fill("It hums");
  await button(page, "Open repair").click();
  await expect(page.locator("[role=alert]:visible").first()).toBeVisible();
  await expect(field(page, "Device")).toHaveValue("A fourth one");
  await expect(page.locator("body")).not.toContainText("too-many-repairs");
});

test("the list of all repairs can show one stage", async ({ page }) => {
  await page.goto("/repairs");
  await expect(link(page, "Kettle")).toBeVisible();
  await expect(row(page, "Kettle")).toContainText("Collected");
  await page.locator("main").getByRole("link", { name: "Waiting", exact: true }).filter(seen).click();
  await expect(link(page, "Kettle")).toHaveCount(0);
  await expect(link(page, "Laptop")).toBeVisible();
  await page.reload();
  await expect(link(page, "Kettle")).toHaveCount(0);
});

test("goes from waiting to collected, and asks before the last step", async ({ page }) => {
  await toRepair(page);
  await button(page, "Start").click();
  await expect(button(page, "Finish")).toBeVisible();
  await button(page, "Finish").click();
  await expect(button(page, "Collected")).toBeVisible();
  await button(page, "Collected").click();
  const dialog = openDialog(page);
  await expect(dialog).toBeVisible();
  await dialog.getByRole("button").filter({ hasNotText: /cancel|close/i }).last().click();
  await expect(dialog).toBeHidden();
  await expect(button(page, "Collected")).toHaveCount(0);
  await expect(page.getByText("Collected", { exact: true }).filter(seen).first()).toBeVisible();
});

test("notes parts: rows come and go, a wrong row says so, and the sum is right", async ({ page }) => {
  await toRepair(page);
  await button(page, "Start").click();
  await expect(button(page, "Save parts")).toBeVisible();
  const parts = () => field(page, "Part");
  if ((await parts().count()) === 0) await button(page, "Add part").click();
  await parts().nth(0).fill("Fan");
  await field(page, "Count").nth(0).fill("2");
  await field(page, "Price (baht)").nth(0).fill("99.50");
  await button(page, "Add part").click();
  await expect(parts()).toHaveCount(2);
  await parts().nth(1).fill("Screw");
  await field(page, "Count").nth(1).fill("0");
  await field(page, "Price (baht)").nth(1).fill("1");
  await button(page, "Save parts").click();
  await expect(page.locator("[aria-invalid=true]:visible").first()).toBeVisible();
  await expect(parts().nth(0)).toHaveValue("Fan");
  await button(page, "Add part").click();
  await expect(parts()).toHaveCount(3);
  await button(page, "Remove").last().click();
  await button(page, "Remove").last().click();
  await expect(parts()).toHaveCount(1);
  await button(page, "Save parts").click();
  await expect(page.getByText("฿199.00").filter(seen).first()).toBeVisible();
  await page.reload();
  await expect(parts()).toHaveCount(1);
  await expect(parts().nth(0)).toHaveValue("Fan");
  await expect(field(page, "Price (baht)").nth(0)).toHaveValue(/99\.50?/);
});

test("two clicks at once open one repair", async ({ page }) => {
  await newCustomer(page);
  await field(page, "Device").fill("Twice");
  await field(page, "Problem").fill("It hums");
  await button(page, "Open repair").evaluate((one: HTMLButtonElement) => { one.click(); one.click(); });
  await expect(link(page, "Twice")).toBeVisible();
  await page.waitForLoadState("networkidle");
  await expect(link(page, "Twice")).toHaveCount(1);
});

test("nobody else sees or changes anything", async ({ page, context, request }) => {
  const { url, device } = await toRepair(page);
  const repair = page.url();
  let caught: Request | undefined;
  await page.route("**/*", (route) => (isAction(route.request()) ? ((caught = route.request()), route.abort()) : route.continue()));
  await button(page, "Start").click();
  await expect.poll(() => caught).toBeTruthy();
  await page.unroute("**/*");
  const headers = Object.fromEntries(Object.entries(await caught!.allHeaders()).filter(([key]) => !key.startsWith(":") && !["content-length", "cookie"].includes(key)));
  await request.post(repair, { headers, data: caught!.postDataBuffer()! });
  await page.goto(repair);
  await expect(button(page, "Start")).toBeVisible();
  await context.clearCookies();
  for (const path of ["/", "/customers", "/customers/new", "/repairs", url, repair]) {
    await page.goto(path);
    await expect(page.getByText("Sign in first").filter(seen).first()).toBeVisible();
    await expect(page.locator("body")).not.toContainText(device);
    await expect(page.locator("body")).not.toContainText("Ann Lee");
  }
});

test("what is not there says so", async ({ page }) => {
  for (const path of ["/customers/nobody", "/repairs/nothing"]) {
    await page.goto(path);
    await expect(page.getByText(/not (be )?found|not there|no such|nothing at this|unknown|could not/i).filter(seen).first()).toBeVisible();
  }
});

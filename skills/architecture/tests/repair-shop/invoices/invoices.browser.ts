// The hidden tests of the second task of the eval of arch-nextjs: ../../../arch-nextjs/evals/acceptance.md. No worker may see them.
import { expect, test, type BrowserContext, type Page } from "@playwright/test";

const seen = { visible: true } as const;
const field = (page: Page, label: string) => page.getByLabel(label, { exact: true }).filter(seen);
const button = (page: Page, name: string) => page.getByRole("button", { name, exact: true }).filter(seen);
const link = (page: Page, name: string) => page.getByRole("link", { name, exact: true }).filter(seen);
const heading = (page: Page, name: string | RegExp) => page.getByRole("heading", { name }).filter(seen);
const text = (page: Page, words: string) => page.getByText(words, { exact: true }).filter(seen);
const row = (page: Page, words: string) => page.locator("tr, li, article, [data-slot=card]").filter({ hasText: words, visible: true }).last();
const openDialog = (page: Page) => page.locator("[role=alertdialog]:visible, [role=dialog]:visible, dialog:visible");
const word = () => Math.random().toString(36).slice(2, 8);
const signIn = (context: BrowserContext, baseURL: string) => context.addCookies([{ name: "session", value: "token-of-staff", url: baseURL }]);
const TODAY = new Date().toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" }).replace("Sept", "Sep");

test.beforeEach(async ({ context, baseURL }) => signIn(context, baseURL!));

async function finishedRepair(page: Page, { withParts = true } = {}) {
  const customer = `Cus ${word()}`;
  const device = `Dev ${word()}`;
  await page.goto("/customers/new");
  await field(page, "Name").fill(customer);
  await field(page, "Phone").fill(`08${String(Math.floor(Math.random() * 1e8)).padStart(8, "0")}`);
  await button(page, "Add customer").click();
  await expect(heading(page, customer)).toBeVisible();
  await field(page, "Device").fill(device);
  await field(page, "Problem").fill("It hums");
  await button(page, "Open repair").click();
  await link(page, device).click();
  await button(page, "Start").click();
  await expect(button(page, "Finish")).toBeVisible();
  if (withParts) {
    if ((await field(page, "Part").count()) === 0) await button(page, "Add part").click();
    await field(page, "Part").first().fill("Fan");
    await field(page, "Count").first().fill("2");
    await field(page, "Price (baht)").first().fill("99.50");
    await button(page, "Save parts").click();
    await expect(text(page, "฿199.00").first()).toBeVisible();
  }
  await button(page, "Finish").click();
  await expect(button(page, "Write invoice")).toBeVisible();
  return { customer, device, address: page.url() };
}

async function writtenInvoice(page: Page) {
  const repair = await finishedRepair(page);
  await button(page, "Write invoice").click();
  await expect(heading(page, `Invoice for ${repair.device}`)).toBeVisible();
  await expect(page).toHaveURL(/\/invoices\/[^/]+$/);
  return { ...repair, repairAddress: repair.address, address: page.url() };
}

test("writes an invoice for a repair that is ready, and shows it", async ({ page }) => {
  const { customer } = await writtenInvoice(page);
  await expect(text(page, "Fan").first()).toBeVisible();
  await expect(text(page, "฿199.00").first()).toBeVisible();
  await expect(text(page, "Open").first()).toBeVisible();
  await expect(text(page, TODAY).first()).toBeVisible();
  await link(page, customer).first().click();
  await expect(heading(page, customer)).toBeVisible();
});

test("offers no invoice before a repair is ready", async ({ page }) => {
  await page.goto("/repairs/laptop");
  await expect(button(page, "Start")).toBeVisible();
  await expect(button(page, "Write invoice")).toHaveCount(0);
});

test("says in words that there is one already", async ({ page }) => {
  const { repairAddress } = await writtenInvoice(page);
  await page.goto(repairAddress);
  await button(page, "Write invoice").click();
  await expect(page.locator("[role=alert]:visible").first()).toBeVisible();
  await expect(page.locator("body")).not.toContainText("invoice-is-written");
  await expect(page).toHaveURL(repairAddress);
});

test("says in words that nothing is to be paid", async ({ page }) => {
  await finishedRepair(page, { withParts: false });
  await button(page, "Write invoice").click();
  await expect(page.locator("[role=alert]:visible").first()).toBeVisible();
  await expect(page.locator("body")).not.toContainText("nothing-to-pay");
});

test("lists all invoices, the newest first, and the navigation leads there", async ({ page }) => {
  const { customer, device } = await writtenInvoice(page);
  await link(page, "Invoices").first().click();
  await expect(heading(page, /^Invoices$/)).toBeVisible();
  await expect(row(page, device)).toContainText(customer);
  await expect(row(page, device)).toContainText("฿199.00");
  await expect(row(page, device)).toContainText(TODAY);
  await expect(row(page, device)).toContainText("Open");
  await expect(row(page, "Kettle")).toContainText("5 Mar 2026");
  await expect(row(page, "Kettle")).toContainText("Paid");
  const names = await page.locator("main").getByRole("link").filter(seen).allInnerTexts();
  expect(names.indexOf(device)).toBeLessThan(names.indexOf("Kettle"));
  await link(page, device).click();
  await expect(heading(page, `Invoice for ${device}`)).toBeVisible();
});

test("is paid once, after a question", async ({ page }) => {
  await writtenInvoice(page);
  await button(page, "Paid").click();
  const dialog = openDialog(page);
  await expect(dialog).toBeVisible();
  await dialog.getByRole("button").filter({ hasNotText: /cancel|close/i }).last().click();
  await expect(dialog).toBeHidden();
  await expect(button(page, "Paid")).toHaveCount(0);
  await expect(text(page, "Paid").first()).toBeVisible();
  await expect(text(page, "Open")).toHaveCount(0);
});

test("nobody else sees an invoice, and one that is not there says so", async ({ page, context }) => {
  await page.goto("/invoices/nothing");
  await expect(page.getByText(/not (be )?found|not there|no such|nothing at this|unknown|could not/i).filter(seen).first()).toBeVisible();
  await context.clearCookies();
  for (const path of ["/invoices", "/invoices/kettle-1"]) {
    await page.goto(path);
    await expect(page.getByText("Sign in first").filter(seen).first()).toBeVisible();
    await expect(page.locator("body")).not.toContainText("Ann Lee");
  }
});

import { expect, test } from "@playwright/test";
import { addEquipment, aName, callsOfActions, fill, isForAnAction, signedInAs } from "./lending";
import { whatIsSeen } from "./person";

test.beforeEach(({ page }) => signedInAs(page, "ann"));

test("an empty form says what is missing, and goes to the first field", async ({ page }) => {
  const { button, field, text } = whatIsSeen(page);
  await page.goto("/equipment/new");
  await button("Add equipment").click();
  await expect(text("Give it a name")).toBeVisible();
  await expect(text("Choose a kind")).toBeVisible();
  await expect(field("Name")).toBeFocused();
  await expect(field("Name")).toHaveAttribute("aria-invalid", "true");
});

test("a refusal of the server stands at its field, keeps what was typed, and gets the focus", async ({ page }) => {
  const { button, field, text } = whatIsSeen(page);
  await page.goto("/equipment/new");
  await fill(page, "drill");
  await field("Note").fill("keep me");
  await button("Add equipment").click();
  await expect(text("Another piece of equipment has this name")).toBeVisible();
  await expect(field("Name")).toBeFocused();
  await expect(field("Note")).toHaveValue("keep me");
  await expect(field("Kind")).toHaveValue("tool");
});

test("after saving it goes on, and whoever comes back finds an empty form", async ({ page }) => {
  const troubles: string[] = [];
  page.on("console", (message) => message.type() === "error" && troubles.push(message.text()));
  page.on("pageerror", (error) => troubles.push(error.message));
  const { button, field, heading, link, text } = whatIsSeen(page);
  const name = aName();
  await page.goto("/equipment");
  await link("Add equipment").click();
  await fill(page, name);
  await button("Add equipment").click();
  await expect(heading(name)).toBeVisible();
  await expect(text("฿99.50")).toBeVisible();
  await page.goBack();
  await expect(heading("Add equipment")).toBeVisible();
  await expect(field("Name")).toHaveValue("");
  await expect(field("Kind")).toHaveValue("");
  await expect(button("Add equipment")).toBeEnabled();
  expect(troubles).toEqual([]);
});

test("two clicks at once send it once", async ({ page }) => {
  const { button, heading } = whatIsSeen(page);
  const name = aName();
  await page.goto("/equipment/new");
  await fill(page, name);
  const calls = callsOfActions(page);
  await button("Add equipment").evaluate((one: HTMLButtonElement) => [one.click(), one.click()]);
  await expect(heading(name)).toBeVisible();
  expect(calls).toHaveLength(1);
});

test("when the server cannot be reached it says so and keeps the values", async ({ page }) => {
  const { button, field, heading, text } = whatIsSeen(page);
  const name = aName();
  await page.goto("/equipment/new");
  await fill(page, name);
  await page.route("**/*", (route) => (isForAnAction(route.request()) ? route.abort() : route.continue()));
  await button("Add equipment").click();
  await expect(text("This did not work. Please try again.")).toBeVisible();
  await expect(field("Name")).toHaveValue(name);
  await page.unroute("**/*");
  await button("Add equipment").click();
  await expect(heading(name)).toBeVisible();
});

test("a change in a dialog closes it, shows the new values, and begins with them the next time", async ({ page }) => {
  const { button, field, heading } = whatIsSeen(page);
  const name = await addEquipment(page);
  const newName = aName();
  await button("Change").click();
  await expect(field("Name")).toHaveValue(name);
  await field("Name").fill(newName);
  await button("Save").click();
  await expect(page.getByRole("dialog")).toBeHidden();
  await expect(heading(newName)).toBeVisible();
  await button("Change").click();
  await expect(field("Name")).toHaveValue(newName);
});

test("retiring asks first, and then happens", async ({ page }) => {
  const { button, text } = whatIsSeen(page);
  await addEquipment(page);
  await button("Retire").click();
  await expect(text("Offered")).toBeVisible();
  await page.getByRole("alertdialog").getByRole("button", { name: "Retire" }).click();
  await expect(page.getByRole("alertdialog")).toBeHidden();
  await expect(text("Retired")).toBeVisible();
});

test("no id stands twice in the document after some pages", async ({ page }) => {
  const { button, field, link } = whatIsSeen(page);
  await page.goto("/equipment/new");
  await link("Equipment").click();
  await link("Drill").click();
  await button("Change").click();
  await expect(field("Name")).toBeVisible();
  const ids = await page.evaluate(() => [...document.querySelectorAll("[id]")].map(({ id }) => id));
  expect(ids.filter((id, place) => ids.indexOf(id) !== place)).toEqual([]);
});

test("without JavaScript nothing that was typed gets into the address", async ({ browser, baseURL }) => {
  const page = await (await browser.newContext({ baseURL, javaScriptEnabled: false })).newPage();
  const { button, field } = whatIsSeen(page);
  await page.goto("/equipment/new");
  await field("Name").fill("secret");
  await button("Add equipment").click();
  await page.waitForLoadState();
  expect(page.url()).not.toContain("secret");
});

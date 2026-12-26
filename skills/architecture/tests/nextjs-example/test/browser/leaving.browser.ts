import { rmSync, writeFileSync } from "node:fs";
import { expect, test, type Page } from "@playwright/test";
import { fill, signedInAs } from "./lending";
import { whatIsSeen } from "./person";

test.beforeEach(({ page }) => signedInAs(page, "ann"));

const openDialogs = (page: Page) => page.locator("[role=dialog], [role=alertdialog]").filter({ visible: true });

for (const opens of ["Change", "Retire"]) {
  test(`${opens}: whoever goes back and forward finds the dialog closed`, async ({ page }) => {
    const { button, heading, link } = whatIsSeen(page);
    await page.goto("/equipment");
    await link("Drill").click();
    await button(opens).click();
    await expect(openDialogs(page)).toHaveCount(1);
    await page.goBack();
    await expect(openDialogs(page)).toHaveCount(0);
    await page.goForward();
    await expect(heading("Drill")).toBeVisible();
    await expect(openDialogs(page)).toHaveCount(0);
  });
}

test("the tab of the browser says where one is, also after Back", async ({ page }) => {
  const { link } = whatIsSeen(page);
  await page.goto("/loans");
  await expect(page).toHaveTitle("My loans");
  await link("Equipment").click();
  await expect(page).toHaveTitle("Equipment");
  await link("Drill").click();
  await expect(page).toHaveTitle("Drill");
  await page.goBack();
  await expect(page).toHaveTitle("Equipment");
});

test("when the sign-in has ended, the form says so and keeps what was typed", async ({ page }) => {
  const { button, field, text } = whatIsSeen(page);
  await page.goto("/equipment/new");
  await fill(page, "Saw");
  await page.context().clearCookies();
  await button("Add equipment").click();
  await expect(text("Sign in first.")).toBeVisible();
  await expect(field("Name")).toHaveValue("Saw");
});

test("a part that breaks leaves the navigation, hides the cause, and can be tried again", async ({ page }) => {
  const { button, heading, link, text } = whatIsSeen(page);
  await signedInAs(page, "unlucky");
  writeFileSync(process.env.LENDING_BREAKS!, "");
  await page.goto("/loans");
  await expect(text("This did not work")).toBeVisible();
  await expect(link("Equipment")).toBeVisible();
  expect(await page.content()).not.toContain("hunter2");
  rmSync(process.env.LENDING_BREAKS!);
  await button("Try again").click();
  await expect(heading("My loans")).toBeVisible();
  await expect(text("You have borrowed nothing yet")).toBeVisible();
});

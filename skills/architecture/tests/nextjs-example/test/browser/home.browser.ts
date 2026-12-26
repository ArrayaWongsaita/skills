import { expect, test } from "@playwright/test";
import { signedInAs } from "./lending";
import { whatIsSeen } from "./person";

test("the first page is the equipment", async ({ page }) => {
  await page.goto("/");
  await expect(whatIsSeen(page).heading("Equipment")).toBeVisible();
  await expect(whatIsSeen(page).link("Drill")).toBeVisible();
});

test("a link looks like one, and a button that leads somewhere looks like a button", async ({ page }) => {
  const { link } = whatIsSeen(page);
  const underline = "text-decoration-line";
  await signedInAs(page, "ann");
  await page.goto("/equipment");
  await expect(link("Drill")).toHaveCSS(underline, "underline");
  await expect(link("Add equipment")).toHaveCSS(underline, "none");
  await expect(link("My loans")).toHaveCSS(underline, "none");
});

test("the navigation says where one is, also on a page below and after Back", async ({ page }) => {
  const { heading, link } = whatIsSeen(page);
  const here = page.locator("nav a[aria-current]");
  await page.goto("/loans");
  await expect(here).toHaveText("My loans");
  await link("Equipment").click();
  await expect(here).toHaveText("Equipment");
  await link("Drill").click();
  await expect(heading("Drill")).toBeVisible();
  await expect(here).toHaveText("Equipment");
  await page.goBack();
  await page.goBack();
  await expect(here).toHaveText("My loans");
  await page.goto("/equipment/drill");
  await expect(here).toHaveText("Equipment");
});

test("the navigation says who is signed in", async ({ page }) => {
  await page.goto("/equipment");
  await expect(page.locator("nav")).not.toContainText("ann");
  await signedInAs(page, "ann");
  await page.reload();
  await expect(page.locator("nav")).toContainText("ann");
});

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

import { expect, test } from "@playwright/test";
import { whatIsSeen } from "./person";

test("the first page is the equipment", async ({ page }) => {
  await page.goto("/");
  await expect(whatIsSeen(page).heading("Equipment")).toBeVisible();
  await expect(whatIsSeen(page).link("Drill")).toBeVisible();
});

import { expect, test } from "@playwright/test";
import { whatIsSeen } from "./person";

test("the first page has its title", async ({ page }) => {
  await page.goto("/");
  await expect(whatIsSeen(page).heading("Untitled")).toBeVisible();
});

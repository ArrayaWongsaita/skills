import { expect, test } from "@playwright/test";
import { whatIsSeen } from "./person";

test("a choice stands in the address and is marked, and the rest of the address stays", async ({ page }) => {
  const { link, text } = whatIsSeen(page);
  const chosen = page.locator("main a[aria-current]");
  await page.goto("/lab?words=drill&words=saw");
  await expect(chosen).toHaveText("By name");
  await link("The newest first").click();
  await expect(page).toHaveURL(/\/lab\?words=drill&words=saw&order=newest$/);
  await expect(chosen).toHaveText("The newest first");
  await expect(text("order: newest")).toBeVisible();
  await link("By name").click();
  await expect(page).toHaveURL(/\/lab\?words=drill&words=saw$/);
  await page.goBack();
  await expect(chosen).toHaveText("The newest first");
});

test("a choice in the middle of a page leaves the page where it is", async ({ page }) => {
  const { link, text } = whatIsSeen(page);
  await page.setViewportSize({ width: 900, height: 260 });
  await page.goto("/lab");
  await expect(link("The newest first")).toBeVisible();
  await page.evaluate(() => window.scrollTo(0, 120));

  await link("The newest first").click();
  await expect(text("order: newest")).toBeVisible();
  expect(await page.evaluate(() => window.scrollY)).toBe(120);
});

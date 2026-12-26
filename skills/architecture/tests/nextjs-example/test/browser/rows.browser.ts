import { expect, test } from "@playwright/test";
import { whatIsSeen } from "./person";

test("errors stand at the right row, from the browser and from the server, and hidden ones are said above the button", async ({ page }) => {
  const { button, field, text } = whatIsSeen(page);
  await page.goto("/lab");
  await button("Save parts").click();
  await expect(field("Part")).toBeFocused();
  await expect(text("Name it")).toBeVisible();

  await field("Part").fill("Fan");
  await field("Count").fill("1");
  await button("Add part").click();
  await field("Part").nth(1).fill("Screw");
  await field("Count").nth(1).fill("12");
  await button("Save parts").click();
  await expect(text("At most 9")).toBeVisible();
  await expect(field("Count").nth(1)).toBeFocused();
  await expect(field("Count").nth(1)).toHaveAttribute("aria-invalid", "true");
  await expect(field("Count").nth(0)).toHaveAttribute("aria-invalid", "false");

  await field("Count").nth(1).fill("2");
  await field("Part").nth(1).fill("used ticket");
  await button("Save parts").click();
  await expect(text("This ticket was used already")).toBeVisible();

  await button("Remove").nth(1).click();
  await button("Save parts").click();
  await expect(text("1 times saved")).toBeVisible();
  await expect(field("Part")).toHaveCount(1);
  await expect(field("Part")).toHaveValue("");
});

test("a list without a row is said above the button", async ({ page }) => {
  const { button, text } = whatIsSeen(page);
  await page.goto("/lab");
  await button("Remove").click();
  await button("Save parts").click();
  await expect(text("Add a part")).toBeVisible();
});

test("a rule about the form as a whole is said above the button", async ({ page }) => {
  const { button, field, text } = whatIsSeen(page);
  await page.goto("/lab");
  await button("Add part").click();
  for (const row of [0, 1]) {
    await field("Part").nth(row).fill("Fan");
    await field("Count").nth(row).fill("1");
  }
  await button("Save parts").click();
  await expect(text("Name each part once")).toBeVisible();
  await field("Part").nth(1).fill("Screw");
  await button("Save parts").click();
  await expect(text("1 times saved")).toBeVisible();
});

test("a form that stays on its page is empty again after saving", async ({ page }) => {
  const { button, field, text } = whatIsSeen(page);
  await page.goto("/lab");
  await field("Title").fill("Fan");
  await field("Urgent").check();
  await button("Wish").click();
  await expect(text("1 wishes")).toBeVisible();
  await expect(field("Title")).toHaveValue("");
  await expect(field("Urgent")).not.toBeChecked();
});

test("a button says what its action refuses", async ({ page }) => {
  await page.goto("/lab");
  await whatIsSeen(page).button("Ask for more").click();
  await expect(whatIsSeen(page).text("Not today")).toBeVisible();
});

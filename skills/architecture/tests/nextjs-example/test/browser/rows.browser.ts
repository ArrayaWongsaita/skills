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

test("Enter in a row sends the form, and no row gets lost", async ({ page }) => {
  const { button, field, text } = whatIsSeen(page);
  await page.goto("/lab");
  await button("Add part").click();
  for (const [row, name] of ["Fan", "Screw"].entries()) {
    await field("Part").nth(row).fill(name);
    await field("Count").nth(row).fill("1");
  }
  await field("Count").nth(1).press("Enter");
  await expect(text("1 times saved")).toBeVisible();
});

test("a click arrives, also when the field that was left is empty", async ({ page }) => {
  const { button, field } = whatIsSeen(page);
  await page.goto("/lab");
  await button("Add part").click();
  await button("Add part").click();
  await expect(field("Part")).toHaveCount(3);
  await button("Remove").nth(2).click();
  await expect(field("Part")).toHaveCount(2);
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

test("a field that depends on another one comes and goes with it", async ({ page }) => {
  const { field } = whatIsSeen(page);
  await page.goto("/lab");
  await expect(field("Reason")).toHaveCount(0);
  await field("Urgent").check();
  await field("Reason").fill("the old one broke");
  await field("Urgent").uncheck();
  await expect(field("Reason")).toHaveCount(0);
});

test("a form in a dialog leaves the form around it alone", async ({ page }) => {
  const { button, field, text } = whatIsSeen(page);
  await page.goto("/lab");
  await button("New shop").click();
  await field("Shop").fill("The one at the corner");
  await button("Add shop").click();
  await expect(page.getByRole("dialog")).toBeHidden();
  await expect(text("Name it")).toHaveCount(0);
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

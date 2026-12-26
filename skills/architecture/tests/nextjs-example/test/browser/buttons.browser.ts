import { expect, test } from "@playwright/test";
import { isForAnAction } from "./lending";
import { whatIsSeen } from "./person";

test("a button says what its action refuses, also what belongs to a field", async ({ page }) => {
  const { button, text } = whatIsSeen(page);
  await page.goto("/lab");
  await button("Ask for more").click();
  await expect(text("Not today")).toBeVisible();
  await button("Take nine").click();
  await expect(text("At most 3 of them")).toBeVisible();
});

test("a question cannot be cancelled once it is being sent, and begins anew the next time", async ({ page }) => {
  const { button, text } = whatIsSeen(page);
  const question = page.getByRole("alertdialog");
  let answer = () => {};
  const answered = new Promise<void>((resolve) => (answer = resolve));
  await page.route("**/*", async (route) => {
    if (isForAnAction(route.request())) await answered;
    await route.continue();
  });
  await page.goto("/lab");
  await button("Take two").click();
  await button("Take them").click();
  await expect(button("Cancel")).toBeDisabled();
  await page.keyboard.press("Escape");
  await expect(question).toBeVisible();
  answer();
  await expect(text("Only one is left")).toBeVisible();
  await button("Cancel").click();
  await expect(question).toBeHidden();
  await button("Take two").click();
  await expect(text("They cannot be given back.")).toBeVisible();
  await expect(text("Only one is left")).toHaveCount(0);
});

import { expect, test, type Request } from "@playwright/test";
import { addEquipment, aName, borrow, callsOfActions, day, isForAnAction, rowOf, signedInAs } from "./lending";
import { whatIsSeen } from "./person";

test.beforeEach(({ page }) => signedInAs(page, aName("person")));

test("borrows, lands on the own loans, and finds the form empty again", async ({ page }) => {
  const name = await addEquipment(page);
  await borrow(page, { purpose: "a shelf" });
  await expect(rowOf(page, name)).toContainText("Open");
  await expect(rowOf(page, name)).toContainText("a shelf");
  await page.goBack();
  await expect(whatIsSeen(page).field("Purpose")).toHaveValue("");
});

test("says what is missing before anything is sent", async ({ page }) => {
  const { button, field } = whatIsSeen(page);
  await addEquipment(page);
  const calls = callsOfActions(page);
  await button("Borrow").click();
  await expect(field("Purpose")).toHaveAttribute("aria-invalid", "true");
  await expect(field("From")).toHaveAttribute("aria-invalid", "true");
  expect(calls).toEqual([]);
});

for (const { what, from, until, at } of [
  { what: "a day that is over", from: day(-2), until: day(1), at: "From" },
  { what: "an end before the start", from: day(3), until: day(1), at: "Until" },
  { what: "more than 14 days", from: day(1), until: day(20), at: "Until" },
]) {
  test(`refuses ${what} at its field and keeps the rest`, async ({ page }) => {
    const { field, heading } = whatIsSeen(page);
    const name = await addEquipment(page);
    await borrow(page, { from, until, purpose: "keep me" });
    await expect(field(at)).toHaveAttribute("aria-invalid", "true");
    await expect(field("Purpose")).toHaveValue("keep me");
    await expect(heading(name)).toBeVisible();
  });
}

test("says in words that the days are taken", async ({ page }) => {
  const { heading, link, text } = whatIsSeen(page);
  const name = await addEquipment(page);
  await borrow(page, { from: day(1), until: day(3) });
  await link(name).click();
  await borrow(page, { from: day(3), until: day(4) });
  await expect(text("Somebody else has it on these days")).toBeVisible();
  await expect(heading(name)).toBeVisible();
});

test("gives back after asking once more", async ({ page }) => {
  const name = await addEquipment(page);
  await borrow(page, {});
  await rowOf(page, name).getByRole("button", { name: "Give back" }).click();
  await expect(rowOf(page, name)).toContainText("Open");
  await page.getByRole("alertdialog").getByRole("button", { name: "Give back" }).click();
  await expect(rowOf(page, name)).toContainText("Returned");
  await expect(rowOf(page, name).getByRole("button")).toHaveCount(0);
});

test("extends in a dialog, refuses at the field, closes when saved, and shows the new day", async ({ page }) => {
  const { button, field } = whatIsSeen(page);
  const name = await addEquipment(page);
  await borrow(page, { from: day(1), until: day(3) });
  await rowOf(page, name).getByRole("button", { name: "Extend" }).click();
  await field("Until").fill(day(30));
  await button("Save").click();
  await expect(field("Until")).toHaveAttribute("aria-invalid", "true");
  await field("Until").fill(day(5));
  await button("Save").click();
  await expect(page.getByRole("dialog")).toBeHidden();
  await expect(rowOf(page, name).locator(`time[datetime="${day(5)}"]`)).toBeVisible();
});

test("retired equipment has no form", async ({ page }) => {
  await page.goto("/equipment/old-lamp");
  await expect(whatIsSeen(page).heading("Old lamp")).toBeVisible();
  await page.waitForLoadState("networkidle");
  await expect(whatIsSeen(page).field("Purpose")).toHaveCount(0);
});

test("equipment that is not there: a sentence, and the navigation stays", async ({ page }) => {
  await page.goto("/equipment/nothing-like-this");
  await expect(whatIsSeen(page).text("There is nothing at this address")).toBeVisible();
  await expect(whatIsSeen(page).link("Equipment")).toBeVisible();
});

test("nobody signed in: a sentence instead of loans, and no form", async ({ page }) => {
  await page.context().clearCookies();
  await page.goto("/loans");
  await expect(whatIsSeen(page).text("Sign in to see your loans")).toBeVisible();
  await page.goto("/equipment/drill");
  await expect(whatIsSeen(page).heading("Drill")).toBeVisible();
  await page.waitForLoadState("networkidle");
  await expect(whatIsSeen(page).field("Purpose")).toHaveCount(0);
});

test("without loans it leads to the equipment", async ({ page }) => {
  await page.goto("/loans");
  await whatIsSeen(page).link("See the equipment").click();
  await expect(whatIsSeen(page).heading("Equipment")).toBeVisible();
});

test("an action refuses who is not signed in, and who is somebody else", async ({ page, baseURL, request }) => {
  const name = await addEquipment(page);
  await borrow(page, {});
  await rowOf(page, name).getByRole("button", { name: "Give back" }).click();
  let caught: Request | undefined;
  await page.route("**/*", (route) => (isForAnAction(route.request()) ? ((caught = route.request()), route.abort()) : route.continue()));
  await page.getByRole("alertdialog").getByRole("button", { name: "Give back" }).click();
  await expect.poll(() => caught).toBeTruthy();
  await page.unroute("**/*");
  const sent = Object.entries(await caught!.allHeaders()).filter(([header]) => !/^(:|cookie$|content-length$)/.test(header));
  for (const [cookie, answer] of [
    ["", "Sign in first."],
    ["session=token-of-somebody-else", "This is not a loan of yours."],
  ]) {
    const answered = await request.post(`${baseURL}/loans`, { headers: { ...Object.fromEntries(sent), cookie: cookie! }, data: caught!.postDataBuffer()! });
    expect(await answered.text()).toContain(answer);
  }
  await page.reload();
  await expect(rowOf(page, name)).toContainText("Open");
});

test("two clicks at once borrow once", async ({ page }) => {
  const { button, field } = whatIsSeen(page);
  const name = await addEquipment(page);
  await field("From").fill(day(1));
  await field("Until").fill(day(2));
  await field("Purpose").fill("twice");
  const calls = callsOfActions(page);
  await button("Borrow").evaluate((one: HTMLButtonElement) => [one.click(), one.click()]);
  await expect(rowOf(page, name)).toBeVisible();
  expect(calls).toHaveLength(1);
});

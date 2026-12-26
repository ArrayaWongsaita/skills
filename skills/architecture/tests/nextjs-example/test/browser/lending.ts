import { expect, type Page, type Request } from "@playwright/test";
import { whatIsSeen } from "./person";

/** The host reads from this cookie who it is. */
export const signedInAs = (page: Page, name: string) => page.context().addCookies([{ name: "session", value: `token-of-${name}`, domain: "localhost", path: "/" }]);

/** A name that no other test uses, for a person or a thing: the tests run at the same time, on the same stores. */
export const aName = (kind = "Thing") => `${kind} ${Math.random().toString(36).slice(2, 9)}`;

/** `2026-03-10`, so many days from now. */
export const day = (fromToday: number) => new Date(Date.now() + fromToday * 86_400_000).toISOString().slice(0, 10);

/** Fills the form of the equipment. */
export async function fill(page: Page, name: string) {
  const { field } = whatIsSeen(page);
  await field("Name").fill(name);
  await field("Kind").selectOption("tool");
  await field("Fee for a day (baht)").fill("99.50");
}

/** Adds equipment as a person does, and stays on its page. */
export async function addEquipment(page: Page): Promise<string> {
  const { button, heading } = whatIsSeen(page);
  const name = aName();
  await page.goto("/equipment/new");
  await fill(page, name);
  await button("Add equipment").click();
  await expect(heading(name)).toBeVisible();
  return name;
}

/** Fills the form on the page of the equipment, and sends it. */
export async function borrow(page: Page, { from = day(1), until = day(3), purpose = "a shelf" }) {
  const { button, field } = whatIsSeen(page);
  await field("From").fill(from);
  await field("Until").fill(until);
  await field("Purpose").fill(purpose);
  await button("Borrow").click();
}

/** Found by its element, not by its role: while a dialog is open, the page below it has no roles. */
export const rowOf = (page: Page, name: string) => page.locator("tr").filter({ hasText: name, visible: true });

export const isForAnAction = (request: Request) => Boolean(request.headers()["next-action"]);

/** Every call of a Server Action from now on. */
export function callsOfActions(page: Page): Request[] {
  const calls: Request[] = [];
  page.on("request", (request) => isForAnAction(request) && calls.push(request));
  return calls;
}

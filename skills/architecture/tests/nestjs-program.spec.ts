// More about the program of arch-nestjs/SKILL.md than its own spec shows, and the program that `pnpm build` makes. Run by test_nestjs.py.
import { spawn } from "node:child_process";
import { once } from "node:events";
import { createServer, type AddressInfo } from "node:net";
import { Logger } from "@nestjs/common";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { runBoxOffice } from "#hosts/nestjs-box-office.host";
import type { Running } from "#hosts/nestjs-server.host";
import { pretendedCards } from "#modules/tickets/infrastructure/external/pretended-cards.adapter";
import { freshDatabase } from "../src/prisma/test-database";

const fresh = freshDatabase();
const running: Running[] = [];
beforeEach(() => {
  Logger.overrideLogger(false);
  vi.spyOn(console, "error").mockImplementation(() => undefined);
});
afterEach(async () => {
  await Promise.all(running.splice(0).map((program) => program.close()));
});

const addShow = (id: string, seats = 50) => fresh.database.orm.tickets.Show.create({ id, title: id, seats, priceSatang: 100 });
const pointsOf = async () => (await fresh.database.orm.rewards.Credit.all()).map(({ customerId }) => customerId).toSorted();

async function open(cards = pretendedCards()) {
  const program = await runBoxOffice({ databaseUrl: fresh.url, cards, jobsEveryMilliseconds: 5 });
  running.push(program);
  const ask = async (who: string | null, route: string, body?: object) => {
    const [method = "", path = ""] = route.split(" ");
    const headers = who === null ? {} : { cookie: `theme=dark; session=token-of-${who}` };
    const answer = await fetch(`${program.url}${path}`, { method, headers, body: JSON.stringify(body) });
    const said = await answer.text();
    return { status: answer.status, body: said === "" ? undefined : JSON.parse(said), cookie: answer.headers.get("set-cookie") };
  };
  return { ask, cards };
}

it("sells to who is signed in, whatever the body says", async () => {
  await addShow("opera");
  const { ask } = await open();
  expect(await ask("ann", "POST /sales", { showId: "opera", buyerId: "ben" })).toMatchObject({ status: 201, body: { showId: "opera" } });
  await expect.poll(pointsOf).toEqual(["ann"]);
});

it("refuses with the status of the table, and closes what the program asks for itself", async () => {
  await addShow("circus", 0);
  const { ask } = await open();
  expect(await ask("ann", "POST /sales", { showId: "circus" })).toMatchObject({ status: 409, body: { reason: "show-is-sold-out" } });
  expect(await ask(null, "GET /points")).toMatchObject({ status: 401, body: { reason: "not-signed-in" } });
  for (const path of ["/finishOpenSales", "/publishEvents", "/addPoints"]) expect((await ask("ann", `POST ${path}`, {})).status).toBe(404);
});

it("finishes a sale without an answer later, without the buyer, and charges once", async () => {
  await addShow("opera");
  const { ask, cards } = await open();
  cards.now = "breaks after the charge";
  expect(await ask("ann", "POST /sales", { showId: "opera" })).toMatchObject({ status: 409, body: { reason: "no-answer" } });
  cards.now = "accepts";
  await expect.poll(pointsOf).toEqual(["ann"]);
  expect(cards.charged()).toBe(1);
});

it("ends the session and clears the cookie", async () => {
  const { ask } = await open();
  const answer = await ask("ann", "POST /sign-out");
  expect([answer.status, answer.body]).toEqual([204, undefined]);
  expect(answer.cookie).toMatch(/^session=; .*Max-Age=0/);
  expect((await ask("ann", "GET /points")).status).toBe(401);
  expect((await ask("ben", "GET /points")).status).toBe(200);
});

it.each([1, 3])("brings the points of every sale once from %i copies of the program", async (copies) => {
  await addShow("opera");
  const cards = pretendedCards();
  const programs = await Promise.all(Array.from({ length: copies }, () => open(cards)));
  const buyers = Array.from({ length: 20 }, (_, index) => `buyer${index}`);
  const bought = await Promise.all(buyers.map((buyer, index) => programs[index % copies]!.ask(buyer, "POST /sales", { showId: "opera" })));
  expect(bought.map(({ status }) => status)).toEqual(buyers.map(() => 201));
  await expect.poll(async () => (await fresh.database.orm.tickets.Event.all()).length, { timeout: 8_000 }).toBe(0);
  expect(await pointsOf()).toEqual(buyers.toSorted());
  expect(cards.charged()).toBe(buyers.length);
}, 30_000);

async function freePort(): Promise<number> {
  const taken = createServer().listen(0, "127.0.0.1");
  await once(taken, "listening");
  const { port } = taken.address() as AddressInfo;
  await new Promise((resolve) => taken.close(resolve));
  return port;
}

async function startProgram(databaseUrl: string) {
  const port = await freePort();
  const program = spawn("node", ["dist/box-office.js"], { env: { ...process.env, DATABASE_URL: databaseUrl, PORT: String(port), WEB_APP: "https://web.example" } });
  let said = "";
  for (const stream of [program.stdout, program.stderr]) stream.on("data", (text) => (said += String(text)));
  const ask = (path: string, options: RequestInit = {}) => fetch(`http://127.0.0.1:${port}${path}`, { ...options, headers: { cookie: "session=token-of-ann", ...options.headers } });
  await expect.poll(async () => ask("/health").then(() => true, () => false), { timeout: 8_000 }).toBe(true);
  return { program, ask, said: () => said };
}

it.each(["SIGTERM", "SIGINT"] as const)("the built program finishes a sale in progress on %s and ends with 0", async (signal) => {
  await addShow("opera");
  const { program, ask, said } = await startProgram(fresh.url);
  expect((await ask("/health")).status).toBe(200);
  const buying = ask("/sales", { method: "POST", body: JSON.stringify({ showId: "opera" }), headers: { origin: "https://web.example" } });
  await expect.poll(async () => (await fresh.database.orm.tickets.Sale.all()).length).toBe(1);
  const before = Date.now();
  program.kill(signal);
  const [[code], bought] = await Promise.all([once(program, "exit"), buying]);
  expect([code, bought.status], said()).toEqual([0, 201]);
  expect(Date.now() - before).toBeLessThan(3_000);
  expect(await fresh.database.orm.tickets.Sale.all()).toMatchObject([{ status: "paid" }]);
  expect(said()).toMatch(/Pretended: the card company/);
}, 30_000);

it("the built program says that it is not healthy without its database, and names the cause only in the log", async () => {
  const { program, ask, said } = await startProgram("postgresql://nobody:secret-word@127.0.0.1:1/nothing");
  const answer = await ask("/health");
  expect([answer.status, await answer.json()]).toEqual([500, { reason: "something-broke" }]);
  await expect.poll(said).toMatch(/ECONNREFUSED/);
  expect(said()).toMatch(/send events failed/);
  expect(said()).not.toContain("secret-word");
  program.kill("SIGTERM");
  expect((await once(program, "exit"))[0]).toBe(0);
}, 30_000);

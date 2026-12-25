// The server of arch-nestjs/SKILL.md on PostgreSQL, and the program that `pnpm build` makes. Run by test_nestjs.py.
import { spawn } from "node:child_process";
import { randomUUID } from "node:crypto";
import { once } from "node:events";
import { createServer, type AddressInfo } from "node:net";
import { expect, it } from "vitest";
import { createBoxOffice } from "#hosts/box-office.modules";
import { boxOfficeJobs } from "#hosts/nestjs-box-office.host";
import { startJobs } from "#hosts/nestjs-server.host";
import { onOneCopy } from "#hosts/one-copy.host";
import { prismaPoints } from "#modules/rewards/infrastructure/prisma/points.adapter";
import { prismaSales } from "#modules/tickets/infrastructure/prisma/sales.adapter";
import { accept, isAccepted } from "#shared/result";
import { openDatabase } from "../src/prisma/database";
import { freshDatabase } from "../src/prisma/test-database";

const fresh = freshDatabase();
const pause = (milliseconds: number) => new Promise((resolve) => setTimeout(resolve, milliseconds));
const addShow = (id: string, seats = 50) => fresh.database.orm.tickets.Show.create({ id, title: id, seats, priceSatang: 100 });

async function until(check: () => Promise<boolean>) {
  for (let tries = 0; tries < 400; tries += 1) {
    if (await check()) return;
    await pause(20);
  }
  throw new Error("it did not happen within 8 seconds");
}

it.each([[1, false], [3, false], [3, true]])("%i copies, one at a time: %s, bring the points of every sale once", async (copies, isLocked) => {
  const show = `show-${copies}-${isLocked}`;
  await addShow(show);
  const sent: string[] = [];
  const opened = Array.from({ length: copies }, () => {
    const database = openDatabase(fresh.url, 5);
    const points = prismaPoints(database);
    const addOnce: typeof points.addOnce = (reference, ...rest) => (sent.push(reference), points.addOnce(reference, ...rest));
    const payments = { charge: async ({ reference }: { reference: string }) => accept(`receipt-${reference}` as never) };
    const boxOffice = createBoxOffice({ sales: prismaSales(database), points: { ...points, addOnce }, payments, ids: { nextSaleId: randomUUID } });
    const jobs = boxOfficeJobs(boxOffice, 5).map((job) => (isLocked ? { ...job, run: () => onOneCopy(database, job.name, job.run) } : job));
    return { boxOffice, database, jobs: startJobs(jobs) };
  });
  const buyers = Array.from({ length: 20 }, (_, index) => `buyer-${show}-${index}`);
  const bought = await Promise.all(buyers.map((buyerId, index) => opened[index % copies]!.boxOffice.tickets.buySeat({ buyerId, showId: show })));
  expect(bought.filter(isAccepted)).toHaveLength(buyers.length);
  await until(async () => (await fresh.database.orm.tickets.Event.all()).length === 0);
  await Promise.all(opened.map(async ({ jobs, database }) => (await jobs.stop(), database.close())));

  const credits = await fresh.database.orm.rewards.Credit.where((credit) => credit.customerId.like(`buyer-${show}-%`)).all();
  expect(credits.map(({ customerId }) => customerId).toSorted()).toEqual(buyers.toSorted());
  if (isLocked || copies === 1) expect(sent).toHaveLength(buyers.length);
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
  await until(async () => ask("/health").then(() => true, () => false));
  return { program, ask, said: () => said };
}

it.each(["SIGTERM", "SIGINT"] as const)("the built program finishes a sale in progress on %s and ends with 0", async (signal) => {
  await addShow(`last-${signal}`);
  const { program, ask, said } = await startProgram(fresh.url);
  expect((await ask("/health")).status).toBe(200);
  const buying = ask("/sales", { method: "POST", body: JSON.stringify({ showId: `last-${signal}` }), headers: { origin: "https://web.example" } });
  await until(async () => (await fresh.database.orm.tickets.Sale.where({ showId: `last-${signal}` }).first()) !== null);
  const before = Date.now();
  program.kill(signal);
  const [[code], bought] = await Promise.all([once(program, "exit"), buying]);
  expect([code, bought.status], said()).toEqual([0, 201]);
  expect(Date.now() - before).toBeLessThan(3_000);
  const { saleId } = (await bought.json()) as { saleId: string };
  expect(await fresh.database.orm.tickets.Sale.where({ id: saleId }).first()).toMatchObject({ status: "paid" });
}, 30_000);

it("the built program says that it is not healthy without its database, and names the cause only in the log", async () => {
  const { program, ask, said } = await startProgram("postgresql://nobody:secret-word@127.0.0.1:1/nothing");
  const answer = await ask("/health");
  expect([answer.status, await answer.json()]).toEqual([500, { reason: "something-broke" }]);
  await until(async () => /ECONNREFUSED/.test(said()));
  expect(said()).toMatch(/send events failed/);
  expect(said()).not.toContain("secret-word");
  program.kill("SIGTERM");
  expect((await once(program, "exit"))[0]).toBe(0);
}, 30_000);

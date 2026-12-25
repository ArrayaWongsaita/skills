// The server of arch-nestjs/SKILL.md with both modules in memory, run by test_nestjs.py.
import { Logger } from "@nestjs/common";
import { afterEach, beforeEach, expect, it } from "vitest";
import { createBoxOffice } from "#hosts/box-office.modules";
import { boxOfficeJobs, createBoxOfficeServer } from "#hosts/nestjs-box-office.host";
import { runOnce } from "#hosts/nestjs-server.host";
import { inMemoryPoints } from "#modules/rewards/infrastructure/in-memory/points.adapter";
import { inMemorySales } from "#modules/tickets/infrastructure/in-memory/sales.adapter";
import { accept, reject } from "#shared/result";
import { randomIdentifier } from "#shared/system.adapters";

beforeEach(() => Logger.overrideLogger(false));
let close: (() => Promise<void>) | undefined;
afterEach(() => close?.());

type Stores = Parameters<typeof createBoxOffice>[0];

async function openBoxOffice(changed: Partial<Stores> = {}) {
  const people = new Map([["t-ann", "ann"], ["t-ben", "ben"], ["t-c%2Fd", "cat"]]);
  const show = (id: string, seatsLeft: number) => ({ id, seatsLeft, priceSatang: 5000, version: 0 }) as never;
  const boxOffice = createBoxOffice({
    sales: inMemorySales([show("opera", 5), show("circus", 0)]),
    points: inMemoryPoints(),
    payments: { charge: async ({ reference }) => accept(`receipt-${reference}` as never) },
    ids: { nextSaleId: randomIdentifier },
    ...changed,
  });
  const sessions = { personOf: async (token: string) => people.get(token) ?? null, end: async (token: string) => void people.delete(token) };
  const server = await createBoxOfficeServer({ boxOffice, sessions, isHealthy: async () => undefined });
  close = () => server.close();
  await server.init();
  const ask = async (who: string | null, method: string, url: string, body?: object) => {
    const answer = await server.inject({ method: method as "GET", url, payload: body && JSON.stringify(body), headers: who ? { cookie: `theme=dark; session=t-${who}` } : {} });
    return { status: answer.statusCode, body: answer.body === "" ? undefined : answer.json(), cookie: answer.headers["set-cookie"] };
  };
  return { ask, jobs: () => runOnce(boxOfficeJobs(boxOffice)) };
}

it("sells a seat to who is signed in, whatever the body says, and brings the points", async () => {
  const { ask, jobs } = await openBoxOffice();
  expect(await ask("ann", "POST", "/sales", { showId: "opera", buyerId: "ben" })).toMatchObject({ status: 201, body: { showId: "opera" } });
  await jobs();
  await jobs();
  expect([(await ask("ann", "GET", "/points")).body, (await ask("ben", "GET", "/points")).body]).toEqual([{ points: 10 }, { points: 0 }]);
});

it("refuses with the status of the table, and closes what the program asks for itself", async () => {
  const { ask } = await openBoxOffice();
  expect(await ask("ann", "POST", "/sales", { showId: "circus" })).toMatchObject({ status: 409, body: { reason: "show-is-sold-out" } });
  expect(await ask(null, "GET", "/points")).toMatchObject({ status: 401, body: { reason: "not-signed-in" } });
  for (const url of ["/finishSale", "/publishEvents", "/addPoints"]) expect((await ask("ann", "POST", url, {})).status).toBe(404);
});

it("finishes a sale without an answer later, without the buyer", async () => {
  let answers = false;
  const charge = async () => (answers ? accept("receipt" as never) : reject("no-answer" as const));
  const { ask, jobs } = await openBoxOffice({ payments: { charge } });
  expect(await ask("ann", "POST", "/sales", { showId: "opera" })).toMatchObject({ status: 409, body: { reason: "no-answer" } });
  answers = true;
  await jobs();
  await jobs();
  expect((await ask("ann", "GET", "/points")).body).toEqual({ points: 10 });
});

it.each(["ann", "c%2Fd"])("ends the session of %s and clears the cookie", async (who) => {
  const { ask } = await openBoxOffice();
  const answer = await ask(who, "POST", "/sign-out");
  expect([answer.status, answer.body]).toEqual([204, undefined]);
  expect(String(answer.cookie)).toMatch(/^session=; .*Max-Age=0/);
  expect((await ask(who, "GET", "/points")).status).toBe(401);
});

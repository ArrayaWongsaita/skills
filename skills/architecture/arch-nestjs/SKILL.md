---
name: arch-nestjs
description: Use when an architecture project gets a NestJS server, when adding or changing a route, a controller, a sign-in check, a cookie or an error answer in one, when files in `presentation/nestjs/` or `src/hosts/nestjs-*` change, or when a NestJS server has to run jobs, send events or stop cleanly.
---

# NestJS

NestJS gets the modules finished and only puts them on HTTP. No file in `domain/` or `application/` knows it, and there are no NestJS services, DTO classes, pipes or feature modules. A reviewer reads one table for each module: who may ask, where each value comes from, and what is refused with which status.

The contract, `docs/architecture/contract.md`, explains the table under HTTP. `arch-application` covers what the modules promise, and how the event of one reaches another.

## 1. Connect

```bash
python3 <arch-core>/scripts/scaffold.py <project> --from arch-nestjs
pnpm add @nestjs/common@12.7.6 @nestjs/core@12.7.6 @nestjs/platform-node@12.7.6 reflect-metadata@0.2.2 rxjs@7.8.2
pnpm add -D esbuild@0.28.2
```

When pnpm writes a line about `esbuild` into `pnpm-workspace.yaml`, set it to `false`; nothing here needs that script.

Two files come with it. Use them as they are; a change there changes every route:

| File | Gives |
|---|---|
| `src/shared/nestjs-responses.ts` | `endpointsOf` (a table becomes a controller), `byCookie`, `cookieIn`, `Public`, `SignedInId` |
| `src/hosts/nestjs-server.host.ts` | `createServer`, `runServer`, `stopOnSignal` |

NestJS 12 is newer than what you remember. Look in the `.d.ts` files of the installed packages before you use something that is not on this page.

## 2. A route is a row in a table

```typescript
// src/modules/tickets/presentation/http/tickets.http.ts
import { fromBody, fromSignIn, text, type RoutesOf } from "#shared/http";
import type { Tickets } from "../../tickets.public-api";

export const ticketsRoutes = {
  buySeat: {
    route: "POST /sales",
    takes: { buyerId: fromSignIn, showId: fromBody(text) },
    refuses: { "show-is-unknown": 404, "show-is-sold-out": 409, "no-answer": 409, "payment-declined": 402 },
  },
} satisfies RoutesOf<Tickets>;
```

```typescript
// src/modules/rewards/presentation/http/rewards.http.ts
import { fromSignIn, type RoutesOf } from "#shared/http";
import type { Rewards } from "../../rewards.public-api";

export const rewardsRoutes = {
  showPoints: { route: "GET /points", takes: { customerId: fromSignIn }, refuses: "nothing" },
} satisfies RoutesOf<Rewards>;
```

- **Leave out what only the program itself may ask,** such as `finishOpenSales`, `publishEvents` and `addPoints`. Without a row nobody can reach it.
- **Do not write a controller that passes a request on.** The table does that, with the sign-in, the reading and the statuses.
- **The status** is the one thing in a table that no tool checks:

| Status | When |
|---|---|
| 404 | it is not there, or it belongs to someone else |
| 409 | not possible as things are now, or nobody knows yet: ask again later |
| 422 | the value itself can never be right |
| 403, 402 | this person may not, or the payment was refused |

Not 408: a browser may send such a request again by itself.

## 3. The program

One function builds everything and runs it. The start file calls it, and so does every test of the whole, so what is tested is what runs:

```typescript
// src/hosts/nestjs-box-office.host.ts
import { randomUUID } from "node:crypto";
import { createAccounts } from "#modules/accounts/accounts.public-api";
import { prismaSessions } from "#modules/accounts/infrastructure/prisma/sessions.adapter";
import { ACCOUNTS, SignOutController } from "#modules/accounts/presentation/nestjs/sign-out.controller";
import { prismaPoints } from "#modules/rewards/infrastructure/prisma/points.adapter";
import { rewardsRoutes } from "#modules/rewards/presentation/http/rewards.http";
import { cardPayments, type CardService } from "#modules/tickets/infrastructure/external/payments.adapter";
import { prismaSales } from "#modules/tickets/infrastructure/prisma/sales.adapter";
import { ticketsRoutes } from "#modules/tickets/presentation/http/tickets.http";
import { byCookie, endpointsOf } from "#shared/nestjs-responses";
import { openDatabase, ping } from "../prisma/database";
import { createBoxOffice } from "./box-office.modules";
import { createServer, runServer, type Running } from "./nestjs-server.host";

type BoxOfficeParts = {
  readonly databaseUrl: string;
  readonly cards: CardService;
  readonly port?: number;
  readonly webApps?: readonly string[];
  readonly jobsEveryMilliseconds?: number;
};

export async function runBoxOffice({ databaseUrl, cards, port, webApps, jobsEveryMilliseconds: everyMilliseconds = 1_000 }: BoxOfficeParts): Promise<Running> {
  const database = openDatabase(databaseUrl);
  const accounts = createAccounts({ sessions: prismaSessions(database) });
  const { tickets, rewards } = createBoxOffice({
    sales: prismaSales(database),
    points: prismaPoints(database),
    payments: cardPayments(cards),
    ids: { nextSaleId: randomUUID },
  });
  const server = await createServer({
    controllers: [endpointsOf("Tickets", tickets, ticketsRoutes), endpointsOf("Rewards", rewards, rewardsRoutes), SignOutController],
    providers: [{ provide: ACCOUNTS, useValue: accounts }],
    signIn: byCookie("session", (token) => accounts.personOf(token)),
    isHealthy: () => ping(database),
    trustedOrigins: webApps,
  });
  const jobs = [
    { name: "send events", everyMilliseconds, run: () => tickets.publishEvents() },
    { name: "finish open sales", everyMilliseconds, run: () => tickets.finishOpenSales() },
  ];
  return runServer(server, { port, jobs, closeLast: () => database.close() });
}
```

**Jobs** are what has to happen without a request. One starts again some time after its last run has ended, and one that throws is logged and runs again. Several copies of the program can all run them: a receiver remembers the reference of an event, and a step asks again with the same one, so it is only double work.

`createServer` already does all of this. Do not write it a second time in a controller, a guard or a filter:

- Every route is closed (401) unless its row says `openTo: "everyone"`. Who asks never comes from the request itself.
- A body that is not JSON is 400. What breaks is 500: the log gets the cause, the caller does not. Leave the logger on, and never catch an error without logging it. The log prints every field of an error, so an adapter never throws one that carries a password or the headers of a request.
- A wrong table, or two routes with one address, stops the start.
- `GET /health` asks `isHealthy`, which throws when the system cannot work. With a database it runs the smallest query.
- A change that a page of another site asks for is refused (403).

**An ordinary controller** is for what a table cannot say: a cookie, a file, a stream, a redirect.

```typescript
// src/modules/accounts/presentation/nestjs/sign-out.controller.ts
import type { IncomingHttpHeaders } from "node:http";
import { Controller, Header, Headers, HttpCode, Inject, Post } from "@nestjs/common";
import { cookieIn } from "#shared/nestjs-responses";
import type { Accounts } from "../../accounts.public-api";

export const ACCOUNTS = Symbol("Accounts");

@Controller()
export class SignOutController {
  constructor(@Inject(ACCOUNTS) private readonly accounts: Accounts) {}

  @Post("sign-out")
  @HttpCode(204)
  @Header("set-cookie", "session=; Path=/; Max-Age=0; HttpOnly; Secure; SameSite=Lax")
  async signOut(@Headers() headers: IncomingHttpHeaders): Promise<void> {
    const token = cookieIn(headers, "session");
    if (token !== null) await this.accounts.end(token);
  }
}
```

It is closed like every other route; `@Public()` opens a method. `@SignedInId()` gives who asks, in a closed method only. A file that is uploaded (`multipart/form-data`) reaches the controller unread. `request.rawBody` has the bytes of every other body, for the signature of a webhook. Every parameter of a constructor has its `@Inject(TOKEN)`, because `emitDecoratorMetadata` is off. Its refusals go out with `refusalBody` and a `StatusByReason`, as the contract says.

## 4. A web app on another address

Do not turn on CORS for it. `cors: { origin: true, credentials: true }` lets the pages of other sites read answers and act as the person who is signed in, wherever the browser sends the cookie along.

- **The web app passes requests on** (a proxy, a rewrite, a call from its server): the browser never asks this server, so CORS is not needed. Put the address of the web app into `trustedOrigins`; it reaches the server through an environment variable.
- **The browser itself has to call this server:** `app.enableCors({ origin: [the exact addresses], credentials: true })`, and the same addresses in `trustedOrigins`. This works only when both are under one domain, such as `app.shop.example` and `api.shop.example`: a browser does not send a `SameSite=Lax` cookie with a call from another site. For any other address take the first way. Never change the cookie to `SameSite=None`.

## 5. Whose thing it is

The guard knows who asks. Whether it is theirs is a rule of the module, so each function that takes an id also takes who asks, and answers about someone else's thing as if it did not exist. One test walks over every closed route with an id, also over the next one that is added:

```typescript
const rightBodies: Readonly<Record<string, object>> = { renameSale: { name: "Front row" } };
const withAnId = Object.entries(ticketsRoutes).filter(([, row]) => row.route.includes("/:") && !("openTo" in row));

it.each(withAnId)("%s answers about the sale of someone else as if it did not exist", async (name, { route }) => {
  const askAs = (who: string, id: string) => ask(who, route.replace(/:\w+/, id), rightBodies[name]);
  const saleId = await saleOf("ann");
  const before = await ask("ann", `GET /sales/${saleId}`);
  expect(await askAs("ben", saleId)).toEqual(await askAs("ben", "no-such-sale"));
  expect(await ask("ann", `GET /sales/${saleId}`)).toEqual(before);
  expect((await askAs("ann", saleId)).status).toBeLessThan(300);
});
```

The last line matters: when ann's own request is refused, such as for a missing body, the one of ben proves nothing. Write a test of its own for a route with two ids, and for an id that comes from the body.

## 6. Start, stop, build

```typescript
// src/hosts/nestjs-box-office-start.host.ts
import { pretendedCards } from "#modules/tickets/infrastructure/external/pretended-cards.adapter";
import { runBoxOffice } from "./nestjs-box-office.host";
import { stopOnSignal } from "./nestjs-server.host";

const { DATABASE_URL = "", PORT = "3000", WEB_APP } = process.env;

console.warn("Pretended: the card company. It accepts every charge, and no money moves.");
const running = await runBoxOffice({ databaseUrl: DATABASE_URL, cards: pretendedCards(), port: Number(PORT), webApps: WEB_APP ? [WEB_APP] : [] });
stopOnSignal(running.close);
```

It reads the environment and builds nothing. A stand-in warns when the program starts, and stands in the report; otherwise it reaches real users, and nobody has noticed.

- **`close`** takes no new request, finishes those in progress and the jobs, and then closes the database. A job that is stuck gets 10 seconds, stands in the log and is left behind. `stopOnSignal` ends the program after 20 seconds with exit code 1, whatever still hangs, so the platform has to wait longer than that before it kills it. A stream that stays open has to end itself.
- **Build:** Node cannot run these sources directly. Put into `package.json`, and add `dist/` to `.gitignore`:

```json
"build": "esbuild src/hosts/nestjs-box-office-start.host.ts --bundle --platform=node --format=esm --packages=external --outfile=dist/box-office.js",
"start": "node dist/box-office.js"
```

## 7. Two rules about cryptography

- **Sign-in is a random token in a cookie** (`HttpOnly`, `Secure`, `SameSite=Lax`), and the server stores only its hash. Not a JWT: it stays valid after a sign-out, and its usual signatures (ES256, EdDSA, RS256) do not hold against a quantum computer.
- **When this program ends TLS itself,** give `createServer` the `https` key and certificate. A client that knows `X25519MLKEM768`, as current browsers do, then gets a key exchange that a quantum computer cannot open. Older ones fall back to P-384, which it could open later. Behind a proxy or a platform this is their setting; say so in the report.

## 8. Tests and the report

```typescript
// test/nestjs-box-office.spec.ts
import { Logger } from "@nestjs/common";
import { afterEach, beforeEach, expect, it } from "vitest";
import { runBoxOffice } from "#hosts/nestjs-box-office.host";
import type { Running } from "#hosts/nestjs-server.host";
import { pretendedCards } from "#modules/tickets/infrastructure/external/pretended-cards.adapter";
import { freshDatabase } from "../src/prisma/test-database";

const fresh = freshDatabase();
let boxOffice: Running;

beforeEach(async () => {
  Logger.overrideLogger(false);
  boxOffice = await runBoxOffice({ databaseUrl: fresh.url, cards: pretendedCards(), jobsEveryMilliseconds: 20 });
});
afterEach(() => boxOffice.close());

async function ask(who: string, route: string, body?: object) {
  const [method = "", path = ""] = route.split(" ");
  const answer = await fetch(`${boxOffice.url}${path}`, { method, headers: { cookie: `session=token-of-${who}` }, body: JSON.stringify(body) });
  return { status: answer.status, body: await answer.json() };
}

it("sells a seat to the person who asks, and brings the points a moment later", async () => {
  await fresh.database.orm.tickets.Show.create({ id: "opera", title: "Opera", seats: 5, priceSatang: 5000 });
  expect(await ask("ann", "POST /sales", { showId: "opera" })).toMatchObject({ status: 201, body: { showId: "opera" } });
  await expect.poll(() => ask("ann", "GET /points")).toEqual({ status: 200, body: { points: 10 } });
});
```

A whole program shows what no lower test can:

- each route once, accepted, with its status and its whole answer
- the walk of section 5
- one event, from the request that causes it to the answer of the module that receives it: `expect.poll` asks until a job has been by

What the domain refuses, what `createServer` does and what the table says is not tested here again.

End the report with this part, next to those of the other skills:

```
Who can reach the server
- open to everyone: <routes>
- web apps that are trusted: <addresses, and where they are set>
- pretended: <what has only a stand-in, and where the real one goes in>
```

## Next to the skills of NestJS

`nest new` can install skills of NestJS itself. They decide how NestJS is written. The contract decides where they differ: no service throws a NestJS exception, no module reads the table of another, and no file is named `.service.ts`, `.module.ts` or `.dto.ts`.

## When not to

- An existing NestJS project that does not follow the contract stays as it is. Say what it would take, and ask.
- WebSockets, GraphQL and message brokers are not covered here, nor a platform where nothing runs between two requests, such as Vercel: the jobs need a program that is always on.

## Reporting problems with this skill

When a script, a check or a rule here is wrong or does not fit, note at once what happened and where. At the end, offer once to report the notes with the `report-skill-issue` skill, or list them in your report when it is not installed.

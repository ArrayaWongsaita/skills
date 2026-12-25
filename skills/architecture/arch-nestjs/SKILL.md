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
| `src/shared/nestjs-responses.ts` | `endpointsOf` (a table becomes a controller), `Public`, `SignedInId`, `cookieIn` |
| `src/hosts/nestjs-server.host.ts` | `createServer`, `startJobs`, `runOnce`, `forEachInTurn`, `stopOnSignal` |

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
    refuses: {
      "buyer-is-unknown": 403,
      "show-is-unknown": 404,
      "sale-is-unknown": 404,
      "show-is-sold-out": 409,
      "changed-meanwhile": 409,
      "no-answer": 409,
      "payment-declined": 402,
    },
  },
} satisfies RoutesOf<Tickets>;
```

```typescript
// src/modules/rewards/presentation/http/rewards.http.ts
import { fromSignIn, type RoutesOf } from "#shared/http";
import type { Rewards } from "../../rewards.public-api";

export const rewardsRoutes = {
  showPoints: { route: "GET /points", takes: { customerId: fromSignIn }, refuses: { "customer-is-unknown": 403 } },
} satisfies RoutesOf<Rewards>;
```

- **Leave out what only the program itself may ask,** such as `finishSale`, `publishEvents` and `addPoints`. Without a row nobody can reach it.
- **Do not write a controller that passes a request on.** The table does that, with the sign-in, the reading and the statuses.
- **The status** is the one thing in a table that no tool checks:

| Status | When |
|---|---|
| 404 | it is not there, or it belongs to someone else |
| 409 | not possible as things are now, or nobody knows yet: ask again later |
| 422 | the value itself can never be right |
| 403, 402 | this person may not, or the payment was refused |

Not 408: a browser may send such a request again by itself.

## 3. The server

```typescript
// src/hosts/nestjs-box-office.host.ts
import type { IncomingHttpHeaders } from "node:http";
import { Controller, Header, Headers, HttpCode, Inject, Post } from "@nestjs/common";
import { rewardsRoutes } from "#modules/rewards/presentation/http/rewards.http";
import { ticketsRoutes } from "#modules/tickets/presentation/http/tickets.http";
import { cookieIn, endpointsOf } from "#shared/nestjs-responses";
import type { createBoxOffice } from "./box-office.modules";
import { createServer, forEachInTurn, type Job } from "./nestjs-server.host";

type BoxOffice = ReturnType<typeof createBoxOffice>;
export type Sessions = { personOf(token: string): Promise<string | null>; end(token: string): Promise<void> };
type Parts = { readonly boxOffice: BoxOffice; readonly sessions: Sessions; isHealthy(): Promise<void>; readonly trustedOrigins?: readonly string[] };

export function createBoxOfficeServer({ boxOffice: { tickets, rewards }, sessions, ...settings }: Parts) {
  return createServer({
    ...settings,
    controllers: [endpointsOf("Tickets", tickets, ticketsRoutes), endpointsOf("Rewards", rewards, rewardsRoutes), SignOutController],
    providers: [{ provide: SESSIONS, useValue: sessions }],
    signIn: {
      async signedInIdOf(headers) {
        const token = cookieIn(headers, "session");
        return token === null ? null : sessions.personOf(token);
      },
    },
  });
}

export function boxOfficeJobs({ tickets }: BoxOffice, everyMilliseconds = 1_000): readonly Job[] {
  return [
    { name: "send events", everyMilliseconds, run: () => tickets.publishEvents() },
    { name: "finish sales", everyMilliseconds, run: async () => forEachInTurn(await tickets.listUnfinishedSales(), ({ saleId }) => tickets.finishSale({ saleId })) },
  ];
}

const SESSIONS = Symbol("Sessions");

@Controller()
class SignOutController {
  constructor(@Inject(SESSIONS) private readonly sessions: Sessions) {}

  @Post("sign-out")
  @HttpCode(204)
  @Header("set-cookie", "session=; Path=/; Max-Age=0; HttpOnly; Secure; SameSite=Lax")
  async signOut(@Headers() headers: IncomingHttpHeaders): Promise<void> {
    const token = cookieIn(headers, "session");
    if (token !== null) await this.sessions.end(token);
  }
}
```

`createServer` already does all of this. Do not write it a second time in a controller, a guard or a filter:

- Every route is closed (401) unless its row says `openTo: "everyone"`. Who asks never comes from the request itself.
- A body that is not JSON is 400. What breaks is 500: the log gets the cause, the caller does not. Leave the logger on, and never catch an error without logging it. The log prints every field of an error, so an adapter never throws one that carries a password or the headers of a request.
- A wrong table, or two routes with one address, stops the start.
- `GET /health` asks `isHealthy`, which throws when the system cannot work. With a database it runs the smallest query.
- A change that a page of another site asks for is refused (403).

**An ordinary controller** is for what a table cannot say: a cookie, a file, a stream, a redirect. It stands in `src/modules/<module>/presentation/nestjs/<name>.controller.ts`, or in the host when it belongs to no module, as above. It is closed like every other route; `@Public()` opens a method. `@SignedInId()` gives who asks, in a closed method only. A file that is uploaded (`multipart/form-data`) reaches the controller unread. `request.rawBody` has the bytes of every other body, for the signature of a webhook. Every parameter of a constructor has its `@Inject(TOKEN)`, because `emitDecoratorMetadata` is off. Its refusals go out with `refusalBody` and a `StatusByReason`, as the contract says.

## 4. A web app on another address

Do not turn on CORS for it. `cors: { origin: true, credentials: true }` lets the pages of other sites read answers and act as the person who is signed in, wherever the browser sends the cookie along.

- **The web app passes requests on** (a proxy, a rewrite, a call from its server): the browser never asks this server, so CORS is not needed. Put the address of the web app into `trustedOrigins`; it reaches the server through an environment variable.
- **The browser itself has to call this server:** `app.enableCors({ origin: [the exact addresses], credentials: true })`, and the same addresses in `trustedOrigins`. This works only when both are under one domain, such as `app.shop.example` and `api.shop.example`: a browser does not send a `SameSite=Lax` cookie with a call from another site. For any other address take the first way. Never change the cookie to `SameSite=None`.

## 5. Whose thing it is

The guard knows who asks. Whether it is theirs is a rule of the module, so each function that takes an id also takes who asks, and answers about someone else's thing as if it did not exist. One test walks over every route with an id, and a new one does not compile until it stands in the list:

```typescript
type Routes = typeof ticketsRoutes;
type WithAnId = { [Name in keyof Routes]: Routes[Name]["route"] extends `${string}/:${string}` ? Name : never }[keyof Routes];

const rightBodies: Record<WithAnId, object> = { showSale: {}, renameSale: { name: "Front row" }, cancelSale: {} };

it.each(Object.entries(rightBodies))("%s answers about the sale of someone else as if it did not exist", async (name, body) => {
  const [method = "", path = ""] = ticketsRoutes[name as WithAnId].route.split(" ");
  const saleId = await saleOf("ann");
  const askAs = (who: string, id: string) => ask(who, method, path.replace(/:\w+/, id), body);
  const before = await ask("ann", "GET", `/sales/${saleId}`);
  expect(await askAs("ben", saleId)).toEqual(await askAs("ben", "no-such-sale"));
  expect(await ask("ann", "GET", `/sales/${saleId}`)).toEqual(before);
  expect((await askAs("ann", saleId)).status).toBeLessThan(300);
});
```

The last line matters: when ann's own request is refused, the one of ben proves nothing. Write a test of its own for a route with two ids, and for an id that comes from the body.

## 6. Jobs

What has to happen without a request is a list of jobs in the host: sending the events, and finishing what was left open.

- **A server that is always on:** `startJobs(jobs)`. A job starts again some time after its last run has ended, and one that throws is logged and runs again. No controller starts one.
- **A platform where timers stand still between two requests,** such as Vercel: `waitUntil(runOnce(jobs))` for what a request left behind, because a bare `runOnce` may stop halfway. For the rest a schedule calls an ordinary `@Public()` route in the host, which compares the `Authorization` header with a secret from the environment, and refuses when that secret is empty. This follows the documentation of the platform; nobody has tried it with this skill, so say that in the report.
- **Several copies of the program** can all run the jobs, because a receiver remembers the reference of an event. It is only double work. With PostgreSQL, one copy at a time does it when the job runs inside this lock. Each locked job keeps one connection for itself while it runs, and its work needs another. So the pool must have more connections than there are locked jobs, or they wait for each other for ever.

```typescript
// src/hosts/one-copy.host.ts
import type { Database } from "../prisma/database";

/** Does the work, unless another copy of the program is doing it right now. */
export async function onOneCopy(database: Database, work: string, run: () => Promise<void>): Promise<void> {
  await database.transaction(async (transaction) => {
    const lock = transaction.raw.sql`select pg_try_advisory_xact_lock(hashtext(${work})) as "isFree"`.returnsRow({ isFree: "pg/bool@1" }).build();
    const [answer] = await transaction.query(lock);
    if (answer?.isFree) await run();
  });
}
```

Every call to the outside gets a time limit in its adapter, such as `signal: AbortSignal.timeout(10_000)` for `fetch`. Without one a job or a request can hang for minutes.

## 7. Start, stop, build

```typescript
// src/hosts/nestjs-box-office-start.host.ts
import { createAccounts } from "#modules/accounts/accounts.public-api";
import { prismaSessions } from "#modules/accounts/infrastructure/prisma/sessions.adapter";
import { prismaPoints } from "#modules/rewards/infrastructure/prisma/points.adapter";
import { cardPayments } from "#modules/tickets/infrastructure/cards/payments.adapter";
import { prismaSales } from "#modules/tickets/infrastructure/prisma/sales.adapter";
import { randomIdentifier } from "#shared/system.adapters";
import { openDatabase } from "../prisma/database";
import { createBoxOffice } from "./box-office.modules";
import { boxOfficeJobs, createBoxOfficeServer } from "./nestjs-box-office.host";
import { startJobs, stopOnSignal } from "./nestjs-server.host";

const { DATABASE_URL = "", PORT = "3000", WEB_APP } = process.env;

const database = openDatabase(DATABASE_URL);
const boxOffice = createBoxOffice({
  sales: prismaSales(database),
  points: prismaPoints(database),
  payments: cardPayments(),
  ids: { nextSaleId: randomIdentifier },
});
const server = await createBoxOfficeServer({
  boxOffice,
  sessions: createAccounts({ sessions: prismaSessions(database) }),
  isHealthy: async () => void (await database.execute(database.raw.sql`select 1`.affectedCount().build())),
  trustedOrigins: WEB_APP ? [WEB_APP] : [],
});
await server.listen(Number(PORT));
const jobs = startJobs(boxOfficeJobs(boxOffice));

stopOnSignal(async () => {
  await server.close();
  await jobs.stop();
  await database.close();
});
```

- **The order of the stop** matters: the server finishes the requests in progress, then the jobs end, then the database closes. `jobs.stop()` gives a stuck job 10 seconds, names it in the log and goes on. `stopOnSignal` ends the program after 20 seconds with exit code 1, whatever still hangs, so the platform has to wait longer than that before it kills it. A stream that stays open has to end itself.
- **Build:** Node cannot run these sources directly. Put into `package.json`, and add `dist/` to `.gitignore`:

```json
"build": "esbuild src/hosts/nestjs-box-office-start.host.ts --bundle --platform=node --format=esm --packages=external --outfile=dist/box-office.js",
"start": "node dist/box-office.js"
```

## 8. Two rules about cryptography

- **Sign-in is a random token in a cookie** (`HttpOnly`, `Secure`, `SameSite=Lax`), and the server stores only its hash. Not a JWT: it stays valid after a sign-out, and its usual signatures (ES256, EdDSA, RS256) do not hold against a quantum computer.
- **When this program ends TLS itself,** give `createServer` the `https` key and certificate. A client that knows `X25519MLKEM768`, as current browsers do, then gets a key exchange that a quantum computer cannot open. Older ones fall back to P-384, which it could open later. Behind a proxy or a platform this is their setting; say so in the report.

## 9. Tests and the report

Test against the real server: `await server.init()`, then `server.inject({ method, url, headers, payload })`, without a port. `Logger.overrideLogger(false)` keeps the output quiet in tests only. Beside the test of section 5:

- each route once accepted and once refused, and each closed route without a sign-in
- a request with `origin` and `sec-fetch-site: cross-site` of another site: 403
- an event that is sent twice, and a receiver that is broken for a while
- `close()` during a request, which ends with its normal answer

End the report with this part, next to those of the other skills:

```
Who can reach the server
- open to everyone: <routes>
- web apps that are trusted: <addresses, and where they are set>
```

## Next to the skills of NestJS

`nest new` can install skills of NestJS itself. They decide how NestJS is written. The contract decides where they differ: no service throws a NestJS exception, no module reads the table of another, and no file is named `.service.ts`, `.module.ts` or `.dto.ts`.

## When not to

- An existing NestJS project that does not follow the contract stays as it is. Say what it would take, and ask.
- WebSockets, GraphQL and message brokers are not covered here.

## Reporting problems with this skill

When something in this skill goes wrong or does not fit (a message from the check that was wrong, a rule that did not fit real code), add one line to a list you keep in the conversation as soon as you see it:

`- <bug|improvement|docs> · <what happened> · <where: the message or rule> · <stage>`

On resume, read the list first. At the end of the run, if any line has no ` → ` mark yet, offer once to report them with the `report-skill-issue` skill, or at once if a problem stops the run. Then mark each line the offer covered: ` → <issue URL>` once reported, or ` → not reported (<date>)` if the user declined or dropped it. A marked line is never offered again. If `report-skill-issue` is not installed, list the unmarked lines in your final report instead.

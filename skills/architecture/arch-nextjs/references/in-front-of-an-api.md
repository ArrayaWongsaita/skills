# The business is in another program

The features are built as the skill describes it. They ask `loansModule()` of the host, and only the host knows that another program stands behind it.

## A program of this project

When the API is a server of the same project, such as one made with `arch-nestjs`, its route tables are the client too:

```ts
// src/hosts/nextjs-lending.host.ts
import "server-only";
import { cookies } from "next/headers";
import type { EquipmentModule } from "#modules/equipment/equipment.public-api";
import { equipmentRoutes } from "#modules/equipment/presentation/http/equipment.http";
import type { LoansModule } from "#modules/loans/loans.public-api";
import { loansRoutes } from "#modules/loans/presentation/http/loans.http";
import { actionFor } from "#shared/form/action";
import { doorOverHttp } from "#shared/nextjs-responses";

export type { EquipmentModule, EquipmentView } from "#modules/equipment/equipment.public-api";
export type { LoansModule, LoanView } from "#modules/loans/loans.public-api";

const session = async () => (await cookies()).get("session")?.value ?? "";
const server = { address: process.env.API_ADDRESS ?? "http://localhost:4000", headers: async () => ({ cookie: `session=${await session()}` }) };

export const equipmentModule = () => doorOverHttp<EquipmentModule>()(equipmentRoutes, server);
export const loansModule = () => doorOverHttp<LoansModule>()(loansRoutes, server);

/** Who is signed in, or null. */
export async function signedInPersonId(): Promise<string | null> {
  const token = await session();
  // Pretended: this believes whoever writes the cookie, as the server of the example does. A real app asks the server whose token it is.
  return token.startsWith("token-of-") ? token.slice("token-of-".length) : null;
}

export const signedInAction = actionFor(signedInPersonId);
```

- **The same functions, types and answers** as the module has. A new refusal in the module does not compile here until it has words. So keep both programs in one project, when you can choose.
- **A route with `openTo: "everyone"`** is asked without `headers`, so a query with `"use cache"` can use it.
- **`build` and `start`** belong to the server then, and those of the web app are `build:web` and `start:web`.

## An API of its own

`src/api/<subject>.api.ts` has a line for each request:

```ts
// src/api/loans.api.ts
import { z } from "zod";
import type { AskApi } from "#shared/nextjs-responses";

const loan = z.object({
  loanId: z.string(),
  equipmentName: z.string(),
  until: z.string(),
  status: z.enum(["open", "returned"]),
});

export type LoanView = z.infer<typeof loan>;
export type LoansModule = ReturnType<typeof loansApi>;

export function loansApi(ask: AskApi) {
  return {
    listLoans: () => ask("GET /loans", { gives: z.array(loan) }),
    borrowEquipment: (body: { readonly equipmentId: string; readonly from: string; readonly until: string }) =>
      ask("POST /loans", { body, gives: loan, refuses: ["equipment-is-taken", "period-is-too-long"] }),
    extendLoan: ({ loanId, until }: { readonly loanId: string; readonly until: string }) =>
      ask("PUT /loans/:loanId/until", { path: { loanId }, body: { until }, gives: loan, refuses: ["loan-is-unknown", "period-is-too-long"] }),
  };
}
```

```ts
// src/hosts/nextjs-lending.host.ts
import "server-only";
import { cookies } from "next/headers";
import { actionFor } from "#shared/form/action";
import { apiAt } from "#shared/nextjs-responses";
import { loansApi } from "../api/loans.api";

export type { LoansModule, LoanView } from "../api/loans.api";

/** The token of who is signed in, or null. */
export async function signedInToken(): Promise<string | null> {
  return (await cookies()).get("session")?.value ?? null;
}

const api = apiAt({
  address: process.env.API_ADDRESS ?? "http://localhost:4000",
  headers: async () => ({ authorization: `Bearer ${await signedInToken()}` }),
});

export const loansModule = () => loansApi(api);
export const signedInAction = actionFor(signedInToken);
```

- **`gives`** has only what the app shows. The answer is checked, so an API that has changed is an error in the log, and not a page with holes.
- **`refuses`** has the reasons that a person can do something about. The function gives a `Result` then, and `RefusalWords` works as with a module. Every other answer is an error.
- **An API that says no reason,** only a status or a sentence, gets one place that makes a reason of it: `apiAt({ …, reasonOf: ({ route, status }) => (route === "POST /customers" && status === 409 ? "email-is-taken" : "") })`.
- **`path`** fills `:loanId`, and **`query`** is what stands behind the question mark: `ask("GET /loans", { query: { status }, gives: z.array(loan) })`. Do not build an address with `${loanId}`: an id such as `../users/1` would lead to another one.
- **Who asks** the API knows from the token, so nobody passes the person on: a query says `if (isMissing(await signedInToken())) return null;` and then `loansModule().listLoans()`. `signedInAction` still asks first, so that nobody else costs a request.
- **A query with `"use cache"`** cannot read a cookie. What everybody may see is asked through a second `apiAt` with `headers: async () => ({})`.

## Both

- **When others change the data too,** such as a second app, do not keep it, or only for as long as an old answer does no harm: `cacheLife("minutes")` beside `cacheTag`.
- **`pnpm browser` needs the other program,** and `next build` too, when a page without parameters shows a list that is kept. Start it first.
- **Parts of a page that ask the same,** and its `generateMetadata`, send one request, and the next page asks again. So every part asks for what it needs itself.
- **A request that takes longer than 10 seconds** is an error, so that no page waits for ever. `mostMilliseconds` beside `address` changes that.
- The browser never talks to the other program: the token stays on the server.

---
name: arch-prisma
description: Use when a module of an architecture project gets its first tables in PostgreSQL or Prisma, when a table that has a migration changes, or when a query needs what no adapter of the project shows yet, such as a join, a total or raw SQL.
---

# Prisma and PostgreSQL

This skill says where things go, which way of reading to use, and how the tables of each module stay its own. `arch-application` says what a `change` promises; the contract, `docs/architecture/contract.md`, has the layout.

## 1. Connect

```bash
python3 <arch-core>/scripts/scaffold.py <project> --from arch-prisma
pnpm add @prisma/orm-postgres@8.0.1 pg
pnpm add -D prisma@8.0.1 @types/pg
pnpm exec prisma contract emit
docker compose -f compose.test-database.yaml up -d --wait
```

`pnpm check` needs the test server from now on. When there is another one, put its address into `.env` as `TEST_DATABASE_URL`; it must be allowed to create databases. Leave the `.ts` files that came with the template as they are: an address or a password in them would be committed. When pnpm writes a line about `esbuild` into `pnpm-workspace.yaml`, set it to `false`; nothing here needs that script. The template says `+postgres17` in `src/prisma/contract.prisma`: change it when the real server is older or newer.

**Prisma 8 is newer than what you remember,** and Prisma 7 examples do not work with it. Before the first query, read `node_modules/@prisma/orm-postgres/skills/prisma-8/SKILL.md`, and from its `references/` the file for the work at hand. That skill decides how Prisma is written; this one decides where it goes. Do not run `prisma orm init`: it lays out a project of its own. Each command says that the agent skills of Prisma are out of date; that needs nothing, because you read them there.

## 2. Tables belong to one module

Each module has one file, `src/prisma/<module>.prisma`, with one namespace of the same name (`gift_cards` for `gift-cards`). In PostgreSQL that is a schema, so two modules can both have a `Show`. The example is the box office of `arch-application`:

```prisma
// src/prisma/tickets.prisma
// use prisma-8

enum SaleStatus {
  @@type("pg/text@1")
  paying   = "paying"
  paid     = "paid"
  declined = "declined"
}

namespace tickets {
  model Show {
    id          String @id
    title       String
    seats       Int
    priceSatang BigInt(as: number)
    sales       Sale[]
  }

  model Sale {
    id          String     @id
    showId      String
    buyerId     String
    priceSatang BigInt(as: number)
    status      SaleStatus
    receipt     String?
    show        Show       @relation(fields: [showId], references: [id])

    @@index([showId, buyerId])
  }

  model Event {
    position BigInt(as: number) @id @default(autoincrement())
    content  Json
  }
}
```

- What belongs to another module is a plain id without a relation, such as `buyerId`. No query touches the tables of another module: ask its public API, once for the whole list and not once for each row. `src/prisma/module-tables.spec.ts` reports what crosses.
- Money and other large numbers are `BigInt(as: number)`. An `Int` ends at 2,147,483,647, which is about 21 million baht in satang.
- A text that is one of a few, such as a status, is an `enum`: the database refuses any other, and the row has the type that the domain expects. Prisma 8.0 wants it above the namespace, so its name must be free in the whole program: `SaleStatus`, not `Status`.
- The unpublished events are a table of the module, because they are saved with the change. `position` keeps their order, and `content` is the event as the domain made it, so a new kind needs no new table.

## 3. The store

`change` and `changeSale` run inside `aloneWith` from `src/prisma/database.ts`: one transaction, that waits for every other one with a name in common, also of another copy of the program. In it the store finds, asks the domain, and saves:

```typescript
// src/modules/tickets/infrastructure/prisma/sales.adapter.ts
import { isRejected, type Result } from "#shared/result";
import { allStoredAs, aloneWith, storedAs, type Database, type Transaction } from "../../../../prisma/database";
import type { SaleStore } from "../../application/tickets.ports";
import { STATUSES_THAT_TAKE_A_SEAT, type BuyerAtShow, type BuyerId, type PayingSale, type Sale, type SaleChange, type SaleId, type ShowId, type TicketsEvent } from "../../domain/sale.entity";

export function prismaSales(database: Database): SaleStore {
  const { Sale, Event } = database.orm.tickets;

  return {
    change: ({ showId, buyerId }, decide) =>
      aloneWith(database, [showId, buyerId], async (transaction) => save(transaction, decide(await buyerAtShow(transaction, showId, buyerId)))),
    changeSale: ({ id, showId, buyerId }, decide) =>
      aloneWith(database, [showId, buyerId], async (transaction) => save(transaction, decide(await saleOf(transaction, id)))),
    async unfinishedSales() {
      return allStoredAs<PayingSale>(await Sale.where({ status: "paying" }).all());
    },
    async unpublishedEvents() {
      const rows = await Event.orderBy((event) => event.position.asc()).all();
      return rows.map(({ position, content }) => ({ position, event: content as TicketsEvent }));
    },
    async markPublished({ position }) {
      await Event.where({ position }).deleteAll();
    },
  };
}

async function buyerAtShow(transaction: Transaction, showId: ShowId, buyerId: BuyerId): Promise<BuyerAtShow> {
  const { Show, Sale } = transaction.orm.tickets;
  const show = await Show.where({ id: showId }).first();
  const { seatsTaken } = await Sale.where({ showId }).where((sale) => sale.status.in(STATUSES_THAT_TAKE_A_SEAT)).aggregate((sales) => ({ seatsTaken: sales.count() }));
  const salesOfBuyer = allStoredAs<Sale>(await Sale.where({ showId, buyerId }).all());
  return { show, seatsTaken, salesOfBuyer };
}

async function saleOf(transaction: Transaction, id: SaleId): Promise<Sale> {
  return storedAs<Sale>(await transaction.orm.tickets.Sale.firstOrThrow({ id }));
}

async function save<Decision extends Result<SaleChange, string>>(transaction: Transaction, decision: Decision): Promise<Decision> {
  if (isRejected(decision)) return decision;
  const { sale, events } = decision.value;
  const { Sale, Event } = transaction.orm.tickets;
  const row = { receipt: null, ...sale };
  await Sale.upsert({ create: row, update: row });
  for (const event of events) await Event.create({ content: event });
  return decision;
}
```

- **Every thing that `about` names goes to `aloneWith`,** and everything that is read there hangs on one of them. A request that changes the same rows under other names does not wait, so `changeSale` takes the names of `change`, and not the id of the sale. What only narrows the search, such as a day, is no name.
- **It reads what can still change the answer,** such as the sales that hold a seat, and not all that the buyer has ever bought: the others wait for it, and the rows grow for years.
- Inside `aloneWith` use only `transaction`, never `database`: each one that waits keeps a connection, and when all are taken, a query outside the transaction waits for ever. Never catch an error there: after the first one PostgreSQL stores nothing, so `aloneWith` throws.
- **A thing is saved whole and read whole.** Its columns have the names of its fields. What only some kinds of it have stands in front with `null`, `{ receipt: null, ...sale }`, so that a thing which loses it also loses it in the table. `storedAs<Sale>(row)` gives it back, because only `save` writes these rows, and a field without a column that fits it does not compile. Do not copy field by field, and do not send a row, or what another module gives, through the `…From` functions again: a rule that becomes stricter would make old rows unreadable.
- **A list of one kind has it from its `where`:** `allStoredAs<Sale>(await Sale.where({ status: "paid" }).all()) as readonly PaidSale[]`. Nothing filters it again: behind a `.filter(isPaid)` no test sees that the `where` is gone.

## 4. Which way to read

| You read | Use |
|---|---|
| what a use case decides about | the ORM: `database.orm.<module>.<Table>` |
| things with their children, or with how many they have | the ORM with `include` |
| columns of two or more tables, a list for a screen, a total | the SQL builder with `innerJoin`, `outerLeftJoin`, `groupBy` |
| what the builder cannot say: `WITH`, `UNION`, a window function | raw SQL, and Zod checks the rows |

**A list reads all its tables of the module in one statement.** Never read the show first and its sales afterwards, and put them together in code: the two answers are from different moments. This also holds when the use case has to know whether the show exists. Start the join at the show with `outerLeftJoin`: no row means that there is no such show, and a row without a sale means that it has none yet. With thousands of rows, `include` took more than twice the time of a join.

A list for a screen has a port of its own beside the store, because it shows columns that no decision needs. The use case calls only this port, not the store as well. The port gives the rows as the query finds them, with a moment as a `Date`. The use case makes the view of each, and adds what a rule works out: `{ ...loan, dueAt: loan.dueAt.toISOString(), daysLeft: daysLeftOf(loan.dueAt, now) }`. So neither the port nor the query changes for a field that is worked out.

A number that a decision works out too, such as the seats that are left, comes from the same function of the domain, and the query brings what that function needs. `Show.include("sales", (sales) => sales.where((sale) => sale.status.in(STATUSES_THAT_TAKE_A_SEAT)).count())` gives each show with its number. One statement reads several kinds of children in this way, and none multiplies the others, as two joins do. Never write the set of statuses or a limit into the query: import it from the domain. Otherwise the rule stands twice, and only one of them is changed later.

A list that joins two tables:

```typescript
// add to src/modules/tickets/application/tickets.ports.ts
export type ListedSale = { readonly saleId: SaleId; readonly showTitle: string; readonly buyerId: BuyerId; readonly status: Sale["status"] };

/** Gives null when there is no such show, and an empty list when it has no sales yet. */
export type SaleLists = { salesOfShow(showId: ShowId): Promise<readonly ListedSale[] | null> };
```

```typescript
// src/modules/tickets/infrastructure/prisma/sale-lists.adapter.ts
import { isEmpty } from "#shared/words";
import type { Database } from "../../../../prisma/database";
import type { SaleLists } from "../../application/tickets.ports";
import type { Sale } from "../../domain/sale.entity";

export function prismaSaleLists(database: Database): SaleLists {
  const { Sale, Show } = database.sql.tickets;

  return {
    async salesOfShow(showId) {
      const rows = await database.query(
        Show.as("show")
          .outerLeftJoin(Sale.as("sale"), (field, is) => is.eq(field.sale.showId, field.show.id))
          .select((field) => ({ showTitle: field.show.title, saleId: field.sale.id, buyerId: field.sale.buyerId, status: field.sale.status }))
          .where((field, is) => is.eq(field.show.id, showId))
          .orderBy((field) => field.sale.id, { direction: "asc" })
          .build(),
      );
      if (isEmpty(rows)) return null;
      return rows.flatMap(({ showTitle, saleId, buyerId, status }) => {
        if (saleId === null) return [];
        if (buyerId === null || status === null) throw new Error(`The sale ${saleId} has no buyer or no status`);
        return [{ showTitle, saleId, buyerId, status: status as Sale["status"] }];
      });
    },
  };
}
```

Only the missing id says that there is no sale. For the builder every column of the other side can be `null`; a row is never left out because of another column.

The builder checks names and types when it compiles, so these rows need no Zod. It gives an `enum` as `string`: cast it, because the database has refused every other text. When the list needs names that another module owns, the use case takes the ids from this list and asks once, through a port that `infrastructure/<other module>/` provides.

Raw SQL is not checked by anyone: a wrong type gives a wrong value or `null`, without an error. So the adapter declares the columns and Zod checks every row (`pnpm add zod`). Values go in as `${value}`, never into the text. A JSON column is checked the same way.

```typescript
const RankedSale = z.object({ saleId: z.string(), place: z.coerce.number().int() });

const ranked = database.raw.sql`
  select "id" as "saleId", rank() over (order by "priceSatang" desc) as place
  from "tickets"."Sale" where "showId" = ${showId}`
  .returnsRow({ saleId: "pg/text@1", place: "pg/int8@1" })
  .build();
return z.array(RankedSale).parse(await database.query(ranked));
```

## 5. The host opens it once

The function of the host that runs the program takes the address, calls `openDatabase(url)`, gives the result to each adapter, and closes it when the program ends. Nothing opens a connection when a file is imported. `ping(database)` throws when it does not answer, for the health check of a server. `openDatabase(url, 20)` allows more than the 10 connections of one copy; all copies together must stay below the limit of the server.

## 6. Tests on the real database

The tests of the module run on PostgreSQL, through its door:

```typescript
// src/modules/tickets/tickets.public-api.spec.ts
import { randomUUID } from "node:crypto";
import { expect, it } from "vitest";
import { isAccepted } from "#shared/result";
import { freshDatabase } from "../../prisma/test-database";
import { cardPayments } from "./infrastructure/external/payments.adapter";
import { pretendedCards } from "./infrastructure/external/pretended-cards.adapter";
import { prismaSales } from "./infrastructure/prisma/sales.adapter";
import { createTickets } from "./tickets.public-api";

const fresh = freshDatabase();

async function boxOfficeWith(seats: number) {
  await fresh.database.orm.tickets.Show.create({ id: "opera", title: "Opera", seats, priceSatang: 10_000 });
  const cards = pretendedCards();
  const published: string[] = [];
  const tickets = createTickets({
    sales: prismaSales(fresh.database),
    payments: cardPayments(cards),
    listeners: { "seat-sold": async ({ buyerId }) => void published.push(buyerId) },
    ids: { nextSaleId: randomUUID },
  });
  return { tickets, cards, published };
}

it("sells the last seat to one of twenty who ask at once, and charges nobody else", async () => {
  const { tickets, cards } = await boxOfficeWith(1);
  const answers = await Promise.all(Array.from({ length: 20 }, (_, number) => tickets.buySeat({ showId: "opera", buyerId: `buyer-${number}` })));
  expect([answers.filter(isAccepted).length, cards.charged()]).toEqual([1, 1]);
});

it("sells one seat to a buyer who asks twenty times at once, and tells each sale once, in their order", async () => {
  const { tickets, cards, published } = await boxOfficeWith(5);
  await tickets.buySeat({ showId: "opera", buyerId: "ben" });
  const answers = await Promise.all(Array.from({ length: 20 }, () => tickets.buySeat({ showId: "opera", buyerId: "ann" })));
  await tickets.publishEvents();
  expect([answers.filter(isAccepted).length, cards.charged(), published]).toEqual([20, 2, ["ben", "ann"]]);
});

it("gives the seat to the next buyer when the card is declined", async () => {
  const { tickets, cards } = await boxOfficeWith(1);
  cards.now = "declines";
  expect(await tickets.buySeat({ showId: "opera", buyerId: "ann" })).toMatchObject({ reason: "payment-declined" });
  cards.now = "accepts";
  expect(await tickets.buySeat({ showId: "opera", buyerId: "ben" })).toMatchObject({ accepted: true });
});
```

What the queries find is shown beside the adapter, in one spec for the module and on one small world:

```typescript
// src/modules/tickets/infrastructure/prisma/sales.adapter.spec.ts
import { beforeEach, expect, it, vi } from "vitest";
import { reject } from "#shared/result";
import { freshDatabase } from "../../../../prisma/test-database";
import { prismaSaleLists } from "./sale-lists.adapter";
import { prismaSales } from "./sales.adapter";

const fresh = freshDatabase();
const opera = { id: "opera", title: "Opera", seats: 5, priceSatang: 10_000 };
const ann = { id: "ann", showId: "opera", buyerId: "ann", priceSatang: 10_000, status: "paying", receipt: null } as const;

beforeEach(async () => {
  const { Show, Sale } = fresh.database.orm.tickets;
  for (const id of ["circus", "opera", "ballet"]) await Show.create({ ...opera, id });
  await Sale.create(ann);
  await Sale.create({ ...ann, id: "ann-at-the-circus", showId: "circus", status: "paid" });
  await Sale.create({ ...ann, id: "ben-who-paid", buyerId: "ben", status: "paid" });
  await Sale.create({ ...ann, id: "carol-declined", buyerId: "carol", status: "declined" });
});

it("decides on the seats taken at this show, and on what this buyer has there", async () => {
  const decide = vi.fn(() => reject("only-looking"));
  await prismaSales(fresh.database).change({ showId: "opera", buyerId: "ann" }, decide);
  expect(decide).toHaveBeenCalledWith({ show: opera, seatsTaken: 2, salesOfBuyer: [ann] });
});

it("goes on with the sales that have no answer, and with no others", async () => {
  expect(await prismaSales(fresh.database).unfinishedSales()).toEqual([ann]);
});

it("lists the sales of a show in their order, and tells a quiet show from one that does not exist", async () => {
  const salesOf = async (showId: string) => (await prismaSaleLists(fresh.database).salesOfShow(showId))?.map(({ saleId }) => saleId);
  expect(await salesOf("opera")).toEqual(["ann", "ben-who-paid", "carol-declined"]);
  expect(await salesOf("ballet")).toEqual([]);
  expect(await salesOf("nowhere")).toBeUndefined();
});
```

- **Beside the row that a query has to find stands one for each of its conditions,** which fails only that one, and whose name says so. In a database with one show and one buyer, a query that has lost its `where` still gives the right answer. A `decide` that refuses shows what a `change` finds.

- `freshDatabase()` builds a database for this test file with the migrations, and drops it at the end. Every test begins with empty tables, so it stores what it needs, also what a migration has put in. A run that is stopped halfway leaves a database named `test_…` behind, which nothing reads. A test of the host gives it `fresh.url`.
- PostgreSQL promises no order without `orderBy`, but mostly gives the rows as they came in, so a forgotten one is found late. `fresh.database` turns such rows round. A list that comes back the wrong way in a test needs an `orderBy`. Two rows can have the same moment, so "who came first" is a number that only goes up: beside the `id`, `position BigInt(as: number) @unique @default(autoincrement())`.

## 7. The first migration, and every later one

The first: `pnpm exec prisma migration plan --name first`, after `contract emit`. Before you change a table that has one, read `references/change-a-table.md`: it says what happens to the rows that exist and to the copies of the program that still run. Commit the `.prisma` file, `contract.json`, `contract.d.ts` and `migrations/` together.

Run `db migrate`, `db update` or `db init` only on a database of your own tests, or on one that the user named for it. Never reset or drop a database that you did not create.

## The report

Say how to start the test server and which command brings a real database up to date (`pnpm exec prisma db migrate --no-advance-ref`, with the address in `DATABASE_URL` and not in the command, where the password would show), and list the migrations that you added, with what they do to rows that exist.

## When not to

- No table before a use case saves or reads it.
- No repository, base class or helper around Prisma besides `database.ts`. The adapter is the wrapper.
- A project on Prisma 7 stays there until the user asks for the move. This skill does not cover it.
- Reports across many modules need a design of their own: say so instead of joining their tables.

## Reporting problems with this skill

When a script, a check or a rule here is wrong or does not fit, note at once what happened and where. At the end, offer once to report the notes with the `report-skill-issue` skill, or list them in your report when it is not installed.

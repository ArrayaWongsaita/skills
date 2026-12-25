---
name: arch-prisma
description: Use when a module of an architecture project keeps its data in PostgreSQL or Prisma, when adding or changing tables, migrations or files in `infrastructure/prisma/` or `src/prisma/`, when a query reads several tables, or when a list needs a join, a total or raw SQL.
---

# Prisma and PostgreSQL

A module that works in memory gets a store in PostgreSQL behind the same port. Its domain and its use cases do not change for that. This skill says where things go, which way of reading to use, and how the tables of each module stay its own. `arch-application` says what a `save` promises; the contract, `docs/architecture/contract.md`, has the layout.

## 1. Connect

```bash
python3 <arch-core>/scripts/scaffold.py <project> --from arch-prisma
pnpm add @prisma/orm-postgres@8.0.1 pg
pnpm add -D prisma@8.0.1 @types/pg
pnpm exec prisma contract emit
docker compose -f compose.test-database.yaml up -d --wait
```

`pnpm check` needs the test server from now on. When there is another one, put its address into `.env` as `TEST_DATABASE_URL`; it must be allowed to create databases. Leave the `.ts` files that came with the template as they are: an address or a password in them would be committed. When pnpm writes a line about `esbuild` into `pnpm-workspace.yaml`, set it to `false`; nothing here needs that script. The template says `+postgres17` in `src/prisma/contract.prisma`: change it when the real server is older or newer.

**Prisma 8 is newer than what you remember,** and Prisma 7 examples do not work with it. Before the first query, read `node_modules/@prisma/orm-postgres/skills/prisma-8/SKILL.md`, and from its `references/` the file for the work at hand. That skill decides how Prisma is written; this one decides where it goes. Do not run `prisma orm init`: it lays out a project of its own.

## 2. Tables belong to one module

Each module has one file, `src/prisma/<module>.prisma`, with one namespace of the same name (`gift_cards` for `gift-cards`). In PostgreSQL that is a schema, so two modules can both have a `Show`. The example is the box office of `arch-application`:

```prisma
// src/prisma/tickets.prisma
// use prisma-8

namespace tickets {
  model Show {
    id          String @id
    title       String
    seatsLeft   Int
    priceSatang BigInt(as: number)
    version     Int
    sales       Sale[]
  }

  model Sale {
    id          String  @id
    showId      String
    buyerId     String
    priceSatang BigInt(as: number)
    status      String
    receipt     String?
    version     Int
    show        Show    @relation(fields: [showId], references: [id])

    @@index([showId, buyerId])
  }

  model SeatSoldEvent {
    position BigInt(as: number) @id @default(autoincrement())
    saleId   String             @unique
    showId   String
    buyerId  String
  }
}
```

- What belongs to another module is a plain id without a relation, such as `buyerId`. No query touches the tables of another module: ask its public API, once for the whole list and not once for each row. `src/prisma/module-tables.spec.ts` reports what crosses.
- Money and other large numbers are `BigInt(as: number)`. An `Int` ends at 2,147,483,647, which is about 21 million baht in satang, and the store in memory does not show that.
- The unpublished events are a table of the module, because they are saved with the change. `position` keeps their order, which a table alone does not. When one sale can have events of several kinds, the unique key is the name of the event and `saleId` together; otherwise the second event refuses the save.
- What makes two requests the same gets a unique key when no guard protects it. The use case then reads by that key first: without it, the second request is told `changed-meanwhile` each time it asks.

## 3. The store

`src/prisma/database.ts` has the three parts that every store needs. `savedWhole` runs the save in one transaction and answers `changed-meanwhile` when someone else was faster: a version that is gone, a unique key that is taken, a transaction that PostgreSQL stopped. Any other error is thrown, because nobody else changed anything.

```typescript
// src/modules/tickets/infrastructure/prisma/sales.adapter.ts
import { assertChanged, savedWhole, type Database } from "../../../../prisma/database";
import type { Sales } from "../../application/tickets.ports";
import { isPaid, isPaying, type PaidSale, type PayingSale, type ReceiptNumber, type Sale, type SeatSold, type Show } from "../../domain/sale.entity";

type ShowRow = { readonly id: string; readonly seatsLeft: number; readonly priceSatang: number; readonly version: number };
type SaleRow = { readonly id: string; readonly showId: string; readonly buyerId: string; readonly priceSatang: number; readonly status: string; readonly receipt: string | null; readonly version: number };
type EventRow = { readonly saleId: string; readonly showId: string; readonly buyerId: string };

export function prismaSales(database: Database): Sales {
  const { Show, Sale, SeatSoldEvent } = database.orm.tickets;

  return {
    async showOf(showId) {
      const row = await Show.where({ id: showId }).first();
      return row === null ? null : showFrom(row);
    },
    async showOfSale(sale) {
      const row = await Show.where({ id: sale.showId }).first();
      if (row === null) throw new Error(`The show of sale ${sale.id} is gone`);
      return showFrom(row);
    },
    async saleOf(saleId) {
      const row = await Sale.where({ id: saleId }).first();
      return row === null ? null : saleFrom(row);
    },
    async saleOfBuyer(showId, buyerId) {
      const rows = await Sale.where({ showId, buyerId }).all();
      return rows.map(saleFrom).find(isOpen) ?? null;
    },
    save: ({ sale, shows, events }) =>
      savedWhole(database, async (transaction) => {
        const { Show, Sale, SeatSoldEvent } = transaction.orm.tickets;
        for (const { id, version, seatsLeft, priceSatang } of shows) {
          assertChanged(await Show.where({ id, version }).updateAndCount({ seatsLeft, priceSatang, version: version + 1 }));
        }
        const { version } = sale;
        const row = { ...sale, receipt: isPaid(sale) ? sale.receipt : null, version: version + 1 };
        if (version === 0) await Sale.create(row);
        else assertChanged(await Sale.where({ id: sale.id, version }).updateAndCount(row));
        for (const { saleId, showId, buyerId } of events) await SeatSoldEvent.create({ saleId, showId, buyerId });
        return { ...sale, version: version + 1 };
      }),
    async unfinishedSales() {
      const rows = await Sale.where({ status: "paying" }).all();
      return rows.map(saleFrom).filter(isPaying);
    },
    async unpublishedEvents() {
      const rows = await SeatSoldEvent.orderBy((event) => event.position.asc()).all();
      return rows.map(eventFrom);
    },
    async markPublished({ saleId }) {
      await SeatSoldEvent.where({ saleId }).deleteAll();
    },
  };
}

function showFrom({ id, seatsLeft, priceSatang, version }: ShowRow): Show {
  return { id: id as Show["id"], seatsLeft, priceSatang, version };
}

function saleFrom({ id, showId, buyerId, priceSatang, status, receipt, version }: SaleRow): Sale {
  const sale = { id: id as Sale["id"], showId: showId as Sale["showId"], buyerId: buyerId as Sale["buyerId"], priceSatang, version };
  const known = saleStatusFrom(status, id);
  if (known !== "paid") return { ...sale, status: known };
  if (receipt === null) throw new Error(`The sale ${id} is paid and has no receipt`);
  return { ...sale, status: known, receipt: receipt as ReceiptNumber };
}

export function saleStatusFrom(status: string, saleId: string): Sale["status"] {
  if (status === "paying" || status === "paid" || status === "declined") return status;
  throw new Error(`The sale ${saleId} is stored with the status ${status}`);
}

function eventFrom({ saleId, showId, buyerId }: EventRow): SeatSold {
  return { name: "seat-sold", saleId: saleId as SeatSold["saleId"], showId: showId as SeatSold["showId"], buyerId: buyerId as SeatSold["buyerId"] };
}

function isOpen(sale: Sale): sale is PayingSale | PaidSale {
  return isPaying(sale) || isPaid(sale);
}
```

- Every update has `id` and `version` in its `where`, and its count goes through `assertChanged`. Write the guard first.
- Inside `savedWhole` use only `transaction`, never `database`, and call nothing outside. Never catch an error there: after the first one PostgreSQL stores nothing of the transaction, so `savedWhole` throws. To leave out a row that exists, look for it first.
- A row becomes a domain type in one function for each type, field by field. A value that the domain does not know is an error, not a cast. When the domain has a function that makes the value, such as `feeFrom`, use it.
- A column that the domain does not have, such as `title`, is left alone by `save`.

## 4. Which way to read

| You read | Use |
|---|---|
| what a use case decides about | the ORM: `database.orm.<module>.<Table>` |
| one thing with its few children | the ORM with `include` |
| columns of two or more tables, a list for a screen, a total | the SQL builder with `innerJoin`, `outerLeftJoin`, `groupBy` |
| what the builder cannot say: `WITH`, `UNION`, a window function | raw SQL, and Zod checks the rows |

**A list reads all its tables of the module in one statement.** Never read the show first and its sales afterwards, and put them together in code: the two answers are from different moments. This also holds when the use case has to know whether the show exists. Start the join at the show with `outerLeftJoin`: no row means that there is no such show, and a row without a sale means that it has none yet. With thousands of rows, `include` took more than twice the time of a join.

A list for a screen has a port of its own beside the store, because it shows columns that no decision needs. The use case calls only this port, not the store as well:

```typescript
// add to src/modules/tickets/application/tickets.ports.ts
export type ListedSale = { readonly saleId: string; readonly showTitle: string; readonly buyerId: string; readonly status: Sale["status"] };

/** Gives null when there is no such show, and an empty list when it has no sales yet. */
export type SaleLists = { salesOfShow(showId: ShowId): Promise<readonly ListedSale[] | null> };
```

```typescript
// src/modules/tickets/infrastructure/prisma/sale-lists.adapter.ts
import { isEmpty } from "#shared/words";
import type { Database } from "../../../../prisma/database";
import type { SaleLists } from "../../application/tickets.ports";
import { saleStatusFrom } from "./sales.adapter";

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
        return [{ showTitle, saleId, buyerId, status: saleStatusFrom(status, saleId) }];
      });
    },
  };
}
```

Only the missing id says that there is no sale. For the builder every column of the other side can be `null`; a row is never left out because of another column.

The builder checks names and types when it compiles, so these rows need no Zod. A text that means one of a few values, such as the status, goes through the same check as in the store. The store in memory gets the same port, for the fast tests. When the list needs names that another module owns, the use case takes the ids from this list and asks once, through a port that `infrastructure/<other module>/` provides.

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

In `src/hosts/<system>.modules.ts`, `openDatabase(url)` stands where the stores are opened, and each adapter gets the result. Nothing opens a connection when a file is imported. The host takes the address as an argument or from `DATABASE_URL`, and closes the database when the program ends. `openDatabase(url, 20)` allows more than the 10 connections of one copy; all copies together must stay below the limit of the server.

## 6. Tests on the real database

What every store must do is a function in `infrastructure/`, and the test of each adapter calls it. So memory and PostgreSQL cannot drift apart:

```typescript
// src/modules/tickets/infrastructure/sales.contract.ts
import { expect, it } from "vitest";
import { isAccepted } from "#shared/result";
import type { Sales } from "../application/tickets.ports";
import { salePaid, saleStarted, type ReceiptNumber, type Show } from "../domain/sale.entity";

/** `salesWith` gives a store that has these shows. */
export function salesContract(salesWith: (shows: readonly Show[]) => Promise<Sales>): void {
  const showNamed = (id: string) => ({ id, seatsLeft: 5, priceSatang: 10_000, version: 0 }) as Show;
  const startedFor = (show: Show, id: string) => {
    const started = saleStarted({ id, showId: show.id, buyerId: `buyer-of-${id}` } as never, show);
    if (!isAccepted(started)) throw new Error(started.reason);
    return started.value;
  };

  it("lets one of many simultaneous changes win, and stores nothing of the others", async () => {
    const show = showNamed("crowded");
    const sales = await salesWith([show]);
    const results = await Promise.all(["a", "b", "c", "d"].map((id) => sales.save(startedFor(show, id))));
    expect(results.filter(isAccepted)).toHaveLength(1);
    expect(await sales.unfinishedSales()).toHaveLength(1);
    expect(await sales.showOf(show.id)).toMatchObject({ seatsLeft: 4, version: 1 });
  });

  it("keeps the event of a paid sale until it is published", async () => {
    const show = showNamed("paid");
    const sales = await salesWith([show]);
    const saved = await sales.save(startedFor(show, "sold"));
    if (!isAccepted(saved)) throw new Error(saved.reason);
    const change = salePaid(saved.value, "receipt" as ReceiptNumber);
    expect(await sales.save(change)).toMatchObject({ accepted: true, value: { status: "paid", version: 2 } });
    expect(await sales.save(change)).toMatchObject({ accepted: false, reason: "changed-meanwhile" });
    expect(await sales.unpublishedEvents()).toEqual(change.events);
    await sales.markPublished(change.events[0]!);
    expect(await sales.unpublishedEvents()).toEqual([]);
  });

  it("gives the events in the order in which they happened", async () => {
    const show = showNamed("ordered");
    const sales = await salesWith([show]);
    for (const id of ["first", "second", "third"]) {
      const saved = await sales.save(startedFor((await sales.showOf(show.id))!, id));
      if (!isAccepted(saved)) throw new Error(saved.reason);
      await sales.save(salePaid(saved.value, `receipt-${id}` as ReceiptNumber));
    }
    expect((await sales.unpublishedEvents()).map(({ saleId }) => saleId)).toEqual(["first", "second", "third"]);
  });
}
```

```typescript
// src/modules/tickets/infrastructure/prisma/sales.adapter.spec.ts
import { all } from "@prisma/orm-postgres/orm-client";
import { freshDatabase } from "../../../../prisma/test-database";
import { salesContract } from "../sales.contract";
import { prismaSales } from "./sales.adapter";

const fresh = freshDatabase();

salesContract(async (shows) => {
  const { Show, Sale, SeatSoldEvent } = fresh.database.orm.tickets;
  for (const table of [SeatSoldEvent, Sale, Show]) await table.where(all()).deleteAll();
  for (const show of shows) await Show.create({ ...show, title: `The ${show.id}` });
  return prismaSales(fresh.database);
});
```

```typescript
// src/modules/tickets/infrastructure/in-memory/sales.adapter.spec.ts
import { salesContract } from "../sales.contract";
import { inMemorySales } from "./sales.adapter";

salesContract(async (shows) => inMemorySales(shows));
```

- `freshDatabase()` builds a database for this test file with the migrations, and drops it at the end. A run that is stopped halfway leaves one named `test_…` behind, which nothing reads. A test of the host gives it `fresh.url`.
- On a real database nobody knows which of two requests wins. Count: one accepted, one charge, one seat less. Do not expect the first one to win, or an id that the winner has made.
- Run the clash tests of `arch-application` through the public API on `prismaSales` too, with more requests at once than there are seats.
- Test a list with rows, one without rows, and one of something that does not exist.

## 7. Change a table

1. Change `src/prisma/<module>.prisma`, then `pnpm exec prisma contract emit`.
2. The first migration: `pnpm exec prisma migration plan --name <what-changes>`. Every later one also says where it starts: `--from <the newest folder in migrations/app>`. When Prisma offers `--from @empty`, do not take it: that plans all tables again. The tests still pass with it, because their databases are new, and the real one refuses it.
3. Say what happens to the rows that exist. The tests do not show a mistake here, because their tables are empty.
   - A new column that must have a value: add `--backfill <Table>.<column>`, and write the value as below. Without it, the migration fails on a table with rows.
   - A new name: add `--rename <Table>.<old>:<Table>.<new>`. Otherwise the old column is dropped with its data.
   - Copies of the old version that still run: they go on when a column is added that may be empty, with the warning `CONTRACT.SIGNATURE_MISMATCH`. They break when a column is renamed or dropped, and their inserts break when a new column must have a value. Then either all copies stop before the migration, or it takes two releases: add first, remove later. Say in the report which one you chose, and the order of the steps.
4. Read the SQL in the new folder, and test it on rows as they are now, as below.
5. `pnpm check`, then commit the `.prisma` file, `contract.json`, `contract.d.ts` and `migrations/` together.

`--backfill` leaves two gaps in `migration.ts` of the new folder. Add the first line above the class, with the imports `postgres` from `@prisma/orm-postgres/runtime` and `contractFromJson` from `@prisma/orm-postgres/static`. `check` finds a row that still needs a value and `run` fills them all. Then `node migrations/app/<folder>/migration.ts` writes the SQL.

```typescript
const { sql } = postgres({ contract: contractFromJson<End>(endContract) });
// …
check: () => sql.tickets.Show.select("id").where((show, is) => is.eq(show.hall, null)).limit(1),
// …
run: () => sql.tickets.Show.update({ hall: "main" }).where((show, is) => is.eq(show.hall, null)),
```

The test stays right when more migrations follow, because it names its two folders. It writes the old rows with SQL, because the types know only the new tables:

```typescript
// src/prisma/migrations.spec.ts
import { expect, it } from "vitest";
import { freshDatabase } from "./test-database";

const beforeHalls = freshDatabase("20260301T0900_first");

it("puts the shows that exist into the main hall and keeps the rest of them", async () => {
  const { database, migrateTo } = beforeHalls;
  await database.execute(database.raw.sql`insert into "tickets"."Show" ("id", "title", "seatsLeft", "priceSatang", "version") values ('old', 'Old', 5, 100, 3)`.affectedCount().build());
  await migrateTo("20260415T1030_hall");
  const shows = database.raw.sql`select "title", "hall", "version" from "tickets"."Show"`.returnsRow({ title: "pg/text@1", hall: "pg/text@1", version: "pg/int4@1" }).build();
  expect(await database.query(shows)).toEqual([{ title: "Old", hall: "main", version: 3 }]);
});
```

Never change a migration that a real database has already run. Run `db migrate`, `db update` or `db init` only on a database of your own tests, or on one that the user named for it. Never reset or drop a database that you did not create.

## The report

Say how to start the test server and which command brings a real database up to date (`pnpm exec prisma db migrate --no-advance-ref`, with the address in `DATABASE_URL` and not in the command, where the password would show), and list the migrations that you added, with what they do to rows that exist.

## When not to

- No table before a use case saves or reads it.
- No repository, base class or helper around Prisma besides `database.ts`. The adapter is the wrapper.
- A project on Prisma 7 stays there until the user asks for the move. This skill does not cover it.
- Reports across many modules need a design of their own: say so instead of joining their tables.

## Reporting problems with this skill

When something in this skill goes wrong or does not fit (a command that changed, a message from the check that was wrong, a rule that did not fit real code), add one line to a list you keep in the conversation as soon as you see it:

`- <bug|improvement|docs> · <what happened> · <where: the message or rule> · <stage>`

On resume, read the list first. At the end of the run, if any line has no ` → ` mark yet, offer once to report them with the `report-skill-issue` skill, or at once if a problem stops the run. Then mark each line the offer covered: ` → <issue URL>` once reported, or ` → not reported (<date>)` if the user declined or dropped it. A marked line is never offered again. If `report-skill-issue` is not installed, list the unmarked lines in your final report instead.

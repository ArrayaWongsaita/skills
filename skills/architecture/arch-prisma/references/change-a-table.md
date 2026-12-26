# Change a table

1. Change `src/prisma/<module>.prisma`, then `pnpm exec prisma contract emit`.
2. `pnpm exec prisma migration plan --name <what-changes> --from <the newest folder in migrations/app>`. When Prisma offers `--from @empty`, do not take it: that plans all tables again. The tests still pass with it, because their databases are new, and the real one refuses it.
3. Say what happens to the rows that exist. The tests do not show a mistake here, because their tables are empty.
   - A new column that must have a value: with a default in the schema, such as `hall String @default("main")`, the rows that exist get it too, and a copy of the old version can still insert. When the value depends on the row, plan with `--backfill <Table>.<column>`, and fill the two gaps in `migration.ts` as Prisma's `references/migrations.md` shows under *Fill a placeholder*. With neither, the migration fails on a table with rows.
   - A new column that may be empty: the rows that exist get `null`. When that would say something wrong about them, such as a sale that was given back by nobody, fill them in the same migration, as the same file shows under *Data changes go in a data transform*.
   - A new name: add `--rename <Table>.<old>:<Table>.<new>`. Otherwise the old column is dropped with its data.
   - Copies of the old version that still run: they go on when a column is added that may be empty or has a default, with the warning `CONTRACT.SIGNATURE_MISMATCH`. They break when a column is renamed or dropped, and their inserts break when a new column must have a value and has no default. Then either all copies stop before the migration, or it takes two releases: add first, remove later. Say in the report which one you chose, and the order of the steps.
4. After every edit of `migration.ts` run it: `node migrations/app/<folder>/migration.ts`. Prisma runs the `ops.json` that this writes, and does not tell when it is older. Then read the SQL in the new folder. When the migration works out values for the rows that exist, test it on such rows, as below. Then `pnpm check`.

The test of such a migration stays right when more of them follow, because it names its two folders. It writes the old rows with SQL, because the types know only the new tables:

```typescript
// src/prisma/migrations.spec.ts
import { expect, it } from "vitest";
import { freshDatabase } from "./test-database";

const beforeHalls = freshDatabase("20260301T0900_first");

it("puts the shows that exist into the main hall and keeps the rest of them", async () => {
  const { database, migrateTo } = beforeHalls;
  await database.execute(database.raw.sql`insert into "tickets"."Show" ("id", "title", "seats", "priceSatang") values ('old', 'Old', 5, 100)`.affectedCount().build());
  await migrateTo("20260415T1030_hall");
  const shows = database.raw.sql`select "title", "hall", "seats" from "tickets"."Show"`.returnsRow({ title: "pg/text@1", hall: "pg/text@1", seats: "pg/int4@1" }).build();
  expect(await database.query(shows)).toEqual([{ title: "Old", hall: "main", seats: 5 }]);
});
```

Never change a migration that a real database has already run.

# `arch-prisma`: design

- Date: 2026-12-25
- Status: Design and plan approved by the owner on 2026-12-25. See "Changes made while building".
- Size: one stack skill with a template. First of `arch-prisma`, `arch-nestjs`, `arch-nextjs`.

## Intent

A module that works in memory gets a PostgreSQL store behind the same port, and keeps every promise that `arch-application` makes. A read over two tables is one join in the database, not two selects put together in the application.

## What was measured

PostgreSQL 17, Node 26, one machine, on 2026-12-25. The statements come from the server's log for Prisma 7 and from `db.toSql` for Prisma 8.

| Orders with the name of their customer | SQL | 20 rows | 20,000 rows |
|---|---|---|---|
| Prisma 7, default | two `SELECT`s, put together in the application | 0.8 ms | 38 ms |
| Prisma 7 with the preview feature `relationJoins` | one, `LEFT JOIN LATERAL` | 0.5 ms | 23 ms |
| Prisma 8, `include` | one, with a subquery for each row | 0.6 ms | 90 ms |
| Prisma 8, SQL builder | one, `INNER JOIN` | 0.5 ms | 38 ms |
| Prisma 8, raw SQL | one, as written | 0.5 ms | 38 ms |

| Tried with Prisma 8.0.1 | Result |
|---|---|
| A wrong column or type in the SQL builder | does not compile |
| Raw SQL whose declared types are wrong | text declared as a number arrives as `null`, a number declared as text arrives as text, and `null` arrives in a column declared without it. Only a missing column is an error |
| The `arch-application` example on a Prisma store | the contract needs no change. One seat and one charge in 400 of 400 double purchases |
| The same store without its check of the version | 4 of the 9 tests of the example fail |
| Twenty simultaneous changes of one show | one is accepted, and nothing of the other 19 is stored |
| A relation to a table of another module | Prisma accepts it, so a check of our own has to refuse it |
| A changed schema without a migration | tests on a migrated database fail |

The first version of the test on the database was unstable: it expected the first of two simultaneous requests to win. In 47 of 400 rounds the second one won.

## Goals

1. The store keeps `arch-application`'s promises on PostgreSQL: one save, versions, `changed-meanwhile`, events saved with the change.
2. A read over several tables is one statement, and its result has checked types.
3. No table, relation or query crosses from one module to another. A check reports it.
4. One set of store tests runs against memory and against PostgreSQL.
5. The skill stays right when Prisma changes its syntax.

## Non-goals

- Prisma's syntax. Its own skill `prisma-8` ships with the packages and follows their version.
- Prisma 7, other databases, hosting, connection poolers, backups.
- Moving an existing Prisma 7 project.
- Joins across modules, reporting databases.

## Approaches

| | For | Against |
|---|---|---|
| **A. A lane for each kind of read** (approved) | a real join where rows are flat, and compile-time types | three ways to know |
| B. The ORM for everything | one way | `include` was the slowest for many rows; no grouping across tables in one flat row |
| C. SQL and Zod for everything | one way that everybody knows | a wrong column shows only when the query runs, and each shape is written twice |

| Work | Lane |
|---|---|
| Load and save what a use case decides about | ORM, with `version` in the `where` of every update |
| One thing with its few children | ORM `include` |
| A view of two or more tables, a list, a total | SQL builder: `innerJoin`, `outerLeftJoin`, `groupBy` |
| `WITH`, `UNION`, window functions | raw SQL, and Zod checks the rows in the adapter |

A JSON column is also checked with Zod, because the database does not know its shape.

## The layout

```
src/prisma/
  contract.prisma            capabilities only
  <module>.prisma            namespace <module> { … }, one for each module
  contract.json, contract.d.ts   written by `prisma contract emit`, committed
  database.ts                openDatabase(url), savedWhole(…), assertChanged(…)
  test-database.ts           freshDatabase(): a migrated database for one test file
  module-tables.spec.ts      the checks of goal 3, and that the emitted files are current
src/modules/<module>/infrastructure/
  <port>.contract.ts         the store tests as a function
  prisma/<port>.adapter.ts   the store
migrations/                  written by Prisma, committed
prisma.config.ts
compose.test-database.yaml   PostgreSQL 17 for the tests, on 127.0.0.1 only
architecture/stacks/prisma.json
```

- A namespace is a PostgreSQL schema, so two modules may both have a table `Show`. A module name with a hyphen gets an underscore.
- A table refers to another module by a plain id column, without a relation.
- The host calls `openDatabase` once and hands the result to the adapters. Nothing opens a connection when a file is imported.

## What the skill says

1. **Read `prisma-8` for syntax.** Run `prisma skills sync` first. What an agent remembers about Prisma is about older versions.
2. **From the port to the tables.** Tables follow what `save` changes together, not the screens. Unique keys follow the natural keys of the use case.
3. **One save, one transaction.** Every update has `id` and `version` in its `where`, and exactly one row must change. `savedWhole` turns a lost race, a taken unique key (`23505`) and a stopped transaction (`40001`, `40P01`) into `changed-meanwhile`. Every other error goes on. No call to the outside inside a transaction, and no hidden retry.
4. **A refusal inside the transaction has to throw.** A returned refusal would commit the half that is already written.
5. **The lane table,** with one join as its example.
6. **Rows become domain types in the adapter,** in one function for each type. A status that the domain does not know is an error, not a cast.
7. **Data of another module** comes through its public API. A list that needs it collects the ids and asks once, not once for each row.
8. **Tests.** The `.contract` runs against memory and PostgreSQL. A test on a real database never says which of two requests wins, only how many do.
9. **Schema changes.** Emit, `migration plan`, read the SQL, commit all of it. Agents never reset a database, and never run `db update` or `db migrate` on one that the user did not name.
10. **When not to.** No tables before a use case needs them, and no repository class around Prisma.

## Testing

1. In pytest, without a database: the example in `SKILL.md` and the template are compiled, linted and pass the import and name checks. A relation and a query across modules are planted, and the checks report them.
2. With Docker: the store tests and the tests of the `arch-application` example run on PostgreSQL. Each safeguard is removed once, and the tests have to notice. Without Docker these are skipped with that reason, and the pull request says whether they ran.
3. Eight paid runs, four with OpenCode and four with Vibe: two without the skill, four with it, two on the final text. All start from the same finished module in memory. The task is a PostgreSQL store, a list over two tables of the module, and a name that belongs to another module.
4. Probes on each result: twenty simultaneous requests, a write that breaks halfway, the statements in the server's log, a planted unknown status, an event after a crash.
5. One fresh reviewer before the last two runs.

## Calls made by the designer, for the owner to check

1. **The folder is `src/prisma/`, not `prisma/` in the root.** It is the same idea, one folder with one file for each module. The checkers read only `src/`, and the code that opens the database has to live there. Two folders named `prisma` would be the alternative.
2. **`pnpm check` needs the test database** once a project uses this skill, and fails with the command that starts it. A skipped test would look like a passed one.
3. **The versions are pinned to 8.0.1.** That release is three days old. A new version is tried in the tests first.
4. **`zod` is installed only when a module needs raw SQL or a JSON column.**
5. **Tests build their database with the migrations,** so a forgotten migration fails before it reaches production.

## Changes made while building

- **The promises needed no teaching.** Both runs without the skill kept all of them on PostgreSQL. Neither used a join, and neither gave a module its own tables. The skill is mostly about those two and the layout.
- **`savedWhole` takes a function that returns what was saved,** not a result. So a refusal cannot be returned from inside the transaction, where it would commit what is already written. It can only be thrown.
- **`freshDatabase()` registers its own start and end** in the test file, so no test can forget to drop its database.
- **The skill points to Prisma's skill inside the installed package.** `prisma skills sync` writes three skills into four agent folders of the project; that is left to the user.
- **`module-tables.spec.ts` also looks for imports of Prisma outside its folders,** because dependency-cruiser cannot resolve packages that only have `exports`. The rule of `arch-core` should learn that in a change of its own.
- A contract without tables can be emitted, so a new project passes the check before its first table.
- **A list starts its join at the parent.** Two of the first four runs read the course first, to know whether it exists. An outer join answers both questions in one statement. The example also checks the status, because two runs copied that it did not.
- **After the review:** a later migration names its start (`--from`), and never `@empty`; `savedWhole` runs one more statement before COMMIT, because PostgreSQL does not tell that an error which was caught has undone everything; events have a position; money is `BigInt(as: number)`; a test file opens at most five connections; and `module-tables.spec.ts` sees the ORM and the builder under another name.
- **A migration is tested on rows as they were:** `freshDatabase(folder)` and `migrateTo(folder)`.
- **Old copies of a program** only warn when the contract is newer, and go on as long as their columns are there. Tried with 8.0.1.
- **Sixteen paid runs were allowed instead of eight,** for a second task: changing a table that has rows. Fourteen were used.

## Limits

One machine and small tables; a slow network makes two selects cost more than here. Prisma gives no official guide for tests on Prisma 8 that was found, so `freshDatabase` is our own. Few runs show that the skill can be followed, not how often. The gap that `arch-application` records, an outside step that does not remember a refusal, is not closed by a database.

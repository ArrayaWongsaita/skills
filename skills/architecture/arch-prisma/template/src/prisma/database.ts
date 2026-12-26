import postgres from "@prisma/orm-postgres/runtime";
import { contractFromJson } from "@prisma/orm-postgres/static";
import type pg from "pg";
import { isAccepted, type Result } from "#shared/result";
import type { Together } from "#shared/together";
import type { Contract } from "./contract.d";
import contractJson from "./contract.json" with { type: "json" };

export type Database = ReturnType<typeof openDatabase>;
export type Transaction = Parameters<Parameters<Database["transaction"]>[0]>[0];

/** Connects at the first query. A host calls this once and passes the result to the adapters. */
export function openDatabase(url: string, mostConnections = 10) {
  return databaseThrough({ url, poolOptions: { max: mostConnections } });
}

/** With `pg`, the connections belong to the caller, who also closes them. */
export function databaseThrough(connections: { readonly url: string; readonly poolOptions: { readonly max: number } } | { readonly pg: pg.Pool }) {
  return postgres({ contract: contractFromJson<Contract>(contractJson), ...connections });
}

/** Throws when the database does not answer. */
export async function ping(database: Database): Promise<void> {
  await database.execute(database.raw.sql`select 1`.affectedCount().build());
}

/** Hands out what `partsOn` builds on one transaction. When the work refuses or throws, nothing of it is stored. */
export function allOrNothing<Parts>(source: Database | Transaction, partsOn: (transaction: Transaction) => Parts): Together<Parts> {
  return async <Answer extends Result<unknown, string>>(work: (parts: Parts) => Promise<Answer>) => {
    let refused: Answer | undefined;
    try {
      return await inTransaction(source, async (transaction) => {
        const answer = await work(partsOn(transaction));
        if (isAccepted(answer)) return answer;
        refused = answer;
        throw new Error("Refused, so nothing is stored");
      });
    } catch (error) {
      if (refused === undefined) throw error;
      return refused;
    }
  };
}

/**
 * Runs `work` in one transaction, or as a part of the one that it is given. Another call that has a name in common waits
 * until that has ended, also in another copy of the program. When `work` throws, nothing of it is stored.
 */
export async function aloneWith<Answer>(source: Database | Transaction, names: readonly string[], work: (transaction: Transaction) => Promise<Answer>): Promise<Answer> {
  return inTransaction(source, async (transaction) => {
    // Why: a machine that dies in the middle must not keep the names for hours.
    await run(transaction, transaction.raw.sql`select set_config('idle_in_transaction_session_timeout', '10s', true)`);
    // Why: everyone takes the names in the same order, so that no two wait for each other.
    for (const name of names.toSorted()) await run(transaction, transaction.raw.sql`select pg_advisory_xact_lock(hashtextextended(${name}, 0))`);
    const answer = await work(transaction);
    // Why: after an error that `work` has caught, PostgreSQL stores nothing, and COMMIT does not tell. The next statement does.
    await run(transaction, transaction.raw.sql`select 1`);
    return answer;
  });
}

/** Runs `work` in a transaction, or as a part of the one that it is given. It may run more than once, so it only stores. */
async function inTransaction<Answer>(source: Database | Transaction, work: (transaction: Transaction) => Promise<Answer>, triesLeft = 4): Promise<Answer> {
  try {
    return await source.transaction(work);
  } catch (error) {
    // Why: only the whole runs again. A part would still hold what the other one waits for.
    const isWhole = "close" in source;
    if (isDeadlock(error) && isWhole && triesLeft > 0) return inTransaction(source, work, triesLeft - 1);
    throw error;
  }
}

/** Of two that wait for each other, PostgreSQL ends one after a second. Nothing of that one is stored. */
function isDeadlock(error: unknown): boolean {
  return error instanceof Error && "sqlState" in error && error.sqlState === "40P01";
}

/** Gives back what `save` has written. A field of the thing without a column that fits it does not compile. */
export function storedAs<Thing>(row: RowOf<Thing>): Thing;
export function storedAs<Thing>(row: RowOf<Thing> | null): Thing | null;
export function storedAs<Thing>(row: RowOf<Thing> | null): Thing | null {
  return row as Thing | null;
}

export function allStoredAs<Thing>(rows: readonly RowOf<Thing>[]): readonly Thing[] {
  return rows as readonly Thing[];
}

/** A row has the fields of every kind of the thing: plain, and `null` where one kind has no such field. */
type RowOf<Thing> = { readonly [Name in FieldNames<Thing>]: ColumnOf<Thing, Name> };
type FieldNames<Thing> = Thing extends unknown ? keyof Thing : never;
type ColumnOf<Thing, Name> = Thing extends unknown ? (Name extends keyof Thing ? Plain<Thing[Name]> : null) : never;
type Plain<Value> = Value extends string ? string : Value extends number ? number : Value extends bigint | boolean | Date | null ? Value : Value extends readonly (infer Item)[] ? readonly Plain<Item>[] : RowOf<Value>;

async function run(transaction: Transaction, statement: ReturnType<Transaction["raw"]["sql"]>): Promise<void> {
  await transaction.execute(statement.affectedCount().build());
}

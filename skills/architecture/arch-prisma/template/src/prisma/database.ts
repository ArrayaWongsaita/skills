import postgres from "@prisma/orm-postgres/runtime";
import { contractFromJson } from "@prisma/orm-postgres/static";
import type pg from "pg";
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

/**
 * Runs `work` in one transaction. Another call that has a name in common waits until it has ended, also in another copy of
 * the program. When `work` throws, nothing of it is stored.
 */
export async function aloneWith<Answer>(database: Database, names: readonly string[], work: (transaction: Transaction) => Promise<Answer>): Promise<Answer> {
  return database.transaction(async (transaction) => {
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

async function run(transaction: Transaction, statement: ReturnType<Transaction["raw"]["sql"]>): Promise<void> {
  await transaction.execute(statement.affectedCount().build());
}

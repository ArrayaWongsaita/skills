import postgres from "@prisma/orm-postgres/runtime";
import { contractFromJson } from "@prisma/orm-postgres/static";
import { accept, reject, type Result } from "#shared/result";
import type { Contract } from "./contract.d";
import contractJson from "./contract.json" with { type: "json" };

export type Database = ReturnType<typeof openDatabase>;
export type Transaction = Parameters<Parameters<Database["transaction"]>[0]>[0];

/** Connects at the first query. A host calls this once and passes the result to the adapters. */
export function openDatabase(url: string, mostConnections = 10) {
  return postgres({ contract: contractFromJson<Contract>(contractJson), url, poolOptions: { max: mostConnections } });
}

// 23505: a unique key is taken. 40001 and 40P01: PostgreSQL stopped one of the transactions that wait for each other.
const SOMEONE_WAS_FASTER = ["23505", "40001", "40P01"];

class ChangedMeanwhile extends Error {}

/** Runs `save` in one transaction. When someone else was faster, nothing of it is stored. Every other error is thrown. */
export async function savedWhole<Saved>(database: Database, save: (transaction: Transaction) => Promise<Saved>): Promise<Result<Saved, "changed-meanwhile">> {
  try {
    return accept(
      await database.transaction(async (transaction) => {
        const saved = await save(transaction);
        await assertStillAlive(transaction);
        return saved;
      }),
    );
  } catch (error) {
    if (error instanceof ChangedMeanwhile || SOMEONE_WAS_FASTER.includes(sqlStateOf(error))) return reject("changed-meanwhile");
    throw error;
  }
}

/** Takes the count of an update with `id` and `version` in its `where`. Without a changed row, someone else was faster. */
export function assertChanged(changedRows: number): void {
  if (changedRows !== 1) throw new ChangedMeanwhile(`${changedRows} rows changed instead of 1`);
}

// Why: after an error that `save` has caught, PostgreSQL stores nothing, and COMMIT does not tell. The next statement does.
async function assertStillAlive(transaction: Transaction): Promise<void> {
  await transaction.execute(transaction.raw.sql`select 1`.affectedCount().build());
}

function sqlStateOf(error: unknown): string {
  if (!(error instanceof Error)) return "";
  if ("sqlState" in error && typeof error.sqlState === "string") return error.sqlState;
  return sqlStateOf(error.cause);
}

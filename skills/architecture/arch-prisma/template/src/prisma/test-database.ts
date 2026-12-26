import { execFile } from "node:child_process";
import { randomUUID } from "node:crypto";
import { existsSync, readFileSync } from "node:fs";
import { createRequire } from "node:module";
import { dirname, join } from "node:path";
import { parseEnv, promisify } from "node:util";
import pg from "pg";
import { afterAll, beforeAll, beforeEach } from "vitest";
import { databaseThrough, type Database } from "./database";

// Why: only this one value. A test must never know the DATABASE_URL that may stand beside it.
const fromFile = existsSync(".env") ? parseEnv(readFileSync(".env", "utf8"))["TEST_DATABASE_URL"] : undefined;
const SERVER = process.env["TEST_DATABASE_URL"] ?? fromFile ?? "postgresql://postgres:test@127.0.0.1:55432/postgres";

// Why: every test file has a pool of its own, and the server gives out a limited number of connections.
const FEW_CONNECTIONS = 5;

type FreshDatabase = {
  /** Read it inside a test. Of the rows that a query gives without ORDER BY the first comes last, because PostgreSQL promises no order. */
  readonly database: Database;
  readonly url: string;
  /** Runs the migrations up to and with this folder of migrations/app. */
  migrateTo(folder: string): Promise<void>;
};

/** Gives the test file that calls it a new database, whose tables are empty at the start of every test, and drops it afterwards. All migrations have run, or those up to and with `folder`. */
export function freshDatabase(folder?: string): FreshDatabase {
  const url = new URL(SERVER);
  url.pathname = `test_${randomUUID().replaceAll("-", "")}`;
  const name = url.pathname.slice(1);
  const migrate = (options: readonly string[]) => runPrisma(["db", "migrate", "--no-advance-ref", ...options], url.href);
  let database: Database | undefined;
  let pool: pg.Pool | undefined;

  // Why: a test that needs what an earlier one has stored fails as soon as it runs alone.
  const emptyTables = async () => {
    const tables = await pool?.query("select string_agg(format('%I.%I', schemaname, tablename), ', ') as names from pg_tables where schemaname not in ('pg_catalog', 'information_schema', 'prisma')");
    if (tables?.rows[0].names) await pool?.query(`truncate ${tables.rows[0].names} restart identity cascade`);
  };

  // Why: a pool opens them one by one, so of twenty requests at once the first would be done before the second begins.
  const openConnections = async () => {
    const clients = await Promise.all(Array.from({ length: FEW_CONNECTIONS }, () => pool?.connect()));
    for (const client of clients) client?.release();
  };

  beforeAll(async () => {
    await onServer(`create database ${name}`);
    await migrate(folder === undefined ? [] : ["--to", folder]);
    pool = new pg.Pool({ connectionString: url.href, max: FEW_CONNECTIONS });
    pool.on("connect", moveFirstRowToTheEnd);
    database = databaseThrough({ pg: pool });
  }, 60_000);

  beforeEach(emptyTables);
  beforeEach(openConnections);

  afterAll(async () => {
    await database?.close();
    await pool?.end();
    await onServer(`drop database if exists ${name} with (force)`);
  });

  return {
    url: url.href,
    migrateTo: (next) => migrate(["--to", next]),
    get database() {
      if (database === undefined) throw new Error("The database opens before the first test: read it inside a test");
      return database;
    },
  };
}

/** Without this, a list with a forgotten order passes every test, because the rows mostly come as they went in. */
function moveFirstRowToTheEnd(client: pg.PoolClient): void {
  const ask = client.query.bind(client) as (statement: string | pg.QueryConfig, ...more: unknown[]) => unknown;
  const query = (statement: string | pg.QueryConfig, ...more: unknown[]) => {
    const answer = ask(statement, ...more);
    const text = typeof statement === "string" ? statement : statement.text;
    if (!(answer instanceof Promise) || /order by/i.test(text)) return answer;
    // Why: the reverse would be right for a list that has the newest first.
    return answer.then((result: pg.QueryResult) => Object.assign(result, { rows: [...result.rows.slice(1), ...result.rows.slice(0, 1)] }));
  };
  Object.assign(client, { query });
}

/** Runs the command of Prisma that the project has installed. The address goes in as a variable, so no message shows its password. */
export async function runPrisma(command: readonly string[], databaseUrl = ""): Promise<void> {
  const packageFile = createRequire(import.meta.url).resolve("prisma/package.json");
  const { bin } = JSON.parse(readFileSync(packageFile, "utf8")) as { readonly bin: { readonly prisma: string } };
  await promisify(execFile)(process.execPath, [join(dirname(packageFile), bin.prisma), ...command], { env: { ...process.env, DATABASE_URL: databaseUrl } });
}

async function onServer(statement: string): Promise<void> {
  const client = new pg.Client({ connectionString: SERVER });
  try {
    await client.connect();
  } catch (error) {
    if (!(error instanceof Error && "code" in error && error.code === "ECONNREFUSED")) throw error;
    const { host } = new URL(SERVER);
    throw new Error(`No test server answers at ${host}. Start it with: docker compose -f compose.test-database.yaml up -d --wait\nOr set TEST_DATABASE_URL.`, { cause: error });
  }
  try {
    await client.query(statement);
  } finally {
    await client.end();
  }
}

import { execFile } from "node:child_process";
import { randomUUID } from "node:crypto";
import { existsSync } from "node:fs";
import { promisify } from "node:util";
import pg from "pg";
import { afterAll, beforeAll } from "vitest";
import { openDatabase, type Database } from "./database";

if (existsSync(".env")) process.loadEnvFile(".env");

const SERVER = process.env["TEST_DATABASE_URL"] ?? "postgresql://postgres:test@127.0.0.1:55432/postgres";

/** Gives the test file that calls it a new database, built by the migrations, and drops it afterwards. Read `database` inside a test. */
export function freshDatabase(): { readonly database: Database; readonly url: string } {
  const url = new URL(SERVER);
  url.pathname = `test_${randomUUID().replaceAll("-", "")}`;
  const name = url.pathname.slice(1);
  let database: Database | undefined;

  beforeAll(async () => {
    await onServer(`create database ${name}`);
    await promisify(execFile)("pnpm", ["exec", "prisma", "db", "migrate", "--db", url.href, "--no-advance-ref"]);
    database = openDatabase(url.href);
  }, 60_000);

  afterAll(async () => {
    await database?.close();
    await onServer(`drop database if exists ${name} with (force)`);
  });

  return {
    url: url.href,
    get database() {
      if (database === undefined) throw new Error("The database opens before the first test: read it inside a test");
      return database;
    },
  };
}

async function onServer(statement: string): Promise<void> {
  const client = new pg.Client({ connectionString: SERVER });
  try {
    await client.connect();
  } catch (error) {
    const { host } = new URL(SERVER);
    throw new Error(`No test server answers at ${host}. Start it with: docker compose -f compose.test-database.yaml up -d --wait\nOr set TEST_DATABASE_URL.`, { cause: error });
  }
  try {
    await client.query(statement);
  } finally {
    await client.end();
  }
}

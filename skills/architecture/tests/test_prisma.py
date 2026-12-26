"""The template and the example of arch-prisma, in a project made by scaffold.py.

The first half needs no database. The second half starts one PostgreSQL container of its own on a free port of 127.0.0.1 and
removes it again; without Docker it is skipped.
"""

import json
import os
import re
import shutil
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

import scaffold
from conftest import ARCH_DIR
from test_template_checks import APPLICATION_EXAMPLE, REST_OF_THE_APPLICATION_EXAMPLE, TICKETS

SKILL = ARCH_DIR / "arch-prisma"
TESTS = Path(__file__).parent
PACKAGES = TESTS / "prisma-project"
STORE = f"{TICKETS}/infrastructure/prisma/sales.adapter.ts"
LIST = f"{TICKETS}/infrastructure/prisma/sale-lists.adapter.ts"
TABLES = "src/prisma/tickets.prisma"
TABLE_CHECKS = "src/prisma/module-tables.spec.ts"


def example():
    """The code blocks of SKILL.md that start with a path; a block that starts with "add to <path>" goes to the end of that file."""
    text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    files = APPLICATION_EXAMPLE | REST_OF_THE_APPLICATION_EXAMPLE
    for add, path, code in re.findall(r"```\w+\n// (add to )?(src/\S+)\n(.*?)```", text, re.DOTALL):
        files[path] = files[path] + "\n" + code if add else code
    return files


def raw_sql_example():
    """The block with raw SQL stands inside a function, so it has no path."""
    text = (SKILL / "references/raw-sql.md").read_text(encoding="utf-8")
    block, = re.findall(r"```typescript\n(const RankedSale = .*?)```", text, re.DOTALL)
    return ('import { z } from "zod";\nimport type { Database } from "../../../../prisma/database";\n\n'
            f"export async function rankedSales(database: Database, showId: string) {{\n{block}}}\n")


def write(root, files):
    for rel, text in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


ENV = {name: value for name, value in os.environ.items() if name not in ("DATABASE_URL", "TEST_DATABASE_URL")} | {"DO_NOT_TRACK": "1"}


def run(root, *command, **env):
    done = subprocess.run(command, cwd=root, capture_output=True, text=True, env={**ENV, **env})
    return done.returncode, done.stdout + done.stderr


def make_project(root):
    """What a user has after scaffold.py, the step that adds Prisma, and the example."""
    if not (PACKAGES / "node_modules").is_dir():
        pytest.fail("run pnpm --dir skills/architecture/tests/prisma-project install --frozen-lockfile first")
    root.mkdir(parents=True)
    scaffold.scaffold(root, skip_install=True)
    scaffold.scaffold_stack(root, SKILL, skip_install=True)
    (root / "node_modules").symlink_to(PACKAGES / "node_modules")
    return root


def emit(root):
    code, out = run(root, "node_modules/.bin/prisma", "contract", "emit")
    assert code == 0, out


def plan(root, name, *options):
    code, out = run(root, "node_modules/.bin/prisma", "migration", "plan", "--name", name, *options)
    assert code == 0, out
    return next((root / "migrations/app").glob(f"*_{name}"))


@pytest.fixture(scope="session")
def finished(tmp_path_factory):
    root = make_project(tmp_path_factory.mktemp("prisma") / "project")
    write(root, example() | {"src/modules/module-map.json": '{ "tickets": [] }\n'})
    emit(root)
    plan(root, "first")
    return root


@pytest.fixture
def project(finished, tmp_path):
    return Path(shutil.copytree(finished, tmp_path / "project", symlinks=True))


def replace(root, rel, old, new):
    path = root / rel
    text = path.read_text(encoding="utf-8")
    assert old in text, f"{rel} has no {old!r}"
    path.write_text(text.replace(old, new), encoding="utf-8")


# --- Without a database


def test_the_packages_of_these_tests_are_those_of_the_template():
    of_the_template = json.loads((ARCH_DIR / "arch-core/template/package.json").read_text(encoding="utf-8"))["devDependencies"]
    ours = json.loads((PACKAGES / "package.json").read_text(encoding="utf-8"))
    assert of_the_template.items() <= ours["devDependencies"].items()


def test_the_skill_names_the_versions_that_these_tests_use():
    ours = json.loads((PACKAGES / "package.json").read_text(encoding="utf-8"))
    text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    for name, version in (ours["dependencies"] | ours["devDependencies"]).items():
        if name in ("@prisma/orm-postgres", "prisma"):
            assert f"{name}@{version}" in text


def test_a_project_without_tables_passes_the_static_checks(tmp_path):
    root = make_project(tmp_path / "project")
    emit(root)
    check_statically(root)


def check_statically(root):
    for command in (["tsc", "--noEmit"], ["depcruise", "src", "--config", ".dependency-cruiser.cjs"], ["eslint", "src"], ["vitest", "run", TABLE_CHECKS]):
        code, out = run(root, f"node_modules/.bin/{command[0]}", *command[1:])
        assert code == 0, out
    code, out = run(root, "node", "scripts/check-file-names.mjs")
    assert code == 0, out


def test_the_example_passes_the_static_checks(finished):
    check_statically(finished)


@pytest.mark.parametrize("name", ["@prisma/orm-postgres/runtime", "prisma/config", "pg"])
def test_the_import_checker_keeps_prisma_out_of_the_routes(project, name):
    write(project, {f"{TICKETS}/presentation/http/probe.http.ts": f'import * as used from "{name}";\n\nexport const probe = used;\n'})
    code, out = run(project, "node_modules/.bin/depcruise", "src", "--config", ".dependency-cruiser.cjs")
    assert code != 0 and "prisma-packages-stay-in-its-folders" in out, out


CROSSING = {
    "a relation": ({TABLES: "namespace tickets {\n  model Sale {\n    id String @id\n    buyerId String\n    buyer buyers.Buyer @relation(fields: [buyerId], references: [id])\n  }\n}\n"}, "tickets.Sale -> buyers.Buyer"),
    "the ORM": ({f"{TICKETS}/infrastructure/prisma/bad.adapter.ts": "export const x = (database: any) => database.orm.buyers.Buyer.all();\n"}, "bad.adapter.ts -> buyers"),
    "the SQL builder": ({f"{TICKETS}/infrastructure/prisma/bad.adapter.ts": "export const x = ({ sql }: any) => sql.buyers.Buyer.select();\n"}, "bad.adapter.ts -> buyers"),
    "raw SQL": ({f"{TICKETS}/infrastructure/prisma/bad.adapter.ts": 'export const x = (database: any) => database.raw.sql`select * from "buyers"."Buyer"`;\n'}, "bad.adapter.ts -> buyers"),
    "raw SQL without quotes": ({f"{TICKETS}/infrastructure/prisma/bad.adapter.ts": "export const x = (database: any) => database.raw.sql`select * from buyers.buyer`;\n"}, "bad.adapter.ts -> buyers"),
}
BAD = f"{TICKETS}/infrastructure/prisma/bad.adapter.ts"
CROSSING |= {way: ({BAD: code}, "bad.adapter.ts -> buyers") for way, code in {
    "taking the namespace out of the ORM": "export const x = (database: any) => {\n  const { buyers } = database.orm;\n  return buyers.Buyer.all();\n};\n",
    "taking two namespaces out of the builder": "export const x = (database: any) => {\n  const { tickets, buyers } = database.sql;\n  return [tickets, buyers.Buyer.select()];\n};\n",
    "the ORM under another name": "export const x = (database: any) => {\n  const db = database.orm;\n  return db.buyers.Buyer.all();\n};\n",
    "raw SQL with a comma": "export const x = (database: any) => database.raw.sql`select * from tickets.sale s, buyers.\"Buyer\" b`;\n",
}.items()}
WITH_BUYERS = {"src/modules/module-map.json": '{ "tickets": [], "buyers": [] }\n', "src/prisma/buyers.prisma": "// use prisma-8\n\nnamespace buyers {\n  model Buyer {\n    id String @id\n  }\n}\n"}


@pytest.mark.parametrize("way", CROSSING)
def test_a_step_into_the_tables_of_another_module_is_reported(project, way):
    files, message = CROSSING[way]
    tables = {TABLES: f"// use prisma-8\n\n{files[TABLES]}"} if TABLES in files else files
    write(project, tables | WITH_BUYERS)
    emit(project)
    code, out = run(project, "node_modules/.bin/vitest", "run", TABLE_CHECKS)
    assert code != 0 and message in out, out


def test_words_about_another_module_are_no_query(project):
    write(project, WITH_BUYERS | {BAD: "// The names come from buyers. This list has only their ids.\n/* Join buyers.Buyer? No: ask the module. */\nexport const x = (buyers: readonly string[]) => {\n  if (buyers.length === 0) throw new Error(\"No names came from buyers.\");\n  return buyers.map((id) => id);\n};\n"})
    emit(project)
    code, out = run(project, "node_modules/.bin/vitest", "run", TABLE_CHECKS)
    assert code == 0, out


@pytest.mark.parametrize("line", ['import pg from "pg";', "import pg from 'pg';", "import postgres from '@prisma/orm-postgres/runtime';", 'const pg = await import("pg");'])
def test_prisma_outside_its_folders_is_reported(project, line):
    write(project, {f"{TICKETS}/infrastructure/letters/letters.adapter.ts": f"{line}\nexport const x = 1;\n"})
    code, out = run(project, "node_modules/.bin/vitest", "run", TABLE_CHECKS)
    assert code != 0 and "letters.adapter.ts" in out, out


# type -> the column or field that the message has to name, or None when it compiles
STORED = {
    "a thing of several kinds with checked values": ("Sale", 'Common & ({ readonly status: "paid"; readonly receipt: string } | { readonly status: "paying" })', None),
    "a thing with its children": ("Show", "{ readonly id: string; readonly priceSatang: Satang; readonly sales: readonly Common[] }", None),
    "a field that has no column": ("Sale", "Common & { readonly gift: boolean }", "gift"),
    "one kind, whose field is empty in the rows of the others": ("Sale", 'Common & { readonly status: "paid"; readonly receipt: string }', "receipt"),
    "a column of another type": ("Sale", "Common & { readonly receipt: number | null }", "receipt"),
    "a column that may be empty although every kind has the field": ("Sale", "Common & { readonly receipt: string }", "receipt"),
}


def test_a_row_is_given_back_only_as_a_thing_that_fits_its_columns(project):
    folder = project / TICKETS / "infrastructure/prisma"
    for number, (table, thing, _) in enumerate(STORED.values()):
        rows = f"database.orm.tickets.{table}" + ('.include("sales")' if table == "Show" else "")
        (folder / f"stored-{number}.adapter.ts").write_text(f"""import {{ allStoredAs, storedAs, type Database }} from "../../../../prisma/database";

type Satang = number & {{ readonly measures: "satang" }};
type Common = {{ readonly id: string; readonly buyerId: string; readonly priceSatang: Satang }};
type Thing = {thing};

export const one = async (database: Database): Promise<Thing | null> => storedAs<Thing>(await {rows}.first());
export const sure = async (database: Database): Promise<Thing> => storedAs<Thing>(await {rows}.firstOrThrow());
export const all = async (database: Database): Promise<readonly Thing[]> => allStoredAs<Thing>(await {rows}.all());
export const common = (thing: Common) => thing;
""", encoding="utf-8")
    _, out = run(project, "node_modules/.bin/tsc", "--noEmit", "--pretty", "false")
    for number, (name, (_, _, missing)) in enumerate(STORED.items()):
        errors = re.findall(rf"stored-{number}\.adapter\.ts\((\d+),.*?(?=\nsrc|\Z)", out, re.DOTALL)
        assert errors == ([] if missing is None else ["7", "8", "9"]), f"{name}: {out}"
        assert missing is None or f"'{missing}'" in out, f"{name}: {out}"


def test_a_list_of_one_kind_has_it_from_its_where(project):
    (project / TICKETS / "infrastructure/prisma/paid-sales.adapter.ts").write_text("""import { allStoredAs, type Database } from "../../../../prisma/database";
import type { PaidSale, Sale } from "../../domain/sale.entity";

export const paidSales = async (database: Database): Promise<readonly PaidSale[]> =>
  allStoredAs<Sale>(await database.orm.tickets.Sale.where({ status: "paid" }).all()) as readonly PaidSale[];
""", encoding="utf-8")
    code, out = run(project, "node_modules/.bin/tsc", "--noEmit", "--pretty", "false")
    assert code == 0, out


def test_types_that_were_not_emitted_are_reported(project):
    replace(project, "src/prisma/contract.d.ts", "seats", "seatsGone")
    code, out = run(project, "node_modules/.bin/vitest", "run", TABLE_CHECKS)
    assert code != 0 and "prisma contract emit" in out, out


def test_a_namespace_that_no_module_has_is_reported(project):
    write(project, {"src/prisma/reports.prisma": "// use prisma-8\n\nnamespace reports {\n  model Report {\n    id String @id\n  }\n}\n"})
    emit(project)
    code, out = run(project, "node_modules/.bin/vitest", "run", TABLE_CHECKS)
    assert code != 0 and "reports" in out, out


def test_a_module_name_with_a_hyphen_has_a_namespace_with_an_underscore(project):
    write(project, {
        "src/modules/module-map.json": '{ "tickets": [], "gift-cards": [] }\n',
        "src/prisma/gift-cards.prisma": "// use prisma-8\n\nnamespace gift_cards {\n  model Sale {\n    id String @id\n  }\n}\n",
        "src/modules/gift-cards/infrastructure/prisma/sales.adapter.ts": "export const own = (database: any) => database.orm.gift_cards.Sale.all();\n",
    })
    emit(project)
    code, out = run(project, "node_modules/.bin/vitest", "run", TABLE_CHECKS)
    assert code == 0, out


def test_a_schema_that_was_not_emitted_is_reported(project):
    replace(project, TABLES, "title ", "name ")
    code, out = run(project, "node_modules/.bin/vitest", "run", TABLE_CHECKS)
    assert code != 0 and "prisma contract emit" in out, out


def test_a_migration_that_was_edited_but_not_run_is_reported(project):
    """Prisma runs the ops.json beside it, and does not tell that a reader of migration.ts sees something else."""
    migration = f"migrations/app/{next((project / 'migrations/app').iterdir()).name}/migration.ts"
    replace(project, migration, "col('title', 'text'", "col('title', 'varchar'")
    code, out = run(project, "node_modules/.bin/vitest", "run", TABLE_CHECKS)
    assert code != 0 and f"run: node {migration}" in out, out
    assert run(project, "node", migration)[0] == 0
    code, out = run(project, "node_modules/.bin/vitest", "run", TABLE_CHECKS)
    assert code == 0, out


def test_without_the_test_server_the_store_tests_fail_and_say_how_to_start_it(finished):
    code, out = run(finished, "node_modules/.bin/vitest", "run", TICKETS, TEST_DATABASE_URL="postgresql://postgres:x@127.0.0.1:1/postgres")
    assert code != 0 and "docker compose -f compose.test-database.yaml up" in out, out


# --- On PostgreSQL


@pytest.fixture(scope="session")
def server():
    if shutil.which("docker") is None or subprocess.run(["docker", "info"], capture_output=True).returncode != 0:
        pytest.skip("Docker does not run, so nothing was tried on PostgreSQL")
    started = subprocess.run(
        ["docker", "run", "-d", "--rm", "-e", "POSTGRES_PASSWORD=test", "-p", "127.0.0.1::5432", "postgres:17-alpine", "-c", "log_statement=all"],
        capture_output=True, text=True)
    assert started.returncode == 0, started.stderr
    container = started.stdout.strip()
    try:
        port = subprocess.run(["docker", "port", container, "5432"], capture_output=True, text=True).stdout.strip().rpartition(":")[2]
        for _ in range(100):
            if subprocess.run(["docker", "exec", container, "pg_isready", "-h", "127.0.0.1", "-U", "postgres"], capture_output=True).returncode == 0:
                break
            time.sleep(0.2)
        yield container, f"postgresql://postgres:test@127.0.0.1:{port}/postgres"
    finally:
        subprocess.run(["docker", "stop", "-t", "1", container], capture_output=True)


PROMISES = "test/promises.spec.ts"


def on_postgresql(root, server, *files):
    return run(root, "node_modules/.bin/vitest", "run", *files, TEST_DATABASE_URL=server[1])


@pytest.fixture(scope="session")
def with_promises(finished, tmp_path_factory):
    root = Path(shutil.copytree(finished, tmp_path_factory.mktemp("promises") / "project", symlinks=True))
    write(root, {PROMISES: (TESTS / "prisma-example.spec.ts").read_text(encoding="utf-8"), f"{TICKETS}/infrastructure/prisma/ranked-sales.adapter.ts": raw_sql_example()})
    return root


def test_the_whole_check_passes_reads_with_a_join_and_leaves_no_database_behind(with_promises, server):
    code, out = run(with_promises, "pnpm", "run", "--silent", "check", TEST_DATABASE_URL=server[1])
    assert code == 0, out
    log = subprocess.run(["docker", "logs", server[0]], capture_output=True, text=True)
    assert re.search(r'FROM "tickets"."Show" AS "show" LEFT JOIN "tickets"."Sale"', log.stdout + log.stderr)
    left = subprocess.run(["docker", "exec", server[0], "psql", "-U", "postgres", "-Atc", "select datname from pg_database where datname like 'test%'"], capture_output=True, text=True)
    assert left.stdout == ""


def test_a_changed_table_without_a_migration_fails_without_showing_the_password(project, server):
    replace(project, TABLES, "title ", "hall String?\n    title ")
    emit(project)
    code, out = on_postgresql(project, server, TICKETS)
    assert code != 0 and "PATH_UNREACHABLE" in out, out
    assert ":test@" not in out


def psql(server, database, statement):
    done = subprocess.run(["docker", "exec", server[0], "psql", "-U", "postgres", "-d", database, "-v", "ON_ERROR_STOP=1", "-Atc", statement], capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    return done.stdout.strip()


def migrate(root, server, database):
    return run(root, "node_modules/.bin/prisma", "db", "migrate", "--no-advance-ref", DATABASE_URL=f"{server[1].rpartition('/')[0]}/{database}")


CHANGE_A_TABLE = SKILL / "references/change-a-table.md"


def test_a_project_says_by_itself_how_a_table_changes():
    """Whoever goes on with a project without the skill looks into the schema."""
    schema = (SKILL / "template/src/prisma/contract.prisma").read_text(encoding="utf-8")
    guide = CHANGE_A_TABLE.read_text(encoding="utf-8")
    for command in ("pnpm exec prisma contract emit", "pnpm exec prisma migration plan --name <what-changes>", "--from <the newest folder in migrations/app>"):
        assert command in schema and command in guide


def test_a_second_migration_fills_required_columns_for_the_rows_that_exist(project, server):
    database = "with_rows"
    psql(server, "postgres", f"create database {database}")
    code, out = migrate(project, server, database)
    assert code == 0, out
    psql(server, database, """insert into tickets."Show" (id, title, seats, "priceSatang") values ('old', 'Old', 5, 100)""")
    first, = (project / "migrations/app").glob("*_first")
    text = CHANGE_A_TABLE.read_text(encoding="utf-8")
    with_default, = re.findall(r"`(hall String @default\(\"main\"\))`", text)
    replace(project, TABLES, "title ", f"{with_default}\n    stage String\n    title ")
    emit(project)
    assert "--backfill <Table>.<column>" in text
    second = plan(project, "hall", "--from", first.name, "--backfill", "Show.stage")
    migration = f"migrations/app/{second.name}/migration.ts"
    # Where the skill sends the reader for the two gaps.
    guide = (PACKAGES / "node_modules/@prisma/orm-postgres/skills/prisma-8/references/migrations.md").read_text(encoding="utf-8")
    assert "Fill a placeholder" in guide and "`references/migrations.md` shows under *Fill a placeholder*" in text
    assert "## Data changes go in a data transform" in guide and "under *Data changes go in a data transform*" in text
    head = """import postgres from "@prisma/orm-postgres/runtime";
import { contractFromJson } from "@prisma/orm-postgres/static";
const { sql } = postgres({ contract: contractFromJson<End>(endContract) });
"""
    replace(project, migration, "export default class", head + "export default class")
    replace(project, migration, "placeholder('tickets.Show.stage:check')", 'sql.tickets.Show.select("id").where((show, is) => is.eq(show.stage, null)).limit(1)')
    replace(project, migration, "placeholder('tickets.Show.stage:run')", 'sql.tickets.Show.update({ stage: "big" }).where((show, is) => is.eq(show.stage, null))')
    code, out = run(project, "node", migration)
    assert code == 0, out
    code, out = migrate(project, server, database)
    assert code == 0, out
    assert psql(server, database, """select hall || ' ' || stage from tickets."Show" where id = 'old'""") == "main big"

    # The test of the skill for this migration, which has to notice a wrong value and must not need the newest tables.
    block, = re.findall(r"```typescript\n// src/prisma/migrations.spec.ts\n(.*?)```", text, re.DOTALL)
    spec = block.replace("20260301T0900_first", first.name).replace("20260415T1030_hall", second.name)
    write(project, {"src/prisma/migrations.spec.ts": spec})
    code, out = on_postgresql(project, server, "src/prisma/migrations.spec.ts")
    assert code == 0 and "1 passed" in out, out
    assert run(project, "node", "scripts/check-file-names.mjs")[0] == 0
    assert run(project, "node_modules/.bin/tsc", "--noEmit", "--skipLibCheck")[1].count("migrations.spec.ts") == 0
    write(project, {"src/prisma/migrations.spec.ts": spec.replace('"main"', '"other"')})
    assert on_postgresql(project, server, "src/prisma/migrations.spec.ts")[0] != 0


def test_a_required_column_without_a_value_fails_on_a_table_with_rows(project, server):
    """Prisma's own reference says that such rows get a temporary value."""
    assert "With neither, the migration fails on a table with rows." in CHANGE_A_TABLE.read_text(encoding="utf-8")
    database = "without_a_value"
    psql(server, "postgres", f"create database {database}")
    assert migrate(project, server, database)[0] == 0
    psql(server, database, """insert into tickets."Show" (id, title, seats, "priceSatang") values ('old', 'Old', 5, 100)""")
    first, = (project / "migrations/app").glob("*_first")
    replace(project, TABLES, "title ", "stage String\n    title ")
    emit(project)
    plan(project, "stage", "--from", first.name)
    code, out = migrate(project, server, database)
    assert code != 0 and "contains null values" in out, out


def test_a_wrong_password_is_told_as_such(finished, server):
    code, out = run(finished, "node_modules/.bin/vitest", "run", TICKETS, TEST_DATABASE_URL=server[1].replace(":test@", ":wrong@"))
    assert code != 0 and "password authentication failed" in out and "No test server answers" not in out, out


def test_the_tests_never_see_the_address_of_the_real_database(project, server):
    write(project, {
        ".env": f"DATABASE_URL=postgresql://real.example/shop\nTEST_DATABASE_URL={server[1]}\n",
        "src/hosts/address.spec.ts": 'import { expect, it } from "vitest";\nimport { freshDatabase } from "../prisma/test-database";\n\nconst fresh = freshDatabase();\n\nit("knows only the test server", async () => {\n  expect(process.env["DATABASE_URL"]).toBeUndefined();\n  expect(await fresh.database.orm.tickets.Show.all()).toEqual([]);\n});\n',
    })
    code, out = run(project, "node_modules/.bin/vitest", "run", "src/hosts/address.spec.ts")
    assert code == 0, out


# What is removed -> file, code, what stands there instead, a test that has to fail
DATABASE = "src/prisma/database.ts"
SAFEGUARDS = {
    "the names": (DATABASE, "for (const name of names.toSorted())", "for (const name of [] as string[])", "sells twenty seats to fifty buyers"),
    "the order of the names": (DATABASE, "names.toSorted()", "names", "lets no two wait for each other"),
    "the show among the names": (STORE, "return [showId, buyerId];", "return [buyerId];", "sells twenty seats to fifty buyers"),
    "the same names for every change of a sale": (STORE, "aloneWith(database, namesOf(sale)", "aloneWith(database, [sale.id]", "keeps a sale paid when its buyer asks again"),
    "the transaction": (DATABASE, "source.transaction(work)", "work(source as unknown as Transaction)", "stores nothing when the work throws"),
    "a swallowed error": (DATABASE, "await run(transaction, transaction.raw.sql`select 1`);", "", "an error was caught inside the work"),
    "the end of a dead program": (DATABASE, "'10s'", "'0'", "whose program is gone"),
    "a part that refuses": (DATABASE, "if (isAccepted(answer)) return answer;", "return answer;", "none when a later part refuses"),
    "a second run after a deadlock": (DATABASE, "isDeadlock(error) &&", "false &&", "runs the whole again"),
    "the listeners": (STORE, "await tell(listenersOn(transaction), events);", "", "with what its listener stores"),
    "the receipt that a sale has lost": (STORE, "{ receipt: null, ...sale }", "sale", "takes the receipt away"),
    "tables that are emptied": ("src/prisma/test-database.ts", "beforeEach(emptyTables);", "", "begins with empty tables"),
    "numbers that begin again": ("src/prisma/test-database.ts", " restart identity", "", "begins with empty tables"),
    "connections that are open": ("src/prisma/test-database.ts", "beforeEach(openConnections);", "", "starts with all its connections open"),
    "rows that change places": ("src/prisma/test-database.ts", 'pool.on("connect", moveFirstRowToTheEnd);', "", "moves the first row to the end"),
}


def test_the_tests_notice_each_safeguard_that_is_missing(with_promises, tmp_path, server):
    def failures(safeguard):
        file, code, instead, _ = SAFEGUARDS[safeguard]
        root = Path(shutil.copytree(with_promises, tmp_path / safeguard.replace(" ", "-"), symlinks=True))
        replace(root, file, code, instead)
        on_postgresql(root, server, "--reporter=json", "--outputFile=report.json", PROMISES)
        report = json.loads((root / "report.json").read_text(encoding="utf-8"))
        return [one["title"] for file in report["testResults"] for one in file["assertionResults"] if one["status"] == "failed"]

    with ThreadPoolExecutor(max_workers=4) as pool:
        found = dict(zip(SAFEGUARDS, pool.map(failures, SAFEGUARDS)))
    assert {safeguard: titles for safeguard, titles in found.items() if not any(SAFEGUARDS[safeguard][3] in title for title in titles)} == {}


def test_no_fault_planted_in_the_example_goes_unnoticed(finished, server):
    code, out = run(finished, "node", "scripts/plant-faults.mjs", TEST_DATABASE_URL=server[1])
    assert code == 0 and out.splitlines()[-1] == "The tests notice every one", out

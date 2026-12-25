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


def plan(root, name):
    code, out = run(root, "node_modules/.bin/prisma", "migration", "plan", "--name", name)
    assert code == 0, out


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


CROSSING = {
    "a relation": ({TABLES: "namespace tickets {\n  model Sale {\n    id String @id\n    buyerId String\n    buyer buyers.Buyer @relation(fields: [buyerId], references: [id])\n  }\n}\n"}, "tickets.Sale -> buyers.Buyer"),
    "the ORM": ({f"{TICKETS}/infrastructure/prisma/bad.adapter.ts": "export const x = (database: any) => database.orm.buyers.Buyer.all();\n"}, "bad.adapter.ts -> buyers"),
    "the SQL builder": ({f"{TICKETS}/infrastructure/prisma/bad.adapter.ts": "export const x = ({ sql }: any) => sql.buyers.Buyer.select();\n"}, "bad.adapter.ts -> buyers"),
    "raw SQL": ({f"{TICKETS}/infrastructure/prisma/bad.adapter.ts": 'export const x = (database: any) => database.raw.sql`select * from "buyers"."Buyer"`;\n'}, "bad.adapter.ts -> buyers"),
    "raw SQL without quotes": ({f"{TICKETS}/infrastructure/prisma/bad.adapter.ts": "export const x = (database: any) => database.raw.sql`select * from buyers.buyer`;\n"}, "bad.adapter.ts -> buyers"),
}


@pytest.mark.parametrize("way", CROSSING)
def test_a_step_into_the_tables_of_another_module_is_reported(project, way):
    files, message = CROSSING[way]
    tables = {TABLES: f"// use prisma-8\n\n{files[TABLES]}"} if TABLES in files else files
    write(project, tables | {"src/modules/module-map.json": '{ "tickets": [], "buyers": [] }\n', "src/prisma/buyers.prisma": "// use prisma-8\n\nnamespace buyers {\n  model Buyer {\n    id String @id\n  }\n}\n"})
    emit(project)
    code, out = run(project, "node_modules/.bin/vitest", "run", TABLE_CHECKS)
    assert code != 0 and message in out, out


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


def test_without_the_test_server_the_store_tests_fail_and_say_how_to_start_it(finished):
    code, out = run(finished, "node_modules/.bin/vitest", "run", f"{TICKETS}/infrastructure/prisma", TEST_DATABASE_URL="postgresql://postgres:x@127.0.0.1:1/postgres")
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


PROMISES = f"{TICKETS}/tickets.public-api.spec.ts"


def on_postgresql(root, server, *files):
    return run(root, "node_modules/.bin/vitest", "run", *files, TEST_DATABASE_URL=server[1])


@pytest.fixture(scope="session")
def with_promises(finished, tmp_path_factory):
    root = Path(shutil.copytree(finished, tmp_path_factory.mktemp("promises") / "project", symlinks=True))
    write(root, {PROMISES: (TESTS / "prisma-example.spec.ts").read_text(encoding="utf-8")})
    return root


def test_the_whole_check_passes_reads_with_a_join_and_leaves_no_database_behind(with_promises, server):
    code, out = run(with_promises, "pnpm", "run", "--silent", "check", TEST_DATABASE_URL=server[1])
    assert code == 0, out
    log = subprocess.run(["docker", "logs", server[0]], capture_output=True, text=True)
    assert re.search(r'FROM "tickets"."Show" AS "show" LEFT JOIN "tickets"."Sale"', log.stdout + log.stderr)
    left = subprocess.run(["docker", "exec", server[0], "psql", "-U", "postgres", "-Atc", "select datname from pg_database where datname like 'test%'"], capture_output=True, text=True)
    assert left.stdout == ""


def test_a_changed_table_without_a_migration_fails(project, server):
    replace(project, TABLES, "title ", "hall String\n    title ")
    emit(project)
    code, out = on_postgresql(project, server, f"{TICKETS}/infrastructure/prisma")
    assert code != 0, out


# What is removed -> file, code, what stands there instead, a test that has to fail
DATABASE = "src/prisma/database.ts"
SAFEGUARDS = {
    "the version of the show": (STORE, "Show.where({ id, version })", "Show.where({ id })", "lets one of twenty"),
    "the version of the sale": (STORE, "Sale.where({ id: sale.id, version })", "Sale.where({ id: sale.id })", "refuses a sale that was saved"),
    "the count of changed rows": (DATABASE, "if (changedRows !== 1) throw", "if (changedRows < 0) throw", "lets one of twenty"),
    "the transaction": (DATABASE, "database.transaction(save)", "save(database as unknown as Transaction)", "after the first write"),
    "a key that is taken": (DATABASE, '"23505", ', "", "tells a taken key as a clash"),
    "a stopped transaction": (DATABASE, '"40P01"', '"40P99"', "when PostgreSQL stops one"),
    "errors that are no clash": (DATABASE, "throw error;", 'return reject("changed-meanwhile");', "throws when the database is gone"),
    "the status of a row": (STORE, "throw new Error(`The sale ${saleId} is stored with the status", "return status as never; throw new Error(`The sale ${saleId} is stored with the status", "a status that the domain does not know"),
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

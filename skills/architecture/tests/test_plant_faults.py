"""`pnpm faults` of the template: it plants one fault after another in the code and names those that no test notices."""

import os
import pty
import shutil
import subprocess

import pytest

from test_template_checks import ORDERING, make_project, run

RULE = f"{ORDERING}/domain/discount.rule.ts"
LIST = f"{ORDERING}/infrastructure/in-memory/open-orders.adapter.ts"
UNTESTED = f"{ORDERING}/domain/quantity.value.ts"
NEW_FILES = {
    RULE: """import { accept, reject, type Result } from "#shared/result";

const MOST_PIECES = 10;

export type Discount = { readonly percent: number; readonly gifts: readonly string[] };

export function discountFor(pieces: number): Result<Discount, "too-many-pieces"> {
  if (pieces > MOST_PIECES) return reject("too-many-pieces");
  if (pieces >= 5) return accept({ percent: 7, gifts: ["a cup"] });
  return accept({ percent: 2, gifts: [] });
}
""",
    RULE.replace(".ts", ".spec.ts"): """import { expect, it } from "vitest";
import { discountFor } from "./discount.rule";

it("takes ten pieces at most", () => {
  expect([10, 11].map((pieces) => discountFor(pieces).accepted)).toEqual([true, false]);
});

it("gives seven percent from five pieces on", () => {
  expect(discountFor(5)).toMatchObject({ value: { percent: 7 } });
});
""",
    LIST: """type Row = { readonly id: string; readonly isOpen: boolean };

/** Reads like a query of a database. */
function table(rows: readonly Row[]) {
  return {
    where: ({ isOpen }: { readonly isOpen: boolean }) => table(rows.filter((row) => row.isOpen === isOpen)),
    orderBy: (name: "id") => table(rows.toSorted((one, other) => one[name].localeCompare(other[name]))),
    all: () => rows,
  };
}

export const openOrders = (rows: readonly Row[]) => table(rows).where({ isOpen: true }).orderBy("id").all();
""",
    LIST.replace(".ts", ".spec.ts"): """import { expect, it } from "vitest";
import { openOrders } from "./open-orders.adapter";

it("lists the orders that are open", () => {
  expect(openOrders([{ id: "a", isOpen: true }, { id: "b", isOpen: false }])).toEqual([{ id: "a", isOpen: true }]);
});
""",
}
# The refusal, its limit twice, the step twice, two numbers, one list; the two parts of the query.
UNNOTICED = [
    f'{RULE}:9 with an empty list in `gifts: ["a cup"]`',
    f"{RULE}:10 with 3 in place of 2",
    f'{LIST}:12 without `.orderBy("id")`',
]


def git(root, *words):
    done = subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *words], cwd=root, capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    return done.stdout


def write(root, files):
    for rel, text in files.items():
        (root / rel).write_text(text, encoding="utf-8")


def faults(root, *since):
    code, out, err = run(root, "node", "scripts/plant-faults.mjs", *since)
    return code, out.splitlines(), err


@pytest.fixture(scope="module")
def before(tmp_path_factory):
    root = make_project(tmp_path_factory.mktemp("faults") / "project")
    git(root, "init", "-q")
    git(root, "add", "-A")
    git(root, "commit", "-qm", "before")
    return root


@pytest.fixture
def project(before, tmp_path):
    root = shutil.copytree(before, tmp_path / "project", symlinks=True)
    write(root, NEW_FILES)
    return root


def test_it_names_the_faults_that_no_test_notices_and_leaves_the_files_alone(project):
    status = git(project, "status", "--short")
    code, lines, err = faults(project, "HEAD")
    assert (code, lines[0], lines[1:-1]) == (0, "Planting 10 faults, one after another", UNNOTICED), err
    assert lines[-1].startswith("No test notices these 3 of 10.") and "take the line out when nothing needs it" in lines[-1]
    assert git(project, "status", "--short") == status and (project / RULE).read_text(encoding="utf-8") == NEW_FILES[RULE]


def test_with_a_commit_only_the_lines_that_changed_since_then_get_a_fault(project):
    git(project, "add", "-A")
    git(project, "commit", "-qm", "after")
    write(project, {RULE: NEW_FILES[RULE].replace("pieces > MOST_PIECES", "pieces >  MOST_PIECES")})
    assert faults(project, "HEAD")[:2] == (0, ["Planting 2 faults, one after another", "The tests notice every one"])


def test_without_a_commit_every_file_with_a_decision_gets_its_faults(project):
    code, lines, err = faults(project)
    assert code == 0 and set(UNNOTICED) < set(lines) and f"{UNTESTED}:4 with >= in `count > 0`" in lines, err


def test_nothing_changed_is_said_as_such(before):
    assert faults(before, "HEAD")[:2] == (0, ["No line changed that a fault can be planted in"])


def test_tests_that_fail_already_come_first(project):
    write(project, {RULE.replace(".ts", ".spec.ts"): NEW_FILES[RULE.replace(".ts", ".spec.ts")].replace("percent: 7", "percent: 8")})
    code, lines, err = faults(project, "HEAD")
    assert code == 1 and lines == [] and f"These tests fail before any fault is planted: {RULE.replace('.ts', '.spec.ts')}" in err


def test_a_commit_that_does_not_exist_is_said_in_one_line(project):
    code, lines, err = faults(project, "nowhere")
    assert code == 1 and lines == [] and "nowhere" in err and len(err.splitlines()) == 1, err


def test_a_terminal_shows_these_lines_and_nothing_else(project):
    main, side = pty.openpty()
    done = subprocess.Popen(["node", "scripts/plant-faults.mjs", "HEAD"], cwd=project, stdout=side, stderr=side, stdin=side)
    os.close(side)
    seen = b""
    while True:
        try:
            part = os.read(main, 4096)
        except OSError:
            break
        if not part:
            break
        seen += part
    os.close(main)
    assert done.wait() == 0
    lines = seen.decode().replace("\r\n", "\n").splitlines()
    assert lines[1:-1] == UNNOTICED and "\x1b" not in seen.decode(), seen.decode()

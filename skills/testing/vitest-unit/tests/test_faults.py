import subprocess
import time

import pytest

RULE = """export function price(total: number, member: boolean, days: number): number {
  if (days < 3) return 0;
  if (total >= 100 && member) return total - 10;
  return total + 5;
}
"""
WEAK = """import { expect, test } from "vitest";
import { price } from "./price";
test("runs", () => { expect(price(200, true, 9)).toBeGreaterThan(0); });
"""


def run(project, *args):
    return project.run("unit-faults", *args)


def with_rule(project, test=WEAK, rule=RULE):
    project.write("src/price.ts", rule)
    project.write("src/price.test.ts", test)


def test_weak_tests_are_told_which_faults_they_miss(project):
    with_rule(project)
    result = run(project)
    assert result.returncode == 0, result.stdout
    for told in ("price.ts:2 with <=", "price.ts:2 with 4 in place of 3", "price.ts:2 never", "price.ts:3 with >", "price.ts:3 with ||",
                 "price.ts:3 with 101 in place of 100", "price.ts:3 always", "price.ts:3 with +", "price.ts:4 with -"):
        assert told in result.stdout, told
    assert "price.ts:2 always" not in result.stdout  # the weak test notices this one


def test_a_full_table_notices_every_one(project):
    project.add("src/discount.ts")
    project.write("src/discount.ts", (project.root / "src/discount.ts").read_text().replace("if (total >= 100)", "if (total >= 100) /* x */"))
    result = run(project)
    assert result.returncode == 0 and "notice every one" in result.stdout, result.stdout


def test_only_changed_lines(project):
    with_rule(project)
    project.commit()
    project.write("src/price.ts", RULE.replace("total + 5", "total + 6"))
    result = run(project)
    assert "price.ts:4" in result.stdout and "price.ts:2" not in result.stdout and "price.ts:3" not in result.stdout
    project.commit()
    assert run(project).returncode == 2 and "--since" in run(project).stdout
    assert "price.ts:4" in run(project, "--since", "HEAD~1").stdout


def test_a_throw_and_a_return_left_out(project):
    with_rule(project, WEAK.replace("price(200, true, 9)", "price(200, true)"),
              'export function price(total: number, member: boolean) {\n  if (total < 0) throw new Error("no");\n  if (!member) return 1;\n  return 2;\n}\n')
    result = run(project)
    assert "price.ts:2 never" in result.stdout and "price.ts:3 never" in result.stdout


def test_an_endless_loop_is_stopped_and_counts_as_noticed(project):
    rule = "export function price(total: number) {\n  let sum = 0;\n  for (let i = 0; i < total; i = i + 1) sum = sum + 1;\n  return sum;\n}\n"
    test = 'import { expect, test } from "vitest";\nimport { price } from "./price";\ntest("adds", () => { expect(price(3)).toBe(3); });\n'
    with_rule(project, test, rule)
    start = time.time()
    result = run(project, "--seconds", "5")
    assert result.returncode == 0 and "notice every one" in result.stdout, result.stdout
    assert time.time() - start < 40
    time.sleep(1)
    left = subprocess.run(["pgrep", "-f", str(project.root)], capture_output=True, text=True).stdout
    assert left == ""


def test_faults_that_do_not_reach_the_tests_are_no_result(project):
    with_rule(project)
    project.write("vitest.config.ts", "export default { test: { server: { deps: { external: [/price\\.ts$/] } } } };\n")
    result = run(project)
    assert result.returncode == 2 and "did not reach" in result.stdout, result.stdout


@pytest.mark.parametrize("extends", ["", "extends: true, "])
def test_a_configuration_with_projects(project, extends):
    with_rule(project)
    project.write("vitest.config.ts", 'export default { test: { projects: [{ %stest: { name: "a", include: ["src/**/*.test.ts"] } }] } };\n' % extends)
    result = run(project)
    assert result.returncode == 0 and "price.ts:2 with <=" in result.stdout, result.stdout


def test_tests_that_fail_already_stop_it(project):
    with_rule(project, WEAK.replace("toBeGreaterThan(0)", "toBe(7)"))
    result = run(project)
    assert result.returncode == 2 and "src/price.test.ts" in result.stdout


def test_a_file_that_no_test_reaches_gets_one_line(project):
    project.write("src/price.ts", RULE)
    result = run(project)
    assert result.returncode == 0 and result.stdout.count("price.ts") == 1 and "no test reaches" in result.stdout.lower()


def test_no_line_that_can_break(project):
    project.write("src/names.ts", 'export const name = "a";\n')
    result = run(project)
    assert result.returncode == 0 and "No fault" in result.stdout


def test_a_limit_says_what_it_left_out(project):
    with_rule(project)
    result = run(project, "--max", "3")
    assert "Planting 3" in result.stdout and "left out" in result.stdout


def test_files_stay_as_they_are(project):
    with_rule(project)
    run(project)
    assert (project.root / "src/price.ts").read_text() == RULE
    assert project.git("status", "--short").split() == ["??", "src/price.test.ts", "??", "src/price.ts"]

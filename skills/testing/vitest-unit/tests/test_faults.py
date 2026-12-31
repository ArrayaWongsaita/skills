import os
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


def test_a_file_that_the_tests_replace_is_no_result(project):
    with_rule(project, WEAK.replace("test(", 'vi.mock("./price", () => ({ price: () => 7 }));\ntest(', 1).replace("expect, test", "expect, test, vi"))
    result = run(project)
    # Vitest 5 does not count such a test among those that use the file, 3 and 4 do.
    assert "vi.mock" in result.stdout or "no test reaches" in result.stdout, result.stdout
    assert "notice" not in result.stdout


@pytest.mark.parametrize("extends", ["", "extends: true, "])
def test_a_configuration_with_projects(project, extends):
    with_rule(project)
    project.write("vitest.config.ts", 'export default { test: { projects: [{ %stest: { name: "a", include: ["src/**/*.test.ts"] } }] } };\n' % extends)
    result = run(project)
    assert result.returncode == 0 and "price.ts:2 with <=" in result.stdout, result.stdout


def test_a_configuration_that_asks_whether_tests_run(project):
    with_rule(project)
    project.write("vitest.config.ts", 'export default { test: { include: process.env.VITEST ? ["src/**/*.test.ts"] : ["none/**"] } };\n')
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
    assert "Planting 3 " in result.stdout and "left out" in result.stdout


def test_files_stay_as_they_are(project):
    with_rule(project)
    run(project)
    assert (project.root / "src/price.ts").read_text() == RULE
    assert project.git("status", "--short").split() == ["??", "src/price.test.ts", "??", "src/price.ts"]


def notices_nothing(body, imports=""):
    return f'import {{ test }} from "vitest";\nimport {{ price }} from "./price";\n{imports}\nvoid price;\ntest("looks at nothing", async () => {{ {body} }}, 30000);\n'


ONE_FAULT = "export const price = (total: number) => total * 7;\n"


def test_slow_tests_do_not_count_as_noticing(project):
    with_rule(project, notices_nothing("await new Promise((done) => setTimeout(done, 2500));"), ONE_FAULT)
    result = run(project, "--seconds", "2")
    assert result.returncode == 0 and "with 8 in place of 7" in result.stdout and "No test notices" in result.stdout, result.stdout


def test_tests_that_cannot_run_side_by_side_run_one_after_another(project):
    body = """const server = createServer(); await new Promise<void>((done, fail) => { server.on("error", fail); server.listen(PORT, () => done()); });
      await new Promise((done) => setTimeout(done, 400)); server.close();""".replace("PORT", str(20000 + os.getpid() % 40000))
    with_rule(project, notices_nothing(body, 'import { createServer } from "node:net";'), "export const price = (total: number) => total * 7 + total * 8;\n")
    result = run(project)
    assert result.returncode == 0 and "side by side" in result.stdout and "No test notices these 3 of 3" in result.stdout, result.stdout


def test_no_fault_goes_into_a_configuration(project):
    with_rule(project)
    project.write("vitest.config.ts", "export default { test: { testTimeout: 9000 } };\n")
    result = run(project)
    assert result.returncode == 0 and "price.ts:2 with <=" in result.stdout and "config" not in result.stdout


def test_what_was_found_is_told_beside_faults_that_did_not_reach(project):
    with_rule(project)
    project.write("src/other.ts", ONE_FAULT)
    project.write("src/other2.test.ts", notices_nothing("").replace("./price", "./other"))
    project.write("vitest.config.ts", "export default { test: { server: { deps: { external: [/other\\.ts$/] } } } };\n")
    result = run(project)
    assert result.returncode == 2 and "did not reach" in result.stdout and "price.ts:2 with <=" in result.stdout


def test_the_git_settings_of_the_user_do_not_matter(project):
    with_rule(project)
    project.commit()
    project.write("src/price.ts", RULE.replace("total + 5", "total + 6"))
    project.git("config", "color.ui", "always")
    project.git("config", "diff.external", "echo")
    project.git("config", "diff.noprefix", "true")
    assert "price.ts:4 with 7" in run(project).stdout


def test_what_a_global_setup_starts_is_stopped(project):
    with_rule(project, WEAK, ONE_FAULT.replace("total: number", "total: number, _a?: boolean, _b?: number"))
    project.write("global.ts", 'import { appendFileSync } from "node:fs";\nexport default () => { appendFileSync("log.txt", "up "); return () => appendFileSync("log.txt", "down "); };\n')
    project.write("vitest.config.ts", 'export default { test: { globalSetup: ["./global.ts"] } };\n')
    run(project)
    log = (project.root / "log.txt").read_text().split()
    assert log.count("up") == log.count("down") > 1


def test_faults_are_valid_code(project):
    rule = """const names = { 1: "one", 2: "two" } as Record<number, string>;
export const price = (a: number, b: number) => a+-b;
export const text = () => 1..toFixed() + (names[1] ?? "");
"""
    test = 'import { test } from "vitest";\nimport { price, text } from "./price";\ntest("runs", () => { price(1, 2); text(); });\n'
    with_rule(project, test, rule)
    result = run(project)
    assert "price.ts:2 with -" in result.stdout and "price.ts:3 with 2 in place of 1." in result.stdout, result.stdout
    assert "notice every one" not in result.stdout


def test_a_test_with_another_name_is_no_code(project):
    project.write("src/price.ts", RULE)
    project.write("checks/price.ts", WEAK.replace("./price", "../src/price").replace("200", "200 + 0"))
    project.write("vitest.config.ts", 'export default { test: { include: ["checks/**/*.ts"] } };\n')
    result = run(project)
    assert "src/price.ts:2" in result.stdout and "checks/price.ts" not in result.stdout


def test_flags_behind_two_dashes_are_refused(project):
    with_rule(project)
    result = run(project, "--", "--since", "HEAD")
    assert result.returncode == 2 and "--since" in result.stdout


def test_another_configuration(project):
    with_rule(project)
    project.write("vitest.config.ts", 'export default { test: { include: ["none/**"] } };\n')
    project.write("unit.config.ts", 'export default { test: { include: ["src/**/*.test.ts"] } };\n')
    assert "price.ts:2 with <=" in run(project, "--config", "unit.config.ts").stdout


def test_a_killed_script_leaves_no_worker(project):
    rule = "export function price(total: number) {\n  let i = 0;\n  while (i < total) i = i + 1;\n  return i;\n}\n"
    with_rule(project, WEAK.replace("price(200, true, 9)", "price(3)"), rule)
    script = subprocess.Popen(["node", "scripts/unit-faults.mjs", "--seconds", "60"], cwd=project.root, stdout=subprocess.DEVNULL)
    time.sleep(9)  # by now a fault is in its endless loop
    script.kill()
    script.wait()
    time.sleep(3)
    assert subprocess.run(["pgrep", "-f", str(project.root)], capture_output=True, text=True).stdout == ""

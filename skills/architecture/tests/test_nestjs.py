"""The template and the example of arch-nestjs, in a project made by scaffold.py.

The first part needs no database. The part on PostgreSQL starts one container of its own, see test_prisma.py; without Docker it is skipped.
"""

import json
import re
import shutil
from pathlib import Path

import pytest

import scaffold
from conftest import ARCH_DIR
from test_prisma import SKILL as PRISMA_SKILL
from test_prisma import emit, example as box_office_on_prisma, plan, replace, run, server, write  # noqa: F401 (server is a fixture)
from test_template_checks import REWARDS_MODULE

SKILL = ARCH_DIR / "arch-nestjs"
TESTS = Path(__file__).parent
PACKAGES = TESTS / "nestjs-project"
SERVER = "src/hosts/nestjs-server.host.ts"
HOST = "src/hosts/nestjs-box-office.host.ts"
RESPONSES = "src/shared/nestjs-responses.ts"


def example():
    """The code blocks that start with a path, and the ordinary controller of the reference beside the tables of the host."""
    text = "".join((SKILL / rel).read_text(encoding="utf-8") for rel in ("SKILL.md", "references/ordinary-controller.md"))
    files = dict(re.findall(r"```typescript\n// ((?:src|test)/\S+)\n(.*?)```", text, re.DOTALL))
    tables = 'endpointsOf("Rewards", rewards, rewardsRoutes)],\n'
    providers, = re.findall(r"^providers: .*\n", text, re.MULTILINE)
    assert files[HOST].count(tables) == 1
    files[HOST] = 'import { ACCOUNTS, SignOutController } from "#modules/accounts/presentation/nestjs/sign-out.controller";\n' + files[HOST].replace(
        tables, tables.replace("],", ", SignOutController],") + f"    {providers}")
    return files


def spec(name):
    return {f"test/{name}": (TESTS / name).read_text(encoding="utf-8")}


def make_project(root):
    """What a user has after scaffold.py and the step that adds NestJS."""
    if not (PACKAGES / "node_modules").is_dir():
        pytest.fail("run pnpm --dir skills/architecture/tests/nestjs-project install --frozen-lockfile first")
    root.mkdir(parents=True)
    scaffold.scaffold(root, skip_install=True)
    scaffold.scaffold_stack(root, SKILL, skip_install=True)
    (root / "node_modules").symlink_to(PACKAGES / "node_modules")
    return root


def check(root):
    """`pnpm check` without the tests."""
    for command in (["tsc", "--noEmit"], ["depcruise", "src", "--config", ".dependency-cruiser.cjs"], ["eslint", "src"]):
        code, out = run(root, f"node_modules/.bin/{command[0]}", *command[1:])
        assert code == 0, out
    code, out = run(root, "node", "scripts/check-file-names.mjs")
    assert code == 0, out


@pytest.fixture(scope="session")
def server_project(tmp_path_factory):
    root = make_project(tmp_path_factory.mktemp("nestjs") / "project")
    write(root, spec("nestjs-server.spec.ts"))
    return root


@pytest.fixture(scope="session")
def box_office(tmp_path_factory):
    """The examples of arch-application, arch-prisma and arch-nestjs in one project, with what tests/nestjs-example/ adds."""
    root = make_project(tmp_path_factory.mktemp("box-office") / "project")
    scaffold.scaffold_stack(root, PRISMA_SKILL, skip_install=True)
    write(root, box_office_on_prisma() | REWARDS_MODULE | example() | spec("nestjs-program.spec.ts"))
    shutil.copytree(TESTS / "nestjs-example", root, dirs_exist_ok=True)
    emit(root)
    plan(root, "first")
    return root


def test_the_packages_of_these_tests_are_those_of_the_template():
    of_the_template = json.loads((ARCH_DIR / "arch-core/template/package.json").read_text(encoding="utf-8"))["devDependencies"]
    ours = json.loads((PACKAGES / "package.json").read_text(encoding="utf-8"))
    assert of_the_template.items() <= ours["devDependencies"].items()


def test_the_template_passes_the_whole_check_and_answers_as_the_contract_says(server_project):
    check(server_project)
    code, out = run(server_project, "node_modules/.bin/vitest", "run")
    assert code == 0, out


def test_the_skill_names_the_versions_that_these_tests_use():
    ours = json.loads((PACKAGES / "package.json").read_text(encoding="utf-8"))
    text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    ours = ours["dependencies"] | ours["devDependencies"]
    for name in ("@nestjs/common", "@nestjs/core", "@nestjs/platform-node", "reflect-metadata", "rxjs", "esbuild"):
        assert f"{name}@{ours[name]}" in text


def test_the_example_passes_the_check(box_office):
    check(box_office)


def test_the_example_works_on_postgresql_and_as_a_built_program(box_office, server, tmp_path):  # noqa: F811
    text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    build = json.loads("{" + re.search(r"```json\n(.*?)```", text, re.DOTALL).group(1) + "}")["build"].split()
    root = Path(shutil.copytree(box_office, tmp_path / "project", symlinks=True))
    # The built program gets a card company that is slow enough to be stopped halfway.
    cards = "src/modules/tickets/infrastructure/external/pretended-cards.adapter.ts"
    asked = "    async charge({ reference }: { readonly reference: string }): Promise<Answer> {\n"
    replace(root, cards, asked, asked + "      await new Promise((resolve) => setTimeout(resolve, 400));\n")
    code, out = run(root, f"node_modules/.bin/{build[0]}", *build[1:])
    assert code == 0, out
    shutil.copy(box_office / cards, root / cards)
    code, out = run(root, "node_modules/.bin/vitest", "run", "test/", TEST_DATABASE_URL=server[1])
    assert code == 0 and "Test Files  2 passed" in re.sub(r"\x1b\[[0-9;]*m", "", out), out


@pytest.fixture(scope="session")
def someone_elses(server_project, tmp_path_factory):
    root = Path(shutil.copytree(server_project, tmp_path_factory.mktemp("someone-elses") / "project", symlinks=True))
    walk, = re.findall(r"```typescript\n(const rightBodies: .*?)```", (SKILL / "SKILL.md").read_text(encoding="utf-8"), re.DOTALL)
    file, = spec("nestjs-someone-elses.spec.ts").items()
    write(root, {file[0]: file[1] + walk})
    return root


@pytest.mark.parametrize("hole, failed", [("none", 0), ("show", 1), ("rename", 1), ("cancel", 1), ("hint", 1)])
def test_the_walk_over_the_routes_finds_a_hole(someone_elses, tmp_path, hole, failed):
    root = Path(shutil.copytree(someone_elses, tmp_path / "project", symlinks=True))
    replace(root, "test/nestjs-someone-elses.spec.ts", 'const HOLE: string = "none"', f'const HOLE: string = "{hole}"')
    code, out = run(root, "node_modules/.bin/vitest", "run", "test/nestjs-someone-elses.spec.ts")
    assert run(root, "node_modules/.bin/tsc", "--noEmit") == (0, "")
    assert (f"{failed} failed" in out if failed else code == 0) and f"{3 - failed} passed" in out, out


def test_the_walk_fails_for_a_route_whose_right_body_is_missing(someone_elses, tmp_path):
    root = Path(shutil.copytree(someone_elses, tmp_path / "project", symlinks=True))
    replace(root, "test/nestjs-someone-elses.spec.ts", '= { renameSale: { name: "Front row" } };', "= {};")
    code, out = run(root, "node_modules/.bin/vitest", "run", "test/nestjs-someone-elses.spec.ts")
    assert code != 0 and "1 failed" in out and "2 passed" in out, out


# file, what is there, what replaces it
SAFEGUARDS = {
    "the guard": (SERVER, "  app.useGlobalGuards(onlySignedIn(signIn));\n", ""),
    "an empty id is nobody": (RESPONSES, "if (!signedInId)", "if (signedInId === null)"),
    "the name of a cookie": (RESPONSES, "cookie.startsWith(`${name}=`)", "cookie.includes(`${name}=`)"),
    "the check of the table": (RESPONSES, "if (faults.length > 0)", "if (faults.length > 99)"),
    "the answers to failures": (SERVER, "  app.useGlobalFilters(new FailureAnswers(adapter));\n", ""),
    "the log of what broke": (RESPONSES, "    this.log.error(error);\n", ""),
    "the protection against other sites": (SERVER, "  app.enableCsrfProtection({ trustedOrigins: [...trustedOrigins] });\n", ""),
    "the security headers": (SERVER, "  app.useSecurityHeaders();\n", ""),
    "every body is JSON": (SERVER, 'app.useBodyParser("json", { type: isNoUpload });', 'app.useBodyParser("json");'),
    "a file is no JSON": (SERVER, "{ type: isNoUpload }", "{ type: () => true }"),
    "the bytes of a body": (SERVER, "    rawBody: true,\n", ""),
    "nobody is not an id": (RESPONSES, 'if (signedInId === "") throw', 'if (signedInId === "-") throw'),
    "the exit code of a stop that fails": (SERVER, 'error("stopping failed", error);\n      process.exit(1);', 'error("stopping failed", error);\n      process.exit(0);'),
    "the limit of the whole stop": (SERVER, "    }, mostMilliseconds);\n    try {", "    }, mostMilliseconds + 60_000);\n    try {"),
    "one route for each address": (SERVER, '    routeConflictPolicy: { duplicate: "error", shadow: "error" },\n', ""),
    "every answer is JSON": (RESPONSES, "return JSON.stringify(body);", "return body;"),
    "the key exchange": (SERVER, ', ecdhCurve: "X25519MLKEM768:secp384r1"', ""),
    "the end of the loop": (SERVER, "      stopping.abort();\n", ""),
    "the limit of stop": (SERVER, "await Promise.race([Promise.all(loops), wait(mostMilliseconds, allEnded.signal)]);", "await Promise.all(loops);"),
    "the name of a stuck job": (SERVER, "if (busy.size > 0)", "if (busy.size > 99)"),
    "the order of the end": (SERVER, "    await running.stop();\n    await closeLast();\n", "    await closeLast();\n    await running.stop();\n"),
    "one end for two calls": (SERVER, "(closing ??= closeAll())", "closeAll()"),
    "a job that fails goes on": (SERVER, "  } catch (error) {\n    new Logger(\"Jobs\")", "  } catch (error) {\n    if (error) throw error;\n    new Logger(\"Jobs\")"),
}


@pytest.mark.parametrize("safeguard", SAFEGUARDS)
def test_the_tests_notice_a_safeguard_that_is_missing(server_project, tmp_path, safeguard):
    root = Path(shutil.copytree(server_project, tmp_path / "project", symlinks=True))
    replace(root, *SAFEGUARDS[safeguard])
    code, out = run(root, "node_modules/.bin/vitest", "run", "test/nestjs-server.spec.ts", "--testTimeout", "3000", "--hookTimeout", "3000")
    assert code != 0 and "Tests " in out, out

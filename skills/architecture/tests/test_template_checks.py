"""The template's checkers, run on a copy of it: a clean mini project passes, each planted violation fails the right one."""

import shutil
import subprocess

import pytest

from conftest import ARCH_DIR

TEMPLATE = ARCH_DIR / "arch-core" / "template"
MODULE = "src/modules/demo"

CLEAN = {
    f"{MODULE}/domain/rules/double.rule.ts": "export const double = (n: number): number => n * 2;\n",
    f"{MODULE}/domain/value-objects/code.vo.ts": (
        "declare const brand: unique symbol;\n"
        "export type Code = string & { readonly [brand]: true };\n"
        "export const codeFrom = (text: string): Code => text as Code;\n"
    ),
    f"{MODULE}/application/use-cases/run-double.use-case.ts": (
        'import { double } from "../../domain/rules/double.rule";\nexport const runDouble = (n: number) => double(n);\n'
    ),
    f"{MODULE}/demo.public-api.ts": 'export { runDouble } from "./application/use-cases/run-double.use-case";\n',
    "src/modules/other/other.public-api.ts": "export const other = 1;\n",
}

VIOLATIONS = {
    "node-builtin-in-domain": (
        {f"{MODULE}/domain/rules/read.rule.ts": 'import { readFileSync } from "node:fs";\nexport const read = readFileSync;\n'},
        "arch", "core-uses-no-node-builtins",
    ),
    "application-imports-infrastructure": (
        {
            f"{MODULE}/infrastructure/adapters/clock.adapter.ts": "export const clock = 1;\n",
            f"{MODULE}/application/use-cases/bad.use-case.ts": 'import { clock } from "../../infrastructure/adapters/clock.adapter";\nexport const bad = clock;\n',
        },
        "arch", "application-is-framework-free",
    ),
    "other-module-without-public-api": (
        {
            "src/modules/other/application/use-cases/peek.use-case.ts": (
                'import { double } from "../../../demo/domain/rules/double.rule";\nexport const peek = double;\n'
            )
        },
        "arch", "other-modules-only-through-public-api",
    ),
    "circular-import": (
        {
            f"{MODULE}/domain/rules/a.rule.ts": 'import { b } from "./b.rule";\nexport const a = () => b;\n',
            f"{MODULE}/domain/rules/b.rule.ts": 'import { a } from "./a.rule";\nexport const b = () => a;\n',
        },
        "arch", "no-circular",
    ),
    "package-in-domain": (
        {f"{MODULE}/domain/rules/zod.rule.ts": 'import { z } from "vitest";\nexport const schema = z;\n'},
        "arch", "domain-uses-no-packages",
    ),
    "package-in-application": (
        {f"{MODULE}/application/use-cases/pkg.use-case.ts": 'import { vi } from "vitest";\nexport const pkg = vi;\n'},
        "arch", "application-uses-no-packages",
    ),
    "cast-readonly": (
        {f"{MODULE}/application/use-cases/c.use-case.ts": 'export const a = (v: string) => v as readonly Email[];\n'},
        "casts", "c.use-case.ts",
    ),
    "cast-paren": (
        {f"{MODULE}/application/use-cases/c.use-case.ts": 'export const a = (v: string) => v as (Email);\n'},
        "casts", "c.use-case.ts",
    ),
    "cast-template": (
        {f"{MODULE}/application/use-cases/c.use-case.ts": 'export const a = (v: string) => `${v as Email}`;\n'},
        "casts", "c.use-case.ts",
    ),
    "cast-split": (
        {f"{MODULE}/application/use-cases/c.use-case.ts": 'export const a = (v: string) => v as\n  Email;\n'},
        "casts", "c.use-case.ts",
    ),
    "misnamed-file": ({f"{MODULE}/domain/rules/helpers.ts": "export const h = 1;\n"}, "names", "helpers.ts"),
    "cast-in-application": (
        {f"{MODULE}/application/use-cases/cast.use-case.ts": 'export const code = "a" as Email;\n'},
        "casts", "cast.use-case.ts:1",
    ),
}


@pytest.fixture
def project(tmp_path):
    if shutil.which("pnpm") is None or not (TEMPLATE / "node_modules").is_dir():
        pytest.fail("run pnpm --dir skills/architecture/arch-core/template install --frozen-lockfile first")
    root = tmp_path / "project"
    shutil.copytree(TEMPLATE, root, ignore=shutil.ignore_patterns("node_modules"))
    (root / "node_modules").symlink_to(TEMPLATE / "node_modules")
    write(root, CLEAN)
    return root


def write(root, files):
    for rel, text in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


def run(root, script):
    done = subprocess.run(["pnpm", "run", "--silent", script], cwd=root, capture_output=True, text=True)
    return done.returncode, done.stdout + done.stderr


@pytest.mark.parametrize("script", ["names", "casts", "arch"])
def test_a_clean_project_passes(project, script):
    code, output = run(project, script)
    assert code == 0, output


@pytest.mark.parametrize("case", VIOLATIONS)
def test_a_planted_violation_fails_the_right_check(project, case):
    files, script, expected = VIOLATIONS[case]
    write(project, files)
    code, output = run(project, script)
    assert code != 0 and expected in output, output


def test_a_cast_inside_a_value_object_is_allowed(project):
    assert run(project, "casts")[0] == 0
    assert "as Code" in (project / f"{MODULE}/domain/value-objects/code.vo.ts").read_text(encoding="utf-8")


def test_a_scaffolded_project_passes_its_own_check(tmp_path):
    import scaffold

    if shutil.which("pnpm") is None or not (TEMPLATE / "node_modules").is_dir():
        pytest.fail("run pnpm --dir skills/architecture/arch-core/template install --frozen-lockfile first")
    root = tmp_path / "scaffolded"
    root.mkdir()
    scaffold.scaffold(root, skip_install=True)
    (root / "node_modules").symlink_to(TEMPLATE / "node_modules")
    write(root, CLEAN)
    code, output = run(root, "check")
    assert code == 0, output
    assert (root / "docs/architecture/contract.md").is_file()


def test_harmless_as_text_is_not_a_cast(project):
    write(project, {
        f"{MODULE}/application/use-cases/ok.use-case.ts": (
            "import {\n  double as twice,\n} from \"../../domain/rules/double.rule\";\n"
            "// stored as Email\nexport const ok = twice(1);\nexport const k = [1] as const;\n"
        )
    })
    code, output = run(project, "casts")
    assert code == 0, output

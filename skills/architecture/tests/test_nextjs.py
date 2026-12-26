"""The template and the example of arch-nextjs, in a project made by scaffold.py.

The tests in a browser use the Chrome that is installed, and are skipped without it.
"""

import json
import shutil
import socket
from pathlib import Path

import pytest

import scaffold
from conftest import ARCH_DIR
from test_prisma import replace, run, write

SKILL = ARCH_DIR / "arch-nextjs"
TESTS = Path(__file__).parent
PACKAGES = TESTS / "nextjs-project"
EXAMPLE = TESTS / "nextjs-example"
START_CHROME = 'const { chromium } = require("@playwright/test"); chromium.launch({ channel: "chrome" }).then((chrome) => chrome.close())'


def free_port():
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


def ours(name, folder):
    return {f"{folder}/{name}": (TESTS / name).read_text(encoding="utf-8")}


def make_project(root, install=True):
    """What a user has after scaffold.py and the commands that connect Next.js. Only `next build` does not follow a link to another node_modules."""
    if not (PACKAGES / "node_modules").is_dir():
        pytest.fail("run pnpm --dir skills/architecture/tests/nextjs-project install --frozen-lockfile first")
    root.mkdir(parents=True)
    scaffold.scaffold(root, skip_install=True)
    scaffold.scaffold_stack(root, SKILL, skip_install=True)
    for name in scaffold.PACKAGE_FILES:
        shutil.copy(PACKAGES / name, root / name)
    shutil.copytree(EXAMPLE / "src/shared/ui", root / "src/shared/ui")
    if not install:
        (root / "node_modules").symlink_to(PACKAGES / "node_modules")
        return root
    replace(root, "playwright.config.ts", "const PORT = 3123;", f"const PORT = {free_port()};")
    code, out = run(root, "pnpm", "install", "--offline", "--frozen-lockfile")
    assert code == 0, out
    return root


@pytest.fixture(scope="session")
def new_project(tmp_path_factory):
    root = make_project(tmp_path_factory.mktemp("nextjs") / "project")
    assert run(root, "git", "init", "--quiet")[0] == run(root, "git", "add", ".")[0] == 0
    return root


@pytest.fixture(scope="session")
def lending_desk(tmp_path_factory):
    root = make_project(tmp_path_factory.mktemp("lending-desk") / "project")
    shutil.copytree(EXAMPLE, root, dirs_exist_ok=True)
    write(root, ours("nextjs-form.spec.ts", "test"))
    return root


@pytest.fixture(scope="session")
def chrome():
    code, out = run(PACKAGES, "node", "-e", START_CHROME)
    if code != 0:
        pytest.skip(f"no Chrome: {out}")


def test_the_packages_of_these_tests_are_those_of_the_template():
    of_the_template = json.loads((ARCH_DIR / "arch-core/template/package.json").read_text(encoding="utf-8"))["devDependencies"]
    ours = json.loads((PACKAGES / "package.json").read_text(encoding="utf-8"))
    assert of_the_template.items() <= ours["devDependencies"].items()


def written_since_git_add(root):
    return [line for line in run(root, "git", "status", "--porcelain")[1].splitlines() if not line.startswith("A  ")]


def test_a_new_project_passes_the_check(new_project):
    code, out = run(new_project, "pnpm", "check")
    assert code == 0, out
    assert written_since_git_add(new_project) == []


def test_a_new_project_shows_its_first_page(new_project, chrome):
    code, out = run(new_project, "pnpm", "browser")
    assert code == 0 and "1 passed" in out, out
    assert written_since_git_add(new_project) == []


def test_the_example_passes_the_whole_check(lending_desk):
    code, out = run(lending_desk, "pnpm", "check")
    assert code == 0, out


def test_what_must_not_compile_does_not(tmp_path):
    root = make_project(tmp_path / "project")
    shutil.copytree(EXAMPLE, root, dirs_exist_ok=True)
    write(root, ours("nextjs-must-not-compile.tsx", "src/features/loans"))
    code, out = run(root, "pnpm", "exec", "next", "typegen")
    assert code == 0, out
    assert run(root, "node_modules/.bin/tsc", "--noEmit") == (0, "")


def test_a_person_can_use_the_example(lending_desk, chrome, tmp_path):
    code, out = run(lending_desk, "pnpm", "browser", LENDING_BREAKS=str(tmp_path / "breaks"))
    assert code == 0 and "skipped" not in out, out

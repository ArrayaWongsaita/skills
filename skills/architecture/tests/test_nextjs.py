"""The template and the example of arch-nextjs, in a project made by scaffold.py.

The tests in a browser use the Chrome that is installed, and are skipped without it.
"""

import json
import re
import shutil
import socket
import subprocess
import time
from pathlib import Path

import pytest

import scaffold
from conftest import ARCH_DIR
from test_prisma import ENV, replace, run, write

SKILL = ARCH_DIR / "arch-nextjs"
NESTJS_SKILL = ARCH_DIR / "arch-nestjs"
API_REFERENCE = "references/in-front-of-an-api.md"
TESTS = Path(__file__).parent
PACKAGES = TESTS / "nextjs-project"
EXAMPLE = TESTS / "nextjs-example"
START_CHROME = 'const { chromium } = require("@playwright/test"); chromium.launch({ channel: "chrome" }).then((chrome) => chrome.close())'


def free_port():
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


def ours(folder, *names):
    return {f"{folder}/{name}": (TESTS / name).read_text(encoding="utf-8") for name in names}


def blocks(rel):
    """The code blocks of a document that start with a path, in their order."""
    return re.findall(r"```tsx?\n// (src/\S+)\n(.*?)```", (SKILL / rel).read_text(encoding="utf-8"), re.DOTALL)


def wait_for(port):
    for _ in range(100):
        with socket.socket() as probe:
            if probe.connect_ex(("127.0.0.1", port)) == 0:
                return
        time.sleep(0.1)
    pytest.fail(f"nothing listens on {port}")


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


def make_lending_desk(root, install=True):
    """The example. It is connected to arch-nestjs too, because its modules also run behind a server."""
    make_project(root, install)
    scaffold.scaffold_stack(root, NESTJS_SKILL, skip_install=True)
    return Path(shutil.copytree(EXAMPLE, root, dirs_exist_ok=True))


@pytest.fixture(scope="session")
def new_project(tmp_path_factory):
    root = make_project(tmp_path_factory.mktemp("nextjs") / "project")
    assert run(root, "git", "init", "--quiet")[0] == run(root, "git", "add", ".")[0] == 0
    return root


@pytest.fixture(scope="session")
def lending_desk(tmp_path_factory):
    root = make_lending_desk(tmp_path_factory.mktemp("lending-desk") / "project")
    write(root, ours("test", "nextjs-form.spec.ts", "nextjs-door.spec.ts", "nextjs-api.spec.ts", "nextjs-other-program.ts") | dict(blocks(API_REFERENCE)[1:2]))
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
    """And the two files for an API of its own do, beside the host of the example."""
    root = make_lending_desk(tmp_path / "project", install=False)
    _, api, (_, host_of_an_api) = blocks(API_REFERENCE)
    write(root, ours("src/features/loans", "nextjs-must-not-compile.tsx") | dict([api]) | {"src/hosts/nextjs-loans-api.host.ts": host_of_an_api})
    code, out = run(root, "pnpm", "exec", "next", "typegen")
    assert code == 0, out
    assert run(root, "node_modules/.bin/tsc", "--noEmit") == (0, "")


def test_a_person_can_use_the_example(lending_desk, chrome, tmp_path):
    code, out = run(lending_desk, "pnpm", "browser", LENDING_BREAKS=str(tmp_path / "breaks"))
    assert code == 0 and "skipped" not in out, out


def test_a_person_can_use_the_example_in_front_of_a_server(chrome, tmp_path):
    """Only the host changes. The store that breaks is now in the server."""
    root = make_lending_desk(tmp_path / "project")
    write(root, dict(blocks(API_REFERENCE)[:1]))
    code, out = run(root, "pnpm", "build")
    assert code == 0, out
    port, breaks = free_port(), str(tmp_path / "breaks")
    server = subprocess.Popen(["pnpm", "start"], cwd=root, env={**ENV, "PORT": str(port), "LENDING_BREAKS": breaks}, stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
    try:
        wait_for(port)
        code, out = run(root, "pnpm", "browser", API_ADDRESS=f"http://127.0.0.1:{port}", LENDING_BREAKS=breaks)
        assert code == 0 and "skipped" not in out, out
    finally:
        server.terminate()
        server.wait(timeout=30)

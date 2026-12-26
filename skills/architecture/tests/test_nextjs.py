"""The template and the example of arch-nextjs, in a project made by scaffold.py.

The tests in a browser use the Chrome that is installed, and are skipped without it.
"""

import json
import re
import shlex
import shutil
import socket
import subprocess
import threading
import time
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.request import urlopen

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
# Text between tags, a text in quotes that begins with a capital letter, and a language such as "en-GB". In the shared parts a person reads that.
WHAT_A_PERSON_READS = """
const ts = require("typescript"), { readFileSync } = require("node:fs");
for (const file of process.argv.slice(1)) {
  const visit = (node) => {
    if ((ts.isJsxText(node) && /\\p{L}/u.test(node.text)) || (ts.isStringLiteral(node) && /^(\\p{Lu}(?!\\p{Lu})|[a-z]{2}-[A-Z]{2}$)/u.test(node.text))) console.log(`${file.split("/").at(-1)}: ${node.text.trim()}`);
    ts.forEachChild(node, visit);
  };
  visit(ts.createSourceFile(file, readFileSync(file, "utf8"), ts.ScriptTarget.Latest, true, ts.ScriptKind.TSX));
}
"""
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


SHOWN = blocks("SKILL.md")


def lines_of(code):
    return [line.strip() for line in code.splitlines() if line.strip()]


def connect_commands(skill):
    """The commands that connect a stack, each as a list of its words."""
    text = (skill / "SKILL.md").read_text(encoding="utf-8")
    return [shlex.split(line) for line in re.search(r"```bash\n(.*?)```", text, re.DOTALL).group(1).splitlines()]


def packages_of(commands):
    added = [word for command in commands if command[:2] == ["pnpm", "add"] for word in command[2:] if word != "-D"]
    return dict(re.fullmatch(r"(@?[^@]+)@?(.*)", word).groups() for word in added)


def wait_for(port):
    for _ in range(100):
        with socket.socket() as probe:
            if probe.connect_ex(("127.0.0.1", port)) == 0:
                return
        time.sleep(0.1)
    pytest.fail(f"nothing listens on {port}")


@contextmanager
def running(root, *command, port, **env):
    program = subprocess.Popen(command, cwd=root, env={**ENV, **env}, stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
    try:
        wait_for(port)
        yield
    finally:
        program.terminate()
        program.wait(timeout=30)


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


def make_project_with_a_server(root, install=True):
    """Connected to arch-nestjs too, because the modules of our apps also run behind a server."""
    make_project(root, install)
    scaffold.scaffold_stack(root, NESTJS_SKILL, skip_install=True)
    return root


def make_lending_desk(root, install=True):
    return Path(shutil.copytree(EXAMPLE, make_project_with_a_server(root, install), dirs_exist_ok=True))


@pytest.fixture(scope="session")
def new_project(tmp_path_factory):
    root = make_project(tmp_path_factory.mktemp("nextjs") / "project")
    assert run(root, "git", "init", "--quiet")[0] == run(root, "git", "add", ".")[0] == 0
    return root


@pytest.fixture(scope="session")
def lending_desk(tmp_path_factory):
    root = make_lending_desk(tmp_path_factory.mktemp("lending-desk") / "project")
    write(root, ours("test", "nextjs-form.spec.ts", "nextjs-typed.spec.ts", "nextjs-door.spec.ts", "nextjs-api.spec.ts", "nextjs-other-program.ts") | dict(blocks(API_REFERENCE)[1:2]))
    return root


@pytest.fixture(scope="session")
def desk_before_a_server(tmp_path_factory):
    """The business is in another program. Only the host changes."""
    root = make_lending_desk(tmp_path_factory.mktemp("before-a-server") / "project")
    write(root, dict(blocks(API_REFERENCE)[:1]))
    for script in ("build", "build:web"):
        code, out = run(root, "pnpm", script)
        assert code == 0, out
    return root


@pytest.fixture(scope="session")
def chrome():
    code, out = run(PACKAGES, "node", "-e", START_CHROME)
    if code != 0:
        pytest.skip(f"no Chrome: {out}")


@pytest.mark.parametrize(("rel", "code"), SHOWN, ids=[rel for rel, _ in SHOWN])
def test_the_code_in_the_skill_is_the_code_of_the_example(rel, code):
    """A block may leave lines out. Those that it shows stand in the example, in the same order."""
    of_the_example = iter(lines_of((EXAMPLE / rel).read_text(encoding="utf-8")))
    assert [line for line in lines_of(code) if line not in of_the_example] == []


def test_a_sign_in_that_believes_every_cookie_says_so_wherever_it_is_shown():
    """Whoever copies it into an app for real people lets everybody in under every name."""
    hosts = [code for _, code in SHOWN + blocks(API_REFERENCE) if "token-of-" in code]
    assert len(hosts) == 2 and [code for code in hosts if "// Pretended: " not in code] == []


def test_the_packages_of_these_tests_are_those_that_the_commands_add():
    of_the_core = json.loads((ARCH_DIR / "arch-core/template/package.json").read_text(encoding="utf-8"))["devDependencies"]
    ours = json.loads((PACKAGES / "package.json").read_text(encoding="utf-8"))
    versions = ours["dependencies"] | ours["devDependencies"]
    added = packages_of(connect_commands(SKILL)) | packages_of(connect_commands(NESTJS_SKILL))
    assert of_the_core.items() <= versions.items()
    assert versions.keys() == added.keys() | of_the_core.keys()
    assert [f"{name}@{version}" for name, version in added.items() if version not in ("", versions[name])] == []


def test_the_connect_commands_bring_the_parts_and_the_scripts_of_these_tests(tmp_path):
    commands = connect_commands(SKILL)
    [parts] = [command[5:] for command in commands if command[:5] == ["pnpm", "exec", "shadcn", "add", "--yes"]]
    assert parts and [part for part in parts if not (EXAMPLE / f"src/shared/ui/{part}.tsx").is_file()] == []

    ours = json.loads((PACKAGES / "package.json").read_text(encoding="utf-8"))["scripts"]
    beside_a_server = re.search(r"`(pnpm pkg set 'scripts\[.+?)`", (SKILL / "SKILL.md").read_text(encoding="utf-8")).group(1)
    [alone] = [command for command in commands if command[:3] == ["pnpm", "pkg", "set"]]
    for command in (alone, shlex.split(beside_a_server)):
        write(tmp_path, {"package.json": "{}"})
        code, out = run(tmp_path, *command)
        assert code == 0, out
        written = json.loads((tmp_path / "package.json").read_text(encoding="utf-8"))["scripts"]
        names = {"build": "build:web", "start": "start:web"}
        assert written and {names.get(name, name): does for name, does in written.items()}.items() <= ours.items()


def test_the_language_of_an_app_stands_in_one_file():
    """An app in another language changes this file, and scaffold.py still brings all the others up to date."""
    src = SKILL / "template/src"
    parts = [src / "app/error.tsx", src / "app/not-found.tsx", *sorted((src / "shared/blocks").iterdir()), *sorted((src / "shared/form").iterdir())]
    code, out = run(PACKAGES, "node", "-e", WHAT_A_PERSON_READS, *map(str, parts))
    assert code == 0, out
    said = [line.split(": ", 1) for line in out.splitlines()]
    assert said and {file for file, _ in said} == {"language.ts"}, out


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


def test_the_start_projects_of_the_eval_pass_the_check(tmp_path):
    """The one of the first task, and what the second task adds to it."""
    root = make_project_with_a_server(tmp_path / "project", install=False)
    for business in ("repair-shop/src", "repair-shop/invoices/src"):
        shutil.copytree(TESTS / business, root / "src", dirs_exist_ok=True)
        code, out = run(root, "pnpm", "check")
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


def test_a_person_can_use_the_example_in_front_of_a_server(desk_before_a_server, chrome, tmp_path):
    """The store that breaks is now in the server."""
    port, breaks = free_port(), str(tmp_path / "breaks")
    with running(desk_before_a_server, "pnpm", "start", port=port, PORT=str(port), LENDING_BREAKS=breaks):
        code, out = run(desk_before_a_server, "pnpm", "exec", "playwright", "test", API_ADDRESS=f"http://127.0.0.1:{port}", LENDING_BREAKS=breaks)
        assert code == 0 and "skipped" not in out, out


def test_parts_of_a_page_that_ask_the_same_send_one_request(desk_before_a_server):
    """Next.js does this for a `fetch`, but not for one with a time limit. The next page asks again."""
    asked = []

    class NothingThere(BaseHTTPRequestHandler):
        def do_GET(self):
            asked.append(self.path)
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"[]")

        def log_message(self, *_):
            pass

    port = free_port()
    with ThreadingHTTPServer(("127.0.0.1", 0), NothingThere) as api:
        threading.Thread(target=api.serve_forever, daemon=True).start()
        with running(desk_before_a_server, "node_modules/.bin/next", "start", "-p", str(port), port=port, API_ADDRESS=f"http://127.0.0.1:{api.server_port}"):
            pages = [urlopen(f"http://127.0.0.1:{port}/lab").read().decode() for _ in range(2)]
        api.shutdown()
    assert [page.count("<p>0 pieces</p>") for page in pages] == [2, 2]
    assert asked == ["/equipment?words=&kind="] * 2
